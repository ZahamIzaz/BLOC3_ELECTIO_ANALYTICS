import pandas as pd
import numpy as np
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================

PROCESSED = Path("data/processed")
STAGING = Path("data/staging")
OUTPUTS = Path("outputs")

PROCESSED.mkdir(parents=True, exist_ok=True)
OUTPUTS.mkdir(parents=True, exist_ok=True)

ELECTIONS_PATH = PROCESSED / "elections_communes_clean.parquet"
DEMOGRAPHIE_PATH = STAGING / "demographie_gironde.parquet"
EMPLOI_PATH = STAGING / "emploi_gironde.parquet"
REVENUS_PATH = STAGING / "revenus_gironde.parquet"
ENTREPRISES_PATH = STAGING / "entreprises_gironde.parquet"
ASSOCIATIONS_PATH = STAGING / "associations_gironde.parquet"
SECURITE_PATH = STAGING / "securite_gironde.parquet"

# Communes écartées du périmètre analytique stable
CODES_GEOGRAPHIE_INSTABLE = {
    "33008",  # Porte-de-Benauge
    "33409",  # Saint-Genis-du-Bois
}

KEY = [
    "id_election",
    "code_insee",
]


# ============================================================
# OUTILS
# ============================================================

def verifier_colonnes(df, colonnes, nom_source):
    manquantes = [
        c for c in colonnes
        if c not in df.columns
    ]

    if manquantes:
        raise ValueError(
            f"{nom_source} : colonnes manquantes : {manquantes}"
        )


def verifier_unicite(df, nom_source):
    doublons = df.duplicated(
        subset=KEY,
        keep=False,
    )

    if doublons.any():
        print(
            df[doublons]
            .sort_values(KEY)
            .head(30)
            .to_string(index=False)
        )

        raise ValueError(
            f"{nom_source} : doublons sur {KEY}"
        )


def merge_one_to_one(base, source, colonnes, nom_source):
    verifier_colonnes(
        source,
        KEY + colonnes,
        nom_source,
    )

    temp = source[
        KEY + colonnes
    ].copy()

    verifier_unicite(
        temp,
        nom_source,
    )

    avant = len(base)

    resultat = base.merge(
        temp,
        on=KEY,
        how="left",
        validate="one_to_one",
    )

    if len(resultat) != avant:
        raise ValueError(
            f"{nom_source} : le nombre de lignes a changé."
        )

    return resultat


# ============================================================
# 1. BASE ELECTORALE
# ============================================================

print("Lecture élections...")

dataset = pd.read_parquet(
    ELECTIONS_PATH
)

verifier_unicite(
    dataset,
    "Elections",
)

print(
    "Shape élections avant filtrage :",
    dataset.shape,
)

# ------------------------------------------------------------
# Périmètre géographique stable
# ------------------------------------------------------------

dataset = dataset[
    ~dataset["code_insee"]
    .isin(CODES_GEOGRAPHIE_INSTABLE)
].copy()

dataset["geographie_stable"] = True

print(
    "Shape élections après filtrage stable :",
    dataset.shape,
)

print("\n--- COMMUNES PAR ELECTION ---")

print(
    dataset.groupby("id_election")
    ["code_insee"]
    .nunique()
)


# ============================================================
# 2. DEMOGRAPHIE
# ============================================================

print("\nFusion démographie...")

demographie = pd.read_parquet(
    DEMOGRAPHIE_PATH
)

dataset = merge_one_to_one(
    dataset,
    demographie,
    [
        "population",
        "part_15_29_ans",
        "part_60_plus",
    ],
    "Demographie",
)


# ============================================================
# 3. EMPLOI
# ============================================================

print("Fusion emploi...")

emploi = pd.read_parquet(
    EMPLOI_PATH
)

dataset = merge_one_to_one(
    dataset,
    emploi,
    [
        "taux_chomage",
        "taux_emploi",
    ],
    "Emploi",
)


# ============================================================
# 4. REVENUS / PAUVRETE
# ============================================================

print("Fusion revenus...")

revenus = pd.read_parquet(
    REVENUS_PATH
)

dataset = merge_one_to_one(
    dataset,
    revenus,
    [
        "niveau_vie_median",
        "taux_pauvrete",
    ],
    "Revenus",
)

dataset["pauvrete_disponible"] = (
    dataset["taux_pauvrete"]
    .notna()
)


# ============================================================
# 5. ACTIVITE ECONOMIQUE
# ============================================================

print("Fusion établissements...")

entreprises = pd.read_parquet(
    ENTREPRISES_PATH
)

dataset = merge_one_to_one(
    dataset,
    entreprises,
    [
        "nb_etablissements",
        "etablissements_pour_1000_habitants",
    ],
    "Entreprises",
)


# ============================================================
# 6. VIE ASSOCIATIVE
# ============================================================

print("Fusion associations...")

associations = pd.read_parquet(
    ASSOCIATIONS_PATH
)

dataset = merge_one_to_one(
    dataset,
    associations,
    [
        "creations_associations_5ans",
        "creations_associations_5ans_pour_1000_habitants",
    ],
    "Associations",
)


# ============================================================
# 7. SECURITE
# ============================================================

print("Fusion sécurité...")

securite = pd.read_parquet(
    SECURITE_PATH
)

colonnes_securite = [
    "securite_degradations_pour_1000",
    "securite_vols_sans_violence_pour_1000",
    "securite_cambriolages_pour_1000",
    "securite_degradations_pour_1000_diffuse",
    "securite_vols_sans_violence_pour_1000_diffuse",
    "securite_cambriolages_pour_1000_diffuse",
]

dataset = merge_one_to_one(
    dataset,
    securite,
    colonnes_securite,
    "Securite",
)


# ============================================================
# 8. VARIABLES DERIVEES
# ============================================================

# Population très asymétrique :
# on conserve la valeur brute ET sa transformation logarithmique.

dataset["log_population"] = np.log1p(
    dataset["population"]
)

# Année de référence N-1 utilisée pour les indicateurs structurels

dataset["annee_reference"] = (
    dataset["id_election"].map(
        {
            "2017_pres_t1": 2016,
            "2022_pres_t1": 2021,
        }
    )
)


# ============================================================
# 9. DEFINITION DES ROLES
# ============================================================

FEATURES_MODELE_STRUCTUREL = [
    "log_population",
    "part_15_29_ans",
    "part_60_plus",
    "taux_chomage",
    "taux_emploi",
    "niveau_vie_median",
    "etablissements_pour_1000_habitants",
    "creations_associations_5ans_pour_1000_habitants",
]

FEATURES_ANALYSE_SEULEMENT = [
    "taux_pauvrete",
    "securite_degradations_pour_1000",
    "securite_vols_sans_violence_pour_1000",
    "securite_cambriolages_pour_1000",
]

TARGET = "target_famille_gagnante"


# ============================================================
# 10. CONTROLES GENERAUX
# ============================================================

print("\n================================================")
print("CONTROLES DATASET ANALYTIQUE")
print("================================================")

print("\nShape finale :", dataset.shape)

print("\n--- OBSERVATIONS PAR ELECTION ---")

print(
    dataset.groupby("id_election")
    .size()
)

print("\n--- COMMUNES UNIQUES ---")

print(
    dataset.groupby("id_election")
    ["code_insee"]
    .nunique()
)

print("\n--- TARGET ---")

print(
    dataset.groupby(
        [
            "id_election",
            TARGET,
        ]
    )
    .size()
)

print("\n--- FEATURES MODELE STRUCTUREL ---")

for colonne in FEATURES_MODELE_STRUCTUREL:

    nb_missing = dataset[colonne].isna().sum()

    pct_missing = (
        nb_missing
        / len(dataset)
        * 100
    )

    print(
        f"{colonne:55s}"
        f" {nb_missing:4d} NaN"
        f" ({pct_missing:5.2f} %)"
    )


print("\n--- VARIABLES ANALYSE UNIQUEMENT ---")

for colonne in FEATURES_ANALYSE_SEULEMENT:

    nb_missing = dataset[colonne].isna().sum()

    pct_missing = (
        nb_missing
        / len(dataset)
        * 100
    )

    print(
        f"{colonne:55s}"
        f" {nb_missing:4d} NaN"
        f" ({pct_missing:5.2f} %)"
    )


# ============================================================
# 11. CONTROLE DES LIGNES COMPLETES DU MODELE STRUCTUREL
# ============================================================

dataset["modele_structurel_complet"] = (
    dataset[
        FEATURES_MODELE_STRUCTUREL
    ]
    .notna()
    .all(axis=1)
)

print("\n--- COMPLETUDE MODELE STRUCTUREL ---")

print(
    dataset.groupby("id_election")
    ["modele_structurel_complet"]
    .agg(
        total="count",
        complets="sum",
    )
)

print(
    "\nTotal lignes structurelles complètes :",
    dataset["modele_structurel_complet"].sum(),
    "/",
    len(dataset),
)


# ============================================================
# 12. DATA QUALITY REPORT
# ============================================================

roles = {}

for c in FEATURES_MODELE_STRUCTUREL:
    roles[c] = "FEATURE_ML_STRUCTUREL"

for c in FEATURES_ANALYSE_SEULEMENT:
    roles[c] = "EDA_ONLY"

roles[TARGET] = "TARGET"

quality_rows = []

for colonne in dataset.columns:

    missing = dataset[colonne].isna().sum()

    quality_rows.append(
        {
            "colonne": colonne,
            "role": roles.get(
                colonne,
                "CONTEXTE_OU_TECHNIQUE",
            ),
            "dtype": str(
                dataset[colonne].dtype
            ),
            "nb_lignes": len(dataset),
            "nb_manquantes": int(missing),
            "taux_manquant_pct": round(
                missing
                / len(dataset)
                * 100,
                2,
            ),
            "nb_valeurs_uniques": int(
                dataset[colonne]
                .nunique(
                    dropna=True
                )
            ),
        }
    )

quality = pd.DataFrame(
    quality_rows
)

quality = quality.sort_values(
    [
        "role",
        "taux_manquant_pct",
        "colonne",
    ]
)


# ============================================================
# 13. DATASET ML STRUCTUREL
# ============================================================

colonnes_ml = (
    [
        "id_election",
        "annee_reference",
        "code_insee",
        "libelle_commune",
    ]
    + FEATURES_MODELE_STRUCTUREL
    + [TARGET]
)

ml_structurel = dataset[
    colonnes_ml
].copy()


# ============================================================
# 14. SAUVEGARDE
# ============================================================

dataset.to_parquet(
    PROCESSED
    / "electio_analytics_communes.parquet",
    index=False,
)

dataset.to_csv(
    PROCESSED
    / "electio_analytics_communes.csv",
    index=False,
    encoding="utf-8-sig",
)

ml_structurel.to_parquet(
    PROCESSED
    / "ml_structurel.parquet",
    index=False,
)

ml_structurel.to_csv(
    PROCESSED
    / "ml_structurel.csv",
    index=False,
    encoding="utf-8-sig",
)

quality.to_csv(
    OUTPUTS
    / "data_quality_analytic.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\n================================================")
print("FICHIERS CREES")
print("================================================")

print(
    "data/processed/"
    "electio_analytics_communes.parquet"
)

print(
    "data/processed/"
    "electio_analytics_communes.csv"
)

print(
    "data/processed/"
    "ml_structurel.parquet"
)

print(
    "data/processed/"
    "ml_structurel.csv"
)

print(
    "outputs/"
    "data_quality_analytic.csv"
)

print("\nAssemblage terminé.")