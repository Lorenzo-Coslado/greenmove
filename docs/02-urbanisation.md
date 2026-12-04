# L2 — Urbanisation et cartographies

> Auteur : Lorenzo (architecte entreprise) · Livrable L2 · Jour 2
> S'appuie sur l'audit [L1](01-audit.md). L'architecture cible détaillée (TO-BE, comparatif) est traitée en L3.

## 1. Principe

Urbaniser, c'est découper le SI comme une ville : en **zones**, puis en **quartiers** et en **blocs**, avec des règles claires sur qui possède quoi et comment les blocs communiquent. Le but est de pouvoir faire évoluer un bloc (changer l'ERP, ajouter un canal) sans casser les autres.

On décrit le SI sur **quatre couches**, de la plus stable (le métier) à la plus changeante (la technique).

```mermaid
flowchart TB
    M["<b>Métier</b><br/>location · maintenance · finance"]
    F["<b>Fonctionnel</b><br/>réserver · facturer · entretenir"]
    A["<b>Applicatif</b><br/>portail · CRM · ERP · API"]
    T["<b>Technique</b><br/>réseau · conteneurs · PostgreSQL · Cloud"]
    M --> F --> A --> T
```

## 2. Les quatre couches appliquées à GreenMove

| Couche | Question | Contenu chez GreenMove | Attendu |
|---|---|---|---|
| **Métier** | Que fait l'entreprise, et qui ? | Macro-processus : louer, entretenir la flotte, facturer, servir le client, piloter | Processus et acteurs (§3) |
| **Fonctionnelle** | De quelles fonctions le métier a-t-il besoin ? | Rechercher un véhicule, créer une réservation, déclarer un incident, émettre une facture… | Blocs fonctionnels et responsabilités (§4, §5) |
| **Applicative** | Quelles applications rendent ces fonctions ? | Portail, CRM, API réservations, ERP, outil maintenance, référentiels, BI | Services et dépendances (L3, L4) |
| **Technique** | Sur quoi tournent ces applications ? | Docker, PostgreSQL, réseau, hébergement local puis Cloud | Déploiement et sécurité (L6, L7) |

Règle de lecture : une couche n'utilise que la couche du dessous. Un processus métier ne dépend jamais directement d'un serveur : il passe par une fonction, rendue par une application.

## 3. Cartographie métier

### 3.1 Macro-processus

```mermaid
flowchart LR
    subgraph Pilotage
        P1[Piloter l'activité]
    end
    subgraph Cœur de métier
        L1[Louer un véhicule]
        L2[Entretenir la flotte]
    end
    subgraph Support
        S1[Facturer et encaisser]
        S2[Servir le client]
        S3[Gérer les référentiels]
    end
    L1 --> S1
    L1 --> S2
    L2 --> L1
    S3 --> L1
    S3 --> L2
    S3 --> S1
    L1 --> P1
    L2 --> P1
    S1 --> P1
```

### 3.2 Processus et acteurs

| Processus | Étapes | Acteurs | Déclencheur | Résultat |
|---|---|---|---|---|
| Louer un véhicule | Rechercher → réserver → retirer → restituer | Client, conseiller agence | Demande du client | Location terminée, prête à facturer |
| Entretenir la flotte | Signaler → diagnostiquer → réparer → remettre en service | Technicien, conseiller agence | Incident ou entretien planifié | Véhicule de nouveau disponible |
| Facturer et encaisser | Calculer → facturer → encaisser → rapprocher | Comptable, client | Fin de location | Facture payée |
| Servir le client | Recevoir → qualifier → traiter → clôturer | Service relation client, client | Réclamation ou demande | Demande résolue |
| Gérer les référentiels | Créer → contrôler → rapprocher → publier | Responsable Data, propriétaires métier | Nouvelle donnée ou doublon détecté | Donnée de référence unique et fiable |
| Piloter l'activité | Collecter → calculer → diffuser | Direction, contrôle de gestion | Fin de période | Indicateurs partagés |

## 4. Cartographie fonctionnelle

Chaque fonction de l'énoncé est rattachée à **un seul quartier fonctionnel** :

```mermaid
flowchart TB
    subgraph RC["Relation client"]
        RC1[Inscription]
        RC2[Profil client]
        RC3[Fidélité]
        RC4[Réclamations]
        RC5[Assistance]
    end
    subgraph OM["Opérations de mobilité"]
        OM1[Recherche de disponibilité]
        OM2[Création de réservation]
        OM3[Annulation]
        OM4[Retrait]
        OM5[Restitution]
        OM6[Localisation véhicule]
        OM7[Incidents]
        OM8[Réparations]
    end
    subgraph FI["Finance"]
        FI1[Paiement]
        FI2[Facturation]
    end
    subgraph RF["Référentiels"]
        RF1[Référentiel clients]
        RF2[Référentiel véhicules<br/>état, statut, tarif]
    end
    subgraph PI["Pilotage"]
        PI1[Indicateurs]
        PI2[Reporting]
    end
    RF --- RC
    RF --- OM
    RF --- FI
    OM --> FI
    RC --> PI
    OM --> PI
    FI --> PI
```
