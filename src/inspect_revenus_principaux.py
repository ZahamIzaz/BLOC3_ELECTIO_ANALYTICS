import pandas as pd

# ==================================================
# 2016
# ==================================================

f2016 = "data/raw/insee/revenus/principaux/base-cc-filosofi-2016.xls"

print("=== FILOSOFI 2016 ===")

xls = pd.ExcelFile(f2016)

print("Feuilles :", xls.sheet_names)

# Recherche automatique de la feuille contenant CODGEO
for sheet in xls.sheet_names:

    preview = pd.read_excel(
        f2016,
        sheet_name=sheet,
        header=None,
        nrows=20
    )

    for i, row in preview.iterrows():

        valeurs = row.astype(str).str.upper()

        if valeurs.str.contains("CODGEO", na=False).any():

            print(
                f"\nFeuille trouvée : {sheet}"
                f" | ligne d'en-tête : {i}"
            )

            df = pd.read_excel(
                f2016,
                sheet_name=sheet,
                header=i,
                nrows=3
            )

            print("\nColonnes 2016 :")
            print(df.columns.tolist())

            print("\nExemple 2016 :")
            print(df.head(3).to_string(index=False))

            break


# ==================================================
# 2021
# ==================================================

f2021 = (
    "data/raw/insee/revenus/principaux/"
    "DS_FILOSOFI_CC_data.csv"
)

print("\n\n=== FILOSOFI 2021 ===")

df2021 = pd.read_csv(
    f2021,
    sep=";",
    nrows=3,
    low_memory=False
)

print("\nColonnes 2021 :")
print(df2021.columns.tolist())

print("\nExemple 2021 :")
print(df2021.head(3).to_string(index=False))


# ==================================================
# METADATA 2021
# ==================================================

meta2021 = (
    "data/raw/insee/revenus/principaux/"
    "DS_FILOSOFI_CC_metadata.csv"
)

meta = pd.read_csv(
    meta2021,
    sep=";",
    low_memory=False
)

print("\n\n=== METADATA 2021 ===")
print("Colonnes metadata :", meta.columns.tolist())

# Afficher seulement les lignes contenant
# les mots intéressants
mask = meta.astype(str).apply(
    lambda col: col.str.contains(
        "médiane|median|pauvreté|pauvrete|TP60",
        case=False,
        na=False
    )
).any(axis=1)

print(
    meta[mask]
    .head(30)
    .to_string(index=False)
)