-- ==========================================================
-- ELECTIO-ANALYTICS
-- Data Warehouse PostgreSQL
-- ==========================================================


-- ==========================================================
-- SCHEMAS
-- ==========================================================

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS dwh;
CREATE SCHEMA IF NOT EXISTS mart;


-- ==========================================================
-- DIMENSION COMMUNE
-- ==========================================================

CREATE TABLE IF NOT EXISTS dwh.dim_commune
(
    commune_sk      BIGSERIAL PRIMARY KEY,

    code_insee      VARCHAR(5) NOT NULL UNIQUE,
    libelle_commune VARCHAR(255) NOT NULL,

    departement_code VARCHAR(3) NOT NULL DEFAULT '33',
    departement_nom  VARCHAR(100) NOT NULL DEFAULT 'Gironde',

    geographie_stable BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================================
-- DIMENSION TEMPS
-- ==========================================================

CREATE TABLE IF NOT EXISTS dwh.dim_temps
(
    temps_sk BIGSERIAL PRIMARY KEY,

    annee INTEGER NOT NULL UNIQUE,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================================
-- DIMENSION INDICATEUR
-- ==========================================================

CREATE TABLE IF NOT EXISTS dwh.dim_indicateur
(
    indicateur_sk BIGSERIAL PRIMARY KEY,

    code_indicateur VARCHAR(100) NOT NULL UNIQUE,
    libelle_indicateur VARCHAR(255) NOT NULL,

    categorie VARCHAR(100) NOT NULL,

    unite VARCHAR(100),

    source VARCHAR(100),

    utilisable_ml BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================================
-- DIMENSION FAMILLE POLITIQUE
-- ==========================================================

CREATE TABLE IF NOT EXISTS dwh.dim_famille_politique
(
    famille_sk BIGSERIAL PRIMARY KEY,

    code_famille VARCHAR(50) NOT NULL UNIQUE,
    libelle_famille VARCHAR(100) NOT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================================
-- FACT INDICATEURS
-- ==========================================================

CREATE TABLE IF NOT EXISTS dwh.fact_indicateur
(
    commune_sk BIGINT NOT NULL,
    temps_sk BIGINT NOT NULL,
    indicateur_sk BIGINT NOT NULL,

    valeur NUMERIC,

    est_disponible BOOLEAN NOT NULL DEFAULT TRUE,

    PRIMARY KEY
    (
        commune_sk,
        temps_sk,
        indicateur_sk
    ),

    CONSTRAINT fk_indicateur_commune
        FOREIGN KEY (commune_sk)
        REFERENCES dwh.dim_commune(commune_sk),

    CONSTRAINT fk_indicateur_temps
        FOREIGN KEY (temps_sk)
        REFERENCES dwh.dim_temps(temps_sk),

    CONSTRAINT fk_indicateur_type
        FOREIGN KEY (indicateur_sk)
        REFERENCES dwh.dim_indicateur(indicateur_sk)
);


-- ==========================================================
-- FACT ELECTION
-- ==========================================================

CREATE TABLE IF NOT EXISTS dwh.fact_election
(
    commune_sk BIGINT NOT NULL,
    temps_sk BIGINT NOT NULL,
    famille_sk BIGINT NOT NULL,

    id_election VARCHAR(50) NOT NULL,

    score_pct NUMERIC,

    famille_gagnante BOOLEAN NOT NULL DEFAULT FALSE,

    target_ambigu BOOLEAN NOT NULL DEFAULT FALSE,

    PRIMARY KEY
    (
        commune_sk,
        temps_sk,
        famille_sk
    ),

    CONSTRAINT fk_election_commune
        FOREIGN KEY (commune_sk)
        REFERENCES dwh.dim_commune(commune_sk),

    CONSTRAINT fk_election_temps
        FOREIGN KEY (temps_sk)
        REFERENCES dwh.dim_temps(temps_sk),

    CONSTRAINT fk_election_famille
        FOREIGN KEY (famille_sk)
        REFERENCES dwh.dim_famille_politique(famille_sk)
);


-- ==========================================================
-- FACT SCENARIO
-- ==========================================================

CREATE TABLE IF NOT EXISTS dwh.fact_scenario
(
    scenario_sk BIGSERIAL PRIMARY KEY,

    commune_sk BIGINT NOT NULL,
    temps_sk BIGINT NOT NULL,
    famille_sk BIGINT NOT NULL,

    horizon VARCHAR(10) NOT NULL,

    score_modele NUMERIC,

    est_famille_predite BOOLEAN NOT NULL DEFAULT FALSE,

    CONSTRAINT fk_scenario_commune
        FOREIGN KEY (commune_sk)
        REFERENCES dwh.dim_commune(commune_sk),

    CONSTRAINT fk_scenario_temps
        FOREIGN KEY (temps_sk)
        REFERENCES dwh.dim_temps(temps_sk),

    CONSTRAINT fk_scenario_famille
        FOREIGN KEY (famille_sk)
        REFERENCES dwh.dim_famille_politique(famille_sk)
);


-- ==========================================================
-- INDEX
-- ==========================================================

CREATE INDEX IF NOT EXISTS idx_fact_indicateur_commune
ON dwh.fact_indicateur(commune_sk);

CREATE INDEX IF NOT EXISTS idx_fact_indicateur_temps
ON dwh.fact_indicateur(temps_sk);

CREATE INDEX IF NOT EXISTS idx_fact_election_commune
ON dwh.fact_election(commune_sk);

CREATE INDEX IF NOT EXISTS idx_fact_scenario_commune
ON dwh.fact_scenario(commune_sk);


-- ==========================================================
-- MART : INDICATEURS STRUCTURELS
-- ==========================================================

CREATE OR REPLACE VIEW mart.v_indicateurs_communes AS

SELECT
    c.code_insee,
    c.libelle_commune,
    t.annee,

    MAX(
        CASE
            WHEN i.code_indicateur = 'population'
            THEN f.valeur
        END
    ) AS population,

    MAX(
        CASE
            WHEN i.code_indicateur = 'part_15_29_ans'
            THEN f.valeur
        END
    ) AS part_15_29_ans,

    MAX(
        CASE
            WHEN i.code_indicateur = 'part_60_plus'
            THEN f.valeur
        END
    ) AS part_60_plus,

    MAX(
        CASE
            WHEN i.code_indicateur = 'taux_chomage'
            THEN f.valeur
        END
    ) AS taux_chomage,

    MAX(
        CASE
            WHEN i.code_indicateur = 'niveau_vie_median'
            THEN f.valeur
        END
    ) AS niveau_vie_median,

    MAX(
        CASE
            WHEN i.code_indicateur =
                 'etablissements_pour_1000_habitants'
            THEN f.valeur
        END
    ) AS etablissements_pour_1000_habitants,

    MAX(
        CASE
            WHEN i.code_indicateur =
                 'creations_associations_5ans_pour_1000_habitants'
            THEN f.valeur
        END
    ) AS creations_associations_5ans_pour_1000_habitants

FROM dwh.fact_indicateur f

JOIN dwh.dim_commune c
    ON c.commune_sk = f.commune_sk

JOIN dwh.dim_temps t
    ON t.temps_sk = f.temps_sk

JOIN dwh.dim_indicateur i
    ON i.indicateur_sk = f.indicateur_sk

GROUP BY
    c.code_insee,
    c.libelle_commune,
    t.annee;