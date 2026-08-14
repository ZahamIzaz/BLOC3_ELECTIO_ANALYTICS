import pandas as pd
from pathlib import Path

# --------------------------------------------------
# Chemins
# --------------------------------------------------

PATH_2016 = Path(
    "data/raw/insee/revenus/principaux/base-cc-filosofi-2016.xls"
)

PATH_2021 = Path(
    "data/raw/insee/revenus/principaux/DS_FILOSOFI_CC_data.csv"
)

ELECTIONS_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# Fonction de normalisation des codes INSEE
# --------------------------------------------------

def normaliser_code_insee(serie):
    return (
        serie.astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
        .str.zfill(5)
    )


# ==================================================
# FILOSOFI 2016
# ==================================================

print("Lecture Filosofi 2016...")

revenus2016 = pd.read_excel(
    PATH_2016,
    sheet_name="COM",
    header=5,
    usecols=[
        "CODGEO",
        "LIBGEO",
        "MED16",
        "TP6016",
    ],
)

revenus2016["CODGEO"] = normaliser_code_insee(
    revenus2016["CODGEO"]
)

# Gironde uniquement
revenus2016 = revenus2016[
    revenus2016["CODGEO"].str.startswith("33")
].copy()

revenus2016 = revenus2016.rename(
    columns={
        "CODGEO": "code_insee",
        "MED16": "niveau_vie_median",
        "TP6016": "taux_pauvrete",
    }
)

revenus2016["annee_indicateur"] = 2016
revenus2016["id_election"] = "2017_pres_t1"

revenus2016 = revenus2016[
    [
        "id_election",
        "annee_indicateur",
        "code_insee",
        "niveau_vie_median",
        "taux_pauvrete",
    ]
]


# ==================================================
# FILOSOFI 2021
# ==================================================

print("Lecture Filosofi 2021...")

revenus2021_raw = pd.read_csv(
    PATH_2021,
    sep=";",
    dtype={
        "GEO": "string",
        "GEO_OBJECT": "string",
        "FILOSOFI_MEASURE": "string",
    },
    low_memory=False,
)

# --------------------------------------------------
# Vérification des mesures attendues
# --------------------------------------------------

mesures_attendues = {
    "MED_SL",
    "PR_MD60",
}

mesures_disponibles = set(
    revenus2021_raw["FILOSOFI_MEASURE"]
    .dropna()
    .unique()
)

mesures_manquantes = (
    mesures_attendues - mesures_disponibles
)

if mesures_manquantes:
    print(
        "\nMesures manquantes :",
        mesures_manquantes
    )

    print(
        "\nMesures disponibles contenant "
        "'MED', 'MD60' ou 'SL' :"
    )

    print(
        sorted(
            [
                x
                for x in mesures_disponibles
                if (
                    "MED" in x
                    or "MD60" in x
                    or "SL" in x
                )
            ]
        )
    )

    raise ValueError(
        "Les mesures Filosofi attendues "
        "ne sont pas toutes présentes."
    )

# --------------------------------------------------
# Commune + année 2021 + nos deux mesures
# --------------------------------------------------

revenus2021 = revenus2021_raw[
    (revenus2021_raw["GEO_OBJECT"] == "COM")
    & (
        revenus2021_raw["TIME_PERIOD"]
        .astype(str)
        .str.replace(".0", "", regex=False)
        == "2021"
    )
    & (
        revenus2021_raw["FILOSOFI_MEASURE"]
        .isin(["MED_SL", "PR_MD60"])
    )
].copy()

revenus2021["GEO"] = normaliser_code_insee(
    revenus2021["GEO"]
)

revenus2021 = revenus2021[
    revenus2021["GEO"].str.startswith("33")
].copy()

# --------------------------------------------------
# Format long -> format large
#
# Avant :
# 33001 | MED_SL  | 21800
# 33001 | PR_MD60 | 11.5
#
# Après :
# 33001 | 21800 | 11.5
# --------------------------------------------------

revenus2021 = (
    revenus2021
    .pivot_table(
        index="GEO",
        columns="FILOSOFI_MEASURE",
        values="OBS_VALUE",
        aggfunc="first",
        dropna=False,
    )
    .reset_index()
)

revenus2021.columns.name = None

revenus2021 = revenus2021.rename(
    columns={
        "GEO": "code_insee",
        "MED_SL": "niveau_vie_median",
        "PR_MD60": "taux_pauvrete",
    }
)

revenus2021["annee_indicateur"] = 2021
revenus2021["id_election"] = "2022_pres_t1"

revenus2021 = revenus2021[
    [
        "id_election",
        "annee_indicateur",
        "code_insee",
        "niveau_vie_median",
        "taux_pauvrete",
    ]
]


# ==================================================
# CONCATENATION 2016 + 2021
# ==================================================

revenus = pd.concat(
    [
        revenus2016,
        revenus2021,
    ],
    ignore_index=True,
)

revenus["niveau_vie_median"] = pd.to_numeric(
    revenus["niveau_vie_median"],
    errors="coerce",
)

revenus["taux_pauvrete"] = pd.to_numeric(
    revenus["taux_pauvrete"],
    errors="coerce",
)


# ==================================================
# CONTRÔLES
# ==================================================

print("\n--- COMMUNES FILOSOFI GIRONDE ---")

print(
    revenus.groupby("id_election")
    ["code_insee"]
    .nunique()
)

print("\n--- VALEURS MANQUANTES ---")

print(
    revenus[
        [
            "niveau_vie_median",
            "taux_pauvrete",
        ]
    ].isna().sum()
)

print("\n--- DISPONIBILITE PAR ELECTION ---")

for election, groupe in revenus.groupby(
    "id_election"
):
    print(f"\n{election}")

    print(
        "Niveau de vie disponible :",
        groupe["niveau_vie_median"]
        .notna()
        .sum(),
        "/",
        len(groupe),
    )

    print(
        "Taux de pauvreté disponible :",
        groupe["taux_pauvrete"]
        .notna()
        .sum(),
        "/",
        len(groupe),
    )


# --------------------------------------------------
# Statistiques
# --------------------------------------------------

print("\n--- STATISTIQUES ---")

print(
    revenus[
        [
            "niveau_vie_median",
            "taux_pauvrete",
        ]
    ].describe()
)


# ==================================================
# JOINTURE DE CONTRÔLE AVEC LES ELECTIONS
# ==================================================

print("\nLecture du dataset électoral...")

elections = pd.read_parquet(
    ELECTIONS_PATH
)

controle = elections[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
    ]
].merge(
    revenus,
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

print(
    "\n--- JOINTURE ELECTIONS / REVENUS ---"
)

print(
    "Observations électorales :",
    len(controle)
)

print(
    "Communes raccordées à Filosofi :",
    controle["annee_indicateur"]
    .notna()
    .sum()
)

print(
    "Sans correspondance géographique :",
    controle["annee_indicateur"]
    .isna()
    .sum()
)

print(
    "Niveau de vie disponible :",
    controle["niveau_vie_median"]
    .notna()
    .sum()
)

print(
    "Taux de pauvreté disponible :",
    controle["taux_pauvrete"]
    .notna()
    .sum()
)


# --------------------------------------------------
# Distinguer :
# - problème de jointure
# - secret statistique
# --------------------------------------------------

sans_geographie = controle[
    controle["annee_indicateur"].isna()
]

pauvrete_non_diffusee = controle[
    controle["annee_indicateur"].notna()
    & controle["taux_pauvrete"].isna()
]

print(
    "\n--- COMMUNES SANS CORRESPONDANCE GEOGRAPHIQUE ---"
)

if len(sans_geographie) == 0:
    print("Aucune.")
else:
    print(
        sans_geographie[
            [
                "id_election",
                "code_insee",
                "libelle_commune",
            ]
        ].to_string(index=False)
    )


print(
    "\n--- TAUX DE PAUVRETE NON DIFFUSE ---"
)

print(
    "Nombre :",
    len(pauvrete_non_diffusee)
)

print(
    pauvrete_non_diffusee[
        [
            "id_election",
            "code_insee",
            "libelle_commune",
            "niveau_vie_median",
        ]
    ]
    .head(30)
    .to_string(index=False)
)


# ==================================================
# SAUVEGARDE
# ==================================================

revenus.to_parquet(
    OUTPUT_DIR / "revenus_gironde.parquet",
    index=False,
)

revenus.to_csv(
    OUTPUT_DIR / "revenus_gironde.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nFichiers créés :")
print("data/staging/revenus_gironde.parquet")
print("data/staging/revenus_gironde.csv")

print(
    "\nTransformation revenus terminée."
)