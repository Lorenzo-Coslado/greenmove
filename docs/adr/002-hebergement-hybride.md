
# ADR-02 — Choix d'un hébergement hybride

## Informations générales

| Élément | Valeur |
|---|---|
| Identifiant | ADR-02 |
| Statut | Proposé |
| Auteur | Alpha Diallo |
| Rôle | Architecte Cloud / Infrastructure |
| Projet | GreenMove 360 |
| Date | 08/12/2026 |

## 1. Contexte

GreenMove souhaite moderniser son système d'information afin
d'améliorer l'intégration des applications, la disponibilité
des services, la sécurité et l'évolutivité de son infrastructure.

Le SI existant repose notamment sur des applications historiques
et une infrastructure locale.

Une migration complète et immédiate vers le Cloud pourrait
entraîner des interruptions de service, des difficultés
d'intégration et des risques de perte de données.

Il est donc nécessaire de choisir une stratégie d'hébergement
adaptée aux besoins de GreenMove et permettant une transformation
progressive du SI.

## 2. Critères de décision

Les critères retenus sont les suivants :

- Continuité des activités.
- Sécurité des applications et des données.
- Maîtrise des coûts.
- Évolutivité de l'infrastructure.
- Compatibilité avec les applications existantes.
- Facilité de maintenance.
- Réduction des risques de migration.
- Réversibilité des choix techniques.

## 3. Alternatives étudiées

### Option 1 — Hébergement entièrement local

L'ensemble des applications et des données reste hébergé
sur l'infrastructure interne de GreenMove.

**Avantages :**

- Maîtrise directe de l'infrastructure.
- Conservation des applications existantes.
- Contrôle physique des équipements.
- Faible dépendance à un fournisseur Cloud.

**Inconvénients :**

- Investissements matériels.
- Maintenance à la charge de GreenMove.
- Évolutivité limitée par les ressources disponibles.
- Mise en place de la haute disponibilité plus complexe.

### Option 2 — Hébergement entièrement Cloud

L'ensemble des applications et des données est progressivement
transféré vers Microsoft Azure, avec pour objectif de supprimer
l'infrastructure locale.

**Avantages :**

- Évolutivité des ressources.
- Accès à des services managés.
- Réduction de la maintenance matérielle.
- Possibilité d'automatiser les déploiements.

**Inconvénients :**

- Risques liés à la migration des applications historiques.
- Dépendance à la connectivité réseau.
- Dépendance au fournisseur Cloud.
- Nécessité de surveiller les coûts de consommation.

### Option 3 — Hébergement hybride

Les applications historiques restent temporairement hébergées
sur l'infrastructure locale, tandis que les nouveaux services
sont progressivement déployés dans le Cloud Azure.

**Avantages :**

- Migration progressive des applications.
- Préservation de la continuité des activités.
- Conservation temporaire des investissements existants.
- Accès aux services Cloud managés.
- Possibilité de retour arrière pendant la migration.

**Inconvénients :**

- Administration de deux environnements.
- Complexité des communications entre les infrastructures.
- Nécessité de sécuriser les échanges entre le SI local et Azure.
- Supervision et gouvernance plus complexes.

## 4. Comparaison des alternatives

| Critère | Local | Cloud | Hybride |
|---|---|---|---|
| Investissement initial | Matériel à financer | Généralement réduit | Progressif |
| Évolutivité | Limitée | Élevée | Progressive |
| Maintenance | Interne | Partiellement déléguée | Partagée |
| Complexité opérationnelle | Moyenne | Moyenne | Élevée |
| Compatibilité avec l'existant | Élevée | À vérifier | Élevée |
| Migration progressive | Limitée | Possible | Favorisée |
| Dépendance au Cloud | Faible | Élevée | Partielle |
| Risque de rupture avec l'existant | Faible | Plus élevé | Maîtrisable |

## 5. Décision retenue

L'hébergement hybride est retenu comme stratégie de transition
pour GreenMove 360.

Les applications historiques sont conservées temporairement
sur l'infrastructure locale.

Les nouveaux services sont destinés à être déployés
progressivement sur Microsoft Azure.

Le prototype de réservation repose sur Docker Compose afin
de faciliter la reproductibilité du déploiement et de préparer
la transition vers une plateforme de conteneurs managée.

Les services Azure envisagés sont :

- Azure Container Apps pour les applications conteneurisées.
- Azure Database for PostgreSQL Flexible Server pour les données.
- Azure Key Vault pour la gestion des secrets.
- Azure Monitor pour la supervision et les alertes.
- Les mécanismes de sauvegarde et de restauration adaptés
  aux services déployés.

## 6. Schéma de principe

```mermaid
flowchart LR
    U[Utilisateurs]

    subgraph LOCAL[Infrastructure locale]
        ERP[ERP historique]
        CRM[CRM historique]
        LEG[Applications existantes]
    end

    subgraph AZURE[Microsoft Azure]
        UI[Interface web]
        API[API de reservation]
        DB[(PostgreSQL Flexible Server)]
        KV[Key Vault]
        MON[Azure Monitor]

        UI --> API
        API --> DB
        API --> KV
        API --> MON
        UI --> MON
        DB --> MON
    end

    U -->|HTTPS| UI
    API <-->|Connexion securisee| ERP
    API <-->|Connexion securisee| CRM
    API <-->|Connexion securisee| LEG
```

## 7. Justification de la décision

L'hébergement hybride constitue un compromis entre
la conservation du SI existant et sa modernisation.

Cette approche permet à GreenMove de limiter les risques
d'une migration complète immédiate tout en bénéficiant
progressivement des avantages du Cloud.

Elle facilite également la mise en place d'un pilote
dans une agence avant une généralisation à l'ensemble
de l'organisation.

Le choix d'Azure repose sur la disponibilité de services
managés adaptés aux besoins du projet, notamment pour
les conteneurs, PostgreSQL, la gestion des secrets
et la supervision.

## 8. Conséquences de la décision

### Conséquences positives

- Migration progressive du système d'information.
- Réduction des risques de rupture de service.
- Amélioration de l'évolutivité.
- Standardisation des déploiements.
- Réduction progressive de la maintenance matérielle.
- Amélioration de la supervision.

### Contraintes supplémentaires

- Sécurisation des communications entre le SI local et Azure.
- Gestion des identités et des autorisations.
- Surveillance des coûts Cloud.
- Synchronisation et gouvernance des données.
- Administration temporaire de deux environnements.
- Mise en place de procédures de sauvegarde et de restauration.

## 9. Conditions de validation

La stratégie d'hébergement devra être évaluée selon
les critères suivants :

- Disponibilité des services pendant la migration.
- Intégrité et cohérence des données.
- Sécurité des communications.
- Maîtrise des coûts d'exploitation.
- Capacité de restauration.
- Respect des objectifs RPO de 24 heures et RTO de 4 heures.
- Validation du pilote avant généralisation.

## 10. Références internes

- [L3 — Architecture cible](../03-architecture-cible.md)
- [L7 — Cloud, sécurité et migration](../07-cloud.md)
- [Plan de travail](../../TASKS.md)
