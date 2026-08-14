import pandas as pd
import numpy as np
from pathlib import Path

# --------------------------------------------------
# Chemins
# --------------------------------------------------

PATH_2016 = Path(
    "data/raw/insee/emploi/base-cc-emploi-pop-active-2016.CSV"
)

PATH_2021 = Path(
    "data/raw/insee/emploi/base-cc-emploi-pop-active-2021.CSV"
)

ELECTIONS_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# Colonnes réellement nécessaires
# --------------------------------------------------

COLS_2016 = [
    "CODGEO",
    "P16_POP1564",
    "P16_ACT1564",
    "P16_ACTOCC1564",
    "P16_CHOM1564",
]

COLS_2021 = [
    "CODGEO",
    "P21_POP1564",
    "P21_ACT1564",
    "P21_ACTOCC1564",
    "P21_CHOM1564",
]

# --------------------------------------------------
# Lecture
# --------------------------------------------------

print("Lecture emploi INSEE 2016...")

emploi2016 = pd.read_csv(
    PATH_2016,
    sep=";",
    usecols=COLS_2016,
    dtype={"CODGEO": "string"},
)

print("Lecture emploi INSEE 2021...")

emploi2021 = pd.read_csv(
    PATH_2021,
    sep=";",
    usecols=COLS_2021,
    dtype={"CODGEO": "string"},
)

print("Lecture du dataset électoral...")

elections = pd.read_parquet(ELECTIONS_PATH)

# --------------------------------------------------
# Filtrage Gironde
# --------------------------------------------------

emploi2016 = emploi2016[
    emploi2016["CODGEO"].str.startswith("33")
].copy()

emploi2021 = emploi2021[
    emploi2021["CODGEO"].str.startswith("33")
].copy()

print("\nCommunes INSEE Gironde :")
print("2016 :", len(emploi2016))
print("2021 :", len(emploi2021))

# --------------------------------------------------
# Normalisation 2016
# --------------------------------------------------

emploi2016 = emploi2016.rename(
    columns={
        "CODGEO": "code_insee",
        "P16_POP1564": "population_15_64",
        "P16_ACT1564": "actifs_15_64",
        "P16_ACTOCC1564": "actifs_occupes_15_64",
        "P16_CHOM1564": "chomeurs_15_64",
    }
)

emploi2016["annee_indicateur"] = 2016
emploi2016["id_election"] = "2017_pres_t1"

# --------------------------------------------------
# Normalisation 2021
# --------------------------------------------------

emploi2021 = emploi2021.rename(
    columns={
        "CODGEO": "code_insee",
        "P21_POP1564": "population_15_64",
        "P21_ACT1564": "actifs_15_64",
        "P21_ACTOCC1564": "actifs_occupes_15_64",
        "P21_CHOM1564": "chomeurs_15_64",
    }
)

emploi2021["annee_indicateur"] = 2021
emploi2021["id_election"] = "2022_pres_t1"

# --------------------------------------------------
# Concaténation
# --------------------------------------------------

emploi = pd.concat(
    [emploi2016, emploi2021],
    ignore_index=True,
)

# --------------------------------------------------
# Conversion numérique
# --------------------------------------------------

numeric_columns = [
    "population_15_64",
    "actifs_15_64",
    "actifs_occupes_15_64",
    "chomeurs_15_64",
]

for column in numeric_columns:
    emploi[column] = pd.to_numeric(
        emploi[column],
        errors="coerce",
    )

# --------------------------------------------------
# Construction des indicateurs
# --------------------------------------------------

# Taux de chômage :
# chômeurs / population active

emploi["taux_chomage"] = np.where(
    emploi["actifs_15_64"] > 0,
    emploi["chomeurs_15_64"]
    / emploi["actifs_15_64"]
    * 100,
    np.nan,
)

# Taux d'emploi :
# personnes ayant un emploi / population 15-64 ans

emploi["taux_emploi"] = np.where(
    emploi["population_15_64"] > 0,
    emploi["actifs_occupes_15_64"]
    / emploi["population_15_64"]
    * 100,
    np.nan,
)

# --------------------------------------------------
# Dataset final emploi
# --------------------------------------------------

emploi_final = emploi[
    [
        "id_election",
        "annee_indicateur",
        "code_insee",
        "population_15_64",
        "actifs_15_64",
        "actifs_occupes_15_64",
        "chomeurs_15_64",
        "taux_chomage",
        "taux_emploi",
    ]
].copy()

# --------------------------------------------------
# Contrôles
# --------------------------------------------------

print("\n--- VALEURS MANQUANTES ---")
print(emploi_final.isna().sum())

print("\n--- CONTROLE DES TAUX ---")

print(
    emploi_final[
        [
            "taux_chomage",
            "taux_emploi",
        ]
    ].describe()
)

# Vérification simple :
# les taux doivent être compris entre 0 et 100

taux_invalides = emploi_final[
    (emploi_final["taux_chomage"] < 0)
    | (emploi_final["taux_chomage"] > 100)
    | (emploi_final["taux_emploi"] < 0)
    | (emploi_final["taux_emploi"] > 100)
]

print(
    "\nNombre de lignes avec taux invalides :",
    len(taux_invalides)
)

# --------------------------------------------------
# Jointure de contrôle avec les élections
# --------------------------------------------------

controle = elections[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
    ]
].merge(
    emploi_final,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

print("\n--- JOINTURE ELECTIONS / EMPLOI ---")

print(
    "Observations électorales :",
    len(controle)
)

print(
    "Observations avec emploi :",
    controle["taux_chomage"].notna().sum()
)

print(
    "Observations sans emploi :",
    controle["taux_chomage"].isna().sum()
)

# --------------------------------------------------
# Communes non trouvées
# --------------------------------------------------

non_trouvees = controle[
    controle["taux_chomage"].isna()
]

print("\n--- COMMUNES NON TROUVEES ---")

if len(non_trouvees) == 0:
    print("Toutes les communes ont été raccordées.")
else:
    print(
        non_trouvees[
            [
                "id_election",
                "code_insee",
                "libelle_commune",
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
            "population_15_64",
            "actifs_15_64",
            "chomeurs_15_64",
            "taux_chomage",
            "taux_emploi",
        ]
    ]
    .head(20)
    .to_string(index=False)
)

# --------------------------------------------------
# Sauvegarde
# --------------------------------------------------

emploi_final.to_parquet(
    OUTPUT_DIR / "emploi_gironde.parquet",
    index=False,
)

emploi_final.to_csv(
    OUTPUT_DIR / "emploi_gironde.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nFichiers créés :")
print("data/staging/emploi_gironde.parquet")
print("data/staging/emploi_gironde.csv")

print("\nTransformation emploi terminée.")