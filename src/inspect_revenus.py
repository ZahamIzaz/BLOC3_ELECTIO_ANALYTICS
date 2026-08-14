import pandas as pd

# ==================================================
# FILOSOFI 2016 - REVENU DISPONIBLE
# ==================================================

f2016 = "data/raw/insee/revenus/FILO2016_DISP_COM.xls"

print("=== FILOSOFI 2016 - DISP_COM ===")

# Lecture brute des premières lignes pour trouver
# automatiquement la vraie ligne d'en-tête.
preview = pd.read_excel(
    f2016,
    sheet_name="ENSEMBLE",
    header=None,
    nrows=30
)

header_row = None

for i, row in preview.iterrows():
    valeurs = row.astype(str).str.upper()

    if valeurs.str.contains("CODGEO", na=False).any():
        header_row = i
        break

if header_row is None:
    raise ValueError(
        "Impossible de trouver la ligne contenant CODGEO dans le fichier 2016."
    )

print("Ligne d'en-tête détectée :", header_row)

df2016 = pd.read_excel(
    f2016,
    sheet_name="ENSEMBLE",
    header=header_row,
    nrows=0
)

print("\n--- COLONNES UTILES 2016 ---")

for c in df2016.columns:
    c_str = str(c).upper()

    if any(
        mot in c_str
        for mot in [
            "CODGEO",
            "LIBGEO",
            "DISP",
            "Q2",
            "TP60",
            "PAUV",
            "MED",
        ]
    ):
        print(c)


# ==================================================
# FILOSOFI 2021 - REVENU DISPONIBLE
# ==================================================

f2021 = "data/raw/insee/revenus/FILO2021_DISP_COM.csv"

print("\n=== FILOSOFI 2021 - DISP_COM ===")

df2021 = pd.read_csv(
    f2021,
    sep=";",
    nrows=0
)

print("\n--- COLONNES UTILES 2021 ---")

for c in df2021.columns:
    c_str = str(c).upper()

    if any(
        mot in c_str
        for mot in [
            "CODGEO",
            "LIBGEO",
            "DISP",
            "Q2",
            "TP60",
            "PAUV",
            "MED",
        ]
    ):
        print(c)