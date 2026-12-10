# Bilan d’intégration du 10 décembre 2026

Références contrôlées par `git ls-remote --heads origin`. La branche locale `integration/greenmove-20261210` part de `main` (65e2566) et contient quatre fusions avec historique, dans l’ordre Diogo (9b0fd39), Amine (87b0387), Alpha (da266fa), Lorenzo (b41ac10). Git a fusionné README et TASKS automatiquement. La relecture a remplacé les mentions « à venir » et mis les cases techniques en accord avec la recette.

## Vérification contre les consignes

Sources : [énoncé étudiant original](../sujet/Projet-GreenMove_360_01_Enonce.pdf), notamment les pages 4 à 15, et [répartition de l’équipe](../TASKS.md). Le constat porte sur les fichiers de la branche locale intégrée.

| Attendu | État | Preuve et travail restant |
|---|---|---|
| L1 · Audit et AS-IS, p. 4 | Présent | [Inventaire, schéma, impacts et risques](01-audit.md), avec propriétaires, dépendances et fréquence des échanges. |
| L2 · Urbanisation, p. 5 | Présent | [Cartographies métier et fonctionnelle](02-urbanisation.md), quatre couches, cinq zones, propriétaires et échanges. |
| L3 · Cible et arbitrages, p. 6 | Présent | [AS-IS, TO-BE et comparaison](03-architecture-cible.md), [ADR API](adr/001-api-modulaire-unique.md), [ADR hébergement](adr/002-hebergement-hybride.md). |
| L4 · Sept routes et flux, p. 7 | Présent | [Catalogue HTTP et flux de création](04-api.md), trois blueprints dans api/, appels vérifiés sur Flask. |
| L5 · Référentiels, MDM et SQL, p. 8–9 | Présent | [Modèles et gouvernance](05-data.md), [initialisation SQL](../init.sql), 13 contrôles PostgreSQL dont la correspondance MASTER-001, l’unicité et l’exclusion de chevauchement. |
| L6 · Code, Compose, démarrage, p. 10 et 13 | Présent et exécuté | Trois services depuis un clone propre. Le Dockerfile charge maintenant api.app et les ports hôte sont configurables. Le README indique les commandes et les adresses. |
| L6 · T01–T10 et preuves, p. 14 | Présent et exécuté | [Rapport détaillé, journal et captures](06-recette.md). T10 inclut des demandes concurrentes. T09 compare les réponses HTTP avant et après recréation des conteneurs. |
| L7 · Cloud, sécurité, trajectoire, p. 11–12 | Présent | [Comparaison, cible Azure, sécurité, objectifs de reprise, agence pilote, retour arrière et risques](07-cloud.md). La conception cloud est théorique, conformément au sujet. |
| Dossier PDF, p. 15 | Manquant dans Git | Les chapitres Markdown et les preuves sont disponibles. Assembler le dossier de 15 à 25 pages hors annexes (format conseillé) et vérifier le rendu des schémas. Le PDF sous sujet/ est l’énoncé. |
| L8 · Présentation, p. 15 | Manquante dans Git | Construire le support de 8 à 10 diapositives et répartir les interventions. |
| L8 · Démonstration et oral | Partiel | Parcours réel exécuté dans Chrome, trois captures disponibles. Répétition collective et soutenance à réaliser (12 min + 5 min de questions, durée adaptable). |

Les reviews humaines, la protection de branche et le kanban restent ouverts dans TASKS. La collection Postman y est facultative. Aucune vérification des rendus éventuels hors dépôt ni de la prestation orale.

## Rejouer la recette

Suivre le [README](../README.md) et les [commandes réellement exécutées](06-recette.md#exécution-sur-le-clone-de-recette). Utiliser une base de recette dédiée : les tests écrivent des clients et des réservations. La pile gmrecette20261210 a été arrêtée après T09 ; son volume contient les données fictives et reste disponible dans Docker Desktop.
