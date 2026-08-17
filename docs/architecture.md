# Architecture technique — Electio-Analytics

## 1. Objectif du document

Ce document décrit l’architecture technique réellement mise en œuvre dans le POC **Electio-Analytics**.

L’architecture couvre :

- la collecte des données ;
- le stockage des fichiers bruts ;
- les transformations Python ;
- les contrôles de qualité ;
- la constitution du dataset analytique ;
- le chargement dans PostgreSQL ;
- l’organisation du DWH ;
- les marts destinés à Power BI ;
- la branche Machine Learning ;
- la production des scénarios N+1, N+2 et N+3.

L’objectif est de garantir une architecture **traçable, reproductible, compréhensible et évolutive**.

---

# 2. Vue d’ensemble

Le flux principal est organisé en plusieurs couches :

```text
Sources publiques
      ↓
RAW
      ↓
ETL Python / Pandas
      ↓
Staging / Processed
      ↓
PostgreSQL
      ↓
DWH
      ↓
Marts
      ↓
Power BI
```

Une branche Machine Learning exploite les données préparées :

```text
Processed
   ↓
Feature engineering
   ↓
Entraînement / évaluation
   ↓
Modèles
   ↓
Scénarios N+1 / N+2 / N+3
   ↓
DWH / Marts / Power BI
```

---

# 3. Schéma d’architecture global

```mermaid
flowchart TD

    A[Sources publiques]

    A --> A1[Résultats électoraux]
    A --> A2[INSEE Démographie]
    A --> A3[INSEE Emploi]
    A --> A4[INSEE FiLoSoFi]
    A --> A5[SIDE / établissements]
    A --> A6[RNA Associations]
    A --> A7[SSMSI Sécurité]

    A1 --> B[data/raw]
    A2 --> B
    A3 --> B
    A4 --> B
    A5 --> B
    A6 --> B
    A7 --> B

    B --> C[ETL Python / Pandas]

    C --> C1[Nettoyage]
    C --> C2[Harmonisation géographique]
    C --> C3[Harmonisation politique]
    C --> C4[Alignement temporel]
    C --> C5[Contrôles qualité]

    C1 --> D[data/processed]
    C2 --> D
    C3 --> D
    C4 --> D
    C5 --> D

    D --> E[PostgreSQL]

    E --> F[DWH]
    F --> F1[Dimensions]
    F --> F2[Tables de faits]

    F --> G[Marts décisionnels]

    G --> H[Power BI]

    D --> I[Machine Learning]
    I --> I1[Modèle structurel A]
    I --> I2[Modèle historique H]
    I --> I3[Modèle enrichi B]

    I1 --> J[Évaluation]
    I2 --> J
    I3 --> J

    J --> K[Scénarios N+1 / N+2 / N+3]
    K --> E
    K --> H
```

---

# 4. Couche Sources

Les principales sources utilisées sont :

| Domaine | Source |
|---|---|
| Élections | Données électorales publiques |
| Démographie | INSEE |
| Emploi | INSEE |
| Revenus / pauvreté | INSEE FiLoSoFi |
| Activité économique | SIDE / données publiques d’établissements |
| Vie associative | Répertoire National des Associations |
| Sécurité | SSMSI |

Les données sont collectées dans leur format source avant transformation.

---

# 5. Couche RAW

Les fichiers bruts sont stockés sous :

```text
data/raw/
```

Organisation principale :

```text
data/raw/
├── elections/
├── insee/
├── securite/
└── associations/
```

Principes :

- conservation du fichier source ;
- absence de modification manuelle du RAW ;
- traçabilité entre la source et les données transformées ;
- possibilité de rejouer les traitements à partir des données d’origine.

Exemples :

```text
data/raw/elections/general_results.parquet
data/raw/elections/candidats_results.parquet
data/raw/associations/rna_waldec_20260801_dpt_33.csv
```

---

# 6. Couche Référentiels

Les mappings et référentiels nécessaires aux transformations sont conservés dans :

```text
data/reference/
```

Exemple principal :

```text
data/reference/candidate_mapping.csv
```

Ce fichier permet de conserver :

- le candidat issu de la source ;
- la nuance source lorsqu’elle existe ;
- la famille politique analytique harmonisée.

Les référentiels sont séparés des données brutes afin de rendre les règles de transformation explicites.

---

# 7. Couche ETL Python

Les traitements sont réalisés avec Python et Pandas.

Les scripts sont stockés principalement dans :

```text
src/
```

Les principales familles de traitements sont :

## 7.1 Élections

Scripts associés :

```text
src/transform_elections.py
src/extract_election_2012.py
src/build_electoral_dataset.py
src/build_electoral_history.py
src/fix_electoral_ties.py
```

Principaux traitements :

- filtrage du périmètre Gironde ;
- agrégation des bureaux de vote vers les communes ;
- recalcul des scores à partir des voix agrégées ;
- harmonisation des candidats ;
- harmonisation des familles politiques ;
- identification du candidat réellement arrivé en tête ;
- gestion explicite des ex æquo ;
- construction de l’historique électoral N-1.

---

## 7.2 Harmonisation géographique

Les changements administratifs sont traités avant les comparaisons temporelles.

Le projet construit un périmètre stable de :

```text
533 communes
```

Les codes INSEE sont utilisés comme clé de jointure principale.

Les communes dont la stabilité temporelle ne peut pas être garantie sur le périmètre étudié sont exclues du périmètre analytique final.

---

## 7.3 Données socio-économiques

Les traitements portent notamment sur :

- démographie ;
- emploi ;
- niveau de vie ;
- pauvreté ;
- établissements ;
- associations ;
- sécurité.

Les variables sont harmonisées au niveau communal.

Les indicateurs dérivés sont calculés dans la couche de transformation.

Exemples :

```text
log_population
etablissements_pour_1000_habitants
creations_associations_5ans_pour_1000_habitants
```

---

# 8. Alignement temporel

Une règle de non-fuite temporelle est appliquée :

```text
Indicateurs 2016 → Election 2017
Indicateurs 2021 → Election 2022
```

Les données utilisées pour expliquer ou prédire une élection sont donc antérieures au scrutin concerné.

Pour la vie associative :

```text
Créations 2012-2016 → Election 2017
Créations 2017-2021 → Election 2022
```

---

# 9. Contrôles qualité

Les contrôles portent notamment sur :

- unicité des codes INSEE ;
- cohérence des agrégations électorales ;
- cohérence des scores ;
- couverture des indicateurs ;
- valeurs manquantes ;
- évolutions géographiques ;
- doublons ;
- ex æquo ;
- cohérence temporelle ;
- non-remplacement des données non diffusées par zéro.

Les résultats de qualité sont notamment exportés dans :

```text
outputs/data_quality_analytic.csv
outputs/audit_targets_tie_aware.csv
```

Les valeurs secrètes ou non diffusées restent manquantes.

---

# 10. Couche Processed

Les jeux de données nettoyés sont stockés dans :

```text
data/processed/
```

Principaux fichiers :

```text
electio_analytics_communes.parquet
electio_analytics_communes.csv

ml_structurel.parquet
ml_structurel.csv

electoral_history_features.parquet
electoral_history_features.csv
```

Cette couche constitue l’interface entre :

- les traitements ETL ;
- le Machine Learning ;
- le chargement PostgreSQL.

---

# 11. PostgreSQL

La base décisionnelle est déployée dans PostgreSQL 16.

Configuration du POC :

```text
SGBD : PostgreSQL 16
Base : electio_analytics
Conteneur : electio_postgres
Port hôte : 5433
```

PostgreSQL est exécuté via Docker.

Le projet utilise plusieurs schémas :

```text
dwh
mart
staging
public
```

---

# 12. Architecture du DWH

Le DWH adopte une organisation décisionnelle de type **étoile / constellation de faits**.

## 12.1 Dimensions

```text
dwh.dim_commune
dwh.dim_temps
dwh.dim_indicateur
dwh.dim_famille_politique
```

## 12.2 Tables de faits

```text
dwh.fact_indicateur
dwh.fact_election
dwh.fact_scenario
```

---

# 13. Schéma logique du DWH

```mermaid
flowchart LR

    DC[dim_commune]
    DT[dim_temps]
    DI[dim_indicateur]
    DF[dim_famille_politique]

    FI[fact_indicateur]
    FE[fact_election]
    FS[fact_scenario]

    DC --> FI
    DT --> FI
    DI --> FI

    DC --> FE
    DT --> FE
    DF --> FE

    DC --> FS
    DT --> FS
    DF --> FS
```

---

# 14. Grain des tables de faits

## 14.1 `fact_indicateur`

Grain :

```text
1 commune
× 1 indicateur
× 1 année de référence
```

Cette table stocke les mesures socio-économiques.

---

## 14.2 `fact_election`

Grain :

```text
1 commune
× 1 élection
× 1 famille politique
```

Cette table stocke notamment les scores électoraux harmonisés.

---

## 14.3 `fact_scenario`

Grain :

```text
1 commune
× 1 horizon
× 1 famille politique prédite
```

Cette table stocke les probabilités produites par le moteur de scénarios.

---

# 15. Volumétrie du DWH

Après chargement du périmètre stable :

```text
dim_commune      : 533 lignes
fact_indicateur  : 15 990 lignes
fact_election    : 7 995 lignes
fact_scenario    : 6 396 lignes
```

Ces volumes correspondent à un POC de taille maîtrisée tout en permettant une analyse territoriale détaillée.

---

# 16. Marts décisionnels

Les marts exposent des vues simplifiées destinées aux usages BI.

Principales vues :

```text
mart.v_indicateurs_communes
mart.v_elections_communes
mart.v_scenarios_communes
mart.v_powerbi_electoral
mart.v_scenarios_resume
```

## 16.1 Rôle des marts

Les marts permettent de :

- simplifier les jointures Power BI ;
- exposer un grain métier clair ;
- éviter de placer les règles principales de transformation dans Power BI ;
- centraliser les calculs réutilisables ;
- sécuriser l’accès aux tables techniques du DWH.

---

# 17. Power BI

Power BI se connecte à PostgreSQL sur :

```text
Serveur : localhost:5433
Base : electio_analytics
Mode : Import
```

Les principales tables chargées sont :

```text
dwh.dim_commune
mart.v_powerbi_electoral
mart.v_scenarios_communes
```

Des tables complémentaires sont utilisées pour :

- les corrélations ;
- les performances des modèles ;
- les visualisations spécifiques.

---

# 18. Modèle Power BI

Le modèle principal repose sur la dimension commune :

```text
Communes[code_insee] 1 → * Electoral[code_insee]

Communes[code_insee] 1 → * Scenarios[code_insee]
```

Les relations sont à sens unique depuis la dimension `Communes`.

Il n’existe pas de relation directe entre `Electoral` et `Scenarios`.

Cette structure limite les ambiguïtés de filtrage.

---

# 19. Pages Power BI

Le dashboard comprend cinq pages principales :

```text
01 - Vue exécutive
02 - Analyse socio-économique
03 - Analyse électorale
04 - Scénarios & performance ML
05 - Corrélations / Heatmap
```

Chaque page répond à un objectif métier distinct.

---

# 20. Architecture Machine Learning

La branche ML utilise les datasets préparés par le pipeline.

```mermaid
flowchart TD

    A[data/processed]
    A --> B[Construction des features]

    B --> C1[Modèle A - Structurel]
    B --> C2[Modèle H - Historique]
    B --> C3[Modèle B - Enrichi]

    C1 --> D[Evaluation 2022]
    C2 --> D
    C3 --> D

    D --> E[Accuracy]
    D --> F[Balanced Accuracy]
    D --> G[Macro-F1]
    D --> H[Weighted-F1]

    D --> I[Comparaison avec baselines]

    B --> J[Moteur de scénarios]
    J --> K[N+1]
    J --> L[N+2]
    J --> M[N+3]
```

---

# 21. Séparation des rôles des modèles

Le projet distingue plusieurs objectifs :

## 21.1 Modèle structurel A

Objectif :

- étudier l’apport des variables socio-économiques.

Variables principales :

```text
log_population
part_15_29_ans
part_60_plus
taux_chomage
niveau_vie_median
etablissements_pour_1000_habitants
creations_associations_5ans_pour_1000_habitants
```

---

## 21.2 Modèle historique H

Objectif :

- mesurer le pouvoir prédictif de l’historique électoral.

Il constitue le meilleur modèle supervisé appris en Accuracy sur le test temporel final.

---

## 21.3 Modèle enrichi B

Objectif :

- combiner les variables socio-économiques et l’historique électoral.

Une version enrichie est utilisée comme moteur de scénarios afin que les projections socio-économiques puissent faire évoluer les résultats entre N+1 et N+3.

---

# 22. Scénarios prospectifs

Les scénarios partent du dernier scrutin de référence disponible dans le POC :

```text
2022
```

Les variables socio-économiques sont projetées à partir de leur évolution passée.

Trois horizons sont produits :

```text
N+1
N+2
N+3
```

Les résultats sont stockés dans :

```text
outputs/scenarios/
```

puis chargés dans le DWH et restitués dans Power BI.

Les scénarios sont des **simulations de sensibilité** et non des probabilités garanties d’un futur résultat électoral.

---

# 23. Sorties Machine Learning

Les résultats sont stockés notamment dans :

```text
outputs/ml/final/
models/final/
```

Exemples :

```text
comparaison_finale_modeles.csv
ablation_historique_socio.csv
confusion_logistique_historique_H.png
```

Les modèles sérialisés sont conservés dans :

```text
models/final/
```

---

# 24. Sécurité et configuration

Dans le POC local, PostgreSQL fonctionne dans un environnement Docker.

Pour une industrialisation, l’architecture devra appliquer les règles suivantes :

- identifiants stockés dans des variables d’environnement ;
- fichier `.env` non versionné ;
- fichier `.env.example` sans secret ;
- principe du moindre privilège ;
- chiffrement TLS pour les connexions distantes ;
- sauvegardes PostgreSQL ;
- journalisation des traitements ;
- contrôle des accès aux données ;
- séparation des comptes techniques et utilisateurs BI.

---

# 25. RGPD et minimisation

Le DWH analytique fonctionne au niveau **communal**.

Le projet ne cherche pas à stocker ou prédire le comportement électoral d’un individu.

Pour les sources susceptibles de contenir des informations nominatives, notamment certains référentiels administratifs :

- seules les informations nécessaires aux agrégations territoriales sont conservées ;
- aucune donnée nominative n’est intégrée dans le dataset analytique final ;
- le principe de minimisation est appliqué.

---

# 26. Reproductibilité

L’architecture doit permettre de rejouer les étapes suivantes :

```text
1. récupération / présence des sources RAW
2. transformation Python
3. contrôles qualité
4. génération des datasets processed
5. entraînement et évaluation ML
6. génération des scénarios
7. chargement PostgreSQL
8. création des marts
9. rafraîchissement Power BI
```

Une étape d’orchestration globale pourra être exposée via :

```text
src/run_pipeline.py
```

afin de réduire les opérations manuelles.

---

# 27. Arborescence logique du projet

```text
BLOC3_ELECTIO_ANALYTICS/
│
├── data/
│   ├── raw/
│   ├── staging/
│   ├── processed/
│   └── reference/
│
├── database/
│   └── sql/
│
├── docs/
│   ├── cadrage.md
│   ├── sources.md
│   └── architecture.md
│
├── models/
│   └── final/
│
├── notebooks/
│
├── outputs/
│   ├── eda/
│   ├── ml/
│   └── scenarios/
│
├── powerbi/
│
├── rapport/
│
├── soutenance/
│
├── src/
│
├── docker-compose.yml
└── requirements.txt
```

---

# 28. Principes d’architecture retenus

Les principaux choix d’architecture sont :

1. **séparer les données brutes des données transformées** ;
2. **centraliser les règles métier dans les traitements Python et le DWH** ;
3. **éviter de faire de Power BI l’outil principal de nettoyage** ;
4. **utiliser le code INSEE comme référentiel géographique commun** ;
5. **séparer dimensions et faits dans PostgreSQL** ;
6. **exposer des marts adaptés aux besoins BI** ;
7. **réutiliser le même socle de données pour l’EDA, le ML et la BI** ;
8. **garantir la traçabilité entre source, transformation et restitution** ;
9. **séparer les modèles explicatifs, prédictifs et de scénarios** ;
10. **documenter les limites et hypothèses de chaque couche**.

---

# 29. Conclusion

L’architecture du POC Electio-Analytics permet de couvrir l’ensemble du cycle de la donnée :

```text
Collecte
→ Stockage RAW
→ Transformation
→ Contrôle qualité
→ Entrepôt décisionnel
→ Machine Learning
→ Scénarios
→ Restitution Power BI
```

Elle répond à l’objectif d’un POC décisionnel reproductible tout en préparant une évolution ultérieure vers une architecture industrialisée.
