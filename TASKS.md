# GreenMove 360 — Répartition du travail

> Projet de synthèse Architecture des SI · 5 jours · 4 devs
> À mettre à la racine du repo. Chacun coche ses cases au fil des PR.

## 1. Le scope en bref

| Bloc | Livrable | Points | Type |
|---|---|---|---|
| Audit AS-IS, inventaire, risques | L1 | 3 | Doc |
| Cartographies métier / fonctionnelle, zones, TO-BE, 2 ADR | L2, L3 | 4 | Doc + schémas |
| Catalogue API, flux, MDM, modèle relationnel, SQL | L4, L5 | 4 | Doc + code |
| Prototype Flask + Streamlit + PostgreSQL + Docker, tests T01–T10 | L6 | 4 | Code |
| Cloud, sécurité, migration, trajectoire | L7 | 3 | Doc + schéma |
| Dossier PDF (15–25 p.) + slides (8–10) + démo | L8 | 2 | Oral |

Le prof note **la cohérence des choix avant la quantité de code** : le minimum accepté est **une API Flask modulaire unique** (3 domaines : clients, véhicules, réservations) + Streamlit + PostgreSQL dans Docker Compose.

## 2. Qui fait quoi

Chaque personne a **un morceau de code du prototype + une ou deux parties du dossier**, pour environ **25 h** de travail chacun. Le reste des 35 h sert aux reviews, aux slides et à la répétition.

| Dev | Rôle | Code (prototype) | Doc (dossier) | Charge estimée |
|---|---|---|---|---|
| **Lorenzo** | Architecte entreprise + front | Interface Streamlit, setup du repo | L1 audit, L2 urbanisation, assemblage du dossier | ~25 h |
| **Diogo** | Architecte applicatif | API Flask (7 routes) | L4 catalogue API + flux, ADR-01 | ~25 h |
| **Amine** | Architecte data | `init.sql` + données, tests T01–T10 | L5 MDM + modèle relationnel, rapport de recette | ~25 h |
| **Alpha** | Architecte cloud | Docker Compose, Dockerfiles, persistance | L3 TO-BE + comparatif, L7 cloud/sécu/migration, ADR-02 | ~25 h |

Chacun prépare aussi **2 slides** sur sa partie et la présente à la soutenance.

---

## 3. To-do par personne

### Lorenzo — Architecte entreprise + interface (~25 h)

**Setup du repo — J1 matin, bloquant (~2 h)**
- [x] Créer le repo privé `greenmove`, inviter Diogo et Amine (Alpha : en attente de son identifiant GitHub)
- [x] Pousser l'arborescence vide sur `main` : `api/`, `ui/`, `docs/`, `tests/`, `.gitignore` (inclure `.env`), `.env.example`
- [x] `.github/pull_request_template.md`
- [ ] Protéger `main` : impossible sur un repo privé sans GitHub Pro → règle « pas de push direct » appliquée par l'équipe
- [ ] GitHub Project (kanban) avec une issue par case de ce fichier

**Code — interface Streamlit `ui/` (J3–J4, ~8 h)**
- [x] `ui/app.py` + `ui/requirements.txt` ; URL de l'API via variable d'environnement (`API_URL=http://api:5000`)
- [x] Petit module `ui/api_client.py` qui centralise les appels HTTP à l'API
- [x] Sélection d'un client (selectbox alimentée par `GET /api/clients`)
- [x] Formulaire de création de client (`POST /api/clients`, affichage du 409 si email déjà pris)
- [x] Choix d'une période (`date_input`) → tableau des véhicules disponibles
- [x] Bouton « Réserver » → message de succès ou erreur de l'API (400 / 404 / 409) affichée proprement
- [x] Liste des réservations du client + bouton « Annuler » (`DELETE`, rafraîchissement)
- [x] Mode simulation (sans API) + tests du parcours `ui/test_app.py`
- [x] Captures d'écran du parcours complet avec la vraie API (après merge de l'API)

**Doc — L1 audit (J1, ~6 h)**
- [x] `docs/01-audit.md` : contexte, acteurs, processus actuels (location, maintenance, finance)
- [x] Inventaire applicatif : application / propriétaire / données / criticité / dépendances / fréquence des échanges (CRM, portail web, ERP, Excel, exports manuels)
- [x] Schéma AS-IS (Mermaid, rendu directement par GitHub)
- [x] Tableau constats → impact → réponse proposée (silos, doublons, serveur local, Excel, reporting manuel)

**Doc — L2 urbanisation (J2, ~5 h)**
- [x] `docs/02-urbanisation.md` : les 4 couches (métier, fonctionnelle, applicative, technique) appliquées à GreenMove
- [x] Cartographie métier et fonctionnelle (Mermaid)
- [x] Zones (relation client, opérations mobilité, finance, référentiels, pilotage) + justification du rattachement de chaque fonction
- [x] Propriétaire de chaque donnée de référence + liste des échanges entre zones

**Fin de projet (J5, ~4 h)**
- [x] `README.md` final : présentation, prérequis, commandes de démarrage, liens vers les docs
- [ ] Assembler le dossier PDF et le squelette des slides
- [ ] Reviewer les PR de Diogo

---

### Diogo — Architecte applicatif / API (~25 h)

**Doc — contrat d'abord (J2, ~6 h)**
- [x] `docs/04-api.md` : catalogue des 7 endpoints (méthode, URL, body, réponses, codes 200/201/204/400/404/409), exemples JSON
- [x] Diagramme du flux « création de réservation » (saisie → validation → dispo ? → transaction SQL → 201/409)
- [x] Description des flux entre applications dans la cible (synchrone API vs événements)
- [x] ADR-01 `docs/adr/001-api-modulaire-unique.md` : une API modulaire vs 3 microservices (contexte, options, choix, conséquences)

**Code — API Flask `api/` (J3–J4, ~17 h)**
> Contrat déjà utilisé par l'interface : voir l'en-tête de `ui/api_client.py` (noms des champs JSON, `client_id` / `vehicule_id`, erreurs `{"error": ...}`).
- [x] Squelette : `app.py` + un Blueprint par domaine (`clients.py`, `vehicules.py`, `reservations.py`) + `db.py` (connexion via variables d'environnement)
- [x] Gestion d'erreurs JSON homogène (`{"error": "..."}`) + `api/requirements.txt`
- [x] `GET /api/clients`, `POST /api/clients` (email normalisé, 400 si champ manquant, 409 si doublon)
- [x] `GET /api/vehicules`, `GET /api/vehicules/disponibles?debut=&fin=` (400 si dates invalides)
- [x] `GET /api/reservations`
- [x] `POST /api/reservations` :
  - [x] 400 si dates invalides / non ISO / `fin <= debut`
  - [x] 404 si client ou véhicule inconnu
  - [x] 409 si véhicule hors service ou chevauchement (fin exclusive)
  - [x] insertion dans une transaction, conversion de l'erreur de contrainte PostgreSQL en 409 (pour T10)
- [x] `DELETE /api/reservations/<id>` → annulation logique (`statut = 'annulee'`), 204, 404 si inconnue

**Review (~2 h)**
- [ ] Reviewer les PR d'Amine

---

### Amine — Architecte data / BDD + tests (~25 h)

**Code — base de données (J1–J2, PR tôt car Diogo en dépend, ~6 h)**
- [x] `init.sql` : tables `client`, `vehicule`, `reservation` (PK, FK, `email` unique, `immatriculation` unique)
- [x] Contraintes métier : `CHECK (fin > debut)`, `CHECK (tarif > 0)`, statut véhicule (`en_service`, `maintenance`…), statut réservation (`active`, `annulee`)
- [x] Anti-chevauchement en base : extension `btree_gist` + `EXCLUDE USING gist (id_vehicule WITH =, daterange(debut, fin, '[)') WITH &&) WHERE (statut = 'active')` → garantit T05 et T10 même en concurrence
- [x] Données fictives : 5 clients, 5 véhicules, 3 réservations (dont véhicule 1 réservé du 10 au 12 janvier 2027 pour T05)

**Doc — L5 MDM et modèle (J3, ~7 h)**
- [x] `docs/05-data.md` : modèle conceptuel + relationnel (schémas Mermaid, à exporter en image pour le PDF), règles métier
- [x] Démarche MDM : normalisation email/téléphone, rapprochement, validation humaine, `MASTER-001`
- [x] Exemple de table de correspondance (C001 / CL458 / WEB23 → MASTER-001) avec provenance
- [x] Règles qualité (complétude, unicité, validité, fraîcheur) + gouvernance (propriétaire, historique, accès)

**Code — tests (J3–J4, ~8 h)**
- [x] `tests/test_api.py` (pytest + requests) couvrant T01 → T08
- [x] Test T10 : deux POST simultanés (threads) → une seule création
- [ ] Optionnel : collection Postman exportée dans `tests/`

**Doc — recette (J4, ~4 h)**
- [x] `docs/06-recette.md` : pour chaque test → date, préconditions, requête, attendu, résultat réel, statut, capture, explication des écarts
- [ ] Reviewer les PR d'Alpha

---

### Alpha — Architecte cloud / infra (~25 h)

**Code — conteneurisation (J1–J2, tout le monde en a besoin, ~6 h)**
- [x] `compose.yaml` : services `db` (postgres:16, volume nommé, `init.sql` monté dans `/docker-entrypoint-initdb.d`, **port non exposé**), `api` (port 5000), `ui` (port 8501)
- [x] `healthcheck` sur `db` + `depends_on: condition: service_healthy`
- [x] `api/Dockerfile`, `ui/Dockerfile`
- [x] `.env.example` (POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB, DATABASE_URL, API_URL) — jamais le vrai `.env` dans Git
- [x] Section « Démarrage » du README (commandes `docker compose ...`)
- [x] Vérifier et documenter T09 : `docker compose down` puis `up` → données conservées

**Doc — L3 architecture cible (J2–J3, ~7 h)**
- [x] `docs/03-architecture-cible.md` : schéma TO-BE (portail → API Gateway → CRM / Réservations / ERP → bus d'événements → MDM / BI) adapté et justifié
- [x] Tableau comparatif centralisé / distribué / cloud / hybride appliqué à GreenMove
- [x] ADR-02 `docs/adr/002-hebergement-hybride.md` (ou cloud, selon votre choix)

**Doc — L7 cloud, sécurité, migration (J4–J5, ~12 h)**
- [x] `docs/07-cloud.md` : architecture Azure théorique (Container Apps, PostgreSQL Flexible Server, Key Vault, Monitor, sauvegardes) + schéma
- [x] Tableau local / cloud / hybride (investissement, évolutivité, maintenance, complexité)
- [x] Sécurité : TLS, authentification, RBAC / droits minimaux, réseau privé pour SQL, secrets dans Key Vault, alertes
- [x] RPO 24 h / RTO 4 h justifiés (présentés comme objectifs, pas comme garanties)
- [x] Trajectoire (audit → MDM → intégration → conteneurisation → cloud), pilote dans une agence, plan de retour arrière
- [x] Tableau des risques (perte de données, interruption, doublons, fuite, surcoûts) → mesure → validation
- [ ] Reviewer les PR de Lorenzo

---

## 4. Ordre et dépendances

```
J1  Lorenzo: repo + squelette      ──► tout le monde peut brancher
J1  Amine:   init.sql (PR tôt)     ──► Diogo code l'API dessus
J2  Alpha:   compose.yaml          ──► tout le monde lance la stack en local
J2  Diogo:   docs/04-api.md        ──► Lorenzo code l'UI et Amine écrit les tests sur le contrat
J3–J4  API + UI + tests en parallèle
J4  merge final, recette complète T01–T10
J5  dossier, slides, répétition
```

En attendant que l'API soit mergée, Lorenzo peut avancer l'UI avec des réponses factices dans `api_client.py`, et Amine écrire ses tests à partir du contrat.

## 5. Règles Git (simples)

- `main` est protégée : **on ne pousse jamais directement dessus**.
- Une branche par tâche : `feat/<prenom>-<sujet>` (ex. `feat/diogo-api-reservations`, `feat/lorenzo-ui`, `docs/alpha-cloud`).
- Petites PR, souvent. Avant d'ouvrir une PR : se mettre à jour avec `main` et vérifier que `docker compose up --build` marche.
- Chaque PR : description (quoi / pourquoi / comment tester) + **1 review d'un autre membre** avant merge.
- Messages de commit : `feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `chore: ...`.
- Pas de secrets dans le repo (`.env` dans `.gitignore`), données 100 % fictives.

Reviews (chacun relit le travail dont il dépend) :

| Auteur | Reviewer |
|---|---|
| Lorenzo (UI, audit) | Alpha |
| Diogo (API) | Lorenzo |
| Amine (BDD, tests) | Diogo |
| Alpha (Docker, cloud) | Amine |

## 6. Définition de « fini »

- [x] `docker compose up --build -d` démarre les 3 services sans erreur
- [x] Dans Streamlit : choisir un client, voir les véhicules dispo, réserver, annuler
- [x] T01 → T10 passent, avec preuves dans `docs/06-recette.md`
- [ ] Dossier PDF + slides prêts, chacun sait présenter sa partie
