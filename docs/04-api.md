# L4 — Contrat HTTP du prototype de réservation

Streamlit utilise l’adresse définie par `API_URL` (dans Compose, `http://api:5000`). Depuis l’hôte, les exemples sont relatifs à `http://localhost:5000`. Ce contrat décrit le comportement attendu pour l’implémentation et la recette.

## Conventions

Les POST acceptent un objet JSON avec `Content-Type: application/json`. Un JSON mal formé, un champ obligatoire absent ou un type incorrect entraîne un 400. Les identifiants sont des entiers positifs attribués par le serveur. Les listes sont des tableaux JSON, éventuellement vides (`[]`). Les exemples de listes ci-dessous montrent un élément pour illustrer leur structure.

Toutes les erreurs métier renvoient un objet JSON, par exemple `{"error":"Véhicule déjà réservé sur cette période."}`. Le code HTTP détermine le traitement et le message peut être affiché dans l’interface.

## Catalogue

| Opération | Exemple de requête | Succès | Erreurs métier |
|---|---|---|---|
| Lister les clients | `GET /api/clients` | 200, tableau de clients | Aucune entrée à valider |
| Créer un client | `POST /api/clients` | 201, client créé | 400 pour saisie invalide, 409 pour email déjà utilisé |
| Lister le parc, maintenance incluse | `GET /api/vehicules` | 200, tableau de véhicules | Aucune entrée à valider |
| Chercher les véhicules disponibles | `GET /api/vehicules/disponibles?debut=2027-01-10&fin=2027-01-12` | 200, tableau de véhicules | 400 pour période absente ou invalide |
| Consulter l’historique | `GET /api/reservations` | 200, tableau de réservations actives et annulées de tous les clients | Aucune entrée à valider |
| Réserver | `POST /api/reservations` | 201, réservation créée | 400 pour saisie invalide, 404 pour client ou véhicule inconnu, 409 pour véhicule hors service ou période occupée |
| Annuler | `DELETE /api/reservations/4` | 204, corps vide | 404 pour réservation inconnue |

Les GET et le DELETE se font sans corps. Pour annuler, remplacer le dernier segment par l’identifiant obtenu à la création. L’interface filtre l’historique par `client_id`.

### Clients

Exemple de réponse à la lecture des clients (200) :

```json
[{"id":1,"nom":"Martin","prenom":"Paul","email":"paul.martin@example.com","telephone":"0600000001"}]
```

Corps de création :

```json
{"nom":"Roux","prenom":"Alice","email":" Alice.Roux@example.com "}
```

Réponse de création (201) :

```json
{"id":6,"nom":"Roux","prenom":"Alice","email":"alice.roux@example.com","telephone":""}
```

Le nom et le prénom sont des chaînes non vides après suppression des espaces de bord. L’email est obligatoire et doit comporter une partie locale et un domaine séparés par un @. Le contrôle d’unicité porte sur l’email après suppression des espaces de bord et passage en minuscules. Le téléphone est une chaîne facultative pour conserver le zéro initial. Une omission ou une chaîne vide donne `""` dans la réponse.

### Véhicules

Exemple de réponse (200) commun aux deux lectures :

```json
[{"id":4,"immatriculation":"GM-004-VE","type":"velo","statut":"en_service","tarif":12.0}]
```

La recherche exige deux dates calendaires valides au format exact AAAA-MM-JJ, avec une fin strictement postérieure au début. Elle retient les véhicules en service dont aucune réservation active ne chevauche la période demandée. Il y a chevauchement si `début_existant < fin_demandée` et `début_demandé < fin_existante`. Une réservation du 10 au 12 laisse donc le véhicule disponible dès le 12, sous réserve de son état et des autres réservations.

### Réservations

Corps de création pour le véhicule 4 dans le jeu initial (T06) :

```json
{"client_id":1,"vehicule_id":4,"debut":"2027-01-10","fin":"2027-01-12"}
```

Les quatre champs sont obligatoires. Les dates suivent les mêmes règles que la recherche. Après validation de la transaction, la réponse (201) contient l’identifiant à utiliser pour T07 :

```json
{"id":4,"client_id":1,"vehicule_id":4,"debut":"2027-01-10","fin":"2027-01-12","statut":"active"}
```

Après le DELETE (204), une lecture de l’historique (200) inclut cette ligne :

```json
[{"id":4,"client_id":1,"vehicule_id":4,"debut":"2027-01-10","fin":"2027-01-12","statut":"annulee"}]
```

Annuler à nouveau cette réservation connue renvoie 204. La période libérée permet une nouvelle création (T08), avec un nouvel identifiant.

## Flux de création

```mermaid
flowchart TD
    A["Streamlit envoie la demande"] --> B{"Champs et période valides ?"}
    B -->|Non| E400["400"]
    B -->|Oui| C{"Client et véhicule connus en transaction ?"}
    C -->|Non| E404["404"]
    C -->|Oui| D{"En service et disponible ?"}
    D -->|Non| E409["409"]
    D -->|Oui| I["Insérer la réservation active"]
    I --> K{"Contrainte anti-chevauchement respectée ?"}
    K -->|Non| R["Rollback puis 409"]
    K -->|Oui| S["Commit puis 201 avec la réservation"]
```

Une consultation des disponibilités ne bloque aucun créneau. Si deux créations concurrentes visent le même véhicule libre sur des périodes qui se chevauchent, la contrainte d’exclusion PostgreSQL sur les réservations actives garantit une seule insertion validée (T10). L’API traduit la violation de cette contrainte en 409.

## Flux entre applications dans la cible

| Échange | Mode et raison |
|---|---|
| Relation client → référentiel clients (E1) | À l’inscription, l’appel synchrone rend immédiatement l’identifiant ou le conflit d’email. |
| Opérations → référentiels (E3, E4) | La réservation requiert une réponse immédiate sur le client et le véhicule. Lors d’un incident, la mise à jour synchrone du statut rend le véhicule indisponible. |
| Référentiels → relation client et finance (E2) | Après validation, un événement diffuse une création, modification ou fusion de fiche maître. |
| Opérations → relation client ou finance (E5, E6) | La création ou l’annulation confirmée déclenche une notification client. La restitution déclenche séparément la facturation. |
| Finance → relation client (E7) | Un événement signale une facture émise ou un paiement reçu. |
| Domaines → pilotage (E8) | Les événements et chargements périodiques alimentent les indicateurs. |

Les références E1 à E8 reprennent la cartographie de Lorenzo. Dans le prototype, Streamlit appelle Flask en HTTP, les trois modules collaborent dans le même processus et Flask accède à PostgreSQL. La diffusion d’événements concerne l’architecture cible. Voir la [décision d’architecture](adr/001-api-modulaire-unique.md).
