# RGPD et sécurité des données — Electio-Analytics

## 1. Objectif du document

Ce document décrit les principes de **protection des données**, de **minimisation**, de **sécurité** et de **traçabilité** appliqués au POC Electio-Analytics.

Le projet travaille principalement avec des données publiques agrégées à l’échelle communale. Il ne vise pas à identifier des électeurs ni à prédire le comportement d’un individu.

---

## 2. Nature des données utilisées

Les principales catégories de données exploitées sont :

- résultats électoraux publics ;
- données démographiques agrégées ;
- données d’emploi agrégées ;
- données de revenus et de pauvreté agrégées ;
- données économiques sur les établissements ;
- données relatives à la vie associative ;
- données de sécurité diffusées sous forme statistique.

La granularité analytique finale est la **commune**.

Le DWH et les datasets ML n’ont pas pour objectif de stocker des données individuelles sur les électeurs.

---

## 3. Données électorales et risque d’interprétation

Les résultats électoraux utilisés sont des résultats officiels agrégés.

Ils permettent de connaître, pour une commune :

- le nombre de voix ;
- les scores par candidat ;
- la famille politique du candidat arrivé en tête.

Ils ne permettent pas d’identifier le vote d’un individu.

Le projet applique donc une règle d’interprétation stricte :

> Une relation observée au niveau communal ne peut pas être utilisée pour déduire le comportement politique d’une personne.

Cette précaution permet de limiter le risque d’**erreur écologique**.

---

## 4. Principe de minimisation

Seules les données nécessaires au POC sont conservées dans les datasets analytiques et le DWH.

Les informations inutiles pour l’analyse sont exclues.

Exemples :

- aucune donnée nominative d’électeur ;
- aucune adresse personnelle d’électeur ;
- aucune donnée permettant de reconstituer un vote individuel ;
- les informations administratives inutiles provenant de référentiels externes ne sont pas intégrées au DWH analytique.

---

## 5. Répertoire National des Associations

Le Répertoire National des Associations peut contenir des informations administratives plus détaillées que celles nécessaires au POC.

Dans Electio-Analytics, l’usage du RNA est limité à la construction d’indicateurs territoriaux tels que :

```text
creations_associations_5ans
creations_associations_5ans_pour_1000_habitants
```

Le dataset analytique final ne conserve pas de données nominatives sur les responsables d’associations.

Le principe retenu est :

```text
donnée source détaillée
→ extraction des champs strictement nécessaires
→ agrégation communale
→ suppression des informations non nécessaires
```

---

## 6. Données de sécurité

Les données SSMSI sont utilisées uniquement sous forme statistique.

Les valeurs non diffusées ou protégées par des règles statistiques restent manquantes.

Elles ne sont jamais remplacées artificiellement par zéro.

Cette règle permet :

- de respecter la logique de diffusion de la source ;
- d’éviter d’interpréter une donnée protégée comme une absence de faits ;
- de limiter les risques d’inférence incorrecte.

---

## 7. Limitation des finalités

Les données sont utilisées uniquement pour les finalités du POC :

- analyse électorale territoriale ;
- analyse de corrélations ;
- Machine Learning ;
- construction de scénarios ;
- restitution décisionnelle dans Power BI.

Le projet ne vise pas :

- le ciblage individuel d’électeurs ;
- le profilage politique d’une personne ;
- la constitution d’une base nominative ;
- la prise de décision automatisée concernant un individu.

---

## 8. Séparation des couches de données

L’architecture sépare :

```text
data/raw
data/reference
data/processed
PostgreSQL / DWH
Power BI
```

Cette séparation permet de limiter l’accès aux données source et de ne diffuser aux outils de restitution que les informations nécessaires.

Power BI exploite principalement des vues métier et non directement l’ensemble des fichiers bruts.

---

## 9. Gestion des accès

Dans une architecture industrialisée, les accès doivent suivre le principe du **moindre privilège**.

Exemple de rôles :

### Compte ETL

Droits nécessaires :

- lecture des sources ;
- écriture dans les zones de staging ;
- chargement des tables DWH.

### Compte BI

Droits nécessaires :

- lecture uniquement sur les marts ;
- absence de droit de modification du DWH.

### Administrateur

Droits réservés :

- création des schémas ;
- gestion des utilisateurs ;
- sauvegardes ;
- supervision.

---

## 10. Gestion des secrets

Les identifiants techniques ne doivent pas être stockés directement dans le code source.

En environnement cible :

```text
DB_HOST
DB_PORT
DB_NAME
DB_USER
DB_PASSWORD
```

doivent être lus depuis des variables d’environnement.

Le fichier :

```text
.env
```

ne doit pas être versionné.

Un fichier :

```text
.env.example
```

peut être versionné afin de documenter les variables attendues sans contenir de secret.

Exemple :

```text
DB_HOST=localhost
DB_PORT=5433
DB_NAME=electio_analytics
DB_USER=electio
DB_PASSWORD=change_me
```

---

## 11. Sécurité PostgreSQL

Pour une mise en production, les mesures suivantes sont recommandées :

- authentification par compte dédié ;
- mots de passe robustes ;
- droits limités par rôle ;
- restriction réseau ;
- chiffrement TLS pour les connexions distantes ;
- journalisation des accès ;
- sauvegardes régulières ;
- politique de restauration testée ;
- séparation des environnements développement / test / production.

---

## 12. Sécurité Docker

Le POC utilise PostgreSQL dans Docker.

Les précautions recommandées sont :

- ne pas intégrer de mot de passe réel dans l’image Docker ;
- utiliser des variables d’environnement ;
- ne pas exposer PostgreSQL sur une interface réseau inutile ;
- conserver les images à jour ;
- limiter les ports exposés ;
- sauvegarder les volumes contenant les données nécessaires.

---

## 13. Traçabilité

La traçabilité repose sur le flux :

```text
source
→ RAW
→ script de transformation
→ dataset processed
→ DWH
→ mart
→ Power BI / Machine Learning
```

Les fichiers RAW sont conservés séparément des données transformées.

Les scripts de transformation constituent la référence des règles appliquées.

Les résultats qualité et les métriques ML sont également exportés dans des fichiers dédiés.

---

## 14. Qualité et protection des données

La sécurité ne concerne pas uniquement les accès.

Une mauvaise transformation peut également produire une information trompeuse.

Le projet applique donc notamment :

- harmonisation des codes INSEE ;
- contrôle des doublons ;
- gestion explicite des ex æquo ;
- maintien des données non diffusées en valeurs manquantes ;
- contrôle de l’alignement temporel ;
- prévention du leakage entre train et test.

---

## 15. Durée de conservation

Dans le cadre du POC pédagogique, les données sont conservées pendant la durée nécessaire :

- au développement ;
- à l’évaluation ;
- à la soutenance ;
- à la reproductibilité du projet.

Dans une phase industrielle, une politique de conservation devra être formalisée selon :

- la finalité de chaque donnée ;
- la fréquence de mise à jour ;
- les obligations applicables ;
- la nécessité métier.

Les copies devenues inutiles devront être supprimées ou archivées de manière contrôlée.

---

## 16. Données personnelles et données agrégées

Le dataset analytique final repose principalement sur des statistiques territoriales.

Aucune information ne doit permettre d’affirmer :

```text
"cette personne vote pour telle famille politique"
```

Les résultats doivent rester interprétés au niveau territorial.

L’utilisation de données agrégées réduit fortement le risque de traitement de données personnelles, mais ne dispense pas d’appliquer les principes de :

- minimisation ;
- finalité ;
- sécurité ;
- traçabilité ;
- contrôle des accès.

---

## 17. Risques identifiés

| Risque | Mesure retenue |
|---|---|
| Profilage individuel | analyse uniquement au niveau communal |
| Conservation de données inutiles | minimisation des champs |
| Données RNA trop détaillées | agrégation communale |
| Secret statistique | valeurs non diffusées conservées en `NaN` |
| Identifiants DB dans le code | variables d’environnement |
| Accès excessifs | moindre privilège |
| Modification du RAW | séparation RAW / processed |
| Mauvaise interprétation politique | documentation de l’erreur écologique |
| Fuite temporelle ML | alignement N-1 et split temporel |

---

## 18. Mesures à prévoir pour une industrialisation

Avant un passage en production, Electio-Analytics devrait mettre en place :

1. une matrice des droits d’accès ;
2. des comptes techniques séparés ;
3. un coffre-fort de secrets ;
4. TLS entre applications et PostgreSQL ;
5. une politique de sauvegarde et restauration ;
6. une politique de conservation ;
7. une journalisation des accès et traitements ;
8. une revue périodique des droits ;
9. une documentation des sources et finalités ;
10. une procédure de gestion des incidents.

---

## 19. Conclusion

Le POC Electio-Analytics adopte une approche fondée sur :

```text
données publiques
+ agrégation communale
+ minimisation
+ absence de profilage individuel
+ traçabilité
+ contrôle des accès
+ gestion prudente des données non diffusées
```

L’objectif est de permettre une analyse décisionnelle électorale tout en limitant les risques liés à la confidentialité, à la sécurité et à la mauvaise interprétation des données.

Dans une phase d’industrialisation, ces principes devront être complétés par une gouvernance formelle des accès, des secrets, de la conservation et des incidents.
