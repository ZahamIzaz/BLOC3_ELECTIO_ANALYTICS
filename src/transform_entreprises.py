import pandas as pd
import numpy as np
from pathlib import Path

# --------------------------------------------------
# Chemins
# --------------------------------------------------

SIDE_PATH = Path(
    "data/raw/insee/entreprises/"
    "DS_SIDE_STOCKS_ET_COM_2023_data.csv"
)

DEMOGRAPHIE_PATH = Path(
    "data/staging/demographie_gironde.parquet"
)

ELECTIONS_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# Lecture SIDE
# On ne charge que les colonnes nécessaires
# --------------------------------------------------

print("Lecture SIDE établissements...")

side = pd.read_csv(
    SIDE_PATH,
    sep=";",
    usecols=[
        "GEO",
        "GEO_OBJECT",
        "SIDE_MEASURE",
        "ACTIVITY",
        "FREQ",
        "TIME_PERIOD",
        "OBS_VALUE",
    ],
    dtype={
        "GEO": "string",
        "GEO_OBJECT": "string",
        "SIDE_MEASURE": "string",
        "ACTIVITY": "string",
        "FREQ": "string",
    },
    low_memory=False,
)

# --------------------------------------------------
# Filtrage
# --------------------------------------------------

print("Filtrage communes / total établissements / 2016-2021...")

etablissements = side[
    (side["GEO_OBJECT"] == "COM")
    & (side["SIDE_MEASURE"] == "UNIT_LOC")
    & (side["ACTIVITY"] == "_T")
    & (side["FREQ"] == "A")
    & (side["TIME_PERIOD"].isin([2016, 2021]))
].copy()

# --------------------------------------------------
# Normaliser le code commune
#
# Exemple :
# 1025 -> 01025
# 33063 -> 33063
# --------------------------------------------------

etablissements["code_insee"] = (
    etablissements["GEO"]
    .astype("string")
    .str.strip()
    .str.zfill(5)
)

# Gironde uniquement
etablissements = etablissements[
    etablissements["code_insee"].str.startswith("33")
].copy()

# --------------------------------------------------
# Valeur numérique
# --------------------------------------------------

etablissements["nb_etablissements"] = pd.to_numeric(
    etablissements["OBS_VALUE"],
    errors="coerce",
)

# --------------------------------------------------
# Correspondance année -> élection
# --------------------------------------------------

etablissements["id_election"] = (
    etablissements["TIME_PERIOD"].map(
        {
            2016: "2017_pres_t1",
            2021: "2022_pres_t1",
        }
    )
)

etablissements["annee_indicateur"] = (
    etablissements["TIME_PERIOD"]
)

# --------------------------------------------------
# Dataset minimal
# --------------------------------------------------

etablissements = etablissements[
    [
        "id_election",
        "annee_indicateur",
        "code_insee",
        "nb_etablissements",
    ]
].copy()

# --------------------------------------------------
# Contrôle unicité
# --------------------------------------------------

doublons = etablissements.duplicated(
    subset=[
        "id_election",
        "code_insee",
    ],
    keep=False,
)

print("\n--- DOUBLONS ---")
print("Nombre de lignes dupliquées :", doublons.sum())

if doublons.any():
    print(
        etablissements[
            doublons
        ].sort_values(
            ["id_election", "code_insee"]
        ).to_string(index=False)
    )

    raise ValueError(
        "Plusieurs lignes SIDE existent pour une même commune/élection."
    )

# --------------------------------------------------
# Communes SIDE
# --------------------------------------------------

print("\n--- COMMUNES SIDE GIRONDE ---")

print(
    etablissements.groupby(
        "id_election"
    )["code_insee"].nunique()
)

# --------------------------------------------------
# Lecture démographie
# --------------------------------------------------

print("\nLecture démographie...")

demographie = pd.read_parquet(
    DEMOGRAPHIE_PATH
)

demographie = demographie[
    [
        "id_election",
        "code_insee",
        "population",
    ]
].copy()

# --------------------------------------------------
# Jointure établissements + population
# --------------------------------------------------

entreprises = etablissements.merge(
    demographie,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

# --------------------------------------------------
# Ratio établissements / 1000 habitants
# --------------------------------------------------

entreprises["etablissements_pour_1000_habitants"] = np.where(
    entreprises["population"] > 0,
    entreprises["nb_etablissements"]
    / entreprises["population"]
    * 1000,
    np.nan,
)

# --------------------------------------------------
# Contrôles
# --------------------------------------------------

print("\n--- VALEURS MANQUANTES ---")

print(
    entreprises.isna().sum()
)

print("\n--- STATISTIQUES ---")

print(
    entreprises[
        [
            "nb_etablissements",
            "etablissements_pour_1000_habitants",
        ]
    ].describe()
)

# --------------------------------------------------
# Jointure avec le dataset électoral
# --------------------------------------------------

elections = pd.read_parquet(
    ELECTIONS_PATH
)

controle = elections[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
    ]
].merge(
    entreprises,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

print("\n--- JOINTURE ELECTIONS / ETABLISSEMENTS ---")

print(
    "Observations électorales :",
    len(controle)
)

print(
    "Avec établissements :",
    controle["nb_etablissements"]
    .notna()
    .sum()
)

print(
    "Sans établissements :",
    controle["nb_etablissements"]
    .isna()
    .sum()
)

# --------------------------------------------------
# Communes absentes de SIDE
# --------------------------------------------------

sans_side = controle[
    controle["nb_etablissements"].isna()
]

print("\n--- COMMUNES ABSENTES DE SIDE ---")

if len(sans_side) == 0:
    print("Aucune.")
else:
    print(
        sans_side[
            [
                "id_election",
                "code_insee",
                "libelle_commune",
            ]
        ].to_string(index=False)
    )

# --------------------------------------------------
# Communes SIDE sans population correspondante
# --------------------------------------------------

sans_population = entreprises[
    entreprises["population"].isna()
]

print("\n--- SIDE SANS POPULATION CORRESPONDANTE ---")

if len(sans_population) == 0:
    print("Aucune.")
else:
    print(
        sans_population[
            [
                "id_election",
                "code_insee",
                "nb_etablissements",
            ]
        ].to_string(index=False)
    )

# --------------------------------------------------
# Exemple
# --------------------------------------------------

print("\n--- EXEMPLE ---")

print(
    controle[
        [
            "id_election",
            "code_insee",
            "libelle_commune",
            "annee_indicateur",
            "population",
            "nb_etablissements",
            "etablissements_pour_1000_habitants",
        ]
    ]
    .head(20)
    .to_string(index=False)
)

# --------------------------------------------------
# Sauvegarde
# --------------------------------------------------

entreprises.to_parquet(
    OUTPUT_DIR / "entreprises_gironde.parquet",
    index=False,
)

entreprises.to_csv(
    OUTPUT_DIR / "entreprises_gironde.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nFichiers créés :")
print("data/staging/entreprises_gironde.parquet")
print("data/staging/entreprises_gironde.csv")

print("\nTransformation entreprises terminée.")