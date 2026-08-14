import pandas as pd
from pathlib import Path

# --------------------------------------------------
# Chemins
# --------------------------------------------------

CANDIDATS_PATH = Path(
    "data/staging/elections_candidats_communes.parquet"
)

GENERAL_PATH = Path(
    "data/staging/elections_general_communes.parquet"
)

WINNERS_PATH = Path(
    "data/staging/elections_winners_communes.parquet"
)

MAPPING_PATH = Path(
    "data/reference/candidate_mapping.csv"
)

OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# Lecture
# --------------------------------------------------

print("Lecture des résultats électoraux...")

candidats = pd.read_parquet(CANDIDATS_PATH)
general = pd.read_parquet(GENERAL_PATH)
winners = pd.read_parquet(WINNERS_PATH)

print("Lecture du référentiel politique...")

mapping = pd.read_csv(MAPPING_PATH)

# --------------------------------------------------
# Jointure avec le référentiel politique
# --------------------------------------------------

candidats = candidats.merge(
    mapping,
    on=[
        "id_election",
        "nom",
        "prenom",
    ],
    how="left",
    validate="many_to_one",
)

# --------------------------------------------------
# Contrôle du mapping
# --------------------------------------------------

non_mappes = (
    candidats[
        candidats["famille_ml"].isna()
    ][
        [
            "id_election",
            "nom",
            "prenom",
        ]
    ]
    .drop_duplicates()
)

print("\n--- CANDIDATS NON MAPPES ---")

if len(non_mappes) == 0:
    print("Aucun candidat non mappé.")
else:
    print(non_mappes.to_string(index=False))

# --------------------------------------------------
# Somme des voix par famille politique
# --------------------------------------------------

familles = (
    candidats
    .groupby(
        [
            "id_election",
            "code_insee",
            "libelle_commune",
            "famille_ml",
        ],
        as_index=False,
    )["voix"]
    .sum()
)

# --------------------------------------------------
# Ajouter le total des exprimés
# --------------------------------------------------

familles = familles.merge(
    general[
        [
            "id_election",
            "code_insee",
            "exprimes",
        ]
    ],
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="many_to_one",
)

# --------------------------------------------------
# Score de chaque famille politique
# --------------------------------------------------

familles["score_famille_pct"] = (
    familles["voix"]
    / familles["exprimes"]
    * 100
)

# --------------------------------------------------
# Passage format LONG -> WIDE
# --------------------------------------------------

scores = (
    familles
    .pivot_table(
        index=[
            "id_election",
            "code_insee",
            "libelle_commune",
        ],
        columns="famille_ml",
        values="score_famille_pct",
        fill_value=0,
    )
    .reset_index()
)

scores.columns.name = None

# Renommage
renommage = {
    "GAUCHE_ECOLOGISTE": "score_gauche_ecologiste",
    "CENTRE": "score_centre",
    "DROITE": "score_droite",
    "EXTREME_DROITE": "score_extreme_droite",
    "AUTRES": "score_autres",
}

scores = scores.rename(columns=renommage)

score_columns = [
    "score_gauche_ecologiste",
    "score_centre",
    "score_droite",
    "score_extreme_droite",
    "score_autres",
]

# --------------------------------------------------
# Famille obtenant le score AGRÉGÉ le plus élevé
# Ceci est un indicateur analytique, PAS notre cible ML
# --------------------------------------------------

reverse_names = {
    "score_gauche_ecologiste": "GAUCHE_ECOLOGISTE",
    "score_centre": "CENTRE",
    "score_droite": "DROITE",
    "score_extreme_droite": "EXTREME_DROITE",
    "score_autres": "AUTRES",
}

scores["famille_score_dominante"] = (
    scores[score_columns]
    .idxmax(axis=1)
    .map(reverse_names)
)

scores["score_famille_dominante"] = (
    scores[score_columns]
    .max(axis=1)
)

# --------------------------------------------------
# Construction de la vraie cible ML :
# famille politique du CANDIDAT arrivé premier
# --------------------------------------------------

winner_mapping = winners.merge(
    mapping[
        [
            "id_election",
            "nom",
            "prenom",
            "famille_detaillee",
            "famille_ml",
        ]
    ],
    on=[
        "id_election",
        "nom",
        "prenom",
    ],
    how="left",
    validate="many_to_one",
)

# Contrôle
winner_non_mappes = winner_mapping[
    winner_mapping["famille_ml"].isna()
]

if len(winner_non_mappes) > 0:
    print("\nERREUR : gagnants non mappés")
    print(
        winner_non_mappes[
            [
                "id_election",
                "code_insee",
                "nom",
                "prenom",
            ]
        ].to_string(index=False)
    )

    raise ValueError(
        "Certains candidats gagnants ne sont pas présents dans le référentiel politique."
    )

winner_mapping = winner_mapping[
    [
        "id_election",
        "code_insee",
        "nom",
        "prenom",
        "score_pct",
        "famille_ml",
    ]
].rename(
    columns={
        "nom": "winner_nom",
        "prenom": "winner_prenom",
        "score_pct": "winner_score_pct",
        "famille_ml": "target_famille_gagnante",
    }
)

scores = scores.merge(
    winner_mapping,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

# --------------------------------------------------
# Ajouter les indicateurs généraux de participation
# --------------------------------------------------

dataset = scores.merge(
    general[
        [
            "id_election",
            "code_insee",
            "inscrits",
            "abstentions",
            "votants",
            "exprimes",
            "taux_abstention",
            "taux_participation",
        ]
    ],
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

# --------------------------------------------------
# Contrôles
# --------------------------------------------------

print("\n--- DIMENSIONS DATASET ---")
print(dataset.shape)

print("\n--- OBSERVATIONS PAR ELECTION ---")
print(dataset.groupby("id_election").size())

print("\n--- CIBLE ML : FAMILLE DU CANDIDAT GAGNANT ---")

print(
    dataset.groupby(
        [
            "id_election",
            "target_famille_gagnante",
        ]
    ).size()
)

print("\n--- SOMME DES SCORES ---")

dataset["somme_scores"] = (
    dataset[score_columns]
    .sum(axis=1)
)

print(
    dataset["somme_scores"]
    .describe()
)

print("\n--- EXEMPLE ---")

print(
    dataset[
        [
            "id_election",
            "code_insee",
            "libelle_commune",
            "score_gauche_ecologiste",
            "score_centre",
            "score_droite",
            "score_extreme_droite",
            "score_autres",
            "famille_score_dominante",
            "winner_nom",
            "winner_prenom",
            "winner_score_pct",
            "target_famille_gagnante",
        ]
    ]
    .head(20)
    .to_string(index=False)
)

# --------------------------------------------------
# Suppression colonne de contrôle
# --------------------------------------------------

dataset = dataset.drop(columns=["somme_scores"])

# --------------------------------------------------
# Sauvegarde
# --------------------------------------------------

dataset.to_parquet(
    OUTPUT_DIR / "elections_communes_clean.parquet",
    index=False,
)

dataset.to_csv(
    OUTPUT_DIR / "elections_communes_clean.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nFichiers créés :")
print("data/processed/elections_communes_clean.parquet")
print("data/processed/elections_communes_clean.csv")

print("\nDataset électoral construit avec succès.")