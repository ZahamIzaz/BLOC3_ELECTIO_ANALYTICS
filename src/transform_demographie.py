import pandas as pd
from pathlib import Path

# --------------------------------------------------
# Chemins
# --------------------------------------------------

PATH_2016 = Path(
    "data/raw/insee/demographie/base-cc-evol-struct-pop-2016.csv"
)

PATH_2021 = Path(
    "data/raw/insee/demographie/base-cc-evol-struct-pop-2021.csv"
)

ELECTIONS_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# Lecture
# --------------------------------------------------

print("Lecture démographie INSEE 2016...")
p2016 = pd.read_csv(
    PATH_2016,
    sep=";",
    low_memory=False
)

print("Lecture démographie INSEE 2021...")
p2021 = pd.read_csv(
    PATH_2021,
    sep=";",
    low_memory=False
)

print("Lecture du dataset électoral...")
elections = pd.read_parquet(ELECTIONS_PATH)

# --------------------------------------------------
# Sélection des colonnes utiles
# --------------------------------------------------

demo2016 = p2016[
    [
        "CODGEO",
        "P16_POP",
        "P16_POP1529",
        "P16_POP6074",
        "P16_POP7589",
        "P16_POP90P",
    ]
].copy()

demo2021 = p2021[
    [
        "CODGEO",
        "P21_POP",
        "P21_POP1529",
        "P21_POP6074",
        "P21_POP7589",
        "P21_POP90P",
    ]
].copy()

# --------------------------------------------------
# Filtrer Gironde
# --------------------------------------------------

demo2016["CODGEO"] = demo2016["CODGEO"].astype(str)
demo2021["CODGEO"] = demo2021["CODGEO"].astype(str)

demo2016 = demo2016[
    demo2016["CODGEO"].str.startswith("33")
].copy()

demo2021 = demo2021[
    demo2021["CODGEO"].str.startswith("33")
].copy()

print("\nCommunes INSEE Gironde :")
print("2016 :", len(demo2016))
print("2021 :", len(demo2021))

# --------------------------------------------------
# Normalisation 2016
# --------------------------------------------------

demo2016 = demo2016.rename(
    columns={
        "CODGEO": "code_insee",
        "P16_POP": "population",
        "P16_POP1529": "pop_15_29",
        "P16_POP6074": "pop_60_74",
        "P16_POP7589": "pop_75_89",
        "P16_POP90P": "pop_90_plus",
    }
)

demo2016["annee_indicateur"] = 2016
demo2016["id_election"] = "2017_pres_t1"

# --------------------------------------------------
# Normalisation 2021
# --------------------------------------------------

demo2021 = demo2021.rename(
    columns={
        "CODGEO": "code_insee",
        "P21_POP": "population",
        "P21_POP1529": "pop_15_29",
        "P21_POP6074": "pop_60_74",
        "P21_POP7589": "pop_75_89",
        "P21_POP90P": "pop_90_plus",
    }
)

demo2021["annee_indicateur"] = 2021
demo2021["id_election"] = "2022_pres_t1"

# --------------------------------------------------
# Concaténation
# --------------------------------------------------

demographie = pd.concat(
    [demo2016, demo2021],
    ignore_index=True
)

# --------------------------------------------------
# Conversion numérique
# --------------------------------------------------

numeric_columns = [
    "population",
    "pop_15_29",
    "pop_60_74",
    "pop_75_89",
    "pop_90_plus",
]

for column in numeric_columns:
    demographie[column] = pd.to_numeric(
        demographie[column],
        errors="coerce"
    )

# --------------------------------------------------
# Construction des indicateurs
# --------------------------------------------------

demographie["pop_60_plus"] = (
    demographie["pop_60_74"]
    + demographie["pop_75_89"]
    + demographie["pop_90_plus"]
)

demographie["part_15_29_ans"] = (
    demographie["pop_15_29"]
    / demographie["population"]
    * 100
)

demographie["part_60_plus"] = (
    demographie["pop_60_plus"]
    / demographie["population"]
    * 100
)

# --------------------------------------------------
# Garder seulement les variables finales
# --------------------------------------------------

demographie_finale = demographie[
    [
        "id_election",
        "annee_indicateur",
        "code_insee",
        "population",
        "part_15_29_ans",
        "part_60_plus",
    ]
].copy()

# --------------------------------------------------
# Contrôles valeurs manquantes
# --------------------------------------------------

print("\n--- VALEURS MANQUANTES ---")
print(demographie_finale.isna().sum())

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
    demographie_finale,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

# --------------------------------------------------
# Vérifier les communes non raccordées
# --------------------------------------------------

non_trouvees = controle[
    controle["population"].isna()
]

print("\n--- JOINTURE ELECTIONS / DEMOGRAPHIE ---")

print("Observations électorales :", len(controle))

print(
    "Observations avec démographie :",
    controle["population"].notna().sum()
)

print(
    "Observations sans démographie :",
    controle["population"].isna().sum()
)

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
# Quelques statistiques
# --------------------------------------------------

print("\n--- STATISTIQUES DEMOGRAPHIQUES ---")

print(
    demographie_finale[
        [
            "population",
            "part_15_29_ans",
            "part_60_plus",
        ]
    ].describe()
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
            "part_15_29_ans",
            "part_60_plus",
        ]
    ]
    .head(20)
    .to_string(index=False)
)

# --------------------------------------------------
# Sauvegarde
# --------------------------------------------------

demographie_finale.to_parquet(
    OUTPUT_DIR / "demographie_gironde.parquet",
    index=False
)

demographie_finale.to_csv(
    OUTPUT_DIR / "demographie_gironde.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\nFichiers créés :")
print("data/staging/demographie_gironde.parquet")
print("data/staging/demographie_gironde.csv")

print("\nTransformation démographique terminée.")