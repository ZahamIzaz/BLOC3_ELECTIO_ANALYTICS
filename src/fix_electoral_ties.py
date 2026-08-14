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

CURRENT_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

CANDIDATS_CURRENT_PATH = Path(
    "data/staging/elections_candidats_communes.parquet"
)

ELECTION_2012_PATH = Path(
    "data/processed/elections_2012_communes_clean.parquet"
)

CANDIDATS_2012_PATH = Path(
    "data/staging/elections_candidats_2012_bureaux.parquet"
)

MAPPING_PATH = Path(
    "data/reference/candidate_mapping.csv"
)

HARMONISATION_PATH = Path(
    "data/reference/commune_harmonization.csv"
)

OUTPUTS = Path("outputs")
ML_OUTPUTS = Path("outputs/ml")

OUTPUTS.mkdir(parents=True, exist_ok=True)
ML_OUTPUTS.mkdir(parents=True, exist_ok=True)

CODES_GEOGRAPHIE_INSTABLE = {
    "33008",
    "33409",
}


# ============================================================
# FONCTION : ANALYSER LES GAGNANTS / EX-AEQUO
# ============================================================

def construire_statut_gagnant(df):
    """
    Attend :
    id_election
    code_insee
    nom
    prenom
    famille_ml
    voix
    """

    df = df.copy()

    df["voix"] = pd.to_numeric(
        df["voix"],
        errors="coerce",
    )

    # Sécurité : une seule ligne par candidat / commune
    agg = (
        df.groupby(
            [
                "id_election",
                "code_insee",
                "nom",
                "prenom",
                "famille_ml",
            ],
            as_index=False,
        )["voix"]
        .sum()
    )

    agg["max_voix"] = (
        agg.groupby(
            [
                "id_election",
                "code_insee",
            ]
        )["voix"]
        .transform("max")
    )

    top = agg[
        agg["voix"] == agg["max_voix"]
    ].copy()

    resume = (
        top.groupby(
            [
                "id_election",
                "code_insee",
            ]
        )
        .agg(
            nb_candidats_max=(
                "nom",
                "size",
            ),
            nb_familles_max=(
                "famille_ml",
                "nunique",
            ),
            familles_max=(
                "famille_ml",
                lambda x: "|".join(
                    sorted(set(x))
                ),
            ),
            candidats_max=(
                "nom",
                lambda x: "|".join(
                    sorted(set(x))
                ),
            ),
            max_voix=(
                "voix",
                "first",
            ),
        )
        .reset_index()
    )

    resume["target_statut"] = np.select(
        [
            resume["nb_candidats_max"] == 1,
            (
                (resume["nb_candidats_max"] > 1)
                & (resume["nb_familles_max"] == 1)
            ),
            resume["nb_familles_max"] > 1,
        ],
        [
            "UNIQUE",
            "EX_AEQUO_MEME_FAMILLE",
            "EX_AEQUO_INTER_FAMILLES",
        ],
        default="INCONNU",
    )

    # Famille cible uniquement si elle est non ambiguë
    resume["target_corrige"] = (
        resume["familles_max"]
        .where(
            resume["nb_familles_max"] == 1
        )
    )

    resume["target_ex_aequo"] = (
        resume["target_statut"]
        == "EX_AEQUO_INTER_FAMILLES"
    )

    return resume, top


# ============================================================
# 1. 2017 / 2022
# ============================================================

print("=== CORRECTION 2017 / 2022 ===")

current = pd.read_parquet(
    CURRENT_PATH
)

candidats_current = pd.read_parquet(
    CANDIDATS_CURRENT_PATH
)

# Normalisation code commune
if "code_insee" in candidats_current.columns:

    candidats_current["code_insee"] = (
        candidats_current["code_insee"]
        .astype("string")
        .str.strip()
        .str.zfill(5)
    )

elif "code_commune" in candidats_current.columns:

    candidats_current["code_insee"] = (
        candidats_current["code_commune"]
        .astype("string")
        .str.strip()
        .str.zfill(5)
    )

else:

    raise ValueError(
        "Aucune colonne commune dans candidats 2017/2022."
    )


mapping = pd.read_csv(
    MAPPING_PATH
)

mapping_current = mapping[
    mapping["id_election"].isin(
        [
            "2017_pres_t1",
            "2022_pres_t1",
        ]
    )
][
    [
        "id_election",
        "nom",
        "prenom",
        "famille_ml",
    ]
].copy()


# Éviter une ancienne colonne éventuelle
candidats_current = candidats_current.drop(
    columns=["famille_ml"],
    errors="ignore",
)

candidats_current = candidats_current.merge(
    mapping_current,
    on=[
        "id_election",
        "nom",
        "prenom",
    ],
    how="left",
    validate="many_to_one",
)

if candidats_current["famille_ml"].isna().any():

    non_mappes = (
        candidats_current[
            candidats_current["famille_ml"].isna()
        ][
            [
                "id_election",
                "nom",
                "prenom",
            ]
        ]
        .drop_duplicates()
    )

    print(non_mappes)

    raise ValueError(
        "Candidats 2017/2022 non mappés."
    )


resume_current, top_current = (
    construire_statut_gagnant(
        candidats_current[
            [
                "id_election",
                "code_insee",
                "nom",
                "prenom",
                "famille_ml",
                "voix",
            ]
        ]
    )
)


print("\n--- EX-AEQUO INTER-FAMILLES ---")

print(
    resume_current[
        resume_current[
            "target_ex_aequo"
        ]
    ]
    .groupby("id_election")
    .size()
)


# Supprimer anciennes colonnes de statut si relance
current = current.drop(
    columns=[
        "target_statut",
        "target_ex_aequo",
        "target_familles_max",
        "target_candidats_max",
    ],
    errors="ignore",
)


current = current.merge(
    resume_current[
        [
            "id_election",
            "code_insee",
            "target_corrige",
            "target_statut",
            "target_ex_aequo",
            "familles_max",
            "candidats_max",
        ]
    ],
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)


# Remplacement de l'ancienne cible
current["target_famille_gagnante"] = (
    current["target_corrige"]
)

current = current.drop(
    columns=["target_corrige"]
)

current = current.rename(
    columns={
        "familles_max":
            "target_familles_max",
        "candidats_max":
            "target_candidats_max",
    }
)


# Pour un ex-aequo inter-familles,
# winner_nom/prenom ne doivent plus désigner
# arbitrairement une personne.
mask_ambig = current[
    "target_ex_aequo"
].fillna(False)

for col in [
    "winner_nom",
    "winner_prenom",
]:

    if col in current.columns:
        current.loc[
            mask_ambig,
            col,
        ] = pd.NA


current.to_parquet(
    CURRENT_PATH,
    index=False,
)

current.to_csv(
    "data/processed/elections_communes_clean.csv",
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# 2. 2012
# ============================================================

print("\n=== CORRECTION 2012 ===")

elect2012 = pd.read_parquet(
    ELECTION_2012_PATH
)

cand2012 = pd.read_parquet(
    CANDIDATS_2012_PATH
)

cand2012["code_source"] = (
    cand2012["code_commune"]
    .astype("string")
    .str.strip()
    .str.zfill(5)
)


# Harmonisation 2012
geo = pd.read_csv(
    HARMONISATION_PATH,
    dtype="string",
)

geo2012 = geo[
    geo["id_election"]
    == "2012_pres_t1"
][
    [
        "code_source",
        "code_cible",
    ]
].copy()

cand2012 = cand2012.merge(
    geo2012,
    on="code_source",
    how="left",
)

cand2012["code_insee"] = (
    cand2012["code_cible"]
    .fillna(cand2012["code_source"])
)

cand2012["id_election"] = (
    "2012_pres_t1"
)


# Mapping politique
mapping2012 = mapping[
    mapping["id_election"]
    == "2012_pres_t1"
][
    [
        "nom",
        "prenom",
        "famille_ml",
    ]
].copy()

cand2012 = cand2012.drop(
    columns=["famille_ml"],
    errors="ignore",
)

cand2012 = cand2012.merge(
    mapping2012,
    on=[
        "nom",
        "prenom",
    ],
    how="left",
    validate="many_to_one",
)

if cand2012["famille_ml"].isna().any():
    raise ValueError(
        "Candidats 2012 non mappés."
    )


resume2012, top2012 = (
    construire_statut_gagnant(
        cand2012[
            [
                "id_election",
                "code_insee",
                "nom",
                "prenom",
                "famille_ml",
                "voix",
            ]
        ]
    )
)


print(
    "\nEx-aequo inter-familles 2012 :",
    resume2012[
        "target_ex_aequo"
    ].sum(),
)


elect2012 = elect2012.drop(
    columns=[
        "target_statut",
        "target_ex_aequo",
        "target_familles_max",
        "target_candidats_max",
    ],
    errors="ignore",
)


elect2012 = elect2012.merge(
    resume2012[
        [
            "code_insee",
            "target_corrige",
            "target_statut",
            "target_ex_aequo",
            "familles_max",
            "candidats_max",
        ]
    ],
    on="code_insee",
    how="left",
    validate="one_to_one",
)


elect2012[
    "target_famille_gagnante"
] = elect2012[
    "target_corrige"
]

elect2012 = elect2012.drop(
    columns=["target_corrige"]
)

elect2012 = elect2012.rename(
    columns={
        "familles_max":
            "target_familles_max",
        "candidats_max":
            "target_candidats_max",
    }
)


mask2012 = elect2012[
    "target_ex_aequo"
].fillna(False)

for col in [
    "winner_nom",
    "winner_prenom",
]:

    if col in elect2012.columns:
        elect2012.loc[
            mask2012,
            col,
        ] = pd.NA


elect2012.to_parquet(
    ELECTION_2012_PATH,
    index=False,
)

elect2012.to_csv(
    "data/processed/elections_2012_communes_clean.csv",
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# 3. AUDIT FINAL
# ============================================================

print("\n============================================")
print("AUDIT FINAL DES TARGETS")
print("============================================")

audit_current = current[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
        "target_famille_gagnante",
        "target_statut",
        "target_familles_max",
        "target_candidats_max",
    ]
].copy()

audit_2012 = elect2012[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
        "target_famille_gagnante",
        "target_statut",
        "target_familles_max",
        "target_candidats_max",
    ]
].copy()


audit = pd.concat(
    [
        audit_2012,
        audit_current,
    ],
    ignore_index=True,
)


print("\n--- STATUTS ---")

print(
    audit.groupby(
        [
            "id_election",
            "target_statut",
        ]
    )
    .size()
)


print("\n--- TARGETS AMBIGUËS ---")

print(
    audit[
        audit["target_statut"]
        == "EX_AEQUO_INTER_FAMILLES"
    ][
        [
            "id_election",
            "code_insee",
            "libelle_commune",
            "target_familles_max",
            "target_candidats_max",
        ]
    ]
    .to_string(index=False)
)


audit.to_csv(
    OUTPUTS
    / "audit_targets_tie_aware.csv",
    index=False,
    encoding="utf-8-sig",
)


# ============================================================
# 4. RECONSTRUIRE HISTORIQUE ELECTORAL
# ============================================================

print("\n============================================")
print("RECONSTRUCTION HISTORIQUE")
print("============================================")

score_cols = [
    "score_gauche_ecologiste",
    "score_centre",
    "score_droite",
    "score_extreme_droite",
    "score_autres",
]


prev2012 = elect2012[
    [
        "code_insee",
        "target_famille_gagnante",
        "target_ex_aequo",
        "winner_score_pct",
    ]
    + score_cols
].copy()

prev2012["id_election"] = (
    "2017_pres_t1"
)


prev2017 = current[
    current["id_election"]
    == "2017_pres_t1"
][
    [
        "code_insee",
        "target_famille_gagnante",
        "target_ex_aequo",
        "winner_score_pct",
    ]
    + score_cols
].copy()

prev2017["id_election"] = (
    "2022_pres_t1"
)


previous = pd.concat(
    [
        prev2012,
        prev2017,
    ],
    ignore_index=True,
)


rename = {
    "target_famille_gagnante":
        "prev_target_famille_gagnante",

    "target_ex_aequo":
        "prev_target_ex_aequo",

    "winner_score_pct":
        "prev_winner_score_pct",
}

for col in score_cols:
    rename[col] = "prev_" + col


previous = previous.rename(
    columns=rename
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


# Périmètre ML stable
history = history[
    ~history["code_insee"]
    .isin(
        CODES_GEOGRAPHIE_INSTABLE
    )
].copy()


history.to_parquet(
    "data/processed/electoral_history_features.parquet",
    index=False,
)

history.to_csv(
    "data/processed/electoral_history_features.csv",
    index=False,
    encoding="utf-8-sig",
)


print(
    "\nShape historique stable :",
    history.shape,
)


# ============================================================
# 5. BASELINE PERSISTANCE CORRIGEE
# ============================================================

print("\n============================================")
print("BASELINE PERSISTANCE CORRIGEE")
print("============================================")

baseline_rows = []


for election in [
    "2017_pres_t1",
    "2022_pres_t1",
]:

    temp = history[
        history["id_election"]
        == election
    ].copy()

    total = len(temp)

    # Il faut :
    # - une vraie cible actuelle non ambiguë
    # - une famille gagnante précédente non ambiguë
    evaluable = temp[
        temp["target_famille_gagnante"]
        .notna()
        &
        temp["prev_target_famille_gagnante"]
        .notna()
    ].copy()

    y_true = evaluable[
        "target_famille_gagnante"
    ]

    y_pred = evaluable[
        "prev_target_famille_gagnante"
    ]

    labels = sorted(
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
        labels=labels,
        average="macro",
        zero_division=0,
    )


    print(f"\n### {election}")

    print(
        "Observations totales :",
        total,
    )

    print(
        "Observations évaluables :",
        len(evaluable),
    )

    print(
        "Couverture :",
        f"{len(evaluable) / total * 100:.1f} %",
    )

    print(
        f"Accuracy          : {accuracy:.3f}"
    )

    print(
        f"Balanced accuracy : {balanced:.3f}"
    )

    print(
        f"Macro F1          : {macro_f1:.3f}"
    )


    baseline_rows.append(
        {
            "id_election": election,
            "observations_totales": total,
            "observations_evaluables":
                len(evaluable),
            "couverture_pct":
                len(evaluable)
                / total
                * 100,
            "accuracy": accuracy,
            "balanced_accuracy": balanced,
            "macro_f1": macro_f1,
        }
    )


baseline = pd.DataFrame(
    baseline_rows
)

baseline.to_csv(
    ML_OUTPUTS
    / "baseline_persistence_tie_aware.csv",
    index=False,
    encoding="utf-8-sig",
)


print("\nFichiers créés :")
print(
    "outputs/audit_targets_tie_aware.csv"
)
print(
    "data/processed/electoral_history_features.parquet"
)
print(
    "outputs/ml/baseline_persistence_tie_aware.csv"
)

print("\nCorrection des ex-aequo terminée.")