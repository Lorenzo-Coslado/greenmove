# L5 — Référentiels, MDM et modèle de données

Ce document décrit le modèle de données du prototype de réservation, les règles métier garanties par PostgreSQL et la démarche de gestion des données de référence (MDM) proposée pour GreenMove. Le script correspondant est [`init.sql`](../init.sql).

## 1. Données de référence et propriétaires

L'audit ([L1](01-audit.md)) montre qu'un même client porte des identifiants différents dans le CRM des agences (`C001`), le portail web (`WEB23`) et l'ERP (`CL458`), et que l'état des véhicules vit dans des fichiers Excel. La cible crée deux référentiels, rattachés à la zone « Référentiels » de l'urbanisation ([L2](02-urbanisation.md)).

| Donnée | Référentiel cible | Propriétaire métier | Identifiant de référence | Consommateurs |
|---|---|---|---|---|
| Client | Référentiel clients (MDM) | Direction relation client, assistée d'un responsable Data | Identifiant maître `MASTER-xxx` | Portail, CRM, réservation, finance, BI |
| Véhicule | Référentiel flotte | Direction des opérations (maintenance) | Immatriculation ou identifiant flotte | Réservation, location, maintenance, BI |
| Réservation | Application de réservation (donnée transactionnelle) | Direction des opérations | Identifiant de réservation | Relation client, finance, BI |

Dans le prototype, ces trois domaines partagent une base PostgreSQL. C'est une simplification du TP : dans la cible, chaque référentiel garde sa base et publie ses changements (voir [L4](04-api.md), flux E2).

## 2. Modèle conceptuel

Un client et un véhicule peuvent être associés à zéro ou plusieurs réservations. Chaque réservation référence exactement un client et un véhicule. Un client maître regroupe zéro ou plusieurs identifiants sources.

```mermaid
erDiagram
    CLIENT ||--o{ RESERVATION : "effectue"
    VEHICULE ||--o{ RESERVATION : "est réservé par"
    CLIENT ||--o{ CLIENT_CORRESPONDANCE : "regroupe"

    CLIENT {
        int id PK "identifiant maître"
        string nom
        string prenom
        string email UK "normalisé"
        string telephone
        timestamptz cree_le
    }
    VEHICULE {
        int id PK
        string immatriculation UK
        string type "voiture, velo, trottinette"
        string statut "en_service, maintenance, hors_service"
        decimal tarif "supérieur à 0"
    }
    RESERVATION {
        int id PK
        int client_id FK
        int vehicule_id FK
        date debut
        date fin "exclusive, supérieure au début"
        string statut "active, annulee"
        timestamptz cree_le
        timestamptz annulee_le
    }
    CLIENT_CORRESPONDANCE {
        int id PK
        int client_id FK
        string systeme_source "CRM, WEB, ERP"
        string id_source
        string regle
        string valide_par
        timestamptz valide_le
    }
```

## 3. Modèle relationnel

Les clés primaires sont soulignées et les clés étrangères précédées de #.

- **client** (<u>id</u>, nom, prenom, email, telephone, cree_le)
- **vehicule** (<u>id</u>, immatriculation, type, statut, tarif)
- **reservation** (<u>id</u>, #client_id, #vehicule_id, debut, fin, statut, cree_le, annulee_le)
- **client_correspondance** (<u>id</u>, #client_id, systeme_source, id_source, regle, valide_par, valide_le)
- Vue **client_maitre** : code `MASTER-001`, coordonnées et liste des identifiants sources de chaque client

Les noms de colonnes (`id`, `client_id`, `vehicule_id`, `debut`, `fin`, `statut`) sont ceux du contrat HTTP. L'API n'a donc pas à les traduire.

## 4. Règles métier et leur garantie

Chaque règle de l'énoncé est garantie par la base elle-même. Elle s'applique même si un autre programme que l'API écrit dans les tables.

| Règle | Mise en œuvre dans `init.sql` | Test |
|---|---|---|
| Email normalisé unique | `UNIQUE (email)` et `CHECK (email = lower(btrim(email)))` : la base refuse un email non normalisé, donc l'unicité porte sur la forme normalisée | T02 |
| Immatriculation unique | `UNIQUE (immatriculation)` | `check_contraintes.sql` |
| Client et véhicule existants | Clés étrangères `ON DELETE RESTRICT` : on ne peut pas supprimer un client ou un véhicule qui a un historique | T04 |
| Date de fin strictement après le début | `CHECK (fin > debut)` | T03 |
| Tarif positif | `CHECK (tarif > 0)` | `check_contraintes.sql` |
| Statuts fermés | `CHECK (statut IN (...))` sur véhicule et réservation | `check_contraintes.sql` |
| Pas de chevauchement de réservations actives | Contrainte d'exclusion `EXCLUDE USING gist (vehicule_id WITH =, daterange(debut, fin, '[)') WITH &&) WHERE (statut = 'active')` | T05, T10 |
| Annulation logique | `statut = 'annulee'` sans suppression ; un trigger renseigne `annulee_le` et interdit de réactiver une réservation annulée | T07, T08 |
| Véhicule en service | Vérifié par l'API dans la transaction de réservation (409) | Contrôle complémentaire |

**Pourquoi une contrainte d'exclusion plutôt qu'un contrôle dans l'API ?** Si deux demandes arrivent en même temps, chacune peut lire « véhicule libre » avant que l'autre n'ait écrit. Seule la base voit les deux insertions : la contrainte valide la première et rejette la seconde (erreur `23P01`), que l'API traduit en 409. C'est ce qui garantit T10. L'intervalle `[)` exclut la date de fin. Une réservation du 10 au 12 laisse donc le véhicule libre dès le 12, comme le prévoit le contrat. La clause `WHERE (statut = 'active')` fait qu'une réservation annulée libère la période (T08).

**Verrou sur le véhicule.** La contrainte suffit à empêcher la double réservation, mais elle ne garantit pas le bon code d'erreur. En pré-recette, avec 5 demandes simultanées sur le même créneau, PostgreSQL a parfois choisi de résoudre le conflit par un interblocage (`40P01 deadlock detected`). L'API recevait alors une erreur non prévue et répondait 500 au lieu de 409 (`[201, 500, 500, 500, 500]`). Les contraintes d'exclusion se comportent ainsi parce qu'elles n'ont pas le mécanisme d'insertion spéculative des index uniques.

La transaction de réservation verrouille donc d'abord la ligne du véhicule : `SELECT statut FROM vehicule WHERE id = %s FOR UPDATE`. Les demandes sur un même véhicule passent alors l'une après l'autre. La deuxième voit la réservation validée par la première et reçoit `23P01`, donc un 409. Ce verrou a deux autres effets :
- le statut lu (« en service ») ne peut pas changer avant la fin de la transaction ;
- les réservations de véhicules différents restent parallèles.

Avec ce verrou, la suite complète a été rejouée 30 fois sans aucun 500. Par précaution, l'API peut aussi traduire `40P01` en 409.

La règle « véhicule en service » n'est pas une contrainte SQL : un véhicule peut passer en maintenance alors qu'il a des réservations futures. Ces réservations restent valides et sont à traiter par le métier.

## 5. Jeu de données de test

Les données sont fictives et identiques au mode simulation de l'interface. On peut donc faire la démonstration avec ou sans API.

| Table | Contenu | Utilité pour la recette |
|---|---|---|
| client | 5 clients (Martin, Durand, Bernard, Petit, Moreau), emails `@example.com` | T01, T02 |
| vehicule | 2 voitures, 2 vélos (dont `GM-003-VE` en maintenance), 1 trottinette | Filtre des véhicules hors service |
| reservation | Véhicule 1 du 10 au 12/01/2027, véhicule 2 du 15 au 18/01/2027, véhicule 5 du 01 au 03/02/2027 | T05 (véhicule 1 occupé) ; véhicule 4 libre pour T06, dont la réservation reçoit l'identifiant 4 |
| client_correspondance | `C001` (CRM), `WEB23` (web), `CL458` (ERP) rattachés au client 1 | Exemple MDM, MASTER-001 |

## 6. Démarche MDM pour les clients

L'énoncé le rappelle : **les noms seuls ne prouvent pas une identité**. Deux « Paul Martin » peuvent être deux personnes. Le rapprochement suit donc cinq étapes.

```mermaid
flowchart LR
    A["Extraction<br/>CRM, web, ERP"] --> B["Normalisation<br/>email, téléphone, nom"]
    B --> C{"Correspondance ?"}
    C -->|"Email identique"| D["Rattachement automatique"]
    C -->|"Indices partiels<br/>(téléphone + nom)"| E["File de validation<br/>responsable Data"]
    C -->|"Aucune"| F["Nouvelle fiche maître"]
    E -->|"Validé"| D
    E -->|"Rejeté"| F
    D --> G["Table de correspondance<br/>+ provenance"]
    F --> G
```

1. **Normalisation**
   - Email : suppression des espaces de bord et passage en minuscules (` Paul.MARTIN@Example.com ` devient `paul.martin@example.com`).
   - Téléphone : chiffres seuls au format international (`06 00-00.00.01` devient `+33600000001`).
   - Nom : suppression des accents et des espaces superflus, servant uniquement à la comparaison.
2. **Correspondance certaine**
   - Un email normalisé identique rattache automatiquement l'identifiant source à la fiche maître.
   - Dans le prototype, c'est la règle appliquée à l'inscription : un email déjà connu donne un 409 au lieu de créer un doublon.
3. **Correspondance probable**
   - Un même téléphone avec un nom proche, ou un même nom et prénom avec une date de naissance identique, ne suffit pas.
   - Le cas part dans une file de validation humaine traitée par le responsable Data.
4. **Validation**
   - Le responsable Data confirme ou rejette le rapprochement.
   - La décision est tracée dans `valide_par` et `valide_le`.
5. **Conservation des identifiants sources**
   - Les identifiants `C001`, `WEB23` et `CL458` ne sont jamais supprimés.
   - Ils sont rattachés à la fiche maître dans la table de correspondance, ce qui permet de retrouver une facture ERP ancienne ou de revenir sur une fusion erronée.

### Exemple de table de correspondance

| Identifiant maître | Système source | Identifiant source | Règle de rapprochement | Validé par | Date |
|---|---|---|---|---|---|
| MASTER-001 | CRM agence | C001 | Email normalisé identique | Responsable Data | 05/01/2027 |
| MASTER-001 | Portail web | WEB23 | Email normalisé identique | Responsable Data | 05/01/2027 |
| MASTER-001 | ERP finance | CL458 | Téléphone normalisé et nom identiques | Responsable Data | 05/01/2027 |

Ces lignes sont chargées par `init.sql`. Pour les consulter avec leur provenance :

```sql
SELECT code_maitre, nom, prenom, identifiants_sources FROM client_maitre;
-- MASTER-001 | Martin | Paul | CRM:C001, ERP:CL458, WEB:WEB23
```

La fiche maître retient pour chaque attribut la source jugée la plus fiable. L'email vient du portail web, où le client le saisit lui-même et le confirme. L'adresse de facturation vient de l'ERP. Une fusion ou une modification validée est diffusée par événement aux applications consommatrices (flux E2 du [catalogue des flux](04-api.md)).

## 7. Règles de qualité

| Dimension | Règle GreenMove | Contrôle | Seuil cible |
|---|---|---|---|
| Complétude | Nom, prénom et email renseignés pour tout client ; immatriculation, type, statut et tarif pour tout véhicule | `NOT NULL` et `CHECK (btrim(nom) <> '')` en base ; taux de fiches complètes dans la BI | 100 % sur les champs obligatoires |
| Unicité | Un email normalisé et une immatriculation par fiche, un identifiant source par système | `UNIQUE` en base ; détection hebdomadaire des doublons probables (même téléphone) | 0 doublon certain ; doublons probables traités sous 5 jours |
| Validité | Email au format `partie@domaine`, dates ISO et fin après le début, statuts et types dans des listes fermées, tarif positif | `CHECK` en base, validation 400 dans l'API | 0 valeur invalide en base |
| Fraîcheur | Le statut d'un véhicule reflète son état réel avant toute réservation | Mise à jour synchrone du statut par la maintenance (flux E4), date de dernière mise à jour suivie dans la BI | Statut à jour en moins de 15 minutes |
| Cohérence | Aucune réservation active chevauchante, aucune réservation sans client ni véhicule | Contrainte d'exclusion et clés étrangères | 0 anomalie |

Les seuils sont des objectifs proposés à valider avec les propriétaires métier. Ce ne sont pas des mesures.

## 8. Gouvernance

- **Propriétaire.** Chaque référentiel a un propriétaire métier (tableau du §1) qui décide des règles. Le responsable Data les applique et arbitre les rapprochements ambigus.
- **Historique.**
  - Aucune réservation n'est supprimée : l'annulation est logique et datée (`annulee_le`).
  - Les clés étrangères `ON DELETE RESTRICT` empêchent d'effacer un client ou un véhicule qui a un historique.
  - Les rapprochements MDM conservent leur provenance et leur validateur.
  - Dans la cible, les modifications de fiches maîtres sont journalisées (qui, quand, avant, après).
- **Accès limités.**
  - La base n'est pas exposée hors du réseau Docker `backend` (voir [L7](07-cloud.md)).
  - L'API est le seul point d'écriture.
  - Dans la cible, l'application utilise un rôle SQL limité à `SELECT`, `INSERT` et `UPDATE` sur ses tables, sans `DELETE` ni droits de structure. Le rôle propriétaire du schéma est réservé aux migrations.
- **Données personnelles.**
  - Les données du prototype sont fictives (`@example.com`).
  - En production, la fiche client relève du RGPD : finalité, durée de conservation, droit d'accès et d'effacement par anonymisation de la fiche, ce qui préserve l'historique des réservations.
