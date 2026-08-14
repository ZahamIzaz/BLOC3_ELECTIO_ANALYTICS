import pandas as pd
from pathlib import Path

# --------------------------------------------------
# Chemins
# --------------------------------------------------

GENERAL_PATH = Path(
    "data/staging/elections_general_gironde.parquet"
)

CANDIDATS_PATH = Path(
    "data/staging/elections_candidats_gironde.parquet"
)

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# Lecture
# --------------------------------------------------

print("Lecture des données électorales Gironde...")

general = pd.read_parquet(GENERAL_PATH)
candidats = pd.read_parquet(CANDIDATS_PATH)

# --------------------------------------------------
# Création du code INSEE
# --------------------------------------------------

# Dans ces fichiers :
# code_departement = "33"
# code_commune = code commune sur 3 caractères
#
# Ex :
# 33 + 063 = 33063

general["code_insee"] = (
    general["code_commune"]
    .astype("string")
    .str.zfill(5)
)

candidats["code_insee"] = (
    candidats["code_commune"]
    .astype("string")
    .str.zfill(5)
)

# --------------------------------------------------
# Harmonisation géographique
# --------------------------------------------------

print("\nHarmonisation de la géographie communale...")

HARMONIZATION_PATH = Path(
    "data/reference/commune_harmonization.csv"
)

harmonization = pd.read_csv(
    HARMONIZATION_PATH,
    dtype={
        "code_source": "string",
        "code_cible": "string",
    }
)

# --------------------------------------------------
# Résultats généraux
# --------------------------------------------------

general = general.merge(
    harmonization[
        [
            "id_election",
            "code_source",
            "code_cible",
            "libelle_cible",
        ]
    ],
    left_on=[
        "id_election",
        "code_insee",
    ],
    right_on=[
        "id_election",
        "code_source",
    ],
    how="left",
)

general["code_insee"] = general[
    "code_cible"
].fillna(
    general["code_insee"]
)

general["libelle_commune"] = general[
    "libelle_cible"
].fillna(
    general["libelle_commune"]
)

general = general.drop(
    columns=[
        "code_source",
        "code_cible",
        "libelle_cible",
    ]
)

# --------------------------------------------------
# Résultats candidats
# --------------------------------------------------

candidats = candidats.merge(
    harmonization[
        [
            "id_election",
            "code_source",
            "code_cible",
        ]
    ],
    left_on=[
        "id_election",
        "code_insee",
    ],
    right_on=[
        "id_election",
        "code_source",
    ],
    how="left",
)

candidats["code_insee"] = candidats[
    "code_cible"
].fillna(
    candidats["code_insee"]
)

candidats = candidats.drop(
    columns=[
        "code_source",
        "code_cible",
    ]
)

# --------------------------------------------------
# 1. Agrégation des résultats généraux par commune
# --------------------------------------------------

print("\nAgrégation des résultats généraux par commune...")

colonnes_a_sommer = [
    "inscrits",
    "abstentions",
    "votants",
    "blancs",
    "nuls",
    "exprimes",
]

general_commune = (
    general
    .groupby(
        [
            "id_election",
            "code_insee",
            "libelle_commune",
        ],
        as_index=False,
    )[colonnes_a_sommer]
    .sum()
)

# --------------------------------------------------
# Recalcul des ratios APRÈS agrégation
# --------------------------------------------------

general_commune["taux_abstention"] = (
    general_commune["abstentions"]
    / general_commune["inscrits"]
    * 100
)

general_commune["taux_participation"] = (
    general_commune["votants"]
    / general_commune["inscrits"]
    * 100
)

general_commune["taux_exprimes_inscrits"] = (
    general_commune["exprimes"]
    / general_commune["inscrits"]
    * 100
)

# --------------------------------------------------
# 2. Agrégation des voix candidats par commune
# --------------------------------------------------

print("Agrégation des candidats par commune...")

candidats_commune = (
    candidats
    .groupby(
        [
            "id_election",
            "code_insee",
            "no_panneau",
            "nuance",
            "sexe",
            "nom",
            "prenom",
        ],
        dropna=False,
        as_index=False,
    )["voix"]
    .sum()
)

# --------------------------------------------------
# Ajouter le nombre total d'exprimés
# pour recalculer le score du candidat
# --------------------------------------------------

candidats_commune = candidats_commune.merge(
    general_commune[
        [
            "id_election",
            "code_insee",
            "libelle_commune",
            "exprimes",
        ]
    ],
    on=["id_election", "code_insee"],
    how="left",
)

candidats_commune["score_pct"] = (
    candidats_commune["voix"]
    / candidats_commune["exprimes"]
    * 100
)

# --------------------------------------------------
# 3. Identifier le gagnant par commune
# --------------------------------------------------

idx_winner = (
    candidats_commune
    .groupby(["id_election", "code_insee"])["voix"]
    .idxmax()
)

winners = (
    candidats_commune
    .loc[idx_winner]
    .copy()
    .sort_values(["id_election", "code_insee"])
)

# --------------------------------------------------
# Contrôles
# --------------------------------------------------

print("\n--- COMMUNES ---")
print(general_commune.groupby("id_election").size())

print("\n--- LIGNES CANDIDATS AGRÉGÉES ---")
print(candidats_commune.groupby("id_election").size())

print("\n--- GAGNANTS ---")
print(winners.groupby("id_election").size())

print("\nExemple des gagnants :")
print(
    winners[
        [
            "id_election",
            "code_insee",
            "libelle_commune",
            "nom",
            "prenom",
            "nuance",
            "voix",
            "score_pct",
        ]
    ].head(20).to_string(index=False)
)

# --------------------------------------------------
# Liste des candidats présents
# --------------------------------------------------

print("\n--- CANDIDATS UNIQUES PAR ELECTION ---")

candidats_uniques = (
    candidats[
        [
            "id_election",
            "no_panneau",
            "nom",
            "prenom",
            "nuance",
        ]
    ]
    .drop_duplicates()
    .sort_values(["id_election", "no_panneau"])
)

print(candidats_uniques.to_string(index=False))

# --------------------------------------------------
# Controle
# --------------------------------------------------

print("\n--- CONTROLE CODES INSEE ---")

print(
    general_commune[
        ["code_insee", "libelle_commune"]
    ]
    .drop_duplicates()
    .head(20)
    .to_string(index=False)
)

codes_invalides = general_commune[
    general_commune["code_insee"].str.len() != 5
]

print("\nCodes INSEE invalides :", len(codes_invalides))

# --------------------------------------------------
# Sauvegarde
# --------------------------------------------------

general_commune.to_parquet(
    OUTPUT_DIR / "elections_general_communes.parquet",
    index=False,
)

candidats_commune.to_parquet(
    OUTPUT_DIR / "elections_candidats_communes.parquet",
    index=False,
)

winners.to_parquet(
    OUTPUT_DIR / "elections_winners_communes.parquet",
    index=False,
)

print("\nFichiers créés :")
print("data/staging/elections_general_communes.parquet")
print("data/staging/elections_candidats_communes.parquet")
print("data/staging/elections_winners_communes.parquet")

print("\nTransformation terminée.")