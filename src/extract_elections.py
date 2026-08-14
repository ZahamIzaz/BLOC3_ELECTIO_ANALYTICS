import pandas as pd
from pathlib import Path

# -----------------------------
# Chemins
# -----------------------------
GENERAL_PATH = Path("data/raw/elections/general_results.parquet")
CANDIDATS_PATH = Path("data/raw/elections/candidats_results.parquet")

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------
# Paramètres du POC
# -----------------------------
DEPARTEMENT = "33"

ELECTIONS = [
    "2017_pres_t1",
    "2022_pres_t1",
]

# -----------------------------
# Lecture des données
# -----------------------------
print("Lecture des résultats généraux...")
general = pd.read_parquet(GENERAL_PATH)

print("Lecture des résultats candidats...")
candidats = pd.read_parquet(CANDIDATS_PATH)

# -----------------------------
# Vérification des scrutins
# -----------------------------
print("\nScrutins présidentiels disponibles :")

presidentielles = sorted(
    [
        value
        for value in general["id_election"].dropna().unique()
        if "_pres_" in str(value)
    ]
)

for election in presidentielles:
    print("-", election)

# -----------------------------
# Filtrage Gironde + élections
# -----------------------------
general_filtered = general[
    (general["code_departement"].astype(str) == DEPARTEMENT)
    & (general["id_election"].isin(ELECTIONS))
].copy()

candidats_filtered = candidats[
    (candidats["code_departement"].astype(str) == DEPARTEMENT)
    & (candidats["id_election"].isin(ELECTIONS))
].copy()

# -----------------------------
# Informations de contrôle
# -----------------------------
print("\n--- RESULTATS GENERAUX ---")
print("Dimensions :", general_filtered.shape)
print(
    general_filtered.groupby("id_election")
    .size()
)

print("\n--- RESULTATS CANDIDATS ---")
print("Dimensions :", candidats_filtered.shape)
print(
    candidats_filtered.groupby("id_election")
    .size()
)

print("\nNombre de communes par élection :")
print(
    general_filtered.groupby("id_election")["code_commune"]
    .nunique()
)

# -----------------------------
# Sauvegarde STAGING
# -----------------------------
general_filtered.to_parquet(
    OUTPUT_DIR / "elections_general_gironde.parquet",
    index=False
)

candidats_filtered.to_parquet(
    OUTPUT_DIR / "elections_candidats_gironde.parquet",
    index=False
)

print("\nFichiers créés :")
print(OUTPUT_DIR / "elections_general_gironde.parquet")
print(OUTPUT_DIR / "elections_candidats_gironde.parquet")

print("\nExtraction terminée.")