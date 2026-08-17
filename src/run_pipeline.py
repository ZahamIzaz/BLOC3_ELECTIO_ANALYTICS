from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
SQL = PROJECT_ROOT / "database" / "sql"
LOG_DIR = PROJECT_ROOT / "outputs" / "pipeline"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / f"pipeline_{dt.datetime.now():%Y%m%d_%H%M%S}.log"

POSTGRES_SERVICE = "postgres"
POSTGRES_USER = "electio"
POSTGRES_DB = "electio_analytics"


# ============================================================
# OUTILS
# ============================================================

def log(message: str = "") -> None:
    print(message)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def run(command: list[str], label: str, stdin_text: str | None = None) -> None:
    log(f"\n[START] {label}")
    start = time.perf_counter()

    result = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        input=stdin_text,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )

    if result.stdout:
        for line in result.stdout.rstrip().splitlines():
            log("    " + line)

    duration = time.perf_counter() - start

    if result.returncode != 0:
        log(f"[KO] {label} ({duration:.1f}s)")
        raise RuntimeError(f"Echec : {label}")

    log(f"[OK] {label} ({duration:.1f}s)")


def run_python(script_name: str, label: str) -> None:
    path = SRC / script_name
    if not path.exists():
        raise FileNotFoundError(f"Script absent : {path}")

    run([sys.executable, str(path)], label)


def run_group(title: str, steps: list[tuple[str, str]]) -> None:
    log("\n" + "=" * 70)
    log(title)
    log("=" * 70)

    for label, script in steps:
        run_python(script, label)


# ============================================================
# ETAPES
# ============================================================

EXTRACTION = [
    ("Extraction élections 2017/2022", "extract_elections.py"),
    ("Extraction présidentielle 2012", "extract_election_2012.py"),
]

TRANSFORMATIONS = [
    ("Transformation élections", "transform_elections.py"),
    ("Construction dataset électoral", "build_electoral_dataset.py"),
    ("Transformation démographie", "transform_demographie.py"),
    ("Transformation emploi", "transform_emploi.py"),
    ("Transformation revenus", "transform_revenus.py"),
    ("Transformation entreprises", "transform_entreprises.py"),
    ("Transformation associations", "transform_associations.py"),
    ("Transformation sécurité", "transform_securite.py"),
]

AUDITS = [
    ("Audit géographie 2012", "audit_geographie_2012.py"),
    ("Audit ex aequo 2012", "audit_ties_2012.py"),
    ("Audit ex aequo 2017/2022", "audit_ties_2017_2022.py"),
    ("Audit sécurité", "audit_securite.py"),
]

HISTORIQUE = [
    ("Construction historique électoral", "build_electoral_history.py"),
    ("Correction finale des ex aequo", "fix_electoral_ties.py"),
]

ANALYSE = [
    ("Construction dataset analytique", "build_analytic_dataset.py"),
    ("Analyse exploratoire / corrélations", "eda_structurel.py"),
]

ML = [
    ("Comparaison finale des modèles", "compare_models_final.py"),
    ("Ablation historique / socio", "ablation_historique.py"),
    ("Scénarios N+1 / N+2 / N+3", "build_scenarios_n123.py"),
]


# ============================================================
# POSTGRESQL
# ============================================================

def postgres_scalar(query: str) -> str:
    result = subprocess.run(
        [
            "docker", "compose", "exec", "-T", POSTGRES_SERVICE,
            "psql", "-t", "-A", "-v", "ON_ERROR_STOP=1",
            "-U", POSTGRES_USER, "-d", POSTGRES_DB,
            "-c", query,
        ],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.returncode != 0:
        raise RuntimeError(result.stdout)

    return result.stdout.strip()


def execute_sql(filename: str, label: str) -> None:
    path = SQL / filename
    sql_text = path.read_text(encoding="utf-8")

    run(
        [
            "docker", "compose", "exec", "-T", POSTGRES_SERVICE,
            "psql", "-v", "ON_ERROR_STOP=1",
            "-U", POSTGRES_USER, "-d", POSTGRES_DB,
        ],
        label,
        stdin_text=sql_text,
    )


def load_dwh() -> None:
    log("\n" + "=" * 70)
    log("POSTGRESQL / DWH")
    log("=" * 70)

    run(
        ["docker", "compose", "up", "-d", POSTGRES_SERVICE],
        "Démarrage PostgreSQL",
    )

    # Attendre que PostgreSQL réponde.
    for attempt in range(30):
        result = subprocess.run(
            [
                "docker", "compose", "exec", "-T", POSTGRES_SERVICE,
                "pg_isready", "-U", POSTGRES_USER, "-d", POSTGRES_DB,
            ],
            cwd=PROJECT_ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        if result.returncode == 0:
            break

        time.sleep(2)
    else:
        raise RuntimeError("PostgreSQL ne répond pas.")

    # Créer le schéma seulement s'il n'existe pas déjà.
    schema_exists = postgres_scalar(
        "SELECT CASE WHEN to_regclass('dwh.dim_commune') IS NULL "
        "THEN '0' ELSE '1' END;"
    )

    if schema_exists == "0":
        execute_sql("01_schema.sql", "Création du schéma DWH")
    else:
        log("[OK] Schéma DWH déjà présent")

    run_python("load_dwh.py", "Chargement du DWH")
    execute_sql("02_marts_powerbi.sql", "Création / mise à jour des marts")

    checks = {
        "dwh.dim_commune": 533,
        "dwh.fact_indicateur": 15990,
        "dwh.fact_election": 7995,
        "dwh.fact_scenario": 6396,
        "mart.v_elections_communes": 1599,
        "mart.v_scenarios_communes": 1599,
        "mart.v_powerbi_electoral": 1066,
        "mart.v_scenarios_resume": 12,
    }

    log("\nContrôle des volumes DWH :")

    for table, expected in checks.items():
        count = int(postgres_scalar(f"SELECT COUNT(*) FROM {table};"))
        status = "OK" if count == expected else "WARN"
        log(f"[{status}] {table}: {count} (attendu {expected})")


# ============================================================
# CONTROLES FINAUX
# ============================================================

def check_outputs() -> None:
    log("\n" + "=" * 70)
    log("CONTROLES FINAUX")
    log("=" * 70)

    expected = [
        "data/processed/electio_analytics_communes.parquet",
        "data/processed/electoral_history_features.parquet",
        "outputs/eda/correlations_features_scores_politiques.csv",
        "outputs/ml/final/comparaison_finale_modeles.csv",
        "outputs/ml/final/ablation_historique_socio.csv",
        "outputs/scenarios/scenarios_n123_communes.csv",
    ]

    missing = []

    for relative in expected:
        path = PROJECT_ROOT / relative
        if path.exists():
            log(f"[OK] {relative}")
        else:
            log(f"[KO] {relative}")
            missing.append(relative)

    if missing:
        raise RuntimeError(
            "Sorties finales manquantes : " + ", ".join(missing)
        )


# ============================================================
# MAIN
# ============================================================

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pipeline reproductible Electio-Analytics"
    )

    parser.add_argument(
        "--extract",
        action="store_true",
        help="Rejoue aussi les scripts d'extraction des données brutes.",
    )

    parser.add_argument(
        "--skip-audits",
        action="store_true",
        help="Ignore les scripts d'audit.",
    )

    parser.add_argument(
        "--skip-db",
        action="store_true",
        help="Ne recharge pas PostgreSQL et les marts.",
    )

    args = parser.parse_args()

    start = dt.datetime.now()

    log("=" * 70)
    log("PIPELINE ELECTIO-ANALYTICS")
    log("=" * 70)
    log(f"Projet : {PROJECT_ROOT}")
    log(f"Python : {sys.executable}")
    log(f"Début  : {start:%Y-%m-%d %H:%M:%S}")
    log(f"Log    : {LOG_FILE.relative_to(PROJECT_ROOT)}")

    try:
        if args.extract:
            run_group("1. EXTRACTION", EXTRACTION)
        else:
            log("\n1. EXTRACTION ignorée : utilisation des fichiers RAW existants.")
            log("   Pour tout rejouer : python .\\src\\run_pipeline.py --extract")

        run_group("2. TRANSFORMATIONS", TRANSFORMATIONS)

        if not args.skip_audits:
            run_group("3. AUDITS", AUDITS)

        run_group("4. HISTORIQUE ELECTORAL", HISTORIQUE)
        run_group("5. DATASET ANALYTIQUE / EDA", ANALYSE)
        run_group("6. MACHINE LEARNING / SCENARIOS", ML)

        check_outputs()

        if not args.skip_db:
            load_dwh()
        else:
            log("\n7. DWH ignoré (--skip-db)")

        end = dt.datetime.now()

        log("\n" + "=" * 70)
        log("PIPELINE TERMINE AVEC SUCCES")
        log("=" * 70)
        log(f"Fin   : {end:%Y-%m-%d %H:%M:%S}")
        log(f"Durée : {end - start}")
        log(f"Log   : {LOG_FILE.relative_to(PROJECT_ROOT)}")

    except Exception as exc:
        log("\n" + "=" * 70)
        log("PIPELINE EN ECHEC")
        log("=" * 70)
        log(f"Erreur : {exc}")
        log(f"Log    : {LOG_FILE.relative_to(PROJECT_ROOT)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
