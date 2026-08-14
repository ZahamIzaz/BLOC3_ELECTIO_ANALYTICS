import pandas as pd
import numpy as np
from pathlib import Path

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    recall_score,
    f1_score,
)

import joblib


# ============================================================
# CONFIGURATION
# ============================================================

ANALYTIC_PATH = Path(
    "data/processed/electio_analytics_communes.parquet"
)

HISTORY_PATH = Path(
    "data/processed/electoral_history_features.parquet"
)

OUTPUT_DIR = Path("outputs/scenarios")
MODEL_DIR = Path("models/final")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "target_famille_gagnante"

KEY = [
    "id_election",
    "code_insee",
]


# ============================================================
# FEATURES SOCIO-ECONOMIQUES
# ============================================================

SOCIO = [
    "log_population",
    "part_15_29_ans",
    "part_60_plus",
    "taux_chomage",
    "niveau_vie_median",
    "etablissements_pour_1000_habitants",
    "creations_associations_5ans_pour_1000_habitants",
]


# ============================================================
# HISTORIQUE ELECTORAL NUMERIQUE
#
# score_autres est retiré car les cinq scores totalisent 100.
# ============================================================

HISTORIQUE = [
    "prev_winner_score_pct",
    "prev_score_gauche_ecologiste",
    "prev_score_centre",
    "prev_score_droite",
    "prev_score_extreme_droite",
]

FEATURES = SOCIO + HISTORIQUE


# ============================================================
# LECTURE
# ============================================================

print("Lecture données...")

analytic = pd.read_parquet(
    ANALYTIC_PATH
)

history = pd.read_parquet(
    HISTORY_PATH
)


# ============================================================
# DONNEES HISTORIQUES POUR APPRENTISSAGE
# ============================================================

history_prev = history[
    KEY
    + [
        "prev_target_famille_gagnante",
        "prev_winner_score_pct",
        "prev_score_gauche_ecologiste",
        "prev_score_centre",
        "prev_score_droite",
        "prev_score_extreme_droite",
        "prev_score_autres",
    ]
].copy()

df = analytic.merge(
    history_prev,
    on=KEY,
    how="left",
    validate="one_to_one",
)


# ============================================================
# TRAIN 2017
#
# Exactement le même échantillon que notre ablation.
# ============================================================

train = df[
    (df["id_election"] == "2017_pres_t1")
    & df[TARGET].notna()
    & df["prev_target_famille_gagnante"].notna()
].copy()


# ============================================================
# TEST 2022
#
# Sert uniquement à vérifier qu'on reproduit bien le résultat
# du modèle B numérique déjà validé.
# ============================================================

test = df[
    (df["id_election"] == "2022_pres_t1")
    & df[TARGET].notna()
    & df["prev_target_famille_gagnante"].notna()
].copy()


print("\n--- ECHANTILLONS ---")

print("Train 2017 :", len(train))
print("Test 2022  :", len(test))


# ============================================================
# MODELE DE SCENARIOS
# ============================================================

model = Pipeline(
    [
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            ),
        ),
        (
            "scaler",
            StandardScaler(),
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=4000,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ]
)


model.fit(
    train[FEATURES],
    train[TARGET],
)


# ============================================================
# VALIDATION DU MODELE DE SCENARIOS SUR 2022
# ============================================================

pred_test = model.predict(
    test[FEATURES]
)

classes_test = sorted(
    test[TARGET].unique()
)

accuracy = accuracy_score(
    test[TARGET],
    pred_test,
)

balanced = recall_score(
    test[TARGET],
    pred_test,
    labels=classes_test,
    average="macro",
    zero_division=0,
)

macro_f1 = f1_score(
    test[TARGET],
    pred_test,
    labels=classes_test,
    average="macro",
    zero_division=0,
)


print("\n--- VALIDATION MODELE DE SCENARIOS ---")

print(
    f"Accuracy          : {accuracy:.3f}"
)

print(
    f"Balanced accuracy : {balanced:.3f}"
)

print(
    f"Macro F1          : {macro_f1:.3f}"
)


# ============================================================
# DONNEES 2017 / 2022 PAR COMMUNE
# ============================================================

d2017 = (
    analytic[
        analytic["id_election"]
        == "2017_pres_t1"
    ]
    .set_index("code_insee")
    .sort_index()
)

d2022 = (
    analytic[
        analytic["id_election"]
        == "2022_pres_t1"
    ]
    .set_index("code_insee")
    .sort_index()
)


codes = (
    d2017.index
    .intersection(d2022.index)
)

print(
    "\nCommunes utilisables pour scénarios :",
    len(codes),
)


# ============================================================
# FONCTION DE PROJECTION
# ============================================================

def projeter_variable(
    ancienne,
    recente,
    horizon,
    feature,
):
    """
    2016 -> 2021 = 5 ans.

    Tendance annuelle :
    (2021 - 2016) / 5

    Projection :
    valeur 2021 + tendance * horizon
    """

    tendance_annuelle = (
        recente - ancienne
    ) / 5.0

    projetee = (
        recente
        + tendance_annuelle * horizon
    )

    # Si 2016 manque mais 2021 existe :
    # scénario conservateur = stabilité.
    projetee = projetee.where(
        ancienne.notna()
        & recente.notna(),
        recente,
    )

    # Bornes logiques
    if feature in [
        "part_15_29_ans",
        "part_60_plus",
        "taux_chomage",
    ]:

        projetee = projetee.clip(
            lower=0,
            upper=100,
        )

    elif feature in [
        "log_population",
        "niveau_vie_median",
        "etablissements_pour_1000_habitants",
        "creations_associations_5ans_pour_1000_habitants",
    ]:

        projetee = projetee.clip(
            lower=0,
        )

    return projetee


# ============================================================
# CONSTRUCTION N+1 / N+2 / N+3
# ============================================================

scenarios = []


for horizon in [1, 2, 3]:

    print(
        f"\nConstruction scénario N+{horizon}..."
    )

    scenario = pd.DataFrame(
        index=codes
    )

    scenario["code_insee"] = codes

    scenario["libelle_commune"] = (
        d2022
        .loc[codes, "libelle_commune"]
        .values
    )

    scenario["horizon"] = (
        f"N+{horizon}"
    )

    scenario["annee_scenario"] = (
        2022 + horizon
    )

    # Les indicateurs utilisés pour une élection
    # sont alignés à N-1.
    scenario[
        "annee_indicateurs_projetes"
    ] = 2021 + horizon


    # --------------------------------------------------------
    # SOCIO : prolongation de tendance 2016 -> 2021
    # --------------------------------------------------------

    for feature in SOCIO:

        ancienne = (
            d2017.loc[
                codes,
                feature,
            ]
        )

        recente = (
            d2022.loc[
                codes,
                feature,
            ]
        )

        scenario[feature] = (
            projeter_variable(
                ancienne,
                recente,
                horizon,
                feature,
            )
            .values
        )


    # --------------------------------------------------------
    # HISTORIQUE ELECTORAL
    #
    # Pour un scénario post-2022,
    # le scrutin précédent connu est 2022.
    # --------------------------------------------------------

    scenario[
        "prev_winner_score_pct"
    ] = (
        d2022.loc[
            codes,
            "winner_score_pct",
        ]
        .values
    )

    scenario[
        "prev_score_gauche_ecologiste"
    ] = (
        d2022.loc[
            codes,
            "score_gauche_ecologiste",
        ]
        .values
    )

    scenario[
        "prev_score_centre"
    ] = (
        d2022.loc[
            codes,
            "score_centre",
        ]
        .values
    )

    scenario[
        "prev_score_droite"
    ] = (
        d2022.loc[
            codes,
            "score_droite",
        ]
        .values
    )

    scenario[
        "prev_score_extreme_droite"
    ] = (
        d2022.loc[
            codes,
            "score_extreme_droite",
        ]
        .values
    )


    # --------------------------------------------------------
    # PREDICTION
    # --------------------------------------------------------

    X_future = scenario[
        FEATURES
    ]

    prediction = model.predict(
        X_future
    )

    probabilites = model.predict_proba(
        X_future
    )

    scenario[
        "famille_predite"
    ] = prediction

    scenario[
        "score_confiance_modele"
    ] = probabilites.max(
        axis=1
    )


    # Probabilité/score du modèle pour chaque famille
    classes = (
        model
        .named_steps[
            "classifier"
        ]
        .classes_
    )

    for i, classe in enumerate(
        classes
    ):

        nom_colonne = (
            "proba_modele_"
            + classe.lower()
        )

        scenario[
            nom_colonne
        ] = probabilites[:, i]


    scenarios.append(
        scenario.reset_index(
            drop=True
        )
    )


# ============================================================
# DATASET SCENARIOS FINAL
# ============================================================

scenarios = pd.concat(
    scenarios,
    ignore_index=True,
)


print("\n--- SHAPE SCENARIOS ---")

print(
    scenarios.shape
)


# ============================================================
# RESUME PAR HORIZON
# ============================================================

resume = (
    scenarios
    .groupby(
        [
            "horizon",
            "annee_scenario",
            "famille_predite",
        ]
    )
    .agg(
        nb_communes=(
            "code_insee",
            "nunique",
        ),
        confiance_moyenne=(
            "score_confiance_modele",
            "mean",
        ),
    )
    .reset_index()
)

resume["pct_communes"] = (
    resume.groupby(
        "horizon"
    )["nb_communes"]
    .transform(
        lambda x:
        x / x.sum() * 100
    )
)


print("\n============================================")
print("SCENARIOS N+1 / N+2 / N+3")
print("============================================")

print(
    resume.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}",
    )
)


# ============================================================
# PROBABILITES MOYENNES
# ============================================================

proba_cols = [
    c
    for c in scenarios.columns
    if c.startswith(
        "proba_modele_"
    )
]

proba_moyennes = (
    scenarios
    .groupby(
        [
            "horizon",
            "annee_scenario",
        ]
    )[proba_cols]
    .mean()
    .reset_index()
)


print(
    "\n--- SCORES MOYENS DU MODELE ---"
)

print(
    proba_moyennes.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}",
    )
)


# ============================================================
# CHANGEMENTS ENTRE N+1 ET N+3
# ============================================================

trajectoires = (
    scenarios
    .pivot(
        index=[
            "code_insee",
            "libelle_commune",
        ],
        columns="horizon",
        values="famille_predite",
    )
    .reset_index()
)

trajectoires.columns.name = None

trajectoires[
    "changement_n1_n3"
] = (
    trajectoires["N+1"]
    != trajectoires["N+3"]
)


print(
    "\nCommunes changeant de famille "
    "entre N+1 et N+3 :",
    trajectoires[
        "changement_n1_n3"
    ].sum(),
)


print(
    "\n--- EXEMPLES DE CHANGEMENTS ---"
)

print(
    trajectoires[
        trajectoires[
            "changement_n1_n3"
        ]
    ]
    .head(30)
    .to_string(index=False)
)


# ============================================================
# SAUVEGARDE
# ============================================================

scenarios.to_csv(
    OUTPUT_DIR
    / "scenarios_n123_communes.csv",
    index=False,
    encoding="utf-8-sig",
)

scenarios.to_parquet(
    OUTPUT_DIR
    / "scenarios_n123_communes.parquet",
    index=False,
)

resume.to_csv(
    OUTPUT_DIR
    / "scenarios_n123_resume.csv",
    index=False,
    encoding="utf-8-sig",
)

proba_moyennes.to_csv(
    OUTPUT_DIR
    / "scenarios_n123_probabilites_moyennes.csv",
    index=False,
    encoding="utf-8-sig",
)

trajectoires.to_csv(
    OUTPUT_DIR
    / "scenarios_n123_trajectoires.csv",
    index=False,
    encoding="utf-8-sig",
)


joblib.dump(
    model,
    MODEL_DIR
    / "logistique_scenarios_B.joblib",
)


print("\nFichiers créés :")

print(
    "outputs/scenarios/"
    "scenarios_n123_communes.csv"
)

print(
    "outputs/scenarios/"
    "scenarios_n123_communes.parquet"
)

print(
    "outputs/scenarios/"
    "scenarios_n123_resume.csv"
)

print(
    "outputs/scenarios/"
    "scenarios_n123_probabilites_moyennes.csv"
)

print(
    "outputs/scenarios/"
    "scenarios_n123_trajectoires.csv"
)

print(
    "models/final/"
    "logistique_scenarios_B.joblib"
)

print(
    "\nScénarios terminés."
)