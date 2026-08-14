import pandas as pd
from pathlib import Path

# ============================================================
# CHEMINS
# ============================================================

GENERAL_PATH = Path(
    "data/raw/elections/general_results.parquet"
)

CANDIDATS_PATH = Path(
    "data/raw/elections/candidats_results.parquet"
)

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ELECTION = "2012_pres_t1"


# ============================================================
# GENERAL
# ============================================================

print("Lecture résultats généraux 2012...")

general = pd.read_parquet(
    GENERAL_PATH,
    filters=[
        ("id_election", "=", ELECTION),
    ],
)

general["code_departement"] = (
    general["code_departement"]
    .astype("string")
    .str.zfill(2)
)

general = general[
    general["code_departement"] == "33"
].copy()


# ============================================================
# CANDIDATS
# ============================================================

print("Lecture candidats 2012...")

candidats = pd.read_parquet(
    CANDIDATS_PATH,
    filters=[
        ("id_election", "=", ELECTION),
    ],
)

candidats["code_departement"] = (
    candidats["code_departement"]
    .astype("string")
    .str.zfill(2)
)

candidats = candidats[
    candidats["code_departement"] == "33"
].copy()


# ============================================================
# CONTROLES
# ============================================================

print("\n--- GENERAL 2012 ---")

print(
    "Lignes bureaux :",
    len(general),
)

print(
    "Communes :",
    general["code_commune"]
    .nunique()
)

print(
    "Bureaux :",
    general[
        [
            "code_commune",
            "code_bv",
        ]
    ]
    .drop_duplicates()
    .shape[0]
)


print("\n--- CANDIDATS 2012 ---")

print(
    "Lignes candidats :",
    len(candidats),
)

print(
    "Communes :",
    candidats["code_commune"]
    .nunique()
)


# ============================================================
# LISTE DES CANDIDATS
# ============================================================

liste_candidats = (
    candidats[
        [
            "no_panneau",
            "nom",
            "prenom",
            "nuance",
        ]
    ]
    .drop_duplicates()
    .sort_values("no_panneau")
)

print("\n--- LISTE CANDIDATS 2012 ---")

print(
    liste_candidats.to_string(
        index=False
    )
)


# ============================================================
# CONTROLE NOMBRE DE CANDIDATS PAR BUREAU
# ============================================================

nb_par_bureau = (
    candidats.groupby(
        [
            "code_commune",
            "code_bv",
        ]
    )
    .size()
)

print("\n--- NOMBRE DE CANDIDATS PAR BUREAU ---")

print(
    nb_par_bureau.value_counts()
    .sort_index()
)


# ============================================================
# GEOGRAPHIE 2012
# ============================================================

communes = (
    general[
        [
            "code_commune",
            "libelle_commune",
        ]
    ]
    .drop_duplicates()
    .sort_values("code_commune")
)

print("\n--- NOMBRE DE COMMUNES 2012 ---")
print(len(communes))

print("\nPremières communes :")

print(
    communes.head(20)
    .to_string(index=False)
)


# ============================================================
# SAUVEGARDE
# ============================================================

general.to_parquet(
    OUTPUT_DIR
    / "elections_general_2012_bureaux.parquet",
    index=False,
)

candidats.to_parquet(
    OUTPUT_DIR
    / "elections_candidats_2012_bureaux.parquet",
    index=False,
)

liste_candidats.to_csv(
    OUTPUT_DIR
    / "candidats_2012.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nFichiers créés :")

print(
    "data/staging/"
    "elections_general_2012_bureaux.parquet"
)

print(
    "data/staging/"
    "elections_candidats_2012_bureaux.parquet"
)

print(
    "data/staging/"
    "candidats_2012.csv"
)

print("\nExtraction 2012 terminée.")