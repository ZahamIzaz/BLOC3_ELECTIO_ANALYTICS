import pandas as pd
from pathlib import Path

# ============================================================
# CHEMINS
# ============================================================

PATH_2012 = Path(
    "data/staging/elections_general_2012_bureaux.parquet"
)

PATH_REFERENCE = Path(
    "data/processed/elections_communes_clean.parquet"
)


# ============================================================
# 2012 : UNE LIGNE PAR COMMUNE
# ============================================================

df2012 = pd.read_parquet(
    PATH_2012
)

communes_2012 = (
    df2012[
        [
            "code_commune",
            "libelle_commune",
        ]
    ]
    .drop_duplicates()
    .copy()
)

communes_2012["code_insee"] = (
    communes_2012["code_commune"]
    .astype("string")
    .str.strip()
    .str.zfill(5)
)

communes_2012 = (
    communes_2012[
        [
            "code_insee",
            "libelle_commune",
        ]
    ]
    .drop_duplicates("code_insee")
    .sort_values("code_insee")
)


# ============================================================
# REFERENCE : 2022
#
# Notre fichier harmonisé contient 535 communes en 2022.
# ============================================================

reference = pd.read_parquet(
    PATH_REFERENCE
)

reference = reference[
    reference["id_election"]
    == "2022_pres_t1"
].copy()

communes_ref = (
    reference[
        [
            "code_insee",
            "libelle_commune",
        ]
    ]
    .drop_duplicates("code_insee")
    .sort_values("code_insee")
)


# ============================================================
# CONTROLES
# ============================================================

print("=== GEOGRAPHIE 2012 ===")
print(
    "Nombre de communes :",
    communes_2012["code_insee"].nunique()
)

print("\n=== REFERENTIEL 2022 ===")
print(
    "Nombre de communes :",
    communes_ref["code_insee"].nunique()
)


# ============================================================
# ENSEMBLES DE CODES
# ============================================================

codes_2012 = set(
    communes_2012["code_insee"]
)

codes_ref = set(
    communes_ref["code_insee"]
)


# ------------------------------------------------------------
# Présentes en 2012 mais plus dans le référentiel
# ------------------------------------------------------------

uniquement_2012 = (
    communes_2012[
        communes_2012["code_insee"]
        .isin(
            codes_2012 - codes_ref
        )
    ]
    .sort_values("code_insee")
)

print(
    "\n--- COMMUNES PRESENTES EN 2012 "
    "MAIS ABSENTES DU REFERENTIEL ---"
)

print(
    "Nombre :",
    len(uniquement_2012)
)

if uniquement_2012.empty:
    print("Aucune.")
else:
    print(
        uniquement_2012.to_string(
            index=False
        )
    )


# ------------------------------------------------------------
# Présentes dans le référentiel mais absentes en 2012
# ------------------------------------------------------------

uniquement_ref = (
    communes_ref[
        communes_ref["code_insee"]
        .isin(
            codes_ref - codes_2012
        )
    ]
    .sort_values("code_insee")
)

print(
    "\n--- COMMUNES DU REFERENTIEL "
    "ABSENTES EN 2012 ---"
)

print(
    "Nombre :",
    len(uniquement_ref)
)

if uniquement_ref.empty:
    print("Aucune.")
else:
    print(
        uniquement_ref.to_string(
            index=False
        )
    )


# ============================================================
# COMMUNES COMMUNES AUX DEUX GEOGRAPHIES
# ============================================================

codes_communs = (
    codes_2012
    & codes_ref
)

print(
    "\n--- CODES COMMUNS ---"
)

print(
    "Nombre :",
    len(codes_communs)
)


# ============================================================
# DIFFERENCES DE LIBELLES A CODE IDENTIQUE
# ============================================================

comparaison = communes_2012.merge(
    communes_ref,
    on="code_insee",
    how="inner",
    suffixes=(
        "_2012",
        "_ref",
    ),
)

comparaison["libelle_different"] = (
    comparaison[
        "libelle_commune_2012"
    ].str.upper()
    !=
    comparaison[
        "libelle_commune_ref"
    ].str.upper()
)

diff_libelles = comparaison[
    comparaison["libelle_different"]
].copy()

print(
    "\n--- LIBELLES DIFFERENTS "
    "POUR UN MEME CODE ---"
)

print(
    "Nombre :",
    len(diff_libelles)
)

if diff_libelles.empty:
    print("Aucun.")
else:
    print(
        diff_libelles[
            [
                "code_insee",
                "libelle_commune_2012",
                "libelle_commune_ref",
            ]
        ]
        .to_string(index=False)
    )


# ============================================================
# SAUVEGARDE AUDIT
# ============================================================

output = Path("outputs")
output.mkdir(
    parents=True,
    exist_ok=True,
)

uniquement_2012.to_csv(
    output
    / "geographie_2012_communes_disparues.csv",
    index=False,
    encoding="utf-8-sig",
)

uniquement_ref.to_csv(
    output
    / "geographie_2012_communes_nouvelles.csv",
    index=False,
    encoding="utf-8-sig",
)

diff_libelles.to_csv(
    output
    / "geographie_2012_libelles_differents.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nAudit géographique terminé.")