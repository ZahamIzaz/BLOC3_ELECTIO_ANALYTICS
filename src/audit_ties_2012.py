import pandas as pd
from pathlib import Path

CANDIDATS_PATH = Path(
    "data/staging/elections_candidats_2012_bureaux.parquet"
)

HARMONISATION_PATH = Path(
    "data/reference/commune_harmonization.csv"
)

MAPPING_PATH = Path(
    "data/reference/candidate_mapping.csv"
)

ELECTION = "2012_pres_t1"

# ============================================================
# LECTURE
# ============================================================

candidats = pd.read_parquet(
    CANDIDATS_PATH
)

candidats["code_source"] = (
    candidats["code_commune"]
    .astype("string")
    .str.strip()
    .str.zfill(5)
)

candidats["voix"] = pd.to_numeric(
    candidats["voix"],
    errors="coerce",
)

# ============================================================
# HARMONISATION GEOGRAPHIQUE
# ============================================================

geo = pd.read_csv(
    HARMONISATION_PATH,
    dtype="string",
)

geo = geo[
    geo["id_election"] == ELECTION
][
    [
        "code_source",
        "code_cible",
    ]
]

candidats = candidats.merge(
    geo,
    on="code_source",
    how="left",
)

candidats["code_insee"] = (
    candidats["code_cible"]
    .fillna(candidats["code_source"])
)

# ============================================================
# MAPPING POLITIQUE
# ============================================================

mapping = pd.read_csv(
    MAPPING_PATH
)

mapping = mapping[
    mapping["id_election"] == ELECTION
][
    [
        "nom",
        "prenom",
        "famille_ml",
    ]
]

candidats = candidats.merge(
    mapping,
    on=["nom", "prenom"],
    how="left",
    validate="many_to_one",
)

# ============================================================
# AGREGER PAR COMMUNE / CANDIDAT
# ============================================================

commune_candidat = (
    candidats
    .groupby(
        [
            "code_insee",
            "nom",
            "prenom",
            "famille_ml",
        ],
        as_index=False,
    )["voix"]
    .sum()
)

# ============================================================
# DETECTION DES EX-AEQUO
# ============================================================

commune_candidat["max_voix"] = (
    commune_candidat
    .groupby("code_insee")["voix"]
    .transform("max")
)

ties = commune_candidat[
    commune_candidat["voix"]
    == commune_candidat["max_voix"]
].copy()

nb_gagnants = (
    ties.groupby("code_insee")
    .size()
)

codes_ties = nb_gagnants[
    nb_gagnants > 1
].index

ties = ties[
    ties["code_insee"]
    .isin(codes_ties)
].sort_values(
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

print("=== EX-AEQUO 2012 ===")

print(
    "Nombre de communes :",
    len(codes_ties)
)

print()

print(
    ties[
        [
            "code_insee",
            "nom",
            "prenom",
            "famille_ml",
            "voix",
        ]
    ].to_string(index=False)
)

# ============================================================
# AMBIGUITE AU NIVEAU DE LA FAMILLE
# ============================================================

familles_par_commune = (
    ties.groupby("code_insee")
    ["famille_ml"]
    .nunique()
)

ambiguës = familles_par_commune[
    familles_par_commune > 1
]

print("\n=== EGALITES ENTRE FAMILLES DIFFERENTES ===")

print(
    "Nombre :",
    len(ambiguës)
)

if len(ambiguës) == 0:
    print("Aucune.")
else:
    print(
        ties[
            ties["code_insee"]
            .isin(ambiguës.index)
        ][
            [
                "code_insee",
                "nom",
                "prenom",
                "famille_ml",
                "voix",
            ]
        ].to_string(index=False)
    )