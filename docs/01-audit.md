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
    subgraph DATA["Données"]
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

## 6. Constats, impacts et réponses proposées

| Constat | Impact | Réponse proposée | Traité dans |
|---|---|---|---|
| **Silos** : chaque métier a son application et sa base | Ressaisies, délais, erreurs de recopie | Exposer chaque domaine par une **API** et faire circuler les changements par une couche d'intégration / d'événements au lieu des exports | L3, L4 |
| **Doublons** : un client a 2 ou 3 identifiants | Factures incohérentes, fidélité impossible à calculer | Mettre en place un **référentiel client (MDM)** avec identifiant maître et table de correspondance | L5 |
| **Serveur local** en agence pour le CRM | Une panne locale arrête l'agence ; pas de sauvegarde centralisée | Centraliser l'hébergement (conteneurs, base managée, sauvegardes), d'abord en local puis vers le Cloud | L6, L7 |
| **Excel** pour la maintenance | État des véhicules obsolète, véhicules en panne réservables | Statut du véhicule dans le **référentiel véhicules**, lu par la réservation en temps réel | L3, L5 |
| **Reporting manuel** | Décisions tardives, chiffres contestés | Alimenter une **BI** à partir des événements et des référentiels, avec des indicateurs définis une seule fois | L2, L3 |
| **Exports manuels non tracés** | Fuite de données possible, aucune preuve de qui a envoyé quoi | Remplacer par des flux API authentifiés et journalisés | L4, L7 |

## 7. Risques du SI actuel

Échelle : probabilité et impact notés de 1 (faible) à 3 (fort). Criticité = probabilité × impact.

| # | Risque | Cause (AS-IS) | Probabilité | Impact | Criticité | Mesure envisagée |
|---|---|---|---|---|---|---|
| R1 | Double réservation d'un même véhicule | Disponibilité non partagée entre web et agences | 3 | 3 | **9** | Une seule source de vérité des réservations + contrôle de chevauchement en base |
| R2 | Facturation erronée | Identifiants clients différents dans chaque outil | 3 | 2 | **6** | Référentiel client et identifiant maître |
| R3 | Arrêt d'une agence | CRM sur un serveur local sans redondance | 2 | 3 | **6** | Hébergement centralisé, sauvegardes, plan de reprise |
| R4 | Perte de données | Pas de sauvegarde centralisée, fichiers Excel locaux | 2 | 3 | **6** | Sauvegardes automatiques et test de restauration |
| R5 | Location d'un véhicule en panne | État maintenance dans Excel | 2 | 3 | **6** | Statut véhicule partagé et vérifié à la réservation |
| R6 | Fuite de données personnelles (RGPD) | Exports CSV envoyés par e-mail | 2 | 3 | **6** | Suppression des exports, accès par rôle, chiffrement |
| R7 | Décisions tardives ou fausses | Reporting consolidé à la main | 3 | 1 | **3** | BI alimentée automatiquement |
| R8 | Résistance au changement | Habitudes Excel, outils propres à chaque agence | 2 | 2 | **4** | Pilote dans une agence, formation, migration progressive |

```mermaid
quadrantChart
    title Cartographie des risques AS-IS
    x-axis Probabilité faible --> Probabilité forte
    y-axis Impact faible --> Impact fort
    quadrant-1 Prioritaire
    quadrant-2 À surveiller
    quadrant-3 Acceptable
    quadrant-4 À réduire
    R1 double réservation: [0.9, 0.9]
    R2 facturation: [0.85, 0.6]
    R3 arrêt agence: [0.55, 0.85]
    R4 perte données: [0.5, 0.9]
    R5 véhicule en panne: [0.6, 0.8]
    R6 fuite RGPD: [0.45, 0.8]
    R7 reporting: [0.9, 0.2]
    R8 changement: [0.55, 0.5]
```

## 8. Synthèse

Le SI actuel fonctionne par silos reliés à la main. Les trois problèmes les plus graves sont **la double réservation (R1), l'absence d'identifiant client commun (R2) et la dépendance à des serveurs et fichiers locaux (R3, R4)**. Ils orientent directement la suite :

1. **Urbaniser** le SI en zones avec un propriétaire par donnée de référence (L2).
2. **Centraliser la réservation** derrière une API qui garantit l'absence de chevauchement (L3, L4, prototype L6).
3. **Créer les référentiels** client et véhicule (MDM, L5).
4. **Héberger proprement** : conteneurs, sauvegardes, puis Cloud (L7).
