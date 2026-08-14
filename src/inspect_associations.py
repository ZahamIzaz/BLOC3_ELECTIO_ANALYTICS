import pandas as pd
from pathlib import Path

PATH = Path(
    "data/raw/associations/"
    "rna_waldec_20260801_dpt_33.csv"
)

print("=== RNA WALDEC GIRONDE ===")
print("Fichier :", PATH)

# ==================================================
# Détection simple de l'encodage
# ==================================================

df = None
encoding_used = None

for encoding in [
    "utf-8-sig",
    "utf-8",
    "latin-1",
]:

    try:
        test = pd.read_csv(
            PATH,
            sep=";",
            encoding=encoding,
            dtype="string",
            nrows=10,
            low_memory=False,
        )

        # On vérifie que le ; est bien le séparateur
        if len(test.columns) > 1:
            df = test
            encoding_used = encoding
            break

    except UnicodeDecodeError:
        continue

if df is None:
    raise ValueError(
        "Impossible de lire correctement le fichier."
    )

print("\nEncodage utilisé :", encoding_used)

# ==================================================
# Colonnes
# ==================================================

print("\n--- COLONNES ---")

for c in df.columns:
    print(c)

# ==================================================
# Exemple
# ==================================================

print("\n--- EXEMPLE ---")

print(
    df.head(5)
    .to_string(index=False)
)

# ==================================================
# Colonnes susceptibles de nous intéresser
# ==================================================

mots = [
    "date",
    "creat",
    "commune",
    "insee",
    "postal",
    "adresse",
    "adrs",
    "position",
    "etat",
    "titre",
]

print("\n--- COLONNES POTENTIELLEMENT UTILES ---")

for c in df.columns:

    nom = str(c).lower()

    if any(mot in nom for mot in mots):
        print(c)

# ==================================================
# Valeurs des colonnes de statut éventuelles
# ==================================================

for c in df.columns:

    nom = str(c).lower()

    if (
        "position" in nom
        or "etat" in nom
        or "statut" in nom
    ):

        print(f"\n--- VALEURS DE {c} ---")

        print(
            df[c]
            .dropna()
            .unique()
            .tolist()
        )