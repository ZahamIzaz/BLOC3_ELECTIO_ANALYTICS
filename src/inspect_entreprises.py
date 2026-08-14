import pandas as pd

DATA_PATH = (
    "data/raw/insee/entreprises/"
    "DS_SIDE_STOCKS_ET_COM_2023_data.csv"
)

META_PATH = (
    "data/raw/insee/entreprises/"
    "DS_SIDE_STOCKS_ET_COM_2023_metadata.csv"
)

# ==================================================
# DATA
# ==================================================

print("=== SIDE ETABLISSEMENTS ===")

data = pd.read_csv(
    DATA_PATH,
    sep=";",
    nrows=10,
    low_memory=False
)

print("\n--- COLONNES DATA ---")
print(data.columns.tolist())

print("\n--- EXEMPLE ---")
print(data.head(10).to_string(index=False))


# ==================================================
# METADATA
# ==================================================

meta = pd.read_csv(
    META_PATH,
    sep=";",
    low_memory=False
)

print("\n=== METADATA ===")
print("\nColonnes metadata :")
print(meta.columns.tolist())

# Recherche des concepts qui nous intéressent
mask = meta.astype(str).apply(
    lambda col: col.str.contains(
        "établissement|etablissement|ensemble|secteur|activité|activite|stock|nombre",
        case=False,
        na=False,
    )
).any(axis=1)

print("\n--- METADATA UTILE ---")

print(
    meta[mask]
    .head(60)
    .to_string(index=False)
)