import pandas as pd
import numpy as np
from pathlib import Path

# ==================================================
# CHEMINS
# ==================================================

RNA_PATH = Path(
    "data/raw/associations/"
    "rna_waldec_20260801_dpt_33.csv"
)

DEMOGRAPHIE_PATH = Path(
    "data/staging/demographie_gironde.parquet"
)

ELECTIONS_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Géographie que nous avons décidé d'écarter
# du périmètre analytique stable.
CODES_GEOGRAPHIE_INSTABLE = {
    "33008",
    "33409",
}


# ==================================================
# LECTURE RNA
# ==================================================

print("Lecture RNA Waldec Gironde...")

rna = pd.read_csv(
    RNA_PATH,
    sep=";",
    encoding="utf-8-sig",
    dtype="string",
    usecols=[
        "id",
        "date_creat",
        "date_disso",
        "adrs_codeinsee",
        "adrs_libcommune",
        "position",
    ],
    low_memory=False,
)

print("Nombre de lignes RNA :", len(rna))


# ==================================================
# CONTROLES IDENTIFIANTS
# ==================================================

print("\n--- IDENTIFIANTS RNA ---")

print(
    "ID manquants :",
    rna["id"].isna().sum()
)

print(
    "ID dupliqués :",
    rna["id"].duplicated().sum()
)

if rna["id"].duplicated().any():
    print(
        "\nExemples de doublons :"
    )

    print(
        rna[
            rna["id"].duplicated(
                keep=False
            )
        ]
        .sort_values("id")
        .head(20)
        .to_string(index=False)
    )


# ==================================================
# DATES
# ==================================================

rna["date_creation"] = pd.to_datetime(
    rna["date_creat"],
    errors="coerce",
)

print("\n--- DATES DE CREATION ---")

print(
    "Dates valides :",
    rna["date_creation"]
    .notna()
    .sum()
)

print(
    "Dates invalides/manquantes :",
    rna["date_creation"]
    .isna()
    .sum()
)

print(
    "Date minimale :",
    rna["date_creation"].min()
)

print(
    "Date maximale :",
    rna["date_creation"].max()
)


# ==================================================
# NORMALISATION CODE INSEE
# ==================================================

rna["code_insee"] = (
    rna["adrs_codeinsee"]
    .astype("string")
    .str.strip()
    .str.replace(r"\.0$", "", regex=True)
    .str.zfill(5)
)

# Garder seulement les codes communaux Gironde valides
rna["code_insee_valide"] = (
    rna["code_insee"]
    .str.match(r"^33\d{3}$", na=False)
)

print("\n--- CODES INSEE ---")

print(
    "Codes Gironde valides :",
    rna["code_insee_valide"].sum()
)

print(
    "Codes absents / invalides :",
    (~rna["code_insee_valide"]).sum()
)


# ==================================================
# EXTRACTION DES DEUX FENETRES
# ==================================================

rna_valide = rna[
    rna["date_creation"].notna()
    & rna["code_insee_valide"]
].copy()


def affecter_election(date):
    if (
        pd.Timestamp("2012-01-01")
        <= date
        <= pd.Timestamp("2016-12-31")
    ):
        return "2017_pres_t1"

    if (
        pd.Timestamp("2017-01-01")
        <= date
        <= pd.Timestamp("2021-12-31")
    ):
        return "2022_pres_t1"

    return pd.NA


rna_valide["id_election"] = (
    rna_valide["date_creation"]
    .apply(affecter_election)
)

rna_fenetres = rna_valide[
    rna_valide["id_election"].notna()
].copy()


# ==================================================
# CONTROLE DES FENETRES
# ==================================================

print("\n--- ASSOCIATIONS DANS LES FENETRES ---")

print(
    rna_fenetres.groupby(
        "id_election"
    )["id"].count()
)

print("\n--- POSITION ACTUELLE ---")

print(
    rna_fenetres.groupby(
        [
            "id_election",
            "position",
        ],
        dropna=False,
    )["id"]
    .count()
)


# ==================================================
# AGREGER LES CREATIONS PAR COMMUNE
# ==================================================

creations = (
    rna_fenetres
    .groupby(
        [
            "id_election",
            "code_insee",
        ]
    )
    .agg(
        creations_associations_5ans=(
            "id",
            "nunique",
        )
    )
    .reset_index()
)


# ==================================================
# CREER UNE GRILLE COMPLETE DES COMMUNES
#
# IMPORTANT :
# contrairement au secret statistique Filosofi/SSMSI,
# absence d'association créée dans le RNA = 0 création.
# ==================================================

demographie = pd.read_parquet(
    DEMOGRAPHIE_PATH
)

base = demographie[
    [
        "id_election",
        "code_insee",
        "population",
    ]
].copy()

base = base[
    ~base["code_insee"]
    .isin(CODES_GEOGRAPHIE_INSTABLE)
].copy()

associations = base.merge(
    creations,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

associations[
    "creations_associations_5ans"
] = (
    associations[
        "creations_associations_5ans"
    ]
    .fillna(0)
    .astype("int64")
)


# ==================================================
# DENSITE POUR 1000 HABITANTS
# ==================================================

associations[
    "creations_associations_5ans_pour_1000_habitants"
] = np.where(
    associations["population"] > 0,
    (
        associations["creations_associations_5ans"]
        / associations["population"]
        * 1000
    ),
    np.nan,
)


# ==================================================
# ANNEE DE REFERENCE
# ==================================================

associations["annee_indicateur"] = (
    associations["id_election"].map(
        {
            "2017_pres_t1": 2016,
            "2022_pres_t1": 2021,
        }
    )
)


# ==================================================
# ORDRE DES COLONNES
# ==================================================

associations = associations[
    [
        "id_election",
        "annee_indicateur",
        "code_insee",
        "population",
        "creations_associations_5ans",
        "creations_associations_5ans_pour_1000_habitants",
    ]
]


# ==================================================
# CONTROLES
# ==================================================

print("\n--- COMMUNES DU DATASET ASSOCIATIF ---")

print(
    associations.groupby(
        "id_election"
    )["code_insee"]
    .nunique()
)

print("\n--- VALEURS MANQUANTES ---")

print(
    associations.isna().sum()
)

print("\n--- STATISTIQUES ---")

print(
    associations[
        [
            "creations_associations_5ans",
            "creations_associations_5ans_pour_1000_habitants",
        ]
    ].describe()
)


# ==================================================
# COMMUNES SANS CREATION
# ==================================================

sans_creation = associations[
    associations[
        "creations_associations_5ans"
    ] == 0
]

print("\n--- COMMUNES AVEC ZERO CREATION ---")

print(
    sans_creation.groupby(
        "id_election"
    )["code_insee"]
    .count()
)


# ==================================================
# JOINTURE AVEC ELECTIONS
# ==================================================

elections = pd.read_parquet(
    ELECTIONS_PATH
)

elections_stables = elections[
    ~elections["code_insee"]
    .isin(CODES_GEOGRAPHIE_INSTABLE)
].copy()

controle = elections_stables[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
    ]
].merge(
    associations,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

print("\n--- JOINTURE ELECTIONS / ASSOCIATIONS ---")

print(
    "Observations électorales stables :",
    len(controle)
)

print(
    "Observations associatives trouvées :",
    controle["annee_indicateur"]
    .notna()
    .sum()
)

print(
    "Sans correspondance :",
    controle["annee_indicateur"]
    .isna()
    .sum()
)


# ==================================================
# TOP COMMUNES
# ==================================================

print("\n--- TOP 15 DENSITE ASSOCIATIVE ---")

print(
    controle[
        [
            "id_election",
            "code_insee",
            "libelle_commune",
            "population",
            "creations_associations_5ans",
            "creations_associations_5ans_pour_1000_habitants",
        ]
    ]
    .sort_values(
        "creations_associations_5ans_pour_1000_habitants",
        ascending=False,
    )
    .head(15)
    .to_string(index=False)
)


# ==================================================
# SAUVEGARDE
# ==================================================

associations.to_parquet(
    OUTPUT_DIR / "associations_gironde.parquet",
    index=False,
)

associations.to_csv(
    OUTPUT_DIR / "associations_gironde.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nFichiers créés :")
print("data/staging/associations_gironde.parquet")
print("data/staging/associations_gironde.csv")

print("\nTransformation associations terminée.")