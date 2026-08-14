import pandas as pd
from pathlib import Path

# ==================================================
# FICHIER
# ==================================================

files = list(
    Path("data/raw/securite").glob("*.parquet")
)

if len(files) != 1:
    raise ValueError(
        f"Nombre de fichiers parquet trouvé : {len(files)}"
    )

PATH = files[0]

print("Fichier utilisé :")
print(PATH)

# ==================================================
# LECTURE
# ==================================================

df = pd.read_parquet(
    PATH,
    columns=[
        "CODGEO_2026",
        "annee",
        "indicateur",
        "unite_de_compte",
        "nombre",
        "taux_pour_mille",
        "est_diffuse",
        "complement_info_nombre",
        "complement_info_taux",
    ],
)

df["code_insee"] = (
    df["CODGEO_2026"]
    .astype("string")
    .str.strip()
    .str.zfill(5)
)

# ==================================================
# GIRONDE + ANNEES N-1
# ==================================================

gironde = df[
    df["code_insee"].str.startswith("33")
    & df["annee"].isin([2016, 2021])
].copy()

print("\n--- DIMENSIONS GIRONDE ---")
print(gironde.shape)

print("\n--- COMMUNES PAR ANNEE ---")

print(
    gironde.groupby("annee")
    ["code_insee"]
    .nunique()
)

# ==================================================
# CONTROLE UNITES DE COMPTE
# ==================================================

print("\n--- UNITES DE COMPTE ---")

unites = (
    gironde[
        [
            "indicateur",
            "unite_de_compte",
        ]
    ]
    .drop_duplicates()
    .sort_values("indicateur")
)

print(unites.to_string(index=False))

# ==================================================
# COUVERTURE
# ==================================================

# Une valeur est réellement utilisable seulement
# si elle est diffusée ET si le taux existe.

gironde["valeur_utilisable"] = (
    (gironde["est_diffuse"] == "diff")
    & gironde["taux_pour_mille"].notna()
)

gironde["zero_diffuse"] = (
    gironde["valeur_utilisable"]
    & (gironde["taux_pour_mille"] == 0)
)

resume = (
    gironde
    .groupby(
        [
            "indicateur",
            "annee",
        ]
    )
    .agg(
        nb_communes=("code_insee", "nunique"),
        nb_diffusees=("valeur_utilisable", "sum"),
        nb_zero_diffuse=("zero_diffuse", "sum"),
        nb_non_diffusees=(
            "est_diffuse",
            lambda x: (x == "ndiff").sum()
        ),
    )
    .reset_index()
)

resume["couverture_pct"] = (
    resume["nb_diffusees"]
    / resume["nb_communes"]
    * 100
).round(1)

print("\n--- COUVERTURE PAR INDICATEUR / ANNEE ---")

print(
    resume.sort_values(
        [
            "indicateur",
            "annee",
        ]
    ).to_string(index=False)
)

# ==================================================
# SCORE MINIMUM DE COUVERTURE
#
# Pour qu'un indicateur soit intéressant pour le ML,
# il doit fonctionner en 2016 ET en 2021.
# ==================================================

pivot = resume.pivot(
    index="indicateur",
    columns="annee",
    values="couverture_pct",
)

pivot = pivot.rename(
    columns={
        2016: "couverture_2016_pct",
        2021: "couverture_2021_pct",
    }
)

pivot["couverture_min_pct"] = (
    pivot[
        [
            "couverture_2016_pct",
            "couverture_2021_pct",
        ]
    ].min(axis=1)
)

pivot = (
    pivot
    .sort_values(
        "couverture_min_pct",
        ascending=False,
    )
    .reset_index()
)

print("\n--- CLASSEMENT DES INDICATEURS ---")

print(
    pivot.to_string(index=False)
)

# ==================================================
# COMPLEMENTS : ON NE LES UTILISE PAS
# ==================================================

print("\n--- INFORMATION NON DIFFUSEE ---")

ndiff = gironde[
    gironde["est_diffuse"] == "ndiff"
]

print(
    "Nombre total de lignes ndiff :",
    len(ndiff)
)

print(
    "Avec complement_info_taux :",
    ndiff["complement_info_taux"]
    .notna()
    .sum()
)

print(
    "\nATTENTION : les colonnes complement_info_* "
    "ne sont pas utilisées comme valeurs réelles."
)

# ==================================================
# SAUVEGARDE
# ==================================================

out = Path("outputs")
out.mkdir(parents=True, exist_ok=True)

resume.to_csv(
    out / "audit_securite_couverture.csv",
    index=False,
    encoding="utf-8-sig",
)

pivot.to_csv(
    out / "audit_securite_classement.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\nFichiers créés :")
print("outputs/audit_securite_couverture.csv")
print("outputs/audit_securite_classement.csv")

print("\nAudit sécurité terminé.")