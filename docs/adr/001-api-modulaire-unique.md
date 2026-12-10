# ADR-01 — Une API Flask modulaire pour le prototype

**Statut** — Choix retenu dans le plan de l’équipe pour le prototype local.

## Contexte

En cinq jours, quatre personnes doivent livrer un parcours de réservation, en démontrer la fiabilité et documenter la modernisation du SI. Le parcours mobilise trois domaines. L’interface doit identifier le client, vérifier l’état du véhicule et obtenir un résultat définitif lors de la réservation, y compris si deux clients demandent le même créneau.

## Options examinées

| Option | Bénéfice pour GreenMove | Coût pour l’équipe |
|---|---|---|
| Une application Flask avec trois Blueprints et une base PostgreSQL | Un point d’entrée pour Streamlit. La transaction de réservation peut contrôler les références et s’appuyer sur une contrainte SQL. | Les modules partagent le cycle de déploiement, la base et la disponibilité du processus Flask. |
| Trois services autonomes pour les clients, les véhicules et les réservations | Chaque domaine peut évoluer, être déployé et dimensionné indépendamment. | Les contrôles interservices introduisent des appels réseau et des scénarios de panne partielle. Avec des données détenues par chaque service, il faut coordonner le statut de la flotte et l’acceptation d’une réservation. |

## Décision

Déployer une application Flask dans Compose, aux côtés de Streamlit et PostgreSQL. Le Blueprint clients gère les inscriptions et l’unicité de l’email. Le Blueprint véhicules expose le parc et la recherche de disponibilité. Le Blueprint réservations gère les créations, l’historique et les annulations. Les modules véhicules et réservations appliquent la même définition du chevauchement. PostgreSQL arbitre les insertions concurrentes.

## Conséquences et réexamen

Le contrat HTTP reste commun à l’interface et aux tests de recette. Une seule API est à construire et à diagnostiquer pendant la démonstration. Un changement de module entraîne le redéploiement de toute l’API, et une panne de celle-ci affecte les trois domaines.

Réexaminer ce choix si l’exploitation révèle un besoin de dimensionner la recherche de véhicules séparément ou si des équipes distinctes prennent en charge les domaines. Une extraction demandera de préciser la propriété des données et la cohérence entre le statut du véhicule et la réservation.

[Consulter le contrat HTTP et le flux de réservation](../04-api.md)
