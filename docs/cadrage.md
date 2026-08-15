\# Cadrage du POC Electio-Analytics



\## 1. Contexte



Electio-Analytics est une start-up spécialisée dans le conseil stratégique

pour les campagnes électorales.



L'objectif du POC est d'évaluer la faisabilité d'une solution permettant

d'analyser et de prévoir des tendances électorales à partir de données

publiques territoriales.



\## 2. Objectifs du POC



Le projet doit permettre de :



\- collecter des données électorales et socio-économiques publiques ;

\- automatiser leur extraction, nettoyage et transformation ;

\- centraliser les données dans un entrepôt décisionnel ;

\- identifier les indicateurs associés aux résultats électoraux ;

\- entraîner et comparer plusieurs modèles supervisés ;

\- produire des scénarios prospectifs à N+1, N+2 et N+3 ;

\- restituer les résultats dans Power BI.



\## 3. Périmètre géographique



Le périmètre retenu est le département de la Gironde (33).



Granularité analytique :

\- commune.



Périmètre analytique stable :

\- 533 communes.



Les codes INSEE 33008 et 33409 ont été exclus du périmètre analytique

afin d'éviter les incohérences liées aux évolutions administratives.



\## 4. Périmètre électoral



Scrutin étudié :

\- élection présidentielle ;

\- premier tour.



Élections utilisées :

\- 2012 : historique électoral pour les variables précédentes ;

\- 2017 : jeu d'apprentissage principal ;

\- 2022 : jeu de test temporel.



La cible principale est :



`target\_famille\_gagnante`



Elle représente la famille politique du candidat arrivé en tête

dans chaque commune.



Familles harmonisées :



\- GAUCHE\_ECOLOGISTE

\- CENTRE

\- DROITE

\- EXTREME\_DROITE

\- AUTRES



Les ex æquo entre familles différentes sont considérés comme

des cibles ambiguës et exclus de l'évaluation supervisée.



\## 5. Sources de données



\### Résultats électoraux

Source :

\- données publiques électorales.



\### Démographie

Source :

\- INSEE.



Variables principales :

\- population ;

\- part des 15-29 ans ;

\- part des 60 ans et plus.



\### Emploi

\- taux de chômage ;

\- taux d'emploi.



\### Revenus / pauvreté

Source :

\- INSEE FiLoSoFi.



Variables :

\- niveau de vie médian ;

\- taux de pauvreté.



\### Activité économique

\- nombre d'établissements ;

\- établissements pour 1000 habitants.



\### Vie associative

Source :

\- Répertoire National des Associations.



Variable :

\- créations d'associations sur 5 ans pour 1000 habitants.



\### Sécurité

Source :

\- SSMSI.



Variables conservées pour l'analyse exploratoire :

\- dégradations ;

\- vols sans violence ;

\- cambriolages.



Les variables de sécurité ne sont pas utilisées dans le modèle structurel

principal en raison d'une couverture insuffisante.



\## 6. Alignement temporel



Afin de limiter la fuite de données, les indicateurs utilisés pour une

élection sont antérieurs au scrutin :



\- indicateurs 2016 → élection 2017 ;

\- indicateurs 2021 → élection 2022.



\## 7. Modèles étudiés



\### Modèle A - Structurel



Variables :

\- log\_population ;

\- part\_15\_29\_ans ;

\- part\_60\_plus ;

\- taux\_chomage ;

\- niveau\_vie\_median ;

\- etablissements\_pour\_1000\_habitants ;

\- creations\_associations\_5ans\_pour\_1000\_habitants.



`taux\_emploi` est exclu du modèle final car fortement corrélé au

`taux\_chomage` (corrélation ≈ -0,803).



\### Modèle H - Historique électoral



Variables issues du scrutin précédent :

\- score gagnant précédent ;

\- score Gauche-Écologiste ;

\- score Centre ;

\- score Droite ;

\- score Extrême droite.



\### Modèle B - Enrichi



Combinaison :

\- variables structurelles ;

\- variables électorales historiques.



\## 8. Stratégie d'évaluation



Split temporel :



\- apprentissage : 2017 ;

\- test : 2022.



Échantillon final comparable :

\- 513 communes.



Métriques :

\- Accuracy ;

\- Balanced Accuracy ;

\- Macro-F1 ;

\- Weighted-F1.



Baseline métier :

\- persistance électorale.



\## 9. Résultats principaux



\### Baseline de persistance



2022 :

\- Accuracy : 74,7 % ;

\- Balanced Accuracy : 73,5 % ;

\- Macro-F1 : 67,1 %.



\### Meilleur modèle supervisé



Régression logistique sur historique électoral :



\- Accuracy : 81,7 % ;

\- Balanced Accuracy : 56,8 % ;

\- Macro-F1 : 57,5 %.



La baseline de persistance reste supérieure au modèle supervisé

en Macro-F1.



\## 10. Analyse exploratoire principale



L'indicateur socio-économique présentant l'association la plus forte

avec les scores politiques est le niveau de vie médian.



Corrélation de Spearman :



\### Centre

\- 2017 : +0,518 ;

\- 2022 : +0,519.



\### Extrême droite

\- 2017 : -0,455 ;

\- 2022 : -0,461.



Ces corrélations sont observées au niveau communal et ne permettent

pas de conclure à une relation causale ou à un comportement individuel.



\## 11. Scénarios prospectifs



Trois horizons sont produits :



\- N+1 ;

\- N+2 ;

\- N+3.



Répartition des communes prédites Extrême droite :



\- N+1 : 81,1 % ;

\- N+2 : 78,6 % ;

\- N+3 : 75,4 %.



Répartition Centre :



\- N+1 : 18,0 % ;

\- N+2 : 20,3 % ;

\- N+3 : 22,9 %.



30 communes changent de famille prédite entre N+1 et N+3.



Ces résultats sont présentés comme des scénarios et non comme

des certitudes électorales.



\## 12. Architecture technique



Flux :



Sources publiques

→ RAW

→ transformations Python / Pandas

→ dataset analytique

→ PostgreSQL DWH

→ marts

→ Power BI / Machine Learning.



DWH PostgreSQL :



Dimensions :

\- dim\_commune ;

\- dim\_temps ;

\- dim\_indicateur ;

\- dim\_famille\_politique.



Faits :

\- fact\_indicateur ;

\- fact\_election ;

\- fact\_scenario.



\## 13. Restitution



Power BI comporte quatre pages :



1\. Vue exécutive ;

2\. Analyse socio-économique ;

3\. Analyse électorale 2017-2022 ;

4\. Scénarios et performance ML.



\## 14. Contraintes et limites



\- faible nombre de cycles électoraux disponibles ;

\- évolutions importantes du paysage politique ;

\- classes déséquilibrées ;

\- données de sécurité incomplètes ;

\- taux de pauvreté très peu diffusé dans les petites communes ;

\- évolutions administratives des communes ;

\- risque de biais écologique ;

\- corrélation ne signifie pas causalité ;

\- scénarios dépendants des hypothèses de projection des indicateurs.



\## 15. Critères de réussite du POC



Le POC est considéré comme fonctionnel si :



\- le pipeline est reproductible ;

\- les données sont tracées et contrôlées ;

\- le DWH est opérationnel ;

\- les visualisations répondent aux besoins métier ;

\- plusieurs modèles sont comparés à une baseline ;

\- les performances sont mesurables ;

\- les scénarios N+1, N+2 et N+3 sont produits ;

\- les limites sont documentées.

