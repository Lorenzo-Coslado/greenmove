# L1 — Audit du SI existant (AS-IS)

> Auteur : Lorenzo (architecte entreprise) · Livrable L1 · Jour 1
> Cas fictif : les chiffres et organisations décrits ici sont des hypothèses pédagogiques.

## 1. Contexte

GreenMove loue des véhicules électriques, des vélos et des trottinettes.

| Indicateur | Valeur |
|---|---|
| Agences | 25 |
| Clients | 50 000 |
| Véhicules (toutes catégories) | 3 000 |
| Collaborateurs | 350 |

La direction veut un SI **intégré, évolutif et compatible Cloud**. Aujourd'hui chaque métier s'est équipé de son côté : les agences utilisent un CRM local, le site web a sa propre application et sa propre base, la finance s'appuie sur un ERP et la maintenance sur des fichiers Excel. Les échanges entre ces outils passent par des **exports manuels**, et un même client n'a pas le même identifiant d'un outil à l'autre.

Objectif de l'audit : comprendre les processus et les applications actuels, mesurer leurs faiblesses et préparer l'urbanisation (L2) et l'architecture cible (L3).

## 2. Acteurs et rôles

| Acteur | Type | Rôle dans le SI | Outils utilisés aujourd'hui |
|---|---|---|---|
| Client | Externe | Réserve, retire et restitue un véhicule, paie, réclame | Portail web, comptoir agence |
| Conseiller agence | Interne | Inscrit les clients, gère les réservations et les retraits au comptoir | CRM local |
| Responsable d'agence | Interne | Pilote la flotte et l'activité de son agence | CRM local, Excel |
| Technicien maintenance | Interne | Déclare et traite les incidents, met un véhicule hors service | Excel |
| Comptable / contrôleur de gestion | Interne | Facture, encaisse, rapproche les paiements | ERP finance |
| Service relation client | Interne | Traite les réclamations et l'assistance | CRM local, e-mail |
| Direction | Interne | Suit les indicateurs (taux d'utilisation, CA, incidents) | Reporting Excel manuel |
| DSI | Interne | Exploite les serveurs et les applications | Serveurs locaux en agence |
| Partenaires (assurance, plateformes de mobilité) | Externe | Échangent des données de sinistres ou de réservations | Aucun échange automatisé |

## 3. Processus métier actuels

### 3.1 Location (réservation → retrait → restitution)

```mermaid
flowchart LR
    A[Client réserve<br/>en ligne ou en agence] --> B{Canal ?}
    B -- Web --> C[Application web<br/>Base clients B]
    B -- Agence --> D[CRM local<br/>Base clients A]
    C --> E[Export manuel<br/>vers l'agence]
    E --> F[Conseiller vérifie<br/>la dispo à la main]
    D --> F
    F --> G[Retrait du véhicule]
    G --> H[Restitution]
    H --> I[Saisie de l'état<br/>et du kilométrage]
    I --> J[Export vers ERP<br/>pour facturation]
```

Points faibles relevés :
- La disponibilité d'un véhicule n'est **pas connue en temps réel** : une réservation web doit être reprise à la main en agence, ce qui provoque des doubles réservations.
- Un client inscrit en ligne puis en agence existe **deux fois** (base A et base B).
- La restitution est ressaisie dans l'ERP pour pouvoir facturer.

### 3.2 Maintenance (incident → réparation → remise en service)

```mermaid
flowchart LR
    A[Incident signalé<br/>par client ou agence] --> B[Technicien saisit<br/>dans Excel]
    B --> C[Véhicule bloqué<br/>prévenu par téléphone/e-mail]
    C --> D[Réparation]
    D --> E[Mise à jour Excel]
    E --> F[Agence informée<br/>à la main]
```

Points faibles relevés :
- L'état du véhicule vit dans un fichier Excel, **pas dans l'outil de réservation** : un véhicule en panne peut encore être réservé.
- Plusieurs versions du fichier circulent, d'où des **stocks et des états obsolètes**.

### 3.3 Finance (facturation → paiement → rapprochement)

```mermaid
flowchart LR
    A[Export des locations<br/>depuis CRM et web] --> B[Import dans l'ERP]
    B --> C[Émission de la facture]
    C --> D[Paiement]
    D --> E[Rapprochement bancaire]
```

Points faibles relevés :
- Les identifiants clients ne correspondent pas entre CRM, web et ERP : **factures en double ou incohérentes**.
- Le délai entre la location et la facture dépend de la fréquence des exports.

### 3.4 Pilotage

La direction reçoit un reporting consolidé à la main à partir d'exports des quatre outils. Il arrive avec plusieurs jours de retard et ses chiffres varient selon qui l'a produit : **les décisions sont tardives**.

## 4. Inventaire applicatif

| # | Application | Propriétaire (métier) | Données gérées | Criticité | Dépendances | Échanges et fréquence |
|---|---|---|---|---|---|---|
| A1 | CRM local (1 instance par agence) | Direction commerciale / responsables d'agence | Clients (base A), réservations agence, réclamations | **Haute** : bloque les retraits si indisponible | Serveur local de l'agence | Export CSV vers ERP : hebdomadaire ; reçoit les réservations web : quotidien, à la main |
| A2 | Application web (portail) | Direction marketing / digital | Clients (base B), réservations en ligne | **Haute** : canal principal de réservation | Hébergement web, base B | Export des réservations vers les agences : quotidien, manuel |
| A3 | ERP finance | Direction financière | Factures, paiements, clients facturés (identifiants propres) | **Haute** : obligations comptables | Base factures | Reçoit les exports CRM et web : hebdomadaire ; envoie des exports pour le reporting : mensuel |
| A4 | Fichiers Excel maintenance | Responsable maintenance | Incidents, réparations, état des véhicules | **Moyenne** : contournable mais source d'erreurs | Postes locaux, partage de fichiers | Envoi aux agences par e-mail : au fil de l'eau, irrégulier |
| A5 | Reporting manuel (Excel) | Contrôle de gestion | Indicateurs consolidés (CA, taux d'utilisation, incidents) | **Moyenne** : pas de blocage opérationnel, mais décisions retardées | Exports de A1, A2, A3, A4 | Consolidation : mensuelle |
| A6 | Exports manuels (CSV / e-mail) | Aucun (pratique informelle) | Copies partielles de toutes les données ci-dessus | **Haute** (risque) : aucune traçabilité | Tous les outils | Variable |

### Inventaire des données de référence

| Donnée | Où elle existe aujourd'hui | Identifiant | Problème |
|---|---|---|---|
| Client | Base A (CRM), base B (web), ERP | `C001`, `WEB23`, `CL458` pour une même personne | Aucun identifiant commun, doublons |
| Véhicule | CRM (par agence), Excel maintenance | Immatriculation ou numéro interne selon l'outil | État (en service / en panne) non partagé |
| Réservation | CRM et application web | Numérotation propre à chaque outil | Pas de vision unique de la disponibilité |
| Facture | ERP | Numéro ERP | Rattachement client incertain |
| Incident | Excel | Ligne de fichier | Pas d'historique fiable |

## 5. Cartographie AS-IS

```mermaid
flowchart TB
    subgraph Canaux
        AG[Agences]
        WEB[Clients web]
        FIN[Finance]
        MAINT[Maintenance]
    end
    subgraph Applications
        CRM[CRM local]
        APP[Application web]
        ERP[ERP finance]
        XLS[Excel]
    end
    subgraph Données
        BA[(Base clients A)]
        BB[(Base clients B)]
        BF[(Base factures)]
        FL[(Fichiers locaux)]
    end
    AG --> CRM --> BA
    WEB --> APP --> BB
    FIN --> ERP --> BF
    MAINT --> XLS --> FL
    BA -.-> EXP[Exports manuels]
    BB -.-> EXP
    BF -.-> EXP
    FL -.-> EXP
    EXP -.-> REP[Reporting manuel]
```

Lecture : quatre **silos verticaux** (un canal, une application, une base) reliés uniquement par des exports manuels (traits pointillés). Il n'existe ni référentiel commun, ni API, ni flux automatisé.
