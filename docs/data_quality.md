# Qualité des données — Electio-Analytics

## 1. Objectif du document

Ce document décrit les contrôles de qualité appliqués aux données du POC **Electio-Analytics**, les anomalies rencontrées, les règles de traitement retenues et les limites conservées dans l’analyse.

L’objectif est de garantir :

- l’exactitude des données ;
- la cohérence entre sources ;
- la comparabilité temporelle ;
- la traçabilité des transformations ;
- la reproductibilité du pipeline ;
- l’absence de corrections arbitraires ;
- une interprétation prudente des résultats.

---

# 2. Principes de qualité retenus

Les règles suivantes sont appliquées dans l’ensemble du projet :

1. **les données brutes ne sont pas modifiées manuellement** ;
2. **les transformations sont réalisées par code** ;
3. **une valeur absente ou non diffusée n’est pas remplacée arbitrairement par zéro** ;
4. **les règles d’harmonisation sont explicites et reproductibles** ;
5. **les comparaisons temporelles sont réalisées uniquement sur un périmètre géographique stable** ;
6. **les cibles électorales ambiguës ne sont pas forcées** ;
7. **les indicateurs utilisés pour une élection doivent être antérieurs au scrutin** ;
8. **les variables insuffisamment couvertes ne sont pas forcées dans le modèle principal** ;
9. **les métriques de Machine Learning sont calculées sur un même échantillon comparable** ;
10. **les limites restent documentées au lieu d’être masquées par des imputations non justifiées**.

---

# 3. Dimensions de qualité suivies

Les contrôles sont regroupés selon plusieurs dimensions.

## 3.1 Complétude

Vérifier si les variables nécessaires sont disponibles pour chaque commune et chaque période.

## 3.2 Unicité

Vérifier qu’une observation attendue n’est pas dupliquée à un même grain.

Exemples :

```text
commune × election
commune × indicateur × année
commune × scénario × famille politique
```

## 3.3 Cohérence

Vérifier la cohérence logique entre :

- nombres de voix ;
- scores ;
- candidats ;
- familles politiques ;
- codes INSEE ;
- années de référence.

## 3.4 Validité

Vérifier que les valeurs restent dans des domaines réalistes.

Exemples :

```text
0 <= score_pct <= 100
0 <= part_15_29_ans <= 100
0 <= part_60_plus <= 100
0 <= taux_chomage <= 100
```

## 3.5 Stabilité temporelle

Vérifier que la même unité géographique représente bien un territoire comparable entre les différentes périodes.

## 3.6 Traçabilité

Chaque variable importante doit pouvoir être reliée à :

```text
source
→ fichier RAW
→ transformation
→ dataset processed
→ table DWH
→ usage EDA / ML / Power BI
```

---

# 4. Qualité du périmètre géographique

## 4.1 Problème rencontré

Les communes françaises évoluent dans le temps :

- fusion ;
- commune nouvelle ;
- changement de code INSEE ;
- modification de périmètre.

Une jointure directe entre les millésimes 2012, 2017, 2022 et les données socio-économiques actuelles aurait créé des incohérences.

## 4.2 Harmonisations réalisées

Les principales harmonisations historiques prises en compte incluent notamment :

```text
33092 Cantois
→ 33008 Porte-de-Benauge

33338 Prignac-en-Médoc
→ 33055 Blaignan-Prignac

33267 Marcillac
→ 33380 Val-de-Livenne
```

D’autres regroupements historiques ont également été traités pour construire un référentiel cohérent.

## 4.3 Périmètre stable final

Après harmonisation, le périmètre analytique retenu comprend :

```text
533 communes
```

Les codes :

```text
33008
33409
```

sont exclus du périmètre analytique stable final afin d’éviter une rupture de comparabilité liée à des évolutions administratives récentes.

## 4.4 Contrôle

Le nombre de communes attendu est contrôlé après chaque étape structurante.

Valeur de référence :

```text
533 communes par période analytique
```

---

# 5. Qualité des résultats électoraux

## 5.1 Agrégation bureau → commune

Les résultats électoraux peuvent être fournis à un grain plus fin que la commune.

Les volumes sont donc agrégés au niveau communal.

Les pourcentages ne sont pas moyennés directement.

La règle retenue est :

```text
1. sommer les volumes de voix
2. sommer les exprimés
3. recalculer les pourcentages au niveau communal
```

Cela évite une erreur statistique liée à une moyenne non pondérée de bureaux de tailles différentes.

---

## 5.2 Harmonisation des candidats

Les candidats sont conservés à partir des données source.

Une table de correspondance analytique permet d’associer chaque candidat à une famille politique harmonisée :

```text
data/reference/candidate_mapping.csv
```

Familles utilisées :

```text
GAUCHE_ECOLOGISTE
CENTRE
DROITE
EXTREME_DROITE
AUTRES
```

La nuance source n’est pas supprimée lorsqu’elle est disponible.

---

## 5.3 Définition correcte du gagnant

La cible principale n’est pas calculée par simple somme des scores de familles.

La règle est :

```text
candidat ayant le plus grand nombre de voix
→ famille politique de ce candidat
```

La variable cible est :

```text
target_famille_gagnante
```

---

# 6. Gestion des ex æquo

## 6.1 Problème

Plusieurs communes présentent des égalités de voix entre candidats.

Une règle arbitraire du type :

```text
prendre la première ligne
```

aurait créé une fausse cible.

## 6.2 Règle retenue

Si les candidats ex æquo appartiennent à la même famille harmonisée :

```text
la famille reste identifiable
```

Si les candidats ex æquo appartiennent à des familles différentes :

```text
target_famille_gagnante = NaN
target_statut = EX_AEQUO_INTER_FAMILLES
```

L’observation n’est alors pas utilisée comme cible supervisée.

## 6.3 Volumes identifiés

Audits réalisés :

```text
2012 : 9 ex æquo inter-familles
2017 : 13 au total
2022 : 8
```

Sur le périmètre stable 2017, 12 cas restent après exclusion des communes hors périmètre.

Ces cas sont conservés dans les fichiers d’audit afin d’assurer la traçabilité.

---

# 7. Qualité des données démographiques

Variables principales :

```text
population
part_15_29_ans
part_60_plus
```

Les millésimes retenus sont :

```text
2016
2021
```

Après harmonisation géographique, la couverture est suffisante pour le périmètre stable.

La population est également transformée en :

```text
log_population
```

afin de réduire l’effet des très grandes différences de taille entre communes.

---

# 8. Qualité des données emploi

Variables :

```text
taux_chomage
taux_emploi
```

Les deux variables disposent d’une couverture suffisante.

Une forte redondance est toutefois observée entre elles.

Corrélation observée entre les deux variables :

```text
environ -0,803
```

Décision :

```text
taux_chomage → conservé dans le modèle structurel
taux_emploi  → conservé dans l’EDA mais retiré du modèle structurel principal
```

Cette décision vise à limiter la redondance entre variables explicatives.

---

# 9. Qualité des données de revenus

## 9.1 Niveau de vie médian

Variable :

```text
niveau_vie_median
```

La couverture est suffisamment élevée pour être utilisée dans le modèle principal.

Le taux de valeurs manquantes observé est faible par rapport aux autres variables sensibles à la diffusion statistique.

Lorsque l’imputation est nécessaire pour le ML :

```text
SimpleImputer(strategy="median")
```

est intégré dans le pipeline scikit-learn.

La médiane est donc apprise uniquement sur le jeu d’entraînement.

Cette règle évite une fuite d’information du jeu de test vers l’entraînement.

---

## 9.2 Taux de pauvreté

Variable :

```text
taux_pauvrete
```

Cette variable présente une très forte proportion de valeurs non diffusées.

Ordre de grandeur observé :

```text
environ 78,6 % de valeurs manquantes
```

Décision :

```text
EDA / audit : oui
modèle principal : non
```

Une absence de diffusion n’est jamais convertie en :

```text
0 %
```

car cela reviendrait à interpréter à tort une donnée inconnue comme une absence de pauvreté.

---

# 10. Qualité des données économiques

Variables principales :

```text
nombre_etablissements
etablissements_pour_1000_habitants
```

Le nombre brut d’établissements dépend fortement de la taille de la commune.

Pour améliorer la comparabilité, le modèle utilise principalement :

```text
etablissements_pour_1000_habitants
```

La population utilisée au dénominateur doit correspondre à la même période de référence que le nombre d’établissements.

---

# 11. Qualité des données associatives

## 11.1 Risque identifié

Utiliser le stock actuel d’associations pour expliquer une élection historique introduirait un biais temporel et un biais de survie.

Une association créée avant une élection peut avoir :

- changé d’adresse ;
- cessé son activité ;
- été modifiée administrativement.

## 11.2 Règle retenue

Le projet utilise un indicateur de **création d’associations sur les cinq années précédant l’élection**.

```text
2012-2016 → élection 2017
2017-2021 → élection 2022
```

Variable principale :

```text
creations_associations_5ans_pour_1000_habitants
```

## 11.3 Limite

Le RNA contient un état administratif courant.

L’adresse actuellement enregistrée peut ne pas représenter parfaitement l’implantation historique au moment de la création.

Cette limite est conservée dans l’interprétation.

---

# 12. Qualité des données de sécurité

## 12.1 Audit

Plusieurs indicateurs SSMSI ont été examinés.

Les indicateurs principaux retenus pour l’EDA incluent notamment :

```text
degradations
vols_sans_violence
cambriolages
```

## 12.2 Problème de couverture

La couverture communale est insuffisante pour une utilisation robuste dans le modèle structurel principal.

Selon les indicateurs étudiés, la couverture observée sur le périmètre stable est seulement de l’ordre de :

```text
29 % à 44 %
```

## 12.3 Règle

Les valeurs non diffusées restent :

```text
NaN
```

et ne sont pas interprétées comme zéro fait enregistré.

## 12.4 Décision

```text
EDA : oui
ML principal : non
```

Cette décision limite le risque d’apprendre principalement la politique de diffusion statistique plutôt que le phénomène de sécurité lui-même.

---

# 13. Alignement temporel et prévention du leakage

Le risque principal dans une analyse électorale est d’utiliser une information connue après le scrutin pour prédire ce même scrutin.

La règle retenue est :

```text
2016 → 2017
2021 → 2022
```

Ainsi :

- aucune variable socio-économique postérieure à l’élection 2017 n’est utilisée pour entraîner l’observation 2017 ;
- aucune variable postérieure à 2022 n’est utilisée pour évaluer la prédiction 2022.

Pour l’historique électoral :

```text
2012 → variables précédentes pour 2017
2017 → variables précédentes pour 2022
```

---

# 14. Split temporel du Machine Learning

Un split aléatoire final aurait mélangé artificiellement des communes des mêmes élections entre entraînement et test.

La stratégie retenue est :

```text
Train : élection 2017
Test  : élection 2022
```

Cette évaluation est plus proche du cas métier réel :

```text
apprendre sur le passé
→ prédire une élection ultérieure
```

---

# 15. Échantillon comparable final

Pour comparer les modèles de manière équitable, les métriques finales sont calculées sur un même échantillon.

Conditions principales :

- cible 2022 non ambiguë ;
- cible électorale précédente disponible ;
- commune appartenant au périmètre stable.

Échantillon final :

```text
Train 2017 : 512 communes
Test 2022  : 513 communes
```

L’ensemble des modèles comparés dans la synthèse finale est évalué sur le même jeu de test lorsque la comparaison directe est réalisée.

---

# 16. Déséquilibre des classes

Les familles politiques ne sont pas représentées de manière équilibrée.

Exemple sur le test 2022 non ambigu :

```text
EXTREME_DROITE largement majoritaire
CENTRE présent
GAUCHE_ECOLOGISTE minoritaire
DROITE absente comme vraie classe gagnante
```

Conséquence :

```text
Accuracy seule = insuffisante
```

Les métriques principales incluent :

```text
Accuracy
Balanced Accuracy
Macro-F1
Weighted-F1
```

Une baseline majoritaire est également utilisée afin de vérifier qu’un modèle n’obtient pas une Accuracy artificiellement élevée en prédisant principalement la classe dominante.

---

# 17. Baselines de qualité prédictive

Deux références simples sont particulièrement utiles.

## 17.1 Dummy majoritaire

Le modèle prédit principalement la classe majoritaire.

Il permet de mesurer le niveau minimal qu’un modèle doit dépasser pour être utile.

## 17.2 Persistance électorale

La famille gagnante précédente est utilisée comme prédiction du scrutin suivant.

Cette baseline représente une hypothèse métier simple :

```text
la commune conserve sa famille dominante précédente
```

Résultat important :

la baseline de persistance reste supérieure aux modèles appris sur certaines métriques équilibrées.

Ce résultat est conservé et présenté plutôt que masqué.

---

# 18. Contrôles sur les scénarios

Les scénarios N+1, N+2 et N+3 ne sont pas présentés comme des observations réelles.

## 18.1 Projections socio-économiques

Les variables sont projetées à partir de leur tendance historique entre :

```text
2016
2021
```

Des bornes logiques sont appliquées aux variables lorsque nécessaire.

## 18.2 Historique électoral

Les scores électoraux précédents restent ancrés sur la dernière élection de référence utilisée par le POC.

## 18.3 Interprétation

La variable :

```text
confiance_modele
```

correspond à une sortie interne du modèle.

Elle ne doit pas être interprétée comme :

- une Accuracy ;
- une probabilité garantie de victoire ;
- une probabilité réelle et calibrée d’une future élection.

Les résultats sont décrits comme :

```text
scénarios de sensibilité
```

---

# 19. Contrôles DWH

Après chargement PostgreSQL, plusieurs contrôles permettent de vérifier les volumes.

Valeurs attendues :

```text
dwh.dim_commune      = 533
dwh.fact_indicateur  = 15 990
dwh.fact_election    = 7 995
dwh.fact_scenario    = 6 396
```

Les marts sont également contrôlés :

```text
mart.v_elections_communes  = 1 599 lignes
mart.v_scenarios_communes  = 1 599 lignes
mart.v_powerbi_electoral   = 1 066 lignes
mart.v_scenarios_resume    = 12 lignes
```

Les résultats des scénarios stockés dans PostgreSQL doivent correspondre aux résultats produits par Python.

---

# 20. Contrôles Power BI

Les principaux contrôles de restitution incluent :

- relations `Communes 1 → * Electoral` ;
- relations `Communes 1 → * Scenarios` ;
- absence de relation directe ambiguë entre Electoral et Scenarios ;
- agrégation en moyenne pour les taux et scores dans les nuages de points ;
- absence de somme de pourcentages ;
- tooltips cohérents avec le visuel ;
- sélection correcte de l’année ;
- suppression des totaux non pertinents sur les matrices de corrélation ;
- cohérence entre les KPI Power BI et les fichiers Python.

Exemples de valeurs de référence :

```text
Communes stables = 533
Scénarios = 1 599
Communes comparables 2017/2022 = 513
Communes ayant changé de famille réelle = 130
Communes changeant entre N+1 et N+3 = 30
```

---

# 21. Fichiers de contrôle existants

Le projet produit plusieurs fichiers d’audit.

Exemples :

```text
outputs/data_quality_analytic.csv
outputs/audit_targets_tie_aware.csv
outputs/ml/baseline_persistence_tie_aware.csv
outputs/ml/final/comparaison_finale_modeles.csv
outputs/ml/final/ablation_historique_socio.csv
```

Ils permettent de vérifier les résultats sans dépendre uniquement de la restitution Power BI.

---

# 22. Synthèse des anomalies et décisions

| Problème | Risque | Décision |
|---|---|---|
| Fusions de communes | comparaison incohérente | harmonisation géographique |
| Géographie non stable | rupture temporelle | périmètre stable de 533 communes |
| Ex æquo inter-familles | faux gagnant | cible ambiguë / exclusion ML |
| Pourcentages par bureau | moyenne statistiquement fausse | recalcul après agrégation |
| Valeurs secrètes | confusion avec zéro | conservation en `NaN` |
| Pauvreté très manquante | modèle biaisé | EDA seulement |
| Sécurité peu diffusée | modèle apprenant la diffusion | EDA seulement |
| Taux emploi / chômage redondants | multicolinéarité / redondance | chômage retenu dans modèle A |
| Données postérieures au scrutin | leakage | alignement N-1 |
| Split aléatoire | test trop optimiste | split temporel 2017→2022 |
| Classes déséquilibrées | Accuracy trompeuse | Macro-F1 + Balanced Accuracy |
| Scénarios ML | surinterprétation | scénarios de sensibilité |

---

# 23. Limites résiduelles

Malgré les contrôles réalisés, plusieurs limites restent présentes :

- nombre réduit de cycles électoraux réellement indépendants ;
- évolution du paysage politique entre les élections ;
- absence de certaines familles dans le jeu de test ;
- non-disponibilité complète des données de sécurité ;
- non-diffusion importante de la pauvreté ;
- évolution méthodologique possible entre millésimes ;
- limites du référentiel RNA pour une analyse historique parfaite ;
- absence de variables politiques conjoncturelles ;
- risque d’erreur écologique ;
- impossibilité d’inférer le comportement individuel à partir de données communales ;
- corrélation différente de causalité.

Ces limites sont intégrées dans l’interprétation finale du POC.

---

# 24. Conclusion

La stratégie de qualité du POC privilégie la **traçabilité et la prudence** plutôt que la complétion artificielle des données.

Les choix les plus structurants sont :

```text
périmètre communal stable
+ agrégation électorale correcte
+ gestion explicite des ex æquo
+ non-remplacement des secrets par zéro
+ exclusion raisonnée des variables trop incomplètes
+ alignement temporel
+ test temporel
+ métriques adaptées au déséquilibre
```

Cette approche permet de produire un jeu de données cohérent pour l’EDA, le DWH, le Machine Learning et Power BI, tout en conservant visibles les limites réelles des sources.
