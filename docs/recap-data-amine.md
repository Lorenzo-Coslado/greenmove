# Récap — partie Architecte Data (Amine)

Ce que contient la branche `feat/amine-data`, comment le vérifier et ce que l'équipe doit savoir pour brancher son travail dessus.

## Livrables

| Fichier | Contenu | Livrable |
|---|---|---|
| [`init.sql`](../init.sql) | Schéma (`client`, `vehicule`, `reservation`, `client_correspondance`, vue `client_maitre`), contraintes métier, données fictives | L5, L6 |
| [`docs/05-data.md`](05-data.md) | Modèle conceptuel et relationnel, règles métier, démarche MDM, qualité, gouvernance | L5 |
| [`tests/test_api.py`](../tests/test_api.py) | Tests T01 à T08 et T10 (2 puis 5 requêtes simultanées), contrôles complémentaires du contrat | L6 |
| [`tests/check_contraintes.sql`](../tests/check_contraintes.sql) | 13 contrôles des règles directement dans PostgreSQL, sans modifier la base | L6 |
| [`docs/06-recette.md`](06-recette.md) | Trame de recette T01 à T10 et résultats de la pré-recette de la couche data | L6 |

## Points clés du schéma

- **Les noms de colonnes sont ceux du contrat HTTP** : `id`, `client_id`, `vehicule_id`, `debut`, `fin`, `statut`. L'API n'a rien à traduire.
- **L'email est stocké normalisé** (sans espaces de bord, en minuscules). La base refuse un email non normalisé, et l'unicité porte donc sur la forme normalisée.
- **Anti-chevauchement :** la contrainte `EXCLUDE USING gist` porte sur les réservations actives, avec une fin exclusive `[)`. Une réservation du 10 au 12 laisse donc le véhicule libre dès le 12.
- **Annulation logique :** passer `statut = 'annulee'` suffit. Un trigger renseigne `annulee_le` et interdit de réactiver la réservation. Annuler deux fois ne provoque pas d'erreur, ce qui permet à l'API de renvoyer 204 comme le prévoit le contrat.
- **Données de test identiques au mode simulation de l'UI** (`ui/api_client.py`). Sur une base neuve, la réservation créée par T06 reçoit l'identifiant 4.

## À faire côté API (Diogo)

1. **Verrouiller le véhicule au début de la transaction de réservation** :
   ```sql
   SELECT statut FROM vehicule WHERE id = %s FOR UPDATE
   ```
   Sans ce verrou, plusieurs `POST` simultanés sur le même créneau provoquent des interblocages PostgreSQL (`40P01`) : l'API renvoie 500 au lieu de 409. C'est reproduit en pré-recette avec `[201, 500, 500, 500, 500]`. Avec le verrou, 30 passes complètes de la suite de tests ont réussi sans aucun 500. Le détail est dans [05-data.md §4](05-data.md#4-règles-métier-et-leur-garantie).
2. Traduire les erreurs PostgreSQL :

   | Code SQLSTATE | Signification | Réponse HTTP |
   |---|---|---|
   | `23505` | Email déjà utilisé | 409 |
   | `23P01` | Chevauchement de réservations | 409 |
   | `40P01` | Interblocage (par précaution) | 409 |

3. `tarif` est un `NUMERIC` : le convertir en `float` pour renvoyer `12.0` en JSON.
4. Les dates sont de type `DATE` : les renvoyer au format `AAAA-MM-JJ`.

## Vérifier

```bash
# Contraintes en base (stack démarrée)
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < tests/check_contraintes.sql

# Tests de l'API (base neuve : docker compose down -v && docker compose up --build -d)
pip install -r tests/requirements.txt
pytest -v tests/
```

`init.sql` n'est exécuté qu'à la création du volume. Après une modification du schéma, il faut lancer `docker compose down -v` pour repartir d'une base neuve.

## Reste à faire

- [ ] Recette officielle sur l'API du projet après le merge de l'API (Diogo) et de `compose.yaml` (Alpha) : remplir les colonnes « Résultat réel », « Statut » et « Preuve » de `docs/06-recette.md`, et faire T09 (redémarrage des conteneurs).
- [ ] Exporter les schémas Mermaid de `05-data.md` en image pour le dossier PDF.
- [ ] Reviewer les PR d'Alpha.
- [ ] Optionnel : collection Postman dans `tests/`.
