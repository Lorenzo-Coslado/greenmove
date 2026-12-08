
# L3 — Architecture cible du SI GreenMove 360

> Auteur : Alpha Diallo — Architecte Cloud / Infrastructure
>
> Livrable L3 — Architecture cible et décisions d'architecture

## 1. Contexte et objectifs

Le système d'information actuel de GreenMove repose sur plusieurs applications peu intégrées : CRM, portail web, ERP, fichiers Excel et échanges manuels.

Cette organisation entraîne plusieurs difficultés :

- Duplication des données clients.
- Manque de synchronisation entre les applications.
- Risque d'incohérence des informations.
- Dépendance à une infrastructure locale.
- Production manuelle des indicateurs de pilotage.
- Difficultés d'évolution du système d'information.

L'architecture cible vise à moderniser progressivement le SI tout en garantissant la continuité des activités de location, de maintenance et de facturation.

Les principaux objectifs sont :

- Centraliser les accès aux services.
- Faciliter les échanges entre les applications.
- Garantir la cohérence des données de référence.
- Réduire le couplage entre les applications.
- Améliorer la disponibilité et la sécurité.
- Faciliter l'évolution du SI.

## 2. Architecture actuelle (AS-IS)

Le SI actuel est organisé autour d'applications qui fonctionnent principalement en silos.

```mermaid
flowchart TB
    C[Clients et agences]
    P[Portail web]
    CRM[CRM]
    ERP[ERP]
    X[Fichiers Excel]
    S[Serveur local]
    R[Reporting manuel]

    C --> P
    C --> CRM
    P -. Exports manuels .-> CRM
    CRM -. Exports manuels .-> ERP
    X -. Saisies manuelles .-> ERP
    ERP --> R
    X --> R
    ERP --- S
```

Les échanges manuels augmentent les risques d'erreurs, de doublons et de perte d'informations.

L'analyse détaillée de l'existant est présentée dans le [livrable L1 — Audit](01-audit.md).

## 3. Architecture cible (TO-BE)

L'architecture cible repose sur une organisation modulaire, des interfaces API standardisées, un référentiel de données commun et des échanges événementiels.

```mermaid
flowchart TB
    U[Clients et collaborateurs]
    P[Portail web et applications]
    G[API Gateway]

    U --> P
    P -->|HTTPS| G

    subgraph APP[Services applicatifs]
        CRM[CRM]
        RES[Service de réservations]
        ERP[ERP]
        MAINT[Gestion de la maintenance]
    end

    G --> CRM
    G --> RES
    G --> ERP
    G --> MAINT

    subgraph INT[Intégration]
        BUS[Bus d'événements]
    end

    CRM --> BUS
    RES --> BUS
    ERP --> BUS
    MAINT --> BUS

    subgraph DATA[Données et pilotage]
        MDM[Référentiels MDM]
        DWH[Entrepôt de données]
        BI[Business Intelligence]
    end

    BUS --> MDM
    BUS --> DWH
    DWH --> BI

    MDM -. Données de référence .-> CRM
    MDM -. Données de référence .-> RES
    MDM -. Données de référence .-> ERP
    MDM -. Données de référence .-> MAINT
```

### 3.1 Description des composants

| Composant | Rôle dans le SI cible |
|---|---|
| Portail web | Point d'accès aux services proposés aux clients et collaborateurs. |
| API Gateway | Point d'entrée des API, routage, contrôle des accès et limitation des requêtes. |
| CRM | Gestion des clients, de la relation client et des réclamations. |
| Service de réservations | Gestion des disponibilités, créations et annulations des réservations. |
| ERP | Gestion de la facturation, des paiements et des opérations financières. |
| Maintenance | Gestion des incidents, réparations et disponibilités de la flotte. |
| Bus d'événements | Diffusion asynchrone des événements métier entre les applications. |
| MDM | Gestion et fiabilisation des données de référence. |
| Entrepôt de données | Consolidation des données nécessaires au pilotage. |
| BI | Production des tableaux de bord et indicateurs décisionnels. |

## 4. Cohérence avec l'urbanisation du SI

L'architecture cible reprend les zones fonctionnelles définies dans le livrable L2.

| Zone | Composants associés |
|---|---|
| Relation client | Portail, CRM |
| Opérations de mobilité | Réservations, maintenance |
| Finance | ERP |
| Référentiels | MDM |
| Pilotage | Entrepôt de données, BI |

Cette organisation permet de définir clairement les responsabilités de chaque application et de limiter les dépendances entre les différentes zones du SI.

## 5. Stratégie d'intégration

Deux modes de communication sont retenus.

### 5.1 Communication synchrone

Les API REST sont utilisées lorsque l'utilisateur attend une réponse immédiate.

Exemples :

- Consultation des véhicules disponibles.
- Création d'une réservation.
- Consultation d'un client.
- Annulation d'une réservation.

Les échanges utilisent HTTP/HTTPS et le format JSON.

La création d'une réservation doit être validée par le service responsable avant de confirmer l'opération au client.

### 5.2 Communication asynchrone

Le bus d'événements permet de diffuser les changements métier sans imposer une dépendance directe entre les applications.

| Événement | Producteur | Consommateurs possibles |
|---|---|---|
| ClientCree | CRM | MDM |
| ReservationCreee | Réservations | ERP, BI |
| ReservationAnnulee | Réservations | ERP, BI |
| VehiculeIndisponible | Maintenance | Réservations, BI |
| FactureEmise | ERP | BI |

Les consommateurs doivent pouvoir gérer les événements reçus plusieurs fois afin d'éviter les traitements en double.

Les événements ne remplacent pas les contrôles transactionnels nécessaires à la création d'une réservation.

## 6. Comparaison des architectures

Les architectures centralisée et distribuée concernent principalement l'organisation des composants.

Le Cloud et l'hébergement hybride concernent principalement leur mode d'hébergement. Ces approches peuvent donc être combinées.

| Critère | Centralisée | Distribuée | Cloud | Hybride |
|---|---|---|---|---|
| Organisation | Composants regroupés | Composants répartis | Ressources hébergées dans le Cloud | Ressources locales et Cloud |
| Investissement initial | Variable selon l'infrastructure | Moyen à élevé | Généralement réduit | Progressif |
| Évolutivité | Limitée par les ressources centrales | Évolution indépendante possible | Ressources ajustables | Évolution progressive |
| Maintenance | Concentrée | Plus complexe | Partiellement déléguée | Partagée |
| Disponibilité | Dépend du système central | Dépend de la redondance | Dépend des services et de leur configuration | Dépend des deux environnements |
| Complexité | Faible à moyenne | Élevée | Moyenne | Élevée |
| Migration | Peu flexible | Par domaine | Nécessite une préparation | Progressive |
| Adaptation à GreenMove | Prototype local | SI cible modulaire | Nouveaux services | Transition depuis le SI existant |

## 7. Choix d'architecture retenu

GreenMove adopte une architecture applicative modulaire avec une trajectoire d'hébergement hybride.

Ce choix permet :

- De conserver temporairement les applications historiques.
- De déployer progressivement les nouveaux services dans le Cloud.
- De limiter les risques liés à une migration complète immédiate.
- D'améliorer progressivement l'intégration des applications.
- De faire évoluer les ressources selon les besoins.
- De préserver la continuité des activités.

L'hébergement hybride constitue une étape de transition. Une migration plus complète vers le Cloud pourra être envisagée lorsque les contraintes techniques, financières et organisationnelles auront été validées.

La décision est détaillée dans l'[ADR-02](adr/002-hebergement-hybride.md).

## 8. Architecture technique du prototype

Le prototype se concentre sur le processus de réservation.

Il repose sur trois conteneurs Docker :

- Une interface Streamlit.
- Une API Flask modulaire.
- Une base PostgreSQL 16.

```mermaid
flowchart TB
    U[Utilisateur]

    subgraph DOCKER[Docker Compose]
        subgraph FRONT[Reseau frontend]
            UI[Streamlit - 8501]
        end

        API[API Flask - 5000]

        subgraph BACK[Reseau backend]
            DB[PostgreSQL - 5432]
            VOL[(Volume postgres_data)]
        end

        UI -->|HTTP REST| API
        API -->|SQL| DB
        DB --- VOL
    end

    U -->|Port 8501| UI
```

### 8.1 Organisation des services

| Service | Technologie | Responsabilité |
|---|---|---|
| ui | Streamlit | Interface utilisateur |
| api | Flask | Logique métier et API REST |
| db | PostgreSQL 16 | Stockage et intégrité des données |

### 8.2 Isolation réseau

Deux réseaux Docker sont configurés :

- frontend : communication entre Streamlit et Flask.
- backend : communication entre Flask et PostgreSQL.

L'API Flask est connectée aux deux réseaux.

PostgreSQL ne dispose d'aucun port publié sur la machine hôte.

### 8.3 Persistance et démarrage

Les données PostgreSQL sont conservées dans le volume nommé `postgres_data`.

Un healthcheck vérifie la disponibilité de PostgreSQL avant le démarrage de l'API.

Les variables de configuration sont définies dans le fichier `.env`, qui n'est pas versionné.

### 8.4 Périmètre du prototype

Le prototype utilise une API Flask unique organisée en modules métier, conformément à l'ADR-01.

L'API Gateway, le bus d'événements, le MDM, l'ERP et les outils BI appartiennent à l'architecture cible globale.

Ils ne sont pas nécessaires au fonctionnement du prototype de réservation.

## 9. Justification des choix techniques

| Choix | Justification |
|---|---|
| Docker Compose | Déploiement reproductible des trois services. |
| Flask | Framework léger adapté à une API REST modulaire. |
| Streamlit | Développement rapide de l'interface du prototype. |
| PostgreSQL | Transactions, contraintes d'intégrité et gestion des accès concurrents. |
| API REST | Interfaces standardisées et découplage applicatif. |
| Bus d'événements | Réduction du couplage entre les applications du SI cible. |
| MDM | Réduction des doublons et amélioration de la qualité des données. |
| Hébergement hybride | Migration progressive et continuité des activités. |

## 10. Conclusion

L'architecture proposée répond aux difficultés identifiées dans le SI actuel de GreenMove.

Elle sépare les responsabilités applicatives, standardise les échanges et améliore la gouvernance des données.

Le prototype conteneurisé constitue une première étape concrète de cette transformation.

La stratégie Cloud, les mesures de sécurité et la trajectoire de migration sont détaillées dans le [livrable L7](07-cloud.md).
