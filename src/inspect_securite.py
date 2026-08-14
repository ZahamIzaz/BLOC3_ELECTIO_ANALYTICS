import pandas as pd
from pathlib import Path

# --------------------------------------------------
# Chercher automatiquement le fichier parquet
# --------------------------------------------------

files = list(
    Path("data/raw/securite").glob("*.parquet")
)

if len(files) == 0:
    raise FileNotFoundError(
        "Aucun fichier Parquet trouvé dans data/raw/securite"
    )

if len(files) > 1:
    print("Plusieurs fichiers trouvés :")
    for f in files:
        print("-", f)

    raise ValueError(
        "Plusieurs fichiers Parquet sont présents."
    )

path = files[0]

print("Fichier utilisé :")
print(path)

# --------------------------------------------------
# Lecture
# --------------------------------------------------

df = pd.read_parquet(path)

print("\n--- DIMENSIONS ---")
print(df.shape)

print("\n--- COLONNES ---")
print(df.columns.tolist())

print("\n--- EXEMPLE ---")
print(df.head(10).to_string(index=False))

# --------------------------------------------------
# Valeurs uniques des colonnes susceptibles
# de contenir les catégories d'infraction
# --------------------------------------------------

for column in df.columns:

    nom = str(column).lower()

    if any(
        mot in nom
        for mot in [
            "indicateur",
            "classe",
            "infraction",
            "type",
        ]
    ):
        print(f"\n--- VALEURS DE {column} ---")

        valeurs = (
            df[column]
            .dropna()
            .astype(str)
            .unique()
        )

        for valeur in sorted(valeurs)[:100]:
            print(valeur)