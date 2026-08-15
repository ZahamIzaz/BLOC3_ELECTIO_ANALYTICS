import pandas as pd
from pathlib import Path

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

import matplotlib.pyplot as plt

from sklearn.metrics import (
    accuracy_score,
    recall_score,
    f1_score,
    confusion_matrix,
    ConfusionMatrixDisplay,
)


# ============================================================
# CONFIGURATION
# ============================================================

ANALYTIC_PATH = Path(
    "data/processed/electio_analytics_communes.parquet"
)

HISTORY_PATH = Path(
    "data/processed/electoral_history_features.parquet"
)

OUTPUT_DIR = Path(
    "outputs/ml/final"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

TARGET = "target_famille_gagnante"

KEY = [
    "id_election",
    "code_insee",
]


# ============================================================
# FEATURES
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

# AUTRES est volontairement omis :
# les cinq scores totalisent 100 %.
HISTORIQUE = [
    "prev_winner_score_pct",
    "prev_score_gauche_ecologiste",
    "prev_score_centre",
    "prev_score_droite",
    "prev_score_extreme_droite",
]

ENRICHI = SOCIO + HISTORIQUE


# ============================================================
# LECTURE
# ============================================================

analytic = pd.read_parquet(
    ANALYTIC_PATH
)

history = pd.read_parquet(
    HISTORY_PATH
)

history = history[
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
    history,
    on=KEY,
    how="left",
    validate="one_to_one",
)


# ============================================================
# MEME ECHANTILLON QUE NOTRE COMPARAISON FINALE
# ============================================================

train = df[
    (df["id_election"] == "2017_pres_t1")
    & df[TARGET].notna()
    & df["prev_target_famille_gagnante"].notna()
].copy()

test = df[
    (df["id_election"] == "2022_pres_t1")
    & df[TARGET].notna()
    & df["prev_target_famille_gagnante"].notna()
].copy()

y_train = train[TARGET]
y_test = test[TARGET]

classes_test = sorted(
    y_test.unique()
)

print("Train :", len(train))
print("Test  :", len(test))

print("\nClasses test :", classes_test)


# ============================================================
# EVALUATION
# ============================================================

resultats = []


def evaluer(nom, y_pred):

    accuracy = accuracy_score(
        y_test,
        y_pred,
    )

    balanced = recall_score(
        y_test,
        y_pred,
        labels=classes_test,
        average="macro",
        zero_division=0,
    )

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
        labels=classes_test,
        average="weighted",
        zero_division=0,
    )

    nb_droite = (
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

    resultats.append(
        {
            "modele": nom,
            "accuracy": accuracy,
            "balanced_accuracy": balanced,
            "macro_f1": macro_f1,
            "weighted_f1": weighted_f1,
            "predictions_droite": int(
                nb_droite
            ),
        }
    )


# ============================================================
# MODELES
# ============================================================

def logistic_pipeline():

    return Pipeline(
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


def rf_pipeline():

    return Pipeline(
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
                    n_estimators=700,
                    min_samples_leaf=3,
                    class_weight="balanced_subsample",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )


experiences = [
    (
        "logistique_historique_H",
        logistic_pipeline(),
        HISTORIQUE,
    ),
    (
        "rf_historique_H",
        rf_pipeline(),
        HISTORIQUE,
    ),
    (
        "logistique_enrichie_numeric_B",
        logistic_pipeline(),
        ENRICHI,
    ),
    (
        "rf_enrichi_numeric_B",
        rf_pipeline(),
        ENRICHI,
    ),
]


for nom, modele, features in experiences:

    modele.fit(
        train[features],
        y_train,
    )

    prediction = modele.predict(
        test[features]
    )

    evaluer(
        nom,
        prediction,
    )

    # ========================================================
    # MATRICE DE CONFUSION DU MODELE SUPERVISE RETENU
    # ========================================================

    if nom == "logistique_historique_H":

        # On conserve également DROITE si le modèle la prédit,
        # même si aucune commune n'a DROITE comme vraie cible en 2022.
        ordre_classes = [
            "GAUCHE_ECOLOGISTE",
            "CENTRE",
            "DROITE",
            "EXTREME_DROITE",
            "AUTRES",
        ]

        classes_presentes = set(y_test.unique()) | set(prediction)

        labels = [
            classe
            for classe in ordre_classes
            if classe in classes_presentes
        ]

        cm = confusion_matrix(
            y_test,
            prediction,
            labels=labels,
        )

        fig, ax = plt.subplots(
            figsize=(9, 7)
        )

        display = ConfusionMatrixDisplay(
            confusion_matrix=cm,
            display_labels=labels,
        )

        display.plot(
            ax=ax,
            values_format="d",
        )

        ax.set_title(
            "Matrice de confusion - Logistique historique H\n"
            "Test temporel : élection présidentielle 2022"
        )

        ax.set_xlabel(
            "Famille prédite"
        )

        ax.set_ylabel(
            "Famille réelle"
        )

        plt.xticks(
            rotation=30,
            ha="right",
        )

        plt.tight_layout()

        output_path = (
            OUTPUT_DIR
            / "confusion_logistique_historique_H.png"
        )

        plt.savefig(
            output_path,
            dpi=200,
            bbox_inches="tight",
        )

        plt.close()

        print(
            "\nMatrice créée :",
            output_path,
        )


# ============================================================
# CLASSEMENT
# ============================================================

resultats = pd.DataFrame(
    resultats
)

resultats = resultats.sort_values(
    [
        "macro_f1",
        "balanced_accuracy",
    ],
    ascending=False,
)

print("\n============================================")
print("ABLATION HISTORIQUE / SOCIO-ECONOMIQUE")
print("============================================")

print(
    resultats.to_string(
        index=False,
        float_format=lambda x: f"{x:.3f}",
    )
)


# ============================================================
# GAIN SOCIO-ECONOMIQUE
# ============================================================

scores = resultats.set_index(
    "modele"
)

print("\n--- VALEUR AJOUTEE SOCIO-ECONOMIQUE ---")

gain_log = (
    scores.loc[
        "logistique_enrichie_numeric_B",
        "macro_f1",
    ]
    -
    scores.loc[
        "logistique_historique_H",
        "macro_f1",
    ]
)

gain_rf = (
    scores.loc[
        "rf_enrichi_numeric_B",
        "macro_f1",
    ]
    -
    scores.loc[
        "rf_historique_H",
        "macro_f1",
    ]
)

print(
    "Gain Macro-F1 logistique B - H :",
    f"{gain_log:+.3f}",
)

print(
    "Gain Macro-F1 RF B - H :",
    f"{gain_rf:+.3f}",
)


# ============================================================
# SAUVEGARDE
# ============================================================

resultats.to_csv(
    OUTPUT_DIR
    / "ablation_historique_socio.csv",
    index=False,
    encoding="utf-8-sig",
)

print(
    "\nFichier créé : "
    "outputs/ml/final/"
    "ablation_historique_socio.csv"
)