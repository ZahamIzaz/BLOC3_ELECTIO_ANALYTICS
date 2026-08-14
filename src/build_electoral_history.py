import pandas as pd
import numpy as np
from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
)

# ============================================================
# CHEMINS
# ============================================================

CANDIDATS_2012_PATH = Path(
    "data/staging/elections_candidats_2012_bureaux.parquet"
)

ELECTIONS_CURRENT_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

HARMONISATION_PATH = Path(
    "data/reference/commune_harmonization.csv"
)

CANDIDATE_MAPPING_PATH = Path(
    "data/reference/candidate_mapping.csv"
)

PROCESSED = Path("data/processed")
OUTPUTS = Path("outputs/ml")

PROCESSED.mkdir(parents=True, exist_ok=True)
OUTPUTS.mkdir(parents=True, exist_ok=True)

ELECTION_2012 = "2012_pres_t1"

FAMILLES = [
    "GAUCHE_ECOLOGISTE",
    "CENTRE",
    "DROITE",
    "EXTREME_DROITE",
    "AUTRES",
]

SCORE_COLUMNS = {
    "GAUCHE_ECOLOGISTE": "score_gauche_ecologiste",
    "CENTRE": "score_centre",
    "DROITE": "score_droite",
    "EXTREME_DROITE": "score_extreme_droite",
    "AUTRES": "score_autres",
}

# Même périmètre stable que notre dataset ML
CODES_GEOGRAPHIE_INSTABLE = {
    "33008",
    "33409",
}


# ============================================================
# 1. REFERENTIEL GEOGRAPHIQUE 2012
# ============================================================

print("Mise à jour référentiel géographique 2012...")

harmonisation_2012 = pd.DataFrame(
    [
        {
            "id_election": ELECTION_2012,
            "code_source": "33008",
            "code_cible": "33008",
            "libelle_cible": "Porte-de-Benauge",
            "motif": "Fusion communale 2019",
        },
        {
            "id_election": ELECTION_2012,
            "code_source": "33092",
            "code_cible": "33008",
            "libelle_cible": "Porte-de-Benauge",
            "motif": "Fusion communale 2019",
        },

        {
            "id_election": ELECTION_2012,
            "code_source": "33018",
            "code_cible": "33018",
            "libelle_cible": "Val-de-Virvee",
            "motif": "Fusion communale 2016",
        },
        {
            "id_election": ELECTION_2012,
            "code_source": "33371",
            "code_cible": "33018",
            "libelle_cible": "Val-de-Virvee",
            "motif": "Fusion communale 2016",
        },
        {
            "id_election": ELECTION_2012,
            "code_source": "33495",
            "code_cible": "33018",
            "libelle_cible": "Val-de-Virvee",
            "motif": "Fusion communale 2016",
        },

        {
            "id_election": ELECTION_2012,
            "code_source": "33055",
            "code_cible": "33055",
            "libelle_cible": "Blaignan-Prignac",
            "motif": "Fusion communale 2019",
        },
        {
            "id_election": ELECTION_2012,
            "code_source": "33338",
            "code_cible": "33055",
            "libelle_cible": "Blaignan-Prignac",
            "motif": "Fusion communale 2019",
        },

        {
            "id_election": ELECTION_2012,
            "code_source": "33106",
            "code_cible": "33106",
            "libelle_cible": "Castets-et-Castillon",
            "motif": "Fusion communale 2017",
        },
        {
            "id_election": ELECTION_2012,
            "code_source": "33107",
            "code_cible": "33106",
            "libelle_cible": "Castets-et-Castillon",
            "motif": "Fusion communale 2017",
        },

        {
            "id_election": ELECTION_2012,
            "code_source": "33268",
            "code_cible": "33268",
            "libelle_cible": "Margaux-Cantenac",
            "motif": "Fusion communale 2017",
        },
        {
            "id_election": ELECTION_2012,
            "code_source": "33091",
            "code_cible": "33268",
            "libelle_cible": "Margaux-Cantenac",
            "motif": "Fusion communale 2017",
        },

        {
            "id_election": ELECTION_2012,
            "code_source": "33380",
            "code_cible": "33380",
            "libelle_cible": "Val-de-Livenne",
            "motif": "Fusion communale 2019",
        },
        {
            "id_election": ELECTION_2012,
            "code_source": "33267",
            "code_cible": "33380",
            "libelle_cible": "Val-de-Livenne",
            "motif": "Fusion communale 2019",
        },
    ]
)

if HARMONISATION_PATH.exists():

    harmonisation = pd.read_csv(
        HARMONISATION_PATH,
        dtype="string",
    )

    harmonisation = pd.concat(
        [
            harmonisation,
            harmonisation_2012,
        ],
        ignore_index=True,
    )

else:

    harmonisation = harmonisation_2012.copy()

harmonisation = (
    harmonisation
    .drop_duplicates(
        subset=[
            "id_election",
            "code_source",
        ],
        keep="last",
    )
    .sort_values(
        [
            "id_election",
            "code_source",
        ]
    )
)

harmonisation.to_csv(
    HARMONISATION_PATH,
    index=False,
    encoding="utf-8-sig",
)

print(
    "Lignes harmonisation 2012 :",
    len(
        harmonisation[
            harmonisation["id_election"]
            == ELECTION_2012
        ]
    ),
)


# ============================================================
# 2. REFERENTIEL POLITIQUE 2012
# ============================================================

print("\nMise à jour mapping candidats 2012...")

mapping_2012 = pd.DataFrame(
    [
        [
            ELECTION_2012,
            "JOLY",
            "Eva",
            "ECOLOGISTE",
            "GAUCHE_ECOLOGISTE",
        ],
        [
            ELECTION_2012,
            "LE PEN",
            "Marine",
            "EXTREME_DROITE",
            "EXTREME_DROITE",
        ],
        [
            ELECTION_2012,
            "SARKOZY",
            "Nicolas",
            "DROITE",
            "DROITE",
        ],
        [
            ELECTION_2012,
            "MELENCHON",
            "Jean-Luc",
            "GAUCHE_RADICALE",
            "GAUCHE_ECOLOGISTE",
        ],
        [
            ELECTION_2012,
            "POUTOU",
            "Philippe",
            "EXTREME_GAUCHE",
            "GAUCHE_ECOLOGISTE",
        ],
        [
            ELECTION_2012,
            "ARTHAUD",
            "Nathalie",
            "EXTREME_GAUCHE",
            "GAUCHE_ECOLOGISTE",
        ],
        [
            ELECTION_2012,
            "CHEMINADE",
            "Jacques",
            "DIVERS",
            "AUTRES",
        ],
        [
            ELECTION_2012,
            "BAYROU",
            "François",
            "CENTRE",
            "CENTRE",
        ],
        [
            ELECTION_2012,
            "DUPONT-AIGNAN",
            "Nicolas",
            "DROITE_SOUVERAINISTE",
            "DROITE",
        ],
        [
            ELECTION_2012,
            "HOLLANDE",
            "François",
            "GAUCHE",
            "GAUCHE_ECOLOGISTE",
        ],
    ],
    columns=[
        "id_election",
        "nom",
        "prenom",
        "famille_detaillee",
        "famille_ml",
    ],
)

if CANDIDATE_MAPPING_PATH.exists():

    mapping = pd.read_csv(
        CANDIDATE_MAPPING_PATH,
    )

    mapping = pd.concat(
        [
            mapping,
            mapping_2012,
        ],
        ignore_index=True,
    )

else:

    mapping = mapping_2012.copy()

mapping = (
    mapping
    .drop_duplicates(
        subset=[
            "id_election",
            "nom",
            "prenom",
        ],
        keep="last",
    )
    .sort_values(
        [
            "id_election",
            "nom",
            "prenom",
        ]
    )
)

mapping.to_csv(
    CANDIDATE_MAPPING_PATH,
    index=False,
    encoding="utf-8-sig",
)

print(
    "Candidats mappés en 2012 :",
    len(
        mapping[
            mapping["id_election"]
            == ELECTION_2012
        ]
    ),
)


# ============================================================
# 3. LECTURE CANDIDATS 2012
# ============================================================

print("\nLecture candidats 2012...")

candidats = pd.read_parquet(
    CANDIDATS_2012_PATH
)

candidats["code_source"] = (
    candidats["code_commune"]
    .astype("string")
    .str.strip()
    .str.zfill(5)
)


# ============================================================
# 4. HARMONISATION GEOGRAPHIQUE
# ============================================================

geo2012 = harmonisation[
    harmonisation["id_election"]
    == ELECTION_2012
][
    [
        "code_source",
        "code_cible",
        "libelle_cible",
    ]
].copy()

candidats = candidats.merge(
    geo2012,
    on="code_source",
    how="left",
)

candidats["code_insee"] = (
    candidats["code_cible"]
    .fillna(
        candidats["code_source"]
    )
)


# ============================================================
# 5. MAPPING POLITIQUE
# ============================================================

map2012 = mapping[
    mapping["id_election"]
    == ELECTION_2012
][
    [
        "nom",
        "prenom",
        "famille_detaillee",
        "famille_ml",
    ]
]

candidats = candidats.merge(
    map2012,
    on=[
        "nom",
        "prenom",
    ],
    how="left",
    validate="many_to_one",
)

non_mappes = (
    candidats[
        candidats["famille_ml"].isna()
    ][
        [
            "nom",
            "prenom",
        ]
    ]
    .drop_duplicates()
)

print("\n--- CANDIDATS NON MAPPES ---")

if non_mappes.empty:
    print("Aucun.")
else:
    print(
        non_mappes.to_string(
            index=False
        )
    )

    raise ValueError(
        "Certains candidats 2012 ne sont pas mappés."
    )


# ============================================================
# 6. AGREGATION BUREAUX -> COMMUNE / CANDIDAT
# ============================================================

candidats["voix"] = pd.to_numeric(
    candidats["voix"],
    errors="coerce",
)

commune_candidat = (
    candidats.groupby(
        [
            "code_insee",
            "nom",
            "prenom",
            "famille_detaillee",
            "famille_ml",
        ],
        as_index=False,
    )["voix"]
    .sum()
)


# ============================================================
# 7. SUFFRAGES EXPRIMES
# ============================================================

exprimes = (
    commune_candidat.groupby(
        "code_insee",
        as_index=False,
    )["voix"]
    .sum()
    .rename(
        columns={
            "voix": "exprimes",
        }
    )
)

commune_candidat = commune_candidat.merge(
    exprimes,
    on="code_insee",
    how="left",
    validate="many_to_one",
)

commune_candidat["score_pct"] = (
    commune_candidat["voix"]
    / commune_candidat["exprimes"]
    * 100
)


# ============================================================
# 8. VAINQUEUR REEL PAR COMMUNE
# ============================================================

max_voix = (
    commune_candidat.groupby(
        "code_insee"
    )["voix"]
    .transform("max")
)

ties = commune_candidat[
    commune_candidat["voix"]
    == max_voix
].groupby(
    "code_insee"
).size()

nb_ties = (
    ties > 1
).sum()

print(
    "\nCommunes avec égalité au maximum :",
    nb_ties,
)

winners = (
    commune_candidat
    .sort_values(
        [
            "code_insee",
            "voix",
            "nom",
        ],
        ascending=[
            True,
            False,
            True,
        ],
    )
    .drop_duplicates(
        "code_insee",
        keep="first",
    )
    [
        [
            "code_insee",
            "nom",
            "prenom",
            "famille_ml",
            "score_pct",
        ]
    ]
    .rename(
        columns={
            "nom": "winner_nom",
            "prenom": "winner_prenom",
            "famille_ml":
                "target_famille_gagnante",
            "score_pct":
                "winner_score_pct",
        }
    )
)


# ============================================================
# 9. SCORES PAR FAMILLE POLITIQUE
# ============================================================

familles = (
    commune_candidat
    .groupby(
        [
            "code_insee",
            "famille_ml",
        ],
        as_index=False,
    )["voix"]
    .sum()
)

familles = familles.merge(
    exprimes,
    on="code_insee",
    how="left",
)

familles["score_famille"] = (
    familles["voix"]
    / familles["exprimes"]
    * 100
)

pivot = familles.pivot(
    index="code_insee",
    columns="famille_ml",
    values="score_famille",
)

for famille in FAMILLES:

    if famille not in pivot.columns:
        pivot[famille] = 0.0

pivot = (
    pivot[FAMILLES]
    .fillna(0)
    .reset_index()
    .rename(
        columns=SCORE_COLUMNS
    )
)

score_cols = list(
    SCORE_COLUMNS.values()
)

pivot["somme_scores"] = (
    pivot[score_cols]
    .sum(axis=1)
)

# Famille dominante par somme agrégée :
# conservée à titre analytique uniquement.
pivot[
    "famille_score_dominante"
] = (
    pivot[score_cols]
    .idxmax(axis=1)
    .str.replace(
        "score_",
        "",
        regex=False,
    )
    .str.upper()
)

# Correction du nom particulier
pivot[
    "famille_score_dominante"
] = pivot[
    "famille_score_dominante"
].replace(
    {
        "GAUCHE_ECOLOGISTE":
            "GAUCHE_ECOLOGISTE",
        "EXTREME_DROITE":
            "EXTREME_DROITE",
    }
)


# ============================================================
# 10. DATASET ELECTORAL 2012 FINAL
# ============================================================

elect2012 = pivot.merge(
    winners,
    on="code_insee",
    how="left",
    validate="one_to_one",
)

elect2012["id_election"] = ELECTION_2012

reference = pd.read_parquet(
    ELECTIONS_CURRENT_PATH
)

reference_2022 = (
    reference[
        reference["id_election"]
        == "2022_pres_t1"
    ][
        [
            "code_insee",
            "libelle_commune",
        ]
    ]
    .drop_duplicates(
        "code_insee"
    )
)

elect2012 = elect2012.merge(
    reference_2022,
    on="code_insee",
    how="left",
    validate="one_to_one",
)


# ============================================================
# 11. CONTROLES 2012
# ============================================================

print("\n============================================")
print("CONTROLES ELECTION 2012 HARMONISEE")
print("============================================")

print(
    "Communes :",
    elect2012["code_insee"].nunique(),
)

print(
    "Shape :",
    elect2012.shape,
)

print(
    "Libellés référence manquants :",
    elect2012["libelle_commune"]
    .isna()
    .sum(),
)

print(
    "Somme scores min :",
    elect2012["somme_scores"].min(),
)

print(
    "Somme scores max :",
    elect2012["somme_scores"].max(),
)

print("\n--- TARGET 2012 ---")

print(
    elect2012[
        "target_famille_gagnante"
    ]
    .value_counts()
)

if elect2012["code_insee"].nunique() != 535:
    raise ValueError(
        "L'élection 2012 harmonisée doit contenir 535 communes."
    )

if not np.allclose(
    elect2012["somme_scores"],
    100.0,
    atol=0.001,
):
    raise ValueError(
        "Les scores politiques 2012 ne totalisent pas 100 %."
    )


# ============================================================
# 12. SAUVEGARDE 2012
# ============================================================

elect2012.to_parquet(
    PROCESSED
    / "elections_2012_communes_clean.parquet",
    index=False,
)

elect2012.to_csv(
    PROCESSED
    / "elections_2012_communes_clean.csv",
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# 13. CREATION DES FEATURES ELECTORALES PRECEDENTES
# ============================================================

print("\nConstruction historique électoral...")

current = reference.copy()

previous_2012 = elect2012[
    [
        "code_insee",
        "target_famille_gagnante",
        "winner_score_pct",
    ]
    + score_cols
].copy()

previous_2012["id_election"] = (
    "2017_pres_t1"
)

previous_2017 = current[
    current["id_election"]
    == "2017_pres_t1"
][
    [
        "code_insee",
        "target_famille_gagnante",
        "winner_score_pct",
    ]
    + score_cols
].copy()

previous_2017["id_election"] = (
    "2022_pres_t1"
)

previous = pd.concat(
    [
        previous_2012,
        previous_2017,
    ],
    ignore_index=True,
)

rename_previous = {
    "target_famille_gagnante":
        "prev_target_famille_gagnante",

    "winner_score_pct":
        "prev_winner_score_pct",
}

for score in score_cols:

    rename_previous[score] = (
        "prev_" + score
    )

previous = previous.rename(
    columns=rename_previous
)

history = current.merge(
    previous,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)


# ============================================================
# 14. PERIMETRE STABLE FINAL
# ============================================================

history = history[
    ~history["code_insee"]
    .isin(
        CODES_GEOGRAPHIE_INSTABLE
    )
].copy()

print("\n--- HISTORIQUE FINAL ---")

print(
    history.groupby(
        "id_election"
    )["code_insee"]
    .nunique()
)

print(
    "Shape :",
    history.shape,
)

print(
    "Historique précédent manquant :",
    history[
        "prev_target_famille_gagnante"
    ]
    .isna()
    .sum(),
)


# ============================================================
# 15. BASELINE METIER = PERSISTANCE
# ============================================================

history[
    "prediction_persistance"
] = history[
    "prev_target_famille_gagnante"
]

baseline_rows = []

print("\n============================================")
print("BASELINE DE PERSISTANCE")
print("============================================")

for election in [
    "2017_pres_t1",
    "2022_pres_t1",
]:

    test = history[
        history["id_election"]
        == election
    ].copy()

    y_true = test[
        "target_famille_gagnante"
    ]

    y_pred = test[
        "prediction_persistance"
    ]

    labels_test = sorted(
        y_true.unique()
    )

    accuracy = accuracy_score(
        y_true,
        y_pred,
    )

    balanced = balanced_accuracy_score(
        y_true,
        y_pred,
    )

    macro_f1 = f1_score(
        y_true,
        y_pred,
        labels=labels_test,
        average="macro",
        zero_division=0,
    )

    nb_droite = (
        y_pred == "DROITE"
    ).sum()

    baseline_rows.append(
        {
            "id_election": election,
            "modele":
                "persistance_electorale",
            "accuracy": accuracy,
            "balanced_accuracy": balanced,
            "macro_f1": macro_f1,
            "predictions_droite": int(
                nb_droite
            ),
        }
    )

    print(f"\n### {election}")

    print(
        f"Accuracy          : {accuracy:.3f}"
    )

    print(
        f"Balanced accuracy : {balanced:.3f}"
    )

    print(
        f"Macro F1          : {macro_f1:.3f}"
    )

    print(
        "Prédictions DROITE :",
        nb_droite,
    )


baseline = pd.DataFrame(
    baseline_rows
)


# ============================================================
# 16. SAUVEGARDE HISTORIQUE
# ============================================================

history.to_parquet(
    PROCESSED
    / "electoral_history_features.parquet",
    index=False,
)

history.to_csv(
    PROCESSED
    / "electoral_history_features.csv",
    index=False,
    encoding="utf-8-sig",
)

baseline.to_csv(
    OUTPUTS
    / "baseline_persistence.csv",
    index=False,
    encoding="utf-8-sig",
)


print("\n============================================")
print("FICHIERS CREES")
print("============================================")

print(
    "data/processed/"
    "elections_2012_communes_clean.parquet"
)

print(
    "data/processed/"
    "elections_2012_communes_clean.csv"
)

print(
    "data/processed/"
    "electoral_history_features.parquet"
)

print(
    "data/processed/"
    "electoral_history_features.csv"
)

print(
    "outputs/ml/"
    "baseline_persistence.csv"
)

print(
    "\nConstruction historique terminée."
)