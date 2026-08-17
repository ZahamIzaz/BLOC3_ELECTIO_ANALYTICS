# Sources de données — Electio-Analytics

## 1. Objectif du document

Ce document recense les sources de données utilisées dans le POC **Electio-Analytics**, leur rôle dans le projet, leur granularité, leur période de référence, les principales variables exploitées et les limites de qualité identifiées.

L’objectif est d’assurer la **traçabilité** des données depuis les fichiers bruts jusqu’aux jeux de données analytiques, au DWH PostgreSQL, aux modèles de Machine Learning et aux visualisations Power BI.

---

## 2. Principes de gestion des sources

Les règles suivantes sont appliquées dans le projet :

- les fichiers bruts sont conservés dans `data/raw/` ;
- les fichiers RAW ne sont pas modifiés manuellement ;
- les transformations sont réalisées par des scripts Python ;
- les données sont harmonisées au niveau communal à partir du code INSEE ;
- les valeurs absentes, non diffusées ou couvertes par le secret statistique ne sont pas remplacées arbitrairement par zéro ;
- les variables utilisées pour expliquer une élection sont antérieures au scrutin afin de limiter les fuites de données ;
- les sources électorales, socio-économiques et territoriales restent identifiables dans les traitements et la documentation.

---

## 3. Vue synthétique des sources

| Domaine | Organisme / source | Périodes principales | Granularité source | Usage principal |
|---|---|---:|---|---|
| Résultats électoraux | Données publiques électorales / Ministère de l’Intérieur | 2012, 2017, 2022 | Bureau de vote / commune | Cible, scores politiques, historique |
| Démographie | INSEE | 2016, 2021 | Commune | EDA + ML |
| Emploi | INSEE | 2016, 2021 | Commune | EDA + ML |
| Revenus / pauvreté | INSEE FiLoSoFi | 2016, 2021 | Commune | EDA + ML partiel |
| Activité économique | SIDE / données publiques d’établissements | 2016, 2021 | Commune | EDA + ML |
| Vie associative | Répertoire National des Associations (RNA) | fenêtres 2012-2016 et 2017-2021 | Association / commune | EDA + ML |
| Sécurité | SSMSI | disponibilité à partir d’environ 2016 | Commune / géographie diffusée | EDA principalement |
| Référentiel géographique | Codes INSEE communaux / référentiel administratif | période du projet | Commune | Harmonisation temporelle |

---

# 4. Résultats électoraux

## 4.1 Source

Les résultats électoraux proviennent de jeux de données publics relatifs aux élections françaises.

Fichiers bruts principaux utilisés dans le projet :

```text
data/raw/elections/general_results.parquet
data/raw/elections/candidats_results.parquet
```

Une extraction spécifique est également réalisée pour l’élection présidentielle de 2012.

## 4.2 Scrutin retenu

Le POC se limite à un scrutin comparable dans le temps :

- élection présidentielle ;
- premier tour ;
- années 2012, 2017 et 2022.

Rôle des élections :

- **2012** : historique électoral N-1 pour les observations 2017 ;
- **2017** : période principale d’apprentissage ;
- **2022** : période de test temporel.

## 4.3 Variables exploitées

Principales informations utilisées :

- code INSEE ;
- commune ;
- candidat ;
- nuance / étiquette disponible dans la source ;
- nombre de voix ;
- suffrages exprimés ;
- score en pourcentage ;
- candidat arrivé en tête ;
- famille politique harmonisée.

## 4.4 Traitements spécifiques

Les données disponibles au niveau bureau de vote sont agrégées au niveau communal.

Les ratios électoraux sont **recalculés après agrégation** à partir des volumes de voix et ne sont pas obtenus par simple moyenne des pourcentages des bureaux.

Les candidats sont harmonisés dans les familles analytiques suivantes :

```text
GAUCHE_ECOLOGISTE
CENTRE
DROITE
EXTREME_DROITE
AUTRES
```

Le mapping analytique est conservé dans :

```text
data/reference/candidate_mapping.csv
```

## 4.5 Gestion des ex æquo

La famille gagnante correspond à la famille du **candidat réellement arrivé en tête** dans la commune.

Lorsqu’un ex æquo implique des candidats appartenant à plusieurs familles politiques différentes :

- aucun gagnant arbitraire n’est créé ;
- `target_famille_gagnante` reste manquant ;
- `target_statut` indique un ex æquo inter-familles ;
- l’observation n’est pas utilisée pour l’évaluation supervisée.

---

# 5. Démographie

## 5.1 Source

Source principale : **INSEE**.

Périodes retenues :

- 2016 ;
- 2021.

Granularité :

- commune.

## 5.2 Variables exploitées

```text
population
part_15_29_ans
part_60_plus
```

Une transformation logarithmique de la population est également calculée pour le modèle :

```text
log_population
```

## 5.3 Usage

Les données démographiques sont utilisées pour :

- l’analyse exploratoire ;
- les corrélations ;
- le modèle structurel ;
- les scénarios prospectifs.

## 5.4 Qualité

Après harmonisation géographique, les variables démographiques principales disposent d’une couverture suffisante sur le périmètre analytique stable.

---

# 6. Emploi

## 6.1 Source

Source : **INSEE**.

Périodes :

- 2016 ;
- 2021.

Granularité :

- commune.

## 6.2 Variables exploitées

```text
taux_chomage
taux_emploi
```

## 6.3 Usage

Les deux variables sont utilisées dans l’EDA.

Pour le modèle structurel principal, `taux_emploi` est retiré afin de limiter la redondance entre variables.

Une forte relation inverse a été observée entre :

```text
taux_chomage
taux_emploi
```

Le modèle structurel conserve donc principalement :

```text
taux_chomage
```

---

# 7. Revenus et pauvreté

## 7.1 Source

Source : **INSEE FiLoSoFi**.

Périodes :

- 2016 ;
- 2021.

## 7.2 Variables exploitées

```text
niveau_vie_median
taux_pauvrete
```

Les libellés diffèrent selon les millésimes des fichiers sources et sont harmonisés lors de la transformation.

## 7.3 Niveau de vie médian

Le niveau de vie médian présente une couverture suffisante pour être utilisé dans le modèle principal.

Lorsque des valeurs sont manquantes dans le dataset ML, l’imputation est réalisée **à partir du jeu d’entraînement uniquement**, par médiane, dans le pipeline scikit-learn.

## 7.4 Taux de pauvreté

Le taux de pauvreté est beaucoup moins diffusé sur les petites communes.

La proportion de valeurs manquantes est trop importante pour en faire une variable fiable du modèle principal.

La variable est donc principalement conservée à des fins :

- d’audit ;
- d’analyse exploratoire ;
- de documentation de la qualité des données.

Une valeur non diffusée n’est jamais remplacée par zéro.

---

# 8. Activité économique

## 8.1 Source

Source : données publiques relatives aux établissements économiques, exploitées à partir des jeux disponibles de type **SIDE / stock d’établissements**.

Périodes utilisées :

- 2016 ;
- 2021.

Granularité finale :

- commune.

## 8.2 Variables

```text
nombre_etablissements
etablissements_pour_1000_habitants
```

La variable normalisée par population est privilégiée dans le modèle :

```text
etablissements_pour_1000_habitants
```

Elle permet de comparer des communes de tailles très différentes.

## 8.3 Usage

- analyse exploratoire ;
- corrélations ;
- modèle structurel ;
- scénarios.

---

# 9. Vie associative

## 9.1 Source

Source : **Répertoire National des Associations (RNA)**.

Fichier brut utilisé dans le projet :

```text
data/raw/associations/rna_waldec_20260801_dpt_33.csv
```

## 9.2 Choix méthodologique

Le stock actuel d’associations n’est pas utilisé directement comme indicateur historique, car il introduirait un biais lié à la survie des associations.

Le POC utilise donc le nombre de **créations d’associations sur les cinq années précédant l’élection**.

Fenêtres utilisées :

```text
2012-2016 → élection 2017
2017-2021 → élection 2022
```

## 9.3 Variables

```text
creations_associations_5ans
creations_associations_5ans_pour_1000_habitants
```

La variable normalisée par population est retenue dans le modèle structurel.

## 9.4 Limites

Le RNA est un référentiel administratif vivant.

L’adresse actuellement enregistrée pour une association peut différer de son implantation historique au moment de sa création.

Cette limite est documentée dans l’interprétation de l’indicateur.

---

# 10. Sécurité

## 10.1 Source

Source : **SSMSI** — données publiques relatives aux crimes et délits enregistrés.

Les fichiers disponibles ont été audités pour la Gironde à l’échelle communale lorsque la diffusion le permet.

## 10.2 Indicateurs étudiés

Plusieurs indicateurs ont été audités.

Les principaux indicateurs conservés pour l’analyse exploratoire sont notamment :

```text
degradations
vols_sans_violence
cambriolages
```

## 10.3 Limites de couverture

La diffusion statistique n’est pas complète pour toutes les communes.

Selon les indicateurs, une part importante du périmètre ne dispose pas de valeur publiée.

Les absences peuvent résulter :

- d’un niveau d’effectif insuffisant ;
- de règles de diffusion ;
- de changements méthodologiques ;
- de l’absence de donnée exploitable pour la période considérée.

## 10.4 Décision de modélisation

Les variables de sécurité ne sont pas utilisées dans le **modèle structurel principal** en raison :

- de leur couverture incomplète ;
- d’une forte proportion de valeurs manquantes ;
- de distributions parfois très concentrées autour de faibles valeurs ;
- du risque de transformer artificiellement une non-diffusion en absence de faits.

Elles restent cependant présentes dans l’EDA et dans la documentation, car la sécurité fait partie des dimensions métier demandées.

---

# 11. Référentiel géographique

## 11.1 Clé principale

La clé géographique principale est :

```text
code_insee
```

La commune constitue le grain analytique commun aux différentes sources après transformation.

## 11.2 Harmonisation temporelle

Les périmètres communaux ont évolué entre 2012, 2017, 2022 et les référentiels administratifs actuels.

Les fusions historiques sont traitées avant l’agrégation et les comparaisons.

Le périmètre analytique stable final comprend :

```text
533 communes
```

Les codes :

```text
33008
33409
```

sont exclus du périmètre stable afin d’éviter une rupture de comparabilité temporelle liée aux évolutions administratives.

---

# 12. Alignement temporel des sources socio-économiques

Pour limiter le risque de fuite de données, les indicateurs sont associés à une élection uniquement lorsqu’ils sont antérieurs au scrutin.

Alignement retenu :

| Année des indicateurs | Élection expliquée |
|---:|---:|
| 2016 | Présidentielle 2017 |
| 2021 | Présidentielle 2022 |

Cette règle s’applique notamment aux variables :

- démographiques ;
- emploi ;
- revenus ;
- activité économique.

Pour la vie associative, une fenêtre historique de cinq ans précédant l’élection est utilisée.

---

# 13. Utilisation des sources par couche

## 13.1 RAW

Les données originales sont conservées dans :

```text
data/raw/
```

Exemples :

```text
data/raw/elections/
data/raw/insee/
data/raw/securite/
data/raw/associations/
```

## 13.2 Références

Les mappings et référentiels internes sont stockés dans :

```text
data/reference/
```

Exemple :

```text
candidate_mapping.csv
```

## 13.3 Processed

Les données nettoyées et harmonisées sont stockées dans :

```text
data/processed/
```

Jeux principaux :

```text
electio_analytics_communes.parquet
electio_analytics_communes.csv

ml_structurel.parquet
ml_structurel.csv

electoral_history_features.parquet
electoral_history_features.csv
```

## 13.4 DWH

Les données structurées sont ensuite chargées dans PostgreSQL :

```text
dwh.dim_commune
dwh.dim_temps
dwh.dim_indicateur
dwh.dim_famille_politique

dwh.fact_indicateur
dwh.fact_election
dwh.fact_scenario
```

Les vues métier sont exposées dans le schéma :

```text
mart
```

---

# 14. Matrice d’utilisation des variables

| Variable | Source | EDA | ML structurel | Scénarios | Remarque |
|---|---|:---:|:---:|:---:|---|
| `log_population` | INSEE | Oui | Oui | Oui | transformation de population |
| `part_15_29_ans` | INSEE | Oui | Oui | Oui | part de population |
| `part_60_plus` | INSEE | Oui | Oui | Oui | part de population |
| `taux_chomage` | INSEE | Oui | Oui | Oui | variable emploi principale |
| `taux_emploi` | INSEE | Oui | Non | Non principal | redondance avec chômage |
| `niveau_vie_median` | FiLoSoFi | Oui | Oui | Oui | imputation train si nécessaire |
| `taux_pauvrete` | FiLoSoFi | Oui | Non | Non | couverture insuffisante |
| `etablissements_pour_1000_habitants` | SIDE / établissements | Oui | Oui | Oui | densité économique |
| `creations_associations_5ans_pour_1000_habitants` | RNA | Oui | Oui | Oui | créations sur fenêtre historique |
| indicateurs sécurité | SSMSI | Oui | Non principal | Non | diffusion incomplète |
| scores électoraux N-1 | résultats électoraux | Oui | Modèles H/B | Oui | historique électoral |

---

# 15. Points de vigilance

Les principales limites liées aux sources sont :

- changement de géographie communale dans le temps ;
- évolution des formats et noms de colonnes entre millésimes ;
- secret statistique ou non-diffusion ;
- couverture incomplète de certaines variables ;
- différences de temporalité entre sources ;
- changements possibles de méthodes statistiques ;
- risque d’erreur écologique lors de l’interprétation de données agrégées ;
- impossibilité de déduire un comportement individuel à partir de résultats communaux.

---

# 16. Traçabilité

La traçabilité du POC repose sur :

```text
Source officielle
→ fichier RAW
→ script de transformation
→ dataset processed
→ chargement DWH
→ mart
→ Power BI / Machine Learning
```

Les transformations ne doivent pas modifier les fichiers RAW d’origine.

Toute variable utilisée dans le modèle ou dans le dashboard doit pouvoir être reliée à :

- une source identifiée ;
- une période ;
- une granularité ;
- une règle de transformation ;
- une utilisation clairement documentée.
