import pandas as pd
from pathlib import Path

# ==================================================
# CONFIGURATION
# ==================================================

files = list(
    Path("data/raw/securite").glob("*.parquet")
)

if len(files) != 1:
    raise ValueError(
        f"Nombre de fichiers parquet trouvé : {len(files)}"
    )

SOURCE_PATH = files[0]

ELECTIONS_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

OUTPUT_DIR = Path("data/staging")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# Indicateurs retenus pour l'ANALYSE EXPLORATOIRE
# --------------------------------------------------

INDICATEURS = {
    "Destructions et dégradations volontaires":
        "securite_degradations_pour_1000",

    "Vols sans violence contre des personnes":
        "securite_vols_sans_violence_pour_1000",

    "Cambriolages de logement":
        "securite_cambriolages_pour_1000",
}


# --------------------------------------------------
# Géographie instable
# --------------------------------------------------

CODES_GEOGRAPHIE_INSTABLE = {
    "33008",  # Porte-de-Benauge
    "33409",  # Saint-Genis-du-Bois
}


# ==================================================
# LECTURE
# ==================================================

print("Lecture SSMSI...")

df = pd.read_parquet(
    SOURCE_PATH,
    columns=[
        "CODGEO_2026",
        "annee",
        "indicateur",
        "unite_de_compte",
        "taux_pour_mille",
        "est_diffuse",
    ],
)


# ==================================================
# FILTRAGE
# ==================================================

df["code_insee"] = (
    df["CODGEO_2026"]
    .astype("string")
    .str.strip()
    .str.zfill(5)
)

securite = df[
    df["code_insee"].str.startswith("33")
    & df["annee"].isin([2016, 2021])
    & df["indicateur"].isin(INDICATEURS.keys())
].copy()


# ==================================================
# ELECTION CORRESPONDANTE
# ==================================================

securite["id_election"] = (
    securite["annee"].map(
        {
            2016: "2017_pres_t1",
            2021: "2022_pres_t1",
        }
    )
)

securite["annee_indicateur"] = securite["annee"]


# ==================================================
# VALEUR UTILISABLE
#
# Une valeur non diffusée reste NaN.
# On ne remplace jamais par 0.
# ==================================================

securite["taux_pour_mille"] = pd.to_numeric(
    securite["taux_pour_mille"],
    errors="coerce",
)

securite["taux_utilisable"] = (
    securite["taux_pour_mille"]
    .where(securite["est_diffuse"] == "diff")
)

securite["est_valeur_diffusee"] = (
    securite["est_diffuse"] == "diff"
)


# ==================================================
# GEOGRAPHIE STABLE
# ==================================================

securite["geographie_stable"] = (
    ~securite["code_insee"]
    .isin(CODES_GEOGRAPHIE_INSTABLE)
)


# ==================================================
# CONTROLES LONG FORMAT
# ==================================================

print("\n--- COMMUNES SSMSI ---")

print(
    securite.groupby("id_election")
    ["code_insee"]
    .nunique()
)

print("\n--- COMMUNES STABLES ---")

print(
    securite[
        securite["geographie_stable"]
    ]
    .groupby("id_election")
    ["code_insee"]
    .nunique()
)


print("\n--- COUVERTURE DES 3 INDICATEURS ---")

couverture = (
    securite[
        securite["geographie_stable"]
    ]
    .groupby(
        [
            "id_election",
            "indicateur",
        ]
    )
    .agg(
        nb_communes=("code_insee", "nunique"),
        nb_diffusees=(
            "taux_utilisable",
            lambda x: x.notna().sum()
        ),
        nb_zero=(
            "taux_utilisable",
            lambda x: (x == 0).sum()
        ),
    )
    .reset_index()
)

couverture["couverture_pct"] = (
    couverture["nb_diffusees"]
    / couverture["nb_communes"]
    * 100
).round(1)

print(
    couverture.to_string(index=False)
)


# ==================================================
# FORMAT LARGE : TAUX
# ==================================================

taux = (
    securite
    .pivot(
        index=[
            "id_election",
            "annee_indicateur",
            "code_insee",
            "geographie_stable",
        ],
        columns="indicateur",
        values="taux_utilisable",
    )
    .reset_index()
)

taux.columns.name = None

taux = taux.rename(
    columns=INDICATEURS
)


# ==================================================
# FORMAT LARGE : FLAGS DE DIFFUSION
# ==================================================

diffusion = securite.copy()

diffusion["nom_flag"] = (
    diffusion["indicateur"]
    .map(INDICATEURS)
    + "_diffuse"
)

diffusion = (
    diffusion
    .pivot(
        index=[
            "id_election",
            "annee_indicateur",
            "code_insee",
            "geographie_stable",
        ],
        columns="nom_flag",
        values="est_valeur_diffusee",
    )
    .reset_index()
)

diffusion.columns.name = None


# ==================================================
# FUSION
# ==================================================

securite_wide = taux.merge(
    diffusion,
    on=[
        "id_election",
        "annee_indicateur",
        "code_insee",
        "geographie_stable",
    ],
    how="left",
    validate="one_to_one",
)


# ==================================================
# CONTROLE SUR LE PERIMETRE STABLE
# ==================================================

stable = securite_wide[
    securite_wide["geographie_stable"]
].copy()

print("\n--- DATASET SECURITE STABLE ---")

print(
    stable.groupby("id_election")
    ["code_insee"]
    .nunique()
)

print("\nShape stable :", stable.shape)


# ==================================================
# JOINTURE AVEC ELECTIONS
# ==================================================

elections = pd.read_parquet(
    ELECTIONS_PATH
)

elections["geographie_stable"] = (
    ~elections["code_insee"]
    .isin(CODES_GEOGRAPHIE_INSTABLE)
)

elections_stables = elections[
    elections["geographie_stable"]
].copy()

controle = elections_stables[
    [
        "id_election",
        "code_insee",
        "libelle_commune",
    ]
].merge(
    stable.drop(
        columns="geographie_stable"
    ),
    on=[
        "id_election",
        "code_insee",
    ],
    how="left",
    validate="one_to_one",
)

print("\n--- JOINTURE ELECTIONS / SECURITE ---")

print(
    "Observations électorales stables :",
    len(controle)
)

print(
    "Lignes SSMSI trouvées :",
    controle["annee_indicateur"]
    .notna()
    .sum()
)

print(
    "Sans correspondance SSMSI :",
    controle["annee_indicateur"]
    .isna()
    .sum()
)


# ==================================================
# MISSINGNESS
# ==================================================

colonnes_securite = list(
    INDICATEURS.values()
)

print("\n--- VALEURS MANQUANTES ---")

for colonne in colonnes_securite:

    disponibles = (
        controle[colonne]
        .notna()
        .sum()
    )

    total = len(controle)

    print(
        f"{colonne}: "
        f"{disponibles}/{total} "
        f"({disponibles / total * 100:.1f} %)"
    )


# ==================================================
# SAUVEGARDE
# ==================================================

securite.to_parquet(
    OUTPUT_DIR / "securite_gironde_long.parquet",
    index=False,
)

securite_wide.to_parquet(
    OUTPUT_DIR / "securite_gironde.parquet",
    index=False,
)

securite_wide.to_csv(
    OUTPUT_DIR / "securite_gironde.csv",
    index=False,
    encoding="utf-8-sig",
)

couverture.to_csv(
    "outputs/securite_couverture_selection.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nFichiers créés :")
print("data/staging/securite_gironde_long.parquet")
print("data/staging/securite_gironde.parquet")
print("data/staging/securite_gironde.csv")
print("outputs/securite_couverture_selection.csv")

print("\nTransformation sécurité terminée.")