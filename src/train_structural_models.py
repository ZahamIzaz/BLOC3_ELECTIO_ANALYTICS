import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import (
    RandomForestClassifier,
    GradientBoostingClassifier,
)

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

from sklearn.utils.class_weight import compute_sample_weight

import joblib


# ============================================================
# CONFIGURATION
# ============================================================

DATA_PATH = Path(
    "data/processed/ml_structurel.parquet"
)

OUTPUT_DIR = Path("outputs/ml")
MODEL_DIR = Path("models")

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

MODEL_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# FEATURES
#
# taux_emploi retiré du modèle V1 :
# corrélation forte avec taux_chomage (-0.803)
# ============================================================

FEATURES = [
    "log_population",
    "part_15_29_ans",
    "part_60_plus",
    "taux_chomage",
    "niveau_vie_median",
    "etablissements_pour_1000_habitants",
    "creations_associations_5ans_pour_1000_habitants",
]

TARGET = "target_famille_gagnante"


# ============================================================
# LECTURE
# ============================================================

print("Lecture dataset ML...")

df = pd.read_parquet(
    DATA_PATH
)

print(
    "Shape :",
    df.shape,
)


# ============================================================
# SPLIT TEMPOREL
# ============================================================

train = df[
    df["id_election"] == "2017_pres_t1"
].copy()

test = df[
    df["id_election"] == "2022_pres_t1"
].copy()

X_train = train[FEATURES]
y_train = train[TARGET]

X_test = test[FEATURES]
y_test = test[TARGET]


print("\n--- SPLIT TEMPOREL ---")

print(
    "Train 2017 :",
    len(train),
)

print(
    "Test 2022 :",
    len(test),
)


print("\n--- CLASSES TRAIN ---")

print(
    y_train.value_counts()
)


print("\n--- CLASSES TEST ---")

print(
    y_test.value_counts()
)


# ============================================================
# CLASSES
# ============================================================

classes_train = sorted(
    y_train.unique()
)

classes_test = sorted(
    y_test.unique()
)

print(
    "\nClasses présentes en apprentissage :",
    classes_train,
)

print(
    "Classes présentes en test :",
    classes_test,
)


# ============================================================
# MODELES
# ============================================================

models = {}


# ------------------------------------------------------------
# BASELINE TECHNIQUE
# ------------------------------------------------------------

models["dummy_majoritaire"] = Pipeline(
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
                strategy="most_frequent"
            ),
        ),
    ]
)


# ------------------------------------------------------------
# REGRESSION LOGISTIQUE
# ------------------------------------------------------------

models["logistic_regression"] = Pipeline(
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
                max_iter=3000,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ]
)


# ------------------------------------------------------------
# RANDOM FOREST
# ------------------------------------------------------------

models["random_forest"] = Pipeline(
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
                n_estimators=500,
                max_depth=None,
                min_samples_leaf=3,
                class_weight="balanced_subsample",
                random_state=42,
                n_jobs=-1,
            ),
        ),
    ]
)


# ------------------------------------------------------------
# GRADIENT BOOSTING
# ------------------------------------------------------------

models["gradient_boosting"] = Pipeline(
    [
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            ),
        ),
        (
            "classifier",
            GradientBoostingClassifier(
                n_estimators=150,
                learning_rate=0.05,
                max_depth=2,
                random_state=42,
            ),
        ),
    ]
)


# ============================================================
# POIDS POUR GRADIENT BOOSTING
# ============================================================

sample_weights = compute_sample_weight(
    class_weight="balanced",
    y=y_train,
)


# ============================================================
# EVALUATION
# ============================================================

resultats = []

predictions = test[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
        TARGET,
    ]
].copy()

rapports = []


for nom, model in models.items():

    print("\n")
    print("=" * 65)
    print(nom.upper())
    print("=" * 65)

    # --------------------------------------------------------
    # Fit
    # --------------------------------------------------------

    if nom == "gradient_boosting":

        model.fit(
            X_train,
            y_train,
            classifier__sample_weight=sample_weights,
        )

    else:

        model.fit(
            X_train,
            y_train,
        )

    # --------------------------------------------------------
    # Prediction
    # --------------------------------------------------------

    y_pred = model.predict(
        X_test
    )

    predictions[
        f"prediction_{nom}"
    ] = y_pred


    # --------------------------------------------------------
    # Metrics
    # --------------------------------------------------------

    accuracy = accuracy_score(
        y_test,
        y_pred,
    )

    balanced_accuracy = balanced_accuracy_score(
        y_test,
        y_pred,
    )

    # Macro-F1 calculé sur les classes réellement présentes
    # dans le test 2022.
    macro_f1 = f1_score(
        y_test,
        y_pred,
        labels=classes_test,
        average="macro",
        zero_division=0,
    )

    weighted_f1 = f1_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0,
    )

    # Combien de fois le modèle prédit DROITE alors qu'aucune
    # commune du test 2022 n'a cette classe réelle.
    nb_prediction_droite = (
        pd.Series(y_pred)
        .eq("DROITE")
        .sum()
    )


    resultats.append(
        {
            "modele": nom,
            "accuracy": accuracy,
            "balanced_accuracy": balanced_accuracy,
            "macro_f1": macro_f1,
            "weighted_f1": weighted_f1,
            "predictions_droite_2022": int(
                nb_prediction_droite
            ),
        }
    )


    print(
        f"Accuracy          : {accuracy:.3f}"
    )

    print(
        f"Balanced accuracy : {balanced_accuracy:.3f}"
    )

    print(
        f"Macro F1          : {macro_f1:.3f}"
    )

    print(
        f"Weighted F1       : {weighted_f1:.3f}"
    )

    print(
        "Prédictions DROITE en 2022 :",
        nb_prediction_droite,
    )


    # --------------------------------------------------------
    # Classification report
    # --------------------------------------------------------

    print(
        "\n--- CLASSIFICATION REPORT ---"
    )

    rapport = classification_report(
        y_test,
        y_pred,
        labels=classes_train,
        output_dict=True,
        zero_division=0,
    )

    print(
        classification_report(
            y_test,
            y_pred,
            labels=classes_train,
            zero_division=0,
        )
    )

    for classe in classes_train:

        rapports.append(
            {
                "modele": nom,
                "classe": classe,
                "precision": rapport[
                    classe
                ]["precision"],
                "recall": rapport[
                    classe
                ]["recall"],
                "f1_score": rapport[
                    classe
                ]["f1-score"],
                "support": rapport[
                    classe
                ]["support"],
            }
        )


    # --------------------------------------------------------
    # Confusion matrix
    # --------------------------------------------------------

    cm = confusion_matrix(
        y_test,
        y_pred,
        labels=classes_train,
    )

    fig, ax = plt.subplots(
        figsize=(8, 7)
    )

    image = ax.imshow(
        cm
    )

    fig.colorbar(
        image,
        ax=ax,
    )

    ax.set_xticks(
        np.arange(
            len(classes_train)
        )
    )

    ax.set_yticks(
        np.arange(
            len(classes_train)
        )
    )

    ax.set_xticklabels(
        classes_train,
        rotation=35,
        ha="right",
    )

    ax.set_yticklabels(
        classes_train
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


    for i in range(
        len(classes_train)
    ):

        for j in range(
            len(classes_train)
        ):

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
        / f"confusion_matrix_{nom}.png",
        dpi=160,
    )

    plt.close()


    # --------------------------------------------------------
    # Sauvegarder modèle
    # --------------------------------------------------------

    joblib.dump(
        model,
        MODEL_DIR
        / f"{nom}_structurel.joblib",
    )


# ============================================================
# RESULTATS GLOBAUX
# ============================================================

resultats_df = pd.DataFrame(
    resultats
)

resultats_df = resultats_df.sort_values(
    [
        "macro_f1",
        "balanced_accuracy",
    ],
    ascending=False,
)


print("\n")
print("=" * 65)
print("CLASSEMENT FINAL")
print("=" * 65)

print(
    resultats_df.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}",
    )
)


# ============================================================
# FEATURE IMPORTANCE RANDOM FOREST
# ============================================================

rf = models["random_forest"]

rf_importance = (
    rf.named_steps[
        "classifier"
    ].feature_importances_
)

importance_rf = pd.DataFrame(
    {
        "feature": FEATURES,
        "importance": rf_importance,
    }
).sort_values(
    "importance",
    ascending=False,
)

print(
    "\n--- IMPORTANCE RANDOM FOREST ---"
)

print(
    importance_rf.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}",
    )
)


# ============================================================
# COEFFICIENTS LOGISTIQUES
# ============================================================

logistic = models[
    "logistic_regression"
]

classifier_logistic = (
    logistic.named_steps[
        "classifier"
    ]
)

coef_rows = []

for classe_index, classe in enumerate(
    classifier_logistic.classes_
):

    for feature_index, feature in enumerate(
        FEATURES
    ):

        coef_rows.append(
            {
                "classe": classe,
                "feature": feature,
                "coefficient": (
                    classifier_logistic.coef_[
                        classe_index,
                        feature_index,
                    ]
                ),
            }
        )

coefficients_logistic = pd.DataFrame(
    coef_rows
)


# ============================================================
# SAUVEGARDE
# ============================================================

resultats_df.to_csv(
    OUTPUT_DIR
    / "comparaison_modeles_structurels.csv",
    index=False,
    encoding="utf-8-sig",
)

pd.DataFrame(
    rapports
).to_csv(
    OUTPUT_DIR
    / "classification_reports.csv",
    index=False,
    encoding="utf-8-sig",
)

predictions.to_csv(
    OUTPUT_DIR
    / "predictions_2022_structurelles.csv",
    index=False,
    encoding="utf-8-sig",
)

importance_rf.to_csv(
    OUTPUT_DIR
    / "importance_random_forest.csv",
    index=False,
    encoding="utf-8-sig",
)

coefficients_logistic.to_csv(
    OUTPUT_DIR
    / "coefficients_logistic_regression.csv",
    index=False,
    encoding="utf-8-sig",
)


print("\nFichiers créés :")

print(
    "outputs/ml/"
    "comparaison_modeles_structurels.csv"
)

print(
    "outputs/ml/"
    "classification_reports.csv"
)

print(
    "outputs/ml/"
    "predictions_2022_structurelles.csv"
)

print(
    "outputs/ml/"
    "importance_random_forest.csv"
)

print(
    "outputs/ml/"
    "coefficients_logistic_regression.csv"
)

print(
    "outputs/ml/"
    "confusion_matrix_*.png"
)

print(
    "models/*_structurel.joblib"
)

print(
    "\nEntraînement structurel terminé."
)