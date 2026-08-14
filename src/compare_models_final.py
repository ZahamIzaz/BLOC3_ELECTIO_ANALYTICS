import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    recall_score,
    f1_score,
    confusion_matrix,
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

OUTPUT_DIR = Path("outputs/ml/final")
MODEL_DIR = Path("models/final")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

TARGET = "target_famille_gagnante"

KEY = [
    "id_election",
    "code_insee",
]


# ============================================================
# FEATURES STRUCTURELLES A
#
# taux_emploi reste exclu :
# corrélation avec taux_chomage = -0.803
# ============================================================

FEATURES_STRUCTURELLES = [
    "log_population",
    "part_15_29_ans",
    "part_60_plus",
    "taux_chomage",
    "niveau_vie_median",
    "etablissements_pour_1000_habitants",
    "creations_associations_5ans_pour_1000_habitants",
]


# ============================================================
# FEATURES HISTORIQUES B
#
# On retire prev_score_autres pour éviter une dépendance
# linéaire exacte :
#
# score_gauche + centre + droite + ED + autres = 100
# ============================================================

FEATURES_HISTORIQUES_NUM = [
    "prev_winner_score_pct",
    "prev_score_gauche_ecologiste",
    "prev_score_centre",
    "prev_score_droite",
    "prev_score_extreme_droite",
]

FEATURE_HISTORIQUE_CAT = (
    "prev_target_famille_gagnante"
)

FEATURES_ENRICHIES_NUM = (
    FEATURES_STRUCTURELLES
    + FEATURES_HISTORIQUES_NUM
)


# ============================================================
# LECTURE
# ============================================================

print("Lecture table analytique...")

analytic = pd.read_parquet(
    ANALYTIC_PATH
)

print(
    "Shape analytique :",
    analytic.shape,
)


print("\nLecture historique électoral...")

history = pd.read_parquet(
    HISTORY_PATH
)

print(
    "Shape historique :",
    history.shape,
)


# ============================================================
# VARIABLES PRECEDENTES UNIQUEMENT
# ============================================================

prev_cols = [
    "prev_target_famille_gagnante",
    "prev_target_ex_aequo",
    "prev_winner_score_pct",
    "prev_score_gauche_ecologiste",
    "prev_score_centre",
    "prev_score_droite",
    "prev_score_extreme_droite",
    "prev_score_autres",
]

history_prev = history[
    KEY + prev_cols
].copy()


# ============================================================
# FUSION
# ============================================================

df = analytic.merge(
    history_prev,
    on=KEY,
    how="left",
    validate="one_to_one",
)

print(
    "\nShape après fusion :",
    df.shape,
)


# ============================================================
# SPLIT TEMPOREL
# ============================================================

train_all = df[
    df["id_election"]
    == "2017_pres_t1"
].copy()

test_all = df[
    df["id_election"]
    == "2022_pres_t1"
].copy()


# ============================================================
# ECHANTILLON COMMUN ET COMPARABLE
#
# Conditions :
#
# 1. target actuelle non ambiguë
# 2. gagnant précédent non ambigu
#
# Ainsi Dummy / Structurel / Enrichi / Persistance
# sont évalués sur EXACTEMENT les mêmes communes.
# ============================================================

train = train_all[
    train_all[TARGET].notna()
    & train_all[
        "prev_target_famille_gagnante"
    ].notna()
].copy()

test = test_all[
    test_all[TARGET].notna()
    & test_all[
        "prev_target_famille_gagnante"
    ].notna()
].copy()


print("\n============================================")
print("ECHANTILLONS COMPARABLES")
print("============================================")

print(
    "Train 2017 total :",
    len(train_all),
)

print(
    "Train 2017 utilisable :",
    len(train),
)

print(
    "Couverture train :",
    f"{len(train) / len(train_all) * 100:.1f} %",
)

print()

print(
    "Test 2022 total :",
    len(test_all),
)

print(
    "Test 2022 utilisable :",
    len(test),
)

print(
    "Couverture test :",
    f"{len(test) / len(test_all) * 100:.1f} %",
)


# ============================================================
# DISTRIBUTIONS
# ============================================================

print("\n--- TARGET TRAIN ---")

print(
    train[TARGET]
    .value_counts()
)

print("\n--- TARGET TEST ---")

print(
    test[TARGET]
    .value_counts()
)


# ============================================================
# X / Y
# ============================================================

X_train_struct = train[
    FEATURES_STRUCTURELLES
]

X_test_struct = test[
    FEATURES_STRUCTURELLES
]


X_train_enrichi = train[
    FEATURES_ENRICHIES_NUM
    + [FEATURE_HISTORIQUE_CAT]
]

X_test_enrichi = test[
    FEATURES_ENRICHIES_NUM
    + [FEATURE_HISTORIQUE_CAT]
]


y_train = train[TARGET]
y_test = test[TARGET]


# Classes réellement observées en 2022
CLASSES_TEST = sorted(
    y_test.unique()
)

# Classes apprises en 2017
CLASSES_TRAIN = sorted(
    y_train.unique()
)


print(
    "\nClasses train :",
    CLASSES_TRAIN,
)

print(
    "Classes test :",
    CLASSES_TEST,
)


# ============================================================
# FONCTION D'EVALUATION
# ============================================================

def evaluer_modele(
    nom,
    y_true,
    y_pred,
):
    accuracy = accuracy_score(
        y_true,
        y_pred,
    )

    # Balanced accuracy :
    # moyenne du recall des classes réellement présentes
    # dans l'élection testée.
    balanced = recall_score(
        y_true,
        y_pred,
        labels=CLASSES_TEST,
        average="macro",
        zero_division=0,
    )

    macro_f1 = f1_score(
        y_true,
        y_pred,
        labels=CLASSES_TEST,
        average="macro",
        zero_division=0,
    )

    weighted_f1 = f1_score(
        y_true,
        y_pred,
        labels=CLASSES_TEST,
        average="weighted",
        zero_division=0,
    )

    nb_droite = int(
        pd.Series(y_pred)
        .eq("DROITE")
        .sum()
    )

    print(f"\n### {nom}")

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
        f"Weighted F1       : {weighted_f1:.3f}"
    )

    print(
        "Prédictions DROITE :",
        nb_droite,
    )

    return {
        "modele": nom,
        "accuracy": accuracy,
        "balanced_accuracy": balanced,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "predictions_droite_2022": nb_droite,
        "nb_test": len(y_true),
    }


# ============================================================
# CONFUSION MATRIX
# ============================================================

def sauvegarder_confusion(
    nom,
    y_true,
    y_pred,
):
    # On conserve DROITE dans l'affichage même si son support
    # réel est nul en 2022.
    labels = CLASSES_TRAIN

    cm = confusion_matrix(
        y_true,
        y_pred,
        labels=labels,
    )

    fig, ax = plt.subplots(
        figsize=(8, 7)
    )

    image = ax.imshow(cm)

    fig.colorbar(
        image,
        ax=ax,
    )

    ax.set_xticks(
        np.arange(len(labels))
    )

    ax.set_yticks(
        np.arange(len(labels))
    )

    ax.set_xticklabels(
        labels,
        rotation=35,
        ha="right",
    )

    ax.set_yticklabels(
        labels
    )

    ax.set_xlabel(
        "Classe prédite"
    )

    ax.set_ylabel(
        "Classe réelle"
    )

    ax.set_title(
        f"Matrice de confusion - {nom}"
    )

    for i in range(len(labels)):
        for j in range(len(labels)):

            ax.text(
                j,
                i,
                cm[i, j],
                ha="center",
                va="center",
            )

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR
        / f"confusion_{nom}.png",
        dpi=170,
    )

    plt.close()


# ============================================================
# RESULTATS / PREDICTIONS
# ============================================================

resultats = []

predictions = test[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
        TARGET,
        "prev_target_famille_gagnante",
    ]
].copy()


# ============================================================
# 1. DUMMY MAJORITAIRE
# ============================================================

dummy = Pipeline(
    [
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            ),
        ),
        (
            "classifier",
            DummyClassifier(
                strategy="most_frequent",
            ),
        ),
    ]
)

dummy.fit(
    X_train_struct,
    y_train,
)

pred_dummy = dummy.predict(
    X_test_struct
)

predictions[
    "prediction_dummy"
] = pred_dummy

resultats.append(
    evaluer_modele(
        "dummy_majoritaire",
        y_test,
        pred_dummy,
    )
)

sauvegarder_confusion(
    "dummy_majoritaire",
    y_test,
    pred_dummy,
)


# ============================================================
# 2. BASELINE PERSISTANCE
# ============================================================

pred_persistance = test[
    "prev_target_famille_gagnante"
].to_numpy()

predictions[
    "prediction_persistance"
] = pred_persistance

resultats.append(
    evaluer_modele(
        "persistance_electorale",
        y_test,
        pred_persistance,
    )
)

sauvegarder_confusion(
    "persistance_electorale",
    y_test,
    pred_persistance,
)


# ============================================================
# 3. MODELE A : RANDOM FOREST STRUCTUREL
# ============================================================

rf_structurel = Pipeline(
    [
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            ),
        ),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=600,
                min_samples_leaf=3,
                class_weight="balanced_subsample",
                random_state=42,
                n_jobs=-1,
            ),
        ),
    ]
)

rf_structurel.fit(
    X_train_struct,
    y_train,
)

pred_structurel = rf_structurel.predict(
    X_test_struct
)

predictions[
    "prediction_rf_structurel"
] = pred_structurel

resultats.append(
    evaluer_modele(
        "rf_structurel_A",
        y_test,
        pred_structurel,
    )
)

sauvegarder_confusion(
    "rf_structurel_A",
    y_test,
    pred_structurel,
)


# ============================================================
# 4. MODELE B : RANDOM FOREST ENRICHI
# ============================================================

numeric_rf = Pipeline(
    [
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            ),
        ),
    ]
)

categorical_rf = Pipeline(
    [
        (
            "onehot",
            OneHotEncoder(
                handle_unknown="ignore",
            ),
        ),
    ]
)

preprocessor_rf = ColumnTransformer(
    [
        (
            "num",
            numeric_rf,
            FEATURES_ENRICHIES_NUM,
        ),
        (
            "cat",
            categorical_rf,
            [FEATURE_HISTORIQUE_CAT],
        ),
    ]
)

rf_enrichi = Pipeline(
    [
        (
            "preprocessor",
            preprocessor_rf,
        ),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=700,
                min_samples_leaf=3,
                class_weight="balanced_subsample",
                random_state=42,
                n_jobs=-1,
            ),
        ),
    ]
)

rf_enrichi.fit(
    X_train_enrichi,
    y_train,
)

pred_enrichi_rf = rf_enrichi.predict(
    X_test_enrichi
)

predictions[
    "prediction_rf_enrichi"
] = pred_enrichi_rf

resultats.append(
    evaluer_modele(
        "rf_enrichi_B",
        y_test,
        pred_enrichi_rf,
    )
)

sauvegarder_confusion(
    "rf_enrichi_B",
    y_test,
    pred_enrichi_rf,
)


# ============================================================
# 5. MODELE B BIS : LOGISTIQUE ENRICHIE
#
# Sert de second modèle enrichi et de comparaison
# interprétable.
# ============================================================

numeric_log = Pipeline(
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
    ]
)

categorical_log = Pipeline(
    [
        (
            "onehot",
            OneHotEncoder(
                handle_unknown="ignore",
                drop="first",
            ),
        ),
    ]
)

preprocessor_log = ColumnTransformer(
    [
        (
            "num",
            numeric_log,
            FEATURES_ENRICHIES_NUM,
        ),
        (
            "cat",
            categorical_log,
            [FEATURE_HISTORIQUE_CAT],
        ),
    ]
)

log_enrichie = Pipeline(
    [
        (
            "preprocessor",
            preprocessor_log,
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

log_enrichie.fit(
    X_train_enrichi,
    y_train,
)

pred_enrichi_log = log_enrichie.predict(
    X_test_enrichi
)

predictions[
    "prediction_log_enrichie"
] = pred_enrichi_log

resultats.append(
    evaluer_modele(
        "logistique_enrichie_B",
        y_test,
        pred_enrichi_log,
    )
)

sauvegarder_confusion(
    "logistique_enrichie_B",
    y_test,
    pred_enrichi_log,
)


# ============================================================
# CLASSEMENT
# ============================================================

resultats_df = pd.DataFrame(
    resultats
)

resultats_df = resultats_df.sort_values(
    [
        "macro_f1",
        "balanced_accuracy",
        "accuracy",
    ],
    ascending=False,
)


print("\n============================================")
print("CLASSEMENT FINAL - MEME ECHANTILLON 2022")
print("============================================")

print(
    resultats_df.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}",
    )
)


# ============================================================
# IMPORTANCE RF STRUCTUREL
# ============================================================

importance_struct = pd.DataFrame(
    {
        "feature":
            FEATURES_STRUCTURELLES,

        "importance":
            rf_structurel
            .named_steps[
                "classifier"
            ]
            .feature_importances_,
    }
).sort_values(
    "importance",
    ascending=False,
)


print(
    "\n--- IMPORTANCE RF STRUCTUREL ---"
)

print(
    importance_struct.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}",
    )
)


# ============================================================
# IMPORTANCE RF ENRICHI
# ============================================================

feature_names_enrichi = (
    rf_enrichi
    .named_steps[
        "preprocessor"
    ]
    .get_feature_names_out()
)

importance_enrichi = pd.DataFrame(
    {
        "feature":
            feature_names_enrichi,

        "importance":
            rf_enrichi
            .named_steps[
                "classifier"
            ]
            .feature_importances_,
    }
).sort_values(
    "importance",
    ascending=False,
)


print(
    "\n--- IMPORTANCE RF ENRICHI ---"
)

print(
    importance_enrichi
    .head(20)
    .to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}",
    )
)


# ============================================================
# GAIN DU MODELE B
# ============================================================

def metric_modele(nom, metric):
    return (
        resultats_df
        .set_index("modele")
        .loc[nom, metric]
    )


macro_struct = metric_modele(
    "rf_structurel_A",
    "macro_f1",
)

macro_enrichi = metric_modele(
    "rf_enrichi_B",
    "macro_f1",
)

macro_persistance = metric_modele(
    "persistance_electorale",
    "macro_f1",
)


print("\n============================================")
print("VALEUR AJOUTEE DE L'HISTORIQUE")
print("============================================")

print(
    "Macro-F1 structurel A :",
    f"{macro_struct:.3f}",
)

print(
    "Macro-F1 persistance  :",
    f"{macro_persistance:.3f}",
)

print(
    "Macro-F1 enrichi B    :",
    f"{macro_enrichi:.3f}",
)

print(
    "Gain B - A            :",
    f"{macro_enrichi - macro_struct:+.3f}",
)

print(
    "Gain B - persistance  :",
    f"{macro_enrichi - macro_persistance:+.3f}",
)


# ============================================================
# SAUVEGARDE
# ============================================================

resultats_df.to_csv(
    OUTPUT_DIR
    / "comparaison_finale_modeles.csv",
    index=False,
    encoding="utf-8-sig",
)

predictions.to_csv(
    OUTPUT_DIR
    / "predictions_finales_2022.csv",
    index=False,
    encoding="utf-8-sig",
)

importance_struct.to_csv(
    OUTPUT_DIR
    / "importance_rf_structurel.csv",
    index=False,
    encoding="utf-8-sig",
)

importance_enrichi.to_csv(
    OUTPUT_DIR
    / "importance_rf_enrichi.csv",
    index=False,
    encoding="utf-8-sig",
)


joblib.dump(
    rf_structurel,
    MODEL_DIR
    / "rf_structurel_A.joblib",
)

joblib.dump(
    rf_enrichi,
    MODEL_DIR
    / "rf_enrichi_B.joblib",
)

joblib.dump(
    log_enrichie,
    MODEL_DIR
    / "logistique_enrichie_B.joblib",
)


print("\nFichiers créés :")

print(
    "outputs/ml/final/"
    "comparaison_finale_modeles.csv"
)

print(
    "outputs/ml/final/"
    "predictions_finales_2022.csv"
)

print(
    "outputs/ml/final/"
    "importance_rf_structurel.csv"
)

print(
    "outputs/ml/final/"
    "importance_rf_enrichi.csv"
)

print(
    "outputs/ml/final/confusion_*.png"
)

print(
    "models/final/*.joblib"
)

print(
    "\nComparaison finale terminée."
)