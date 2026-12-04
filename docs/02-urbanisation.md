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
    subgraph CM["Cœur de métier"]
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

## 5. Zones d'urbanisation et justification

| Zone | Rôle | Fonctions rattachées | Pourquoi ici |
|---|---|---|---|
| **Relation client** | Tout ce qui concerne la relation avec le client, quel que soit le canal | Inscription, profil, fidélité, réclamations, assistance | Ces fonctions partagent le même interlocuteur (le client) et le même rythme de changement (marketing, canaux). L'inscription **crée** une demande de client, mais la donnée maître est publiée par le référentiel. |
| **Opérations de mobilité** | Le cœur de métier : mettre un véhicule à disposition et le garder en état | Recherche de disponibilité, réservation, annulation, retrait, restitution, localisation, incidents, réparations | Ces fonctions manipulent toutes la **disponibilité d'un véhicule** : une réservation et une panne s'excluent. Les garder ensemble évite qu'un véhicule en panne soit réservé (risque R5). |
| **Finance** | Transformer l'activité en chiffre d'affaires | Paiement, facturation | Contraintes propres (comptabilité, obligations légales, ERP) ; la finance consomme les locations terminées mais ne les modifie pas. |
| **Référentiels** | Détenir la version unique des données partagées | Référentiel clients, référentiel véhicules | Ces données sont utilisées par **toutes** les autres zones. Les isoler garantit un seul identifiant (risque R2) et un seul propriétaire. |
| **Pilotage** | Mesurer et décider | Indicateurs, reporting | Lit les données de toutes les zones, n'en modifie aucune. Le séparer évite que le reporting dépende des bases de production. |

Cas discutés :
- **Localisation** : rattachée aux opérations et non au référentiel véhicules, car c'est une donnée qui change en continu (position GPS), pas une donnée de référence.
- **Incidents et réparations** : rattachés aux opérations plutôt qu'à une zone « maintenance » séparée, car leur effet principal est de rendre un véhicule indisponible. Ils mettent à jour le **statut** du véhicule dans le référentiel.
- **Fidélité** : dans la relation client ; elle a besoin des locations terminées, qu'elle reçoit par événement.

## 6. Propriétaires des données de référence

Chaque donnée de référence a **un seul propriétaire**, seul autorisé à la créer et la modifier. Les autres zones la lisent ou en reçoivent les changements.

| Donnée | Zone propriétaire | Propriétaire (rôle) | Identifiant unique | Qui la lit |
|---|---|---|---|---|
| Client | Référentiels | Responsable Data clients (avec la direction commerciale) | Identifiant maître (`MASTER-xxx`) ; email normalisé unique | Relation client, opérations, finance, pilotage |
| Véhicule (fiche, type, tarif, statut) | Référentiels | Responsable flotte | Identifiant flotte ; immatriculation unique | Opérations, finance, pilotage |
| Réservation | Opérations de mobilité | Responsable des opérations | Identifiant réservation | Relation client, finance, pilotage |
| Incident | Opérations de mobilité | Responsable maintenance | Identifiant incident | Référentiel véhicules (statut), pilotage |
| Facture, paiement | Finance | Directeur financier | Numéro de facture (ERP) | Relation client, pilotage |
| Indicateur | Pilotage | Contrôle de gestion | Code indicateur | Direction |

## 7. Échanges entre zones

| # | Source | Cible | Donnée échangée | Mode | Fréquence |
|---|---|---|---|---|---|
| E1 | Relation client | Référentiels | Demande de création / modification d'un client | API (synchrone) | À chaque inscription |
| E2 | Référentiels | Relation client, finance | Client créé / modifié / fusionné | Événement | Temps réel |
| E3 | Opérations | Référentiels | Lecture client et véhicule (existence, statut, tarif) | API (synchrone) | À chaque réservation |
| E4 | Opérations | Référentiels | Changement de statut véhicule (panne, réparé) | API | À chaque incident |
| E5 | Opérations | Finance | Location terminée (durée, tarif, client) | Événement | À chaque restitution |
| E6 | Opérations | Relation client | Réservation créée / annulée (confirmation, fidélité) | Événement | Temps réel |
| E7 | Finance | Relation client | Facture émise, paiement reçu | Événement | À chaque facture |
| E8 | Toutes | Pilotage | Événements métier et données de référence | Événements + chargement BI | Continu / quotidien |

```mermaid
flowchart LR
    RC[Relation client]
    OM[Opérations de mobilité]
    FI[Finance]
    RF[(Référentiels)]
    PI[Pilotage]
    RC -- "E1 API" --> RF
    RF -. "E2 évt" .-> RC
    RF -. "E2 évt" .-> FI
    OM -- "E3/E4 API" --> RF
    OM -. "E5 évt" .-> FI
    OM -. "E6 évt" .-> RC
    FI -. "E7 évt" .-> RC
    RC -. E8 .-> PI
    OM -. E8 .-> PI
    FI -. E8 .-> PI
    RF -. E8 .-> PI
```

Traits pleins : appels API synchrones (on a besoin de la réponse tout de suite). Pointillés : événements (on informe sans attendre, ce qui évite le couplage direct entre applications).

## 8. Règles d'urbanisation retenues

1. **Une donnée, un propriétaire** : seule la zone propriétaire écrit la donnée de référence.
2. **Pas d'accès direct à la base d'une autre zone** : on passe par son API ou on écoute ses événements.
3. **Plus d'export manuel** : tout échange est un flux identifié (tableau §7), authentifié et journalisé.
4. **Le pilotage lit, il n'écrit pas.**
5. **Le prototype** applique ces règles à petite échelle : une API modulaire avec trois domaines (clients, véhicules, réservations) et une base unique, ce qui est accepté par l'énoncé pour limiter la charge (voir ADR-01).
