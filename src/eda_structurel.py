import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================

DATA_PATH = Path(
    "data/processed/electio_analytics_communes.parquet"
)

OUTPUT_DIR = Path("outputs/eda")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FEATURES = [
    "log_population",
    "part_15_29_ans",
    "part_60_plus",
    "taux_chomage",
    "taux_emploi",
    "niveau_vie_median",
    "etablissements_pour_1000_habitants",
    "creations_associations_5ans_pour_1000_habitants",
]

SCORES_POLITIQUES = [
    "score_gauche_ecologiste",
    "score_centre",
    "score_droite",
    "score_extreme_droite",
    "score_autres",
]

TARGET = "target_famille_gagnante"


# ============================================================
# LECTURE
# ============================================================

print("Lecture dataset analytique...")

df = pd.read_parquet(DATA_PATH)

print("Shape :", df.shape)

# ============================================================
# 1. DISTRIBUTION DE LA CIBLE
# ============================================================

print("\n--- DISTRIBUTION DE LA CIBLE ---")

target_counts = (
    df.groupby(
        ["id_election", TARGET]
    )
    .size()
    .reset_index(name="nb_communes")
)

target_counts["pct"] = (
    target_counts.groupby("id_election")
    ["nb_communes"]
    .transform(
        lambda x: x / x.sum() * 100
    )
)

print(target_counts.to_string(index=False))

target_counts.to_csv(
    OUTPUT_DIR / "distribution_target.csv",
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# 2. STATISTIQUES DESCRIPTIVES
# ============================================================

stats = (
    df.groupby("id_election")[FEATURES]
    .describe()
    .transpose()
)

stats.to_csv(
    OUTPUT_DIR / "statistiques_features.csv",
    encoding="utf-8-sig",
)

print("\nStatistiques descriptives enregistrées.")


# ============================================================
# 3. HISTOGRAMMES
# ============================================================

print("Création histogrammes...")

for feature in FEATURES:

    valeurs = df[feature].dropna()

    plt.figure(figsize=(8, 5))

    plt.hist(
        valeurs,
        bins=30,
        edgecolor="black",
    )

    plt.title(
        f"Distribution - {feature}"
    )

    plt.xlabel(feature)
    plt.ylabel("Nombre d'observations")

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / f"hist_{feature}.png",
        dpi=150,
    )

    plt.close()


# ============================================================
# 4. MATRICE DE CORRELATION DES FEATURES
# ============================================================

print("Calcul corrélations entre features...")

corr_features = (
    df[FEATURES]
    .corr(method="pearson")
)

corr_features.to_csv(
    OUTPUT_DIR / "correlation_features_pearson.csv",
    encoding="utf-8-sig",
)

# ------------------------------------------------------------
# Heatmap sans seaborn
# ------------------------------------------------------------

fig, ax = plt.subplots(
    figsize=(11, 9)
)

im = ax.imshow(
    corr_features.values,
    aspect="auto",
)

ax.set_xticks(
    np.arange(len(FEATURES))
)

ax.set_yticks(
    np.arange(len(FEATURES))
)

ax.set_xticklabels(
    FEATURES,
    rotation=75,
    ha="right",
)

ax.set_yticklabels(
    FEATURES
)

fig.colorbar(
    im,
    ax=ax,
    label="Corrélation de Pearson",
)

ax.set_title(
    "Corrélation entre indicateurs structurels"
)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "heatmap_features.png",
    dpi=180,
)

plt.close()


# ============================================================
# 5. CORRELATIONS FEATURES / SCORES POLITIQUES
#
# On calcule séparément 2017 et 2022.
# C'est beaucoup plus rigoureux que de mélanger les élections.
# ============================================================

print("Calcul corrélations indicateurs / scores politiques...")

resultats = []

for election in sorted(
    df["id_election"].unique()
):

    sous_df = df[
        df["id_election"] == election
    ].copy()

    for feature in FEATURES:

        for score in SCORES_POLITIQUES:

            temp = sous_df[
                [
                    feature,
                    score,
                ]
            ].dropna()

            if len(temp) < 3:
                continue

            pearson = (
                temp[feature]
                .corr(
                    temp[score],
                    method="pearson",
                )
            )

            spearman = (
                temp[feature]
                .corr(
                    temp[score],
                    method="spearman",
                )
            )

            resultats.append(
                {
                    "id_election": election,
                    "feature": feature,
                    "score_politique": score,
                    "n": len(temp),
                    "correlation_pearson": pearson,
                    "correlation_spearman": spearman,
                    "abs_pearson": abs(pearson),
                    "abs_spearman": abs(spearman),
                }
            )

corr_politique = pd.DataFrame(
    resultats
)

corr_politique = corr_politique.sort_values(
    [
        "id_election",
        "abs_spearman",
    ],
    ascending=[
        True,
        False,
    ],
)

corr_politique.to_csv(
    OUTPUT_DIR
    / "correlations_features_scores_politiques.csv",
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# 6. TOP CORRELATIONS
# ============================================================

print("\n--- TOP CORRELATIONS PAR ELECTION ---")

for election in sorted(
    df["id_election"].unique()
):

    print(f"\n### {election}")

    top = (
        corr_politique[
            corr_politique[
                "id_election"
            ] == election
        ]
        .sort_values(
            "abs_spearman",
            ascending=False,
        )
        .head(15)
    )

    print(
        top[
            [
                "feature",
                "score_politique",
                "n",
                "correlation_pearson",
                "correlation_spearman",
            ]
        ]
        .to_string(
            index=False,
            float_format=lambda x: f"{x:.3f}",
        )
    )


# ============================================================
# 7. MOYENNES / MEDIANES PAR FAMILLE GAGNANTE
# ============================================================

print(
    "\nComparaison des features par famille gagnante..."
)

comparaison = (
    df.groupby(
        [
            "id_election",
            TARGET,
        ]
    )[FEATURES]
    .agg(
        [
            "count",
            "mean",
            "median",
        ]
    )
)

comparaison.to_csv(
    OUTPUT_DIR
    / "features_par_famille_gagnante.csv",
    encoding="utf-8-sig",
)


# ============================================================
# 8. BOXPLOTS PAR TARGET
# ============================================================

for election in sorted(
    df["id_election"].unique()
):

    sous_df = df[
        df["id_election"] == election
    ].copy()

    familles = sorted(
        sous_df[TARGET]
        .dropna()
        .unique()
    )

    for feature in FEATURES:

        groupes = [
            sous_df.loc[
                sous_df[TARGET] == famille,
                feature,
            ].dropna().values
            for famille in familles
        ]

        plt.figure(
            figsize=(10, 6)
        )

        plt.boxplot(
            groupes,
            tick_labels=familles,
            showfliers=False,
        )

        plt.title(
            f"{feature} selon la famille gagnante - {election}"
        )

        plt.xlabel(
            "Famille politique gagnante"
        )

        plt.ylabel(feature)

        plt.xticks(
            rotation=30,
            ha="right",
        )

        plt.tight_layout()

        plt.savefig(
            OUTPUT_DIR
            / f"boxplot_{election}_{feature}.png",
            dpi=150,
        )

        plt.close()


# ============================================================
# 9. CONTROLE DES CORRELATIONS TRES FORTES ENTRE FEATURES
#
# Permet de repérer la multicolinéarité avant le ML.
# ============================================================

fortes = []

for i in range(
    len(FEATURES)
):

    for j in range(
        i + 1,
        len(FEATURES),
    ):

        f1 = FEATURES[i]
        f2 = FEATURES[j]

        corr = corr_features.loc[
            f1,
            f2,
        ]

        if abs(corr) >= 0.70:

            fortes.append(
                {
                    "feature_1": f1,
                    "feature_2": f2,
                    "correlation": corr,
                }
            )

fortes_df = pd.DataFrame(
    fortes
)

print(
    "\n--- CORRELATIONS >= |0.70| ENTRE FEATURES ---"
)

if fortes_df.empty:
    print("Aucune.")
else:
    print(
        fortes_df
        .sort_values(
            "correlation",
            key=lambda x: abs(x),
            ascending=False,
        )
        .to_string(
            index=False,
            float_format=lambda x: f"{x:.3f}",
        )
    )

fortes_df.to_csv(
    OUTPUT_DIR
    / "fortes_correlations_features.csv",
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# FIN
# ============================================================

print("\n============================================")
print("EDA STRUCTURELLE TERMINEE")
print("============================================")

print("\nFichiers principaux :")
print(
    "outputs/eda/"
    "distribution_target.csv"
)
print(
    "outputs/eda/"
    "correlations_features_scores_politiques.csv"
)
print(
    "outputs/eda/"
    "correlation_features_pearson.csv"
)
print(
    "outputs/eda/"
    "heatmap_features.png"
)
print(
    "outputs/eda/"
    "features_par_famille_gagnante.csv"
)

print(
    "\n+ histogrammes et boxplots dans outputs/eda/"
)