import math
from pathlib import Path

import pandas as pd
import psycopg2


# ============================================================
# CONFIGURATION BDD
# ============================================================

DB_CONFIG = {
    "host": "localhost",
    "port": 5433,
    "dbname": "electio_analytics",
    "user": "electio",
    "password": "electio_dev",
}


# ============================================================
# FICHIERS
# ============================================================

ANALYTIC_PATH = Path(
    "data/processed/electio_analytics_communes.parquet"
)

ELECTIONS_CURRENT_PATH = Path(
    "data/processed/elections_communes_clean.parquet"
)

ELECTIONS_2012_PATH = Path(
    "data/processed/elections_2012_communes_clean.parquet"
)

SCENARIOS_PATH = Path(
    "outputs/scenarios/scenarios_n123_communes.parquet"
)


CODES_GEOGRAPHIE_INSTABLE = {
    "33008",
    "33409",
}


FAMILLES = [
    "GAUCHE_ECOLOGISTE",
    "CENTRE",
    "DROITE",
    "EXTREME_DROITE",
    "AUTRES",
]


SCORE_COLS = {
    "GAUCHE_ECOLOGISTE":
        "score_gauche_ecologiste",

    "CENTRE":
        "score_centre",

    "DROITE":
        "score_droite",

    "EXTREME_DROITE":
        "score_extreme_droite",

    "AUTRES":
        "score_autres",
}


# ============================================================
# INDICATEURS DWH
# ============================================================

INDICATEURS = {
    "population": {
        "libelle": "Population",
        "categorie": "DEMOGRAPHIE",
        "unite": "habitants",
        "source": "INSEE",
        "ml": False,
    },

    "log_population": {
        "libelle": "Logarithme de la population",
        "categorie": "DEMOGRAPHIE",
        "unite": "log(1+x)",
        "source": "Calcul Electio-Analytics / INSEE",
        "ml": True,
    },

    "part_15_29_ans": {
        "libelle": "Part des 15-29 ans",
        "categorie": "DEMOGRAPHIE",
        "unite": "%",
        "source": "INSEE",
        "ml": True,
    },

    "part_60_plus": {
        "libelle": "Part des 60 ans et plus",
        "categorie": "DEMOGRAPHIE",
        "unite": "%",
        "source": "INSEE",
        "ml": True,
    },

    "taux_chomage": {
        "libelle": "Taux de chômage",
        "categorie": "EMPLOI",
        "unite": "%",
        "source": "INSEE",
        "ml": True,
    },

    "taux_emploi": {
        "libelle": "Taux d'emploi",
        "categorie": "EMPLOI",
        "unite": "%",
        "source": "INSEE",
        "ml": False,
    },

    "niveau_vie_median": {
        "libelle": "Niveau de vie médian",
        "categorie": "REVENUS",
        "unite": "euros",
        "source": "INSEE FiLoSoFi",
        "ml": True,
    },

    "taux_pauvrete": {
        "libelle": "Taux de pauvreté",
        "categorie": "REVENUS",
        "unite": "%",
        "source": "INSEE FiLoSoFi",
        "ml": False,
    },

    "nb_etablissements": {
        "libelle": "Nombre d'établissements",
        "categorie": "ECONOMIE",
        "unite": "établissements",
        "source": "INSEE",
        "ml": False,
    },

    "etablissements_pour_1000_habitants": {
        "libelle":
            "Établissements pour 1000 habitants",
        "categorie": "ECONOMIE",
        "unite": "pour 1000 habitants",
        "source": "INSEE",
        "ml": True,
    },

    "creations_associations_5ans": {
        "libelle":
            "Créations d'associations sur 5 ans",
        "categorie": "VIE_ASSOCIATIVE",
        "unite": "associations",
        "source": "RNA",
        "ml": False,
    },

    "creations_associations_5ans_pour_1000_habitants": {
        "libelle":
            "Créations d'associations sur 5 ans pour 1000 habitants",
        "categorie": "VIE_ASSOCIATIVE",
        "unite": "pour 1000 habitants",
        "source": "RNA",
        "ml": True,
    },

    "securite_degradations_pour_1000": {
        "libelle":
            "Destructions et dégradations pour 1000 habitants",
        "categorie": "SECURITE",
        "unite": "pour 1000 habitants",
        "source": "SSMSI",
        "ml": False,
    },

    "securite_vols_sans_violence_pour_1000": {
        "libelle":
            "Vols sans violence contre des personnes pour 1000 habitants",
        "categorie": "SECURITE",
        "unite": "pour 1000 habitants",
        "source": "SSMSI",
        "ml": False,
    },

    "securite_cambriolages_pour_1000": {
        "libelle":
            "Cambriolages pour 1000 habitants",
        "categorie": "SECURITE",
        "unite": "pour 1000 habitants",
        "source": "SSMSI",
        "ml": False,
    },
}


# ============================================================
# OUTILS
# ============================================================

def sql_value(value):
    """
    Convertit NaN / numpy types en valeurs adaptées PostgreSQL.
    """

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float):
        if math.isnan(value):
            return None

    return value


def get_dimension_mapping(
    cursor,
    table,
    sk_col,
    business_col,
):
    cursor.execute(
        f"""
        SELECT {sk_col}, {business_col}
        FROM {table}
        """
    )

    return {
        business_value: sk
        for sk, business_value
        in cursor.fetchall()
    }


# ============================================================
# LECTURE DES DONNEES
# ============================================================

print("Lecture dataset analytique...")

analytic = pd.read_parquet(
    ANALYTIC_PATH
)

print(
    "Shape analytique :",
    analytic.shape,
)


print("\nLecture élections 2017/2022...")

elections_current = pd.read_parquet(
    ELECTIONS_CURRENT_PATH
)


print("\nLecture élections 2012...")

elections_2012 = pd.read_parquet(
    ELECTIONS_2012_PATH
)


print("\nLecture scénarios...")

scenarios = pd.read_parquet(
    SCENARIOS_PATH
)


# ============================================================
# PERIMETRE STABLE
# ============================================================

elections_2012 = elections_2012[
    ~elections_2012["code_insee"]
    .isin(CODES_GEOGRAPHIE_INSTABLE)
].copy()

elections_current = elections_current[
    ~elections_current["code_insee"]
    .isin(CODES_GEOGRAPHIE_INSTABLE)
].copy()


print("\n--- PERIMETRE ---")

print(
    "Communes analytiques :",
    analytic["code_insee"].nunique(),
)

print(
    "2012 :",
    elections_2012["code_insee"].nunique(),
)

print(
    "2017/2022 :"
)

print(
    elections_current.groupby(
        "id_election"
    )["code_insee"].nunique()
)

print(
    "Scénarios :",
    scenarios["code_insee"].nunique(),
)


# ============================================================
# CONNEXION
# ============================================================

print("\nConnexion PostgreSQL...")

conn = psycopg2.connect(
    **DB_CONFIG
)

conn.autocommit = False

cursor = conn.cursor()


try:

    # ========================================================
    # RESET DES FAITS
    # ========================================================

    print(
        "\nNettoyage anciennes tables de faits..."
    )

    cursor.execute(
        """
        TRUNCATE TABLE
            dwh.fact_scenario,
            dwh.fact_election,
            dwh.fact_indicateur
        RESTART IDENTITY;
        """
    )


    # ========================================================
    # DIM COMMUNE
    # ========================================================

    print("\nChargement dim_commune...")

    communes = (
        analytic[
            [
                "code_insee",
                "libelle_commune",
            ]
        ]
        .drop_duplicates("code_insee")
        .sort_values("code_insee")
    )

    for _, row in communes.iterrows():

        cursor.execute(
            """
            INSERT INTO dwh.dim_commune
            (
                code_insee,
                libelle_commune,
                departement_code,
                departement_nom,
                geographie_stable
            )
            VALUES (%s, %s, %s, %s, %s)

            ON CONFLICT (code_insee)
            DO UPDATE SET
                libelle_commune =
                    EXCLUDED.libelle_commune,
                geographie_stable =
                    EXCLUDED.geographie_stable
            """,
            (
                row["code_insee"],
                row["libelle_commune"],
                "33",
                "Gironde",
                True,
            ),
        )


    # ========================================================
    # DIM TEMPS
    # ========================================================

    print("Chargement dim_temps...")

    annees = {
        2012,
        2016,
        2017,
        2021,
        2022,
        2023,
        2024,
        2025,
    }

    for annee in sorted(annees):

        cursor.execute(
            """
            INSERT INTO dwh.dim_temps
            (
                annee
            )
            VALUES (%s)

            ON CONFLICT (annee)
            DO NOTHING
            """,
            (
                annee,
            ),
        )


    # ========================================================
    # DIM FAMILLE POLITIQUE
    # ========================================================

    print(
        "Chargement dim_famille_politique..."
    )

    LIBELLES_FAMILLES = {
        "GAUCHE_ECOLOGISTE":
            "Gauche / Écologiste",

        "CENTRE":
            "Centre",

        "DROITE":
            "Droite",

        "EXTREME_DROITE":
            "Extrême droite",

        "AUTRES":
            "Autres",
    }

    for famille in FAMILLES:

        cursor.execute(
            """
            INSERT INTO
                dwh.dim_famille_politique
            (
                code_famille,
                libelle_famille
            )
            VALUES (%s, %s)

            ON CONFLICT (code_famille)
            DO UPDATE SET
                libelle_famille =
                    EXCLUDED.libelle_famille
            """,
            (
                famille,
                LIBELLES_FAMILLES[
                    famille
                ],
            ),
        )


    # ========================================================
    # DIM INDICATEUR
    # ========================================================

    print(
        "Chargement dim_indicateur..."
    )

    indicateurs_disponibles = {}

    for code, meta in INDICATEURS.items():

        if code not in analytic.columns:

            print(
                "  - colonne absente, ignorée :",
                code,
            )

            continue

        indicateurs_disponibles[
            code
        ] = meta

        cursor.execute(
            """
            INSERT INTO dwh.dim_indicateur
            (
                code_indicateur,
                libelle_indicateur,
                categorie,
                unite,
                source,
                utilisable_ml
            )
            VALUES
            (
                %s, %s, %s,
                %s, %s, %s
            )

            ON CONFLICT (code_indicateur)
            DO UPDATE SET

                libelle_indicateur =
                    EXCLUDED.libelle_indicateur,

                categorie =
                    EXCLUDED.categorie,

                unite =
                    EXCLUDED.unite,

                source =
                    EXCLUDED.source,

                utilisable_ml =
                    EXCLUDED.utilisable_ml
            """,
            (
                code,
                meta["libelle"],
                meta["categorie"],
                meta["unite"],
                meta["source"],
                meta["ml"],
            ),
        )


    # ========================================================
    # MAPPINGS SK
    # ========================================================

    commune_sk = get_dimension_mapping(
        cursor,
        "dwh.dim_commune",
        "commune_sk",
        "code_insee",
    )

    temps_sk = get_dimension_mapping(
        cursor,
        "dwh.dim_temps",
        "temps_sk",
        "annee",
    )

    indicateur_sk = get_dimension_mapping(
        cursor,
        "dwh.dim_indicateur",
        "indicateur_sk",
        "code_indicateur",
    )

    famille_sk = get_dimension_mapping(
        cursor,
        "dwh.dim_famille_politique",
        "famille_sk",
        "code_famille",
    )


    # ========================================================
    # FACT INDICATEUR
    # ========================================================

    print(
        "\nChargement fact_indicateur..."
    )

    nb_fact_indicateur = 0

    for _, row in analytic.iterrows():

        code = row["code_insee"]

        # Indicateurs N-1 :
        # 2016 pour scrutin 2017,
        # 2021 pour scrutin 2022.
        annee_reference = int(
            row["annee_reference"]
        )

        for indicateur in (
            indicateurs_disponibles.keys()
        ):

            value = sql_value(
                row[indicateur]
            )

            cursor.execute(
                """
                INSERT INTO dwh.fact_indicateur
                (
                    commune_sk,
                    temps_sk,
                    indicateur_sk,
                    valeur,
                    est_disponible
                )
                VALUES
                (
                    %s, %s, %s, %s, %s
                )
                """,
                (
                    commune_sk[code],
                    temps_sk[
                        annee_reference
                    ],
                    indicateur_sk[
                        indicateur
                    ],
                    value,
                    value is not None,
                ),
            )

            nb_fact_indicateur += 1


    print(
        "Lignes fact_indicateur :",
        nb_fact_indicateur,
    )


    # ========================================================
    # FACT ELECTION
    # ========================================================

    print(
        "\nChargement fact_election..."
    )

    elections = pd.concat(
        [
            elections_2012,
            elections_current,
        ],
        ignore_index=True,
        sort=False,
    )

    nb_fact_election = 0

    for _, row in elections.iterrows():

        annee_election = int(
            str(
                row["id_election"]
            )[:4]
        )

        target = row.get(
            "target_famille_gagnante"
        )

        target_ambigu = pd.isna(
            target
        )

        for famille, score_col in (
            SCORE_COLS.items()
        ):

            score = sql_value(
                row.get(
                    score_col
                )
            )

            est_gagnante = (
                (not target_ambigu)
                and target == famille
            )

            cursor.execute(
                """
                INSERT INTO dwh.fact_election
                (
                    commune_sk,
                    temps_sk,
                    famille_sk,
                    id_election,
                    score_pct,
                    famille_gagnante,
                    target_ambigu
                )
                VALUES
                (
                    %s, %s, %s,
                    %s, %s, %s, %s
                )
                """,
                (
                    commune_sk[
                        row["code_insee"]
                    ],
                    temps_sk[
                        annee_election
                    ],
                    famille_sk[
                        famille
                    ],
                    row["id_election"],
                    score,
                    est_gagnante,
                    target_ambigu,
                ),
            )

            nb_fact_election += 1


    print(
        "Lignes fact_election :",
        nb_fact_election,
    )


    # ========================================================
    # FACT SCENARIO
    # ========================================================

    print(
        "\nChargement fact_scenario..."
    )

    nb_fact_scenario = 0

    for _, row in scenarios.iterrows():

        for famille in FAMILLES:

            proba_col = (
                "proba_modele_"
                + famille.lower()
            )

            if proba_col not in scenarios.columns:
                continue

            proba = sql_value(
                row[
                    proba_col
                ]
            )

            est_predite = (
                row["famille_predite"]
                == famille
            )

            cursor.execute(
                """
                INSERT INTO dwh.fact_scenario
                (
                    commune_sk,
                    temps_sk,
                    famille_sk,
                    horizon,
                    score_modele,
                    est_famille_predite
                )
                VALUES
                (
                    %s, %s, %s,
                    %s, %s, %s
                )
                """,
                (
                    commune_sk[
                        row["code_insee"]
                    ],
                    temps_sk[
                        int(
                            row[
                                "annee_scenario"
                            ]
                        )
                    ],
                    famille_sk[
                        famille
                    ],
                    row["horizon"],
                    proba,
                    est_predite,
                ),
            )

            nb_fact_scenario += 1


    print(
        "Lignes fact_scenario :",
        nb_fact_scenario,
    )


    # ========================================================
    # COMMIT
    # ========================================================

    conn.commit()

    print(
        "\nChargement DWH terminé avec succès."
    )


except Exception:

    conn.rollback()

    print(
        "\nERREUR : transaction annulée."
    )

    raise


finally:

    cursor.close()
    conn.close()