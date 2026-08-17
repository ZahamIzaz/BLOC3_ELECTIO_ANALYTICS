Cadrage du POC Electio-Analytics

1. Contexte

Electio-Analytics est une start-up spécialisée dans le conseil stratégique appliqué aux campagnes électorales.
Le besoin métier consiste à évaluer la faisabilité d’une solution capable d’exploiter des données publiques territoriales afin d’analyser les tendances électorales et de produire des scénarios prospectifs à moyen terme.

Le présent projet constitue une preuve de concept (POC). Il ne vise pas à prédire une élection avec certitude, mais à démontrer la faisabilité d’une chaîne décisionnelle complète, traçable et reproductible, depuis les sources de données jusqu’à la restitution BI et aux modèles de Machine Learning.

2. Objectifs du POC

Le POC doit permettre de :

collecter des données électorales et socio-économiques publiques ;

nettoyer, normaliser et harmoniser les données collectées ;

automatiser les traitements d’extraction, de transformation et de chargement ;

stocker les données dans une base structurée et un entrepôt décisionnel ;

analyser les relations entre les indicateurs territoriaux et les résultats électoraux ;

construire et comparer plusieurs modèles supervisés ;

comparer les modèles à des baselines simples ;

produire des scénarios prospectifs à N+1, N+2 et N+3 ;

restituer les résultats dans des visualisations accessibles à un public non technique ;

documenter les choix, limites, règles de qualité et hypothèses du POC.

3. Périmètre géographique

3.1 Zone retenue

Le territoire retenu est le département de la Gironde (33).

La commune constitue la granularité analytique principale du projet.

3.2 Justification

La Gironde a été retenue pour les raisons suivantes :

disponibilité de résultats électoraux historiques à l’échelle communale ;

disponibilité de nombreuses données socio-économiques publiques ;

diversité territoriale importante entre zones urbaines, périurbaines, rurales et littorales ;

volumétrie suffisante pour tester une approche de Machine Learning tout en restant exploitable dans le cadre d’un POC ;

possibilité de produire une restitution cartographique détaillée à l’échelle communale.

3.3 Périmètre géographique stable

Les évolutions administratives des communes sont prises en compte afin de conserver un périmètre comparable dans le temps.

Le périmètre analytique stable retenu comprend 533 communes.

Les codes INSEE 33008 et 33409 sont exclus du périmètre stable en raison d’évolutions administratives empêchant une comparaison temporelle homogène sur toute la période étudiée.

4. Périmètre électoral et temporel

Le scrutin retenu est :

élection présidentielle ;

premier tour.

Les élections exploitées sont :

2012 : constitution de l’historique électoral nécessaire aux variables N-1 ;

2017 : période principale d’apprentissage ;

2022 : période de test temporel.

Ce choix permet de comparer des scrutins de même nature et de limiter les biais liés à la comparaison de systèmes électoraux différents.

5. Indicateurs et sources retenus

Les données exploitées sont issues de sources publiques officielles ou institutionnelles.

5.1 Résultats électoraux

Sources publiques électorales.

Données principales :

résultats par candidat ;

suffrages exprimés ;

scores électoraux ;

candidat arrivé en tête ;

famille politique harmonisée.

5.2 Démographie

Source : INSEE.

Indicateurs :

population ;

part des 15-29 ans ;

part des 60 ans et plus.

5.3 Emploi

Source : INSEE.

Indicateurs :

taux de chômage ;

taux d’emploi.

5.4 Revenus et pauvreté

Source : INSEE FiLoSoFi.

Indicateurs :

niveau de vie médian ;

taux de pauvreté, lorsque la donnée est diffusée.

5.5 Activité économique

Source : données publiques d’entreprises / établissements (SIDE / Sirene selon les jeux utilisés).

Indicateurs :

nombre d’établissements ;

établissements pour 1 000 habitants.

5.6 Vie associative

Source : Répertoire National des Associations (RNA).

Indicateurs :

créations d’associations sur une fenêtre de cinq ans ;

créations d’associations pour 1 000 habitants.

5.7 Sécurité

Source : SSMSI.

Indicateurs analysés selon disponibilité :

dégradations ;

vols sans violence ;

cambriolages.

Les variables insuffisamment diffusées ou trop incomplètes ne sont pas forcées dans le modèle principal.

6. Définition de la cible électorale

La variable cible principale est :

target_famille_gagnante

Elle correspond à la famille politique du candidat réellement arrivé en tête dans une commune.

Les candidats sont harmonisés dans les familles suivantes :

GAUCHE_ECOLOGISTE

CENTRE

DROITE

EXTREME_DROITE

AUTRES

L’harmonisation politique est conservée séparément des libellés et nuances des sources afin de préserver la traçabilité.

7. Règles d’harmonisation principales

7.1 Harmonisation géographique

Les résultats électoraux et indicateurs socio-économiques sont harmonisés sur un référentiel communal stable.

Les fusions et changements de codes INSEE sont traités avant les comparaisons temporelles.

7.2 Gestion des ex æquo

Lorsqu’un ex æquo concerne plusieurs candidats appartenant à des familles politiques différentes, aucun gagnant arbitraire n’est créé.

La cible est alors considérée comme ambiguë et exclue de l’évaluation supervisée.

7.3 Valeurs manquantes et secret statistique

Une donnée non publiée, secrète ou absente n’est jamais remplacée arbitrairement par zéro.

Les valeurs non disponibles restent manquantes et leur traitement dépend de l’usage analytique ou ML.

8. Alignement temporel

Afin de limiter les fuites de données, les variables explicatives socio-économiques doivent être antérieures au scrutin qu’elles servent à expliquer ou prédire.

Alignement retenu :

indicateurs 2016 → élection 2017 ;

indicateurs 2021 → élection 2022.

Aucune information postérieure à une élection n’est utilisée pour entraîner un modèle visant cette même élection.

9. Architecture cible

Le flux cible du POC est le suivant :

Sources publiques
        ↓
Données RAW
        ↓
ETL Python / Pandas
        ↓
Contrôles qualité et harmonisation
        ↓
Données nettoyées / processed
        ↓
PostgreSQL / DWH
        ↓
Marts décisionnels
        ↓
Power BI

En parallèle :
Données préparées → Machine Learning → Modèles → Scénarios N+1 / N+2 / N+3

Principales technologies :

Python ;

Pandas ;

scikit-learn ;

PostgreSQL ;

Docker ;

Power BI ;

formats CSV et Parquet.

10. Critères de réussite du POC

Le POC est considéré comme abouti si :

les sources utilisées sont identifiées et traçables ;

le périmètre géographique est stable et justifié ;

les données sont nettoyées et harmonisées ;

les traitements sont reproductibles ;

une base de données structurée et un entrepôt décisionnel sont opérationnels ;

l’analyse exploratoire inclut des cartes, distributions et analyses de corrélation ;

plusieurs modèles supervisés sont testés et comparés ;

au moins une baseline métier est utilisée ;

l’évaluation repose sur des métriques adaptées au déséquilibre des classes ;

des scénarios à N+1, N+2 et N+3 sont produits ;

les résultats sont restitués dans Power BI ;

les limites, hypothèses et risques d’interprétation sont documentés.

11. Hors périmètre et limites de cadrage

Le POC ne vise pas :

à prédire avec certitude le résultat d’une future élection ;

à profiler ou prédire le comportement d’un électeur individuel ;

à établir des relations causales entre caractéristiques socio-économiques et vote ;

à produire une solution industrielle nationale directement exploitable sans phase supplémentaire de validation ;

à intégrer l’ensemble des facteurs politiques, médiatiques, conjoncturels ou liés aux candidats.

Les résultats doivent être interprétés comme des analyses territoriales et scénarios de sensibilité, et non comme des certitudes électorales.