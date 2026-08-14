-- ==========================================================
-- ELECTIO-ANALYTICS
-- MARTS POWER BI
-- ==========================================================


-- ==========================================================
-- 1. MART ELECTIONS
--
-- Grain :
-- 1 ligne = 1 commune x 1 élection
-- ==========================================================

CREATE OR REPLACE VIEW mart.v_elections_communes AS

SELECT
    c.code_insee,
    c.libelle_commune,

    t.annee AS annee_election,

    e.id_election,

    MAX(
        CASE
            WHEN fp.code_famille = 'GAUCHE_ECOLOGISTE'
            THEN e.score_pct
        END
    ) AS score_gauche_ecologiste,

    MAX(
        CASE
            WHEN fp.code_famille = 'CENTRE'
            THEN e.score_pct
        END
    ) AS score_centre,

    MAX(
        CASE
            WHEN fp.code_famille = 'DROITE'
            THEN e.score_pct
        END
    ) AS score_droite,

    MAX(
        CASE
            WHEN fp.code_famille = 'EXTREME_DROITE'
            THEN e.score_pct
        END
    ) AS score_extreme_droite,

    MAX(
        CASE
            WHEN fp.code_famille = 'AUTRES'
            THEN e.score_pct
        END
    ) AS score_autres,

    MAX(
        CASE
            WHEN e.famille_gagnante
            THEN fp.code_famille
        END
    ) AS famille_gagnante,

    MAX(
        CASE
            WHEN e.famille_gagnante
            THEN e.score_pct
        END
    ) AS score_famille_gagnante,

    BOOL_OR(
        e.target_ambigu
    ) AS target_ambigu

FROM dwh.fact_election e

JOIN dwh.dim_commune c
    ON c.commune_sk = e.commune_sk

JOIN dwh.dim_temps t
    ON t.temps_sk = e.temps_sk

JOIN dwh.dim_famille_politique fp
    ON fp.famille_sk = e.famille_sk

GROUP BY
    c.code_insee,
    c.libelle_commune,
    t.annee,
    e.id_election;

-- ==========================================================
-- 2. MART SCENARIOS
--
-- Grain :
-- 1 ligne = 1 commune x 1 horizon
-- ==========================================================

CREATE OR REPLACE VIEW mart.v_scenarios_communes AS

SELECT
    c.code_insee,
    c.libelle_commune,

    t.annee AS annee_scenario,

    s.horizon,

    MAX(
        CASE
            WHEN fp.code_famille = 'GAUCHE_ECOLOGISTE'
            THEN s.score_modele
        END
    ) AS proba_gauche_ecologiste,

    MAX(
        CASE
            WHEN fp.code_famille = 'CENTRE'
            THEN s.score_modele
        END
    ) AS proba_centre,

    MAX(
        CASE
            WHEN fp.code_famille = 'DROITE'
            THEN s.score_modele
        END
    ) AS proba_droite,

    MAX(
        CASE
            WHEN fp.code_famille = 'EXTREME_DROITE'
            THEN s.score_modele
        END
    ) AS proba_extreme_droite,

    MAX(
        CASE
            WHEN fp.code_famille = 'AUTRES'
            THEN s.score_modele
        END
    ) AS proba_autres,

    MAX(
        CASE
            WHEN s.est_famille_predite
            THEN fp.code_famille
        END
    ) AS famille_predite,

    MAX(
        CASE
            WHEN s.est_famille_predite
            THEN s.score_modele
        END
    ) AS confiance_modele

FROM dwh.fact_scenario s

JOIN dwh.dim_commune c
    ON c.commune_sk = s.commune_sk

JOIN dwh.dim_temps t
    ON t.temps_sk = s.temps_sk

JOIN dwh.dim_famille_politique fp
    ON fp.famille_sk = s.famille_sk

GROUP BY
    c.code_insee,
    c.libelle_commune,
    t.annee,
    s.horizon;

-- ==========================================================
-- 3. MART POWER BI ELECTORAL + INDICATEURS
--
-- 2017 utilise les indicateurs 2016
-- 2022 utilise les indicateurs 2021
--
-- Grain :
-- 1 ligne = 1 commune x 1 élection
-- ==========================================================

CREATE OR REPLACE VIEW mart.v_powerbi_electoral AS

SELECT
    e.code_insee,
    e.libelle_commune,

    e.annee_election,

    CASE
        WHEN e.annee_election = 2017 THEN 2016
        WHEN e.annee_election = 2022 THEN 2021
        ELSE NULL
    END AS annee_indicateurs,

    e.id_election,

    e.famille_gagnante,
    e.score_famille_gagnante,
    e.target_ambigu,

    e.score_gauche_ecologiste,
    e.score_centre,
    e.score_droite,
    e.score_extreme_droite,
    e.score_autres,

    i.population,
    i.part_15_29_ans,
    i.part_60_plus,
    i.taux_chomage,
    i.niveau_vie_median,
    i.etablissements_pour_1000_habitants,
    i.creations_associations_5ans_pour_1000_habitants

FROM mart.v_elections_communes e

LEFT JOIN mart.v_indicateurs_communes i

    ON i.code_insee = e.code_insee

    AND i.annee =
        CASE
            WHEN e.annee_election = 2017 THEN 2016
            WHEN e.annee_election = 2022 THEN 2021
            ELSE NULL
        END

WHERE e.annee_election IN
(
    2017,
    2022
);

-- ==========================================================
-- 4. RESUME SCENARIOS
-- ==========================================================

CREATE OR REPLACE VIEW mart.v_scenarios_resume AS

SELECT
    annee_scenario,
    horizon,
    famille_predite,

    COUNT(*) AS nb_communes,

    ROUND(
        COUNT(*) * 100.0
        / SUM(COUNT(*)) OVER (
            PARTITION BY horizon
        ),
        2
    ) AS pct_communes,

    ROUND(
        AVG(confiance_modele)::numeric,
        4
    ) AS confiance_moyenne

FROM mart.v_scenarios_communes

GROUP BY
    annee_scenario,
    horizon,
    famille_predite;