import pandas as pd
from pathlib import Path

CANDIDATS_PATH = Path(
    "data/staging/elections_candidats_communes.parquet"
)

MAPPING_PATH = Path(
    "data/reference/candidate_mapping.csv"
)

ELECTIONS = [
    "2017_pres_t1",
    "2022_pres_t1",
]

# ============================================================
# LECTURE CANDIDATS
# ============================================================

df = pd.read_parquet(
    CANDIDATS_PATH
)

# ------------------------------------------------------------
# Détection colonne code commune
# ------------------------------------------------------------

if "code_insee" in df.columns:

    df["code_insee"] = (
        df["code_insee"]
        .astype("string")
        .str.strip()
        .str.zfill(5)
    )

elif "code_commune" in df.columns:

    df["code_insee"] = (
        df["code_commune"]
        .astype("string")
        .str.strip()
        .str.zfill(5)
    )

else:

    raise ValueError(
        "Aucune colonne code_insee/code_commune trouvée."
    )


df = df[
    df["id_election"].isin(ELECTIONS)
].copy()

df["voix"] = pd.to_numeric(
    df["voix"],
    errors="coerce",
)


# ============================================================
# MAPPING POLITIQUE
# ============================================================

mapping = pd.read_csv(
    MAPPING_PATH
)

mapping = mapping[
    mapping["id_election"]
    .isin(ELECTIONS)
][
    [
        "id_election",
        "nom",
        "prenom",
        "famille_ml",
    ]
].copy()


df = df.merge(
    mapping,
    on=[
        "id_election",
        "nom",
        "prenom",
    ],
    how="left",
    validate="many_to_one",
)


# ============================================================
# CONTROLE MAPPING
# ============================================================

non_mappes = (
    df[
        df["famille_ml"].isna()
    ][
        [
            "id_election",
            "nom",
            "prenom",
        ]
    ]
    .drop_duplicates()
)

print("=== CANDIDATS NON MAPPES ===")

if non_mappes.empty:
    print("Aucun.")
else:
    print(
        non_mappes.to_string(
            index=False
        )
    )

    raise ValueError(
        "Candidats non mappés."
    )


# ============================================================
# AGREGER PAR COMMUNE / CANDIDAT
# ============================================================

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


# ============================================================
# MAXIMUM PAR COMMUNE
# ============================================================

agg["max_voix"] = (
    agg.groupby(
        [
            "id_election",
            "code_insee",
        ]
    )["voix"]
    .transform("max")
)


gagnants = agg[
    agg["voix"]
    == agg["max_voix"]
].copy()


# ============================================================
# COMMUNES AVEC PLUSIEURS CANDIDATS AU MAXIMUM
# ============================================================

nb_gagnants = (
    gagnants.groupby(
        [
            "id_election",
            "code_insee",
        ]
    )
    .size()
)

codes_ties = (
    nb_gagnants[
        nb_gagnants > 1
    ]
    .reset_index()[
        [
            "id_election",
            "code_insee",
        ]
    ]
)


ties = gagnants.merge(
    codes_ties,
    on=[
        "id_election",
        "code_insee",
    ],
    how="inner",
)


# ============================================================
# AFFICHAGE
# ============================================================

print("\n============================================")
print("EX-AEQUO 2017 / 2022")
print("============================================")


for election in ELECTIONS:

    temp = ties[
        ties["id_election"]
        == election
    ].copy()

    print(f"\n=== {election} ===")

    print(
        "Nombre de communes avec égalité :",
        temp["code_insee"].nunique(),
    )

    if temp.empty:

        print("Aucune.")

    else:

        print(
            temp[
                [
                    "code_insee",
                    "nom",
                    "prenom",
                    "famille_ml",
                    "voix",
                ]
            ]
            .sort_values(
                [
                    "code_insee",
                    "nom",
                ]
            )
            .to_string(index=False)
        )


# ============================================================
# EGALITES ENTRE FAMILLES DIFFERENTES
# ============================================================

if ties.empty:

    ambigu = pd.DataFrame()

else:

    familles = (
        ties.groupby(
            [
                "id_election",
                "code_insee",
            ]
        )["famille_ml"]
        .nunique()
        .reset_index(
            name="nb_familles"
        )
    )

    ambigu = familles[
        familles["nb_familles"] > 1
    ]


print("\n============================================")
print("EGALITES ENTRE FAMILLES DIFFERENTES")
print("============================================")

for election in ELECTIONS:

    temp = ambigu[
        ambigu["id_election"]
        == election
    ]

    print(
        f"{election} :",
        len(temp),
        "commune(s)",
    )


# ============================================================
# SAUVEGARDE
# ============================================================

Path("outputs").mkdir(
    parents=True,
    exist_ok=True,
)

ties.to_csv(
    "outputs/audit_ties_2017_2022.csv",
    index=False,
    encoding="utf-8-sig",
)

print(
    "\nFichier créé : "
    "outputs/audit_ties_2017_2022.csv"
)