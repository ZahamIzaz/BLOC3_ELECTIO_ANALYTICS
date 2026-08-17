# Electio-Analytics — POC Prévision Électorale

> **MSPR Bloc 3 — Big Data & Business Intelligence**
> EPSI — Certification RNCP35584 Expert en Informatique et Système d'Information

---

## Présentation du projet

Electio-Analytics est une start-up spécialisée dans le conseil stratégique pour les campagnes électorales.
Ce projet est une **preuve de concept (POC)** visant à démontrer la faisabilité technique d'une chaîne décisionnelle complète permettant d'analyser les relations entre des caractéristiques territoriales et les résultats électoraux, puis de produire des scénarios prospectifs à moyen terme.

### Périmètre géographique

| Paramètre | Valeur |
|---|---|
| Département | Gironde (33) |
| Granularité | Commune |
| Périmètre stable | 533 communes |
| Exclusions | Codes INSEE 33008 et 33409 (fusions administratives) |

### Périmètre électoral

| Paramètre | Valeur |
|---|---|
| Scrutin | Élection présidentielle — 1er tour |
| Historique | 2012 (features d'ancrage) |
| Entraînement | 2017 |
| Test | 2022 (513 communes comparables) |

---

## Architecture du pipeline

```
Sources publiques (data.gouv.fr / INSEE)
    │
    ▼
data/raw/           ← Données brutes (élections, INSEE, RNA, sécurité)
    │
    ▼  src/extract_*.py + src/transform_*.py
    │
    ▼
data/staging/       ← Données nettoyées par thématique (parquet + CSV)
    │
    ▼  src/build_*.py
    │
    ▼
data/processed/     ← Dataset analytique consolidé
    │
    ├──▶ PostgreSQL DWH (docker-compose)   ← src/load_dwh.py
    │         └── marts décisionnels       ← Power BI
    │
    └──▶ Machine Learning                  ← src/train_*.py + src/compare_models_final.py
              └── Scénarios N+1/N+2/N+3   ← src/build_scenarios_n123.py
```

---

## Structure du dépôt

```
BLOC3_ELECTIO_ANALYTICS/
├── data/
│   ├── raw/                    # Données brutes (non modifiées)
│   │   ├── elections/
│   │   ├── insee/
│   │   ├── associations/
│   │   └── securite/
│   ├── staging/                # Données transformées par source
│   ├── processed/              # Datasets analytiques finaux
│   └── reference/              # Tables de référence (mapping candidats, harmonisation communes)
│
├── src/                        # Scripts Python (ETL + ML)
│   ├── extract_elections.py
│   ├── extract_election_2012.py
│   ├── transform_*.py          # Transformation par source (6 sources)
│   ├── build_electoral_dataset.py
│   ├── build_analytic_dataset.py
│   ├── build_electoral_history.py
│   ├── build_scenarios_n123.py
│   ├── eda_structurel.py
│   ├── train_structural_models.py
│   ├── compare_models_final.py
│   ├── ablation_historique.py
│   ├── load_dwh.py
│   └── audit_*.py / inspect_*.py / fix_*.py
│
├── database/
│   ├── sql/
│   │   ├── 01_schema.sql       # Schéma DWH (dims + facts)
│   │   └── 02_marts_powerbi.sql # Vues métier Power BI
│   └── docker/
│
├── models/                     # Modèles entraînés (.joblib)
│   ├── *.joblib                # Modèles structurels (A)
│   └── final/                  # Modèles finaux (B — enrichis)
│
├── outputs/
│   ├── eda/                    # Visualisations EDA (PNG + CSV)
│   ├── ml/                     # Métriques et matrices de confusion
│   │   └── final/              # Comparaison finale des modèles
│   └── scenarios/              # Prédictions N+1, N+2, N+3
│
├── powerbi/
│   └── BLOC3POWERBI.pbix       # Dashboard Power BI
│
├── docs/
│   └── cadrage.md              # Document de cadrage du POC
│
├── notebooks/                  # Notebooks Jupyter (EDA interactif)
├── rapport/                    # Dossier de synthèse (livrable)
├── soutenance/                 # Support de présentation (livrable)
│
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Sources de données

| Source | Type | Variables principales |
|---|---|---|
| data.gouv.fr — Résultats électoraux | Élections | Scores par candidat, commune, tour |
| INSEE — Démographie | CSV | Population, part 15-29 ans, part 60+ ans |
| INSEE — Emploi | CSV | Taux de chômage, taux d'emploi |
| INSEE — Revenus FiLoSoFi | CSV/XLS | Niveau de vie médian, taux de pauvreté |
| INSEE — Entreprises SIDE | CSV | Établissements pour 1 000 habitants |
| RNA — Associations | CSV | Créations d'associations sur 5 ans pour 1 000 habitants |
| Ministère de l'Intérieur — Sécurité | Parquet | Dégradations, vols, cambriolages |

> Les données socio-économiques sont antérieures aux élections qu'elles expliquent (données 2016 → présidentielle 2017 ; données 2021 → présidentielle 2022) afin d'éviter toute fuite de données.

---

## Variables du modèle structurel

| Variable | Source | Justification |
|---|---|---|
| `log_population` | INSEE Démographie | Taille de la commune |
| `part_15_29_ans` | INSEE Démographie | Jeunesse, mobilisation |
| `part_60_plus` | INSEE Démographie | Séniorité, participation |
| `taux_chomage` | INSEE Emploi | Précarité économique |
| `niveau_vie_median` | INSEE Revenus | Richesse territoriale |
| `etablissements_pour_1000_hab` | INSEE Entreprises | Dynamisme économique |
| `creations_associations_5ans_pour_1000_hab` | RNA | Tissu civique |

> Le taux d'emploi est exclu du modèle en raison de sa forte redondance avec le taux de chômage.

---

## Cible de classification

```
target_famille_gagnante ∈ {GAUCHE_ECOLOGISTE, CENTRE, DROITE, EXTREME_DROITE, AUTRES}
```

Les ex æquo entre familles politiques différentes sont exclus de l'évaluation supervisée.

---

## Résultats des modèles

| Modèle | Accuracy | Balanced Accuracy | Macro-F1 |
|---|---|---|---|
| **rf_enrichi_B** (Random Forest + historique) | **80,3 %** | 49,5 % | 50,8 % |
| persistance_electorale (baseline métier) | 74,7 % | **73,5 %** | **67,1 %** |
| logistique_enrichie_B | 72,3 % | 55,1 % | 54,5 % |
| dummy_majoritaire | 70,2 % | 33,3 % | 27,5 % |
| rf_structurel_A | 47,8 % | 42,4 % | 40,4 % |

> La persistance électorale reste supérieure sur les métriques équilibrées. Ce résultat est en soi une conclusion du POC : avec le volume historique disponible (3 élections), une règle métier simple est difficile à dépasser sur les classes minoritaires.

### Indicateur le plus corrélé

Le **niveau de vie médian** présente les associations les plus fortes (Spearman, 2022) :
- Niveau de vie médian / CENTRE : **+0,519**
- Niveau de vie médian / EXTREME_DROITE : **−0,461**

---

## Scénarios prospectifs (N+1, N+2, N+3)

| Horizon | EXTREME_DROITE | CENTRE | Communes en mutation |
|---|---|---|---|
| N+1 | 81,1 % | 18,0 % | — |
| N+2 | 78,6 % | 20,3 % | — |
| N+3 | 75,4 % | 22,9 % | 30 communes |

> Ces résultats sont des **scénarios de sensibilité**, non des prédictions certaines d'une élection réelle.

---

## Installation et exécution

### Prérequis

- Python 3.10+
- Docker Desktop
- Power BI Desktop (pour visualiser `powerbi/BLOC3POWERBI.pbix`)

### 1. Installer les dépendances Python

```bash
pip install -r requirements.txt
# Dépendances ML non listées (à installer séparément)
pip install scikit-learn joblib seaborn sqlalchemy psycopg2-binary
```

### 2. Lancer la base de données PostgreSQL

```bash
docker-compose up -d
```

La base `electio_analytics` est initialisée automatiquement depuis `database/sql/`.

| Paramètre | Valeur |
|---|---|
| Hôte | localhost |
| Port | 5433 |
| Base | electio_analytics |
| Utilisateur | electio |
| Mot de passe | electio_dev |

### 3. Exécuter le pipeline ETL (ordre recommandé)

```bash
# Extraction
python src/extract_elections.py
python src/extract_election_2012.py

# Transformation par source
python src/transform_elections.py
python src/transform_demographie.py
python src/transform_emploi.py
python src/transform_revenus.py
python src/transform_entreprises.py
python src/transform_associations.py
python src/transform_securite.py

# Construction des datasets
python src/build_electoral_dataset.py
python src/build_electoral_history.py
python src/build_analytic_dataset.py

# Chargement DWH
python src/load_dwh.py
```

### 4. Analyse exploratoire

```bash
python src/eda_structurel.py
# Visualisations générées dans outputs/eda/
```

### 5. Entraînement et comparaison des modèles

```bash
python src/train_structural_models.py
python src/compare_models_final.py
python src/ablation_historique.py
# Résultats dans outputs/ml/final/
```

### 6. Génération des scénarios

```bash
python src/build_scenarios_n123.py
# Résultats dans outputs/scenarios/
```

---

## Entrepôt de données — Schéma DWH

```
dwh.dim_commune          ← Référentiel communes (code INSEE, libellé, département)
dwh.dim_temps            ← Dimension temporelle
dwh.dim_indicateur       ← Référentiel des indicateurs socio-économiques
dwh.dim_famille_politique ← Familles politiques harmonisées

dwh.fact_indicateur      ← Valeurs des indicateurs par commune et période
dwh.fact_election        ← Résultats électoraux par commune et scrutin
dwh.fact_scenario        ← Prédictions N+1 / N+2 / N+3

mart.v_elections_communes ← Vue pivot pour Power BI (scores par famille)
```

---

## Qualité des données

Des audits ont été réalisés et leurs résultats sont disponibles dans `outputs/` :

| Audit | Fichier |
|---|---|
| Cohérence géographique 2012 | `geographie_2012_communes_*.csv` |
| Ex æquo électoraux 2017/2022 | `audit_ties_2017_2022.csv` |
| Couverture sécurité | `securite_couverture_selection.csv` |
| Qualité analytique globale | `data_quality_analytic.csv` |

---

## Limites identifiées

- Faible nombre d'élections indépendantes disponibles (3 scrutins)
- Déséquilibre des classes politiques en Gironde (DROITE/CENTRE sur-représentés)
- Biais écologique : les corrélations observées sont au niveau communal, pas individuel
- Données de sécurité et de pauvreté à couverture partielle
- Probabilités des modèles non calibrées comme probabilités réelles de résultat électoral
- Scénarios dépendants des hypothèses de projection des variables socio-économiques

---

## Livrables

| Livrable | Emplacement | État |
|---|---|---|
| Code Python documenté | `src/` | ✅ 28 scripts |
| Données nettoyées | `data/processed/` | ✅ CSV + Parquet |
| Schéma DWH (SQL) | `database/sql/` | ✅ |
| Visualisations EDA | `outputs/eda/` | ✅ 31 fichiers |
| Modèles ML | `models/final/` | ✅ 4 modèles |
| Scénarios N+1/N+2/N+3 | `outputs/scenarios/` | ✅ |
| Dashboard Power BI | `powerbi/BLOC3POWERBI.pbix` | ✅ |
| Document de cadrage | `docs/cadrage.md` | ✅ |
| Dossier de synthèse | `rapport/` | ⏳ En cours |
| Support de soutenance | `soutenance/` | ⏳ En cours |

---

## Équipe projet

Projet réalisé dans le cadre de la **MSPR Bloc 3** — EPSI M1
Certification Professionnelle Expert en Informatique et Système d'Information — RNCP35584
