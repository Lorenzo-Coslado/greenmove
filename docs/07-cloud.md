
# L7 — Cloud, sécurité et migration

> Auteur : Alpha Diallo — Architecte Cloud / Infrastructure
>
> Projet GreenMove 360

## 1. Contexte et objectifs

La modernisation du système d'information de GreenMove nécessite
une infrastructure capable d'accompagner l'évolution des activités
de location de véhicules électriques, vélos et trottinettes.

L'infrastructure cible doit répondre aux objectifs suivants :

- Améliorer la disponibilité des applications.
- Garantir la sécurité des données.
- Faciliter le déploiement des nouveaux services.
- Adapter les ressources à l'évolution des besoins.
- Réduire les risques liés à la migration.
- Assurer la continuité des activités des agences.
- Maîtriser les coûts d'exploitation.

Conformément à l'ADR-02, une stratégie d'hébergement hybride
est retenue pour accompagner progressivement la transformation
du système d'information.

## 2. Comparaison des modes d'hébergement

| Critère | Local (On-premise) | Cloud | Hybride |
|---|---|---|---|
| Investissement initial | Achat de serveurs, stockage et équipements réseau | Généralement réduit | Investissement progressif |
| Coûts récurrents | Électricité, maintenance, renouvellement | Facturation selon les ressources consommées | Combinaison des deux modèles |
| Évolutivité | Limitée par les équipements disponibles | Adaptation dynamique des ressources | Évolution progressive |
| Maintenance | Assurée par GreenMove | Partiellement déléguée au fournisseur | Responsabilités partagées |
| Disponibilité | Dépend de la redondance locale | Dépend des services et de leur configuration | Dépend des deux environnements |
| Complexité | Administration locale | Administration des services Cloud | Gestion de deux environnements |
| Sécurité | Contrôle direct des équipements | Responsabilité partagée | Politique commune aux deux environnements |
| Migration | Conservation de l'existant | Transfert des applications et données | Migration progressive |
| Réversibilité | Dépend des technologies utilisées | Dépend des services sélectionnés | Maintien temporaire de l'existant |

### 2.1 Choix retenu

L'hébergement hybride permet de conserver temporairement les
applications historiques tout en déployant progressivement
les nouveaux services dans Microsoft Azure.

Cette approche limite les risques d'interruption et facilite
la migration par étapes.

Elle nécessite cependant une gouvernance commune, une supervision
centralisée et une sécurisation des communications entre les
environnements locaux et Cloud.

## 3. Architecture Cloud Azure

### 3.1 Schéma d'architecture

```mermaid
flowchart TB
    U[Clients et collaborateurs]

    subgraph AZURE[Microsoft Azure]
        ID[Microsoft Entra ID]
        ING[Ingress HTTPS]

        subgraph VNET[Azure Virtual Network]
            subgraph ACA[Azure Container Apps]
                UI[Interface Streamlit]
                API[API Flask]
            end

            DB[(PostgreSQL Flexible Server)]
            VPN[Azure VPN Gateway]
        end

        ACR[Azure Container Registry]
        KV[Azure Key Vault]
        MON[Azure Monitor et Log Analytics]
        BK[Retention des sauvegardes PostgreSQL]

        ING --> UI
        UI -->|API interne| API
        API -->|SQL chiffre TLS| DB
        API -->|Identite managee| KV
        ACR --> UI
        ACR --> API
        UI -. Journaux .-> MON
        API -. Journaux .-> MON
        DB -. Metriques .-> MON
        DB --> BK
    end

    subgraph LOCAL[Infrastructure locale GreenMove]
        ERP[ERP historique]
        CRM[CRM historique]
        LEG[Applications existantes]
        FW[Pare-feu et passerelle VPN]

        ERP --> FW
        CRM --> FW
        LEG --> FW
    end

    U -->|HTTPS| ING
    U <-->|Authentification| ID
    ING -. Controle des identites .-> ID
    FW <-->|VPN site a site| VPN
    VPN <--> API
```

### 3.2 Services Azure retenus

| Service | Fonction | Justification |
|---|---|---|
| Azure Container Apps | Hébergement de Flask et Streamlit | Exécution de conteneurs sans administrer directement les serveurs |
| Azure Container Registry | Stockage des images Docker | Centralisation et gestion des versions des images |
| Azure Database for PostgreSQL Flexible Server | Base de données managée | Administration simplifiée, sauvegardes et restauration |
| Azure Virtual Network | Réseau privé Azure | Isolation des ressources et contrôle des communications |
| Azure VPN Gateway | Connexion entre Azure et le SI local | Sécurisation des échanges avec les applications historiques |
| Azure Key Vault | Gestion des secrets | Protection des mots de passe et informations sensibles |
| Microsoft Entra ID | Gestion des identités | Authentification et contrôle des accès |
| Azure Monitor | Supervision | Collecte des métriques et déclenchement des alertes |
| Log Analytics | Centralisation des journaux | Analyse des incidents et diagnostic |
| Sauvegardes PostgreSQL | Protection des données | Restauration après incident ou erreur humaine |

### 3.3 Modèle de services Cloud

L'architecture privilégie les services managés de type PaaS
(Platform as a Service).

GreenMove reste responsable de ses applications, de ses données,
de la configuration de la sécurité et des autorisations.

Microsoft assure la gestion de l'infrastructure sous-jacente
des services managés.

Cette approche réduit la charge d'administration par rapport
à une infrastructure composée uniquement de machines virtuelles.

### 3.4 Organisation des flux

| Source | Destination | Protocole | Utilité |
|---|---|---|---|
| Utilisateur | Interface web | HTTPS/443 | Accès sécurisé à l'application |
| Interface Streamlit | API Flask | HTTPS interne | Opérations de réservation |
| API Flask | PostgreSQL | TCP/5432 avec TLS | Consultation et modification des données |
| API Flask | Key Vault | HTTPS/443 | Récupération des secrets |
| Applications | Azure Monitor | HTTPS/443 | Transmission des journaux et métriques |
| Infrastructure locale | Azure | VPN IPsec | Échanges sécurisés avec le SI historique |

La base PostgreSQL ne doit pas être directement accessible
depuis Internet.

L'API dispose d'un accès interne et seules les interfaces
nécessitant un accès utilisateur sont publiées.

## 4. Transition de Docker Compose vers Azure

Le prototype local utilise Docker Compose pour orchestrer
les trois services nécessaires au processus de réservation.

L'architecture Cloud reprend les mêmes composants applicatifs,
tout en remplaçant certains éléments locaux par des services
managés.

| Prototype local | Architecture Azure |
|---|---|
| Conteneur Streamlit | Azure Container Apps |
| Conteneur Flask | Azure Container Apps |
| Images Docker locales | Azure Container Registry |
| Conteneur PostgreSQL 16 | PostgreSQL Flexible Server |
| Volume postgres_data | Stockage persistant managé |
| Réseaux Docker | Azure Virtual Network |
| Variables du fichier .env | Variables de configuration et Key Vault |
| Docker Compose logs | Azure Monitor et Log Analytics |
| Ports publiés sur l'hôte | Ingress HTTPS |

### 4.1 Déploiement cible

```mermaid
flowchart LR
    G[Depot Git]
    B[Construction des images Docker]
    T[Verification des images]
    R[Azure Container Registry]
    A[Azure Container Apps]
    M[Azure Monitor]

    G --> B
    B --> T
    T --> R
    R --> A
    A --> M
```

Les images Docker sont construites à partir du code source,
identifiées par une version puis stockées dans Azure Container
Registry.

Azure Container Apps récupère les images pour déployer
les applications.

Le versionnement des images facilite la reproductibilité
des déploiements et le retour vers une version précédente.

## 5. Sécurité du système d'information

La sécurité repose sur les principes de confidentialité,
d'intégrité et de disponibilité des données.

### 5.1 Confidentialité, intégrité et disponibilité

| Principe | Objectif | Mesures |
|---|---|---|
| Confidentialité | Empêcher les accès non autorisés | Authentification, RBAC, TLS, réseau privé |
| Intégrité | Préserver l'exactitude des données | Transactions, contraintes PostgreSQL, journalisation |
| Disponibilité | Maintenir l'accès aux services | Supervision, redondance, sauvegardes et restauration |

### 5.2 Authentification et gestion des identités

Microsoft Entra ID permet de centraliser la gestion des identités
des collaborateurs.

Les mesures suivantes sont retenues :

- Authentification des utilisateurs.
- Authentification multifacteur pour les comptes sensibles.
- Séparation des comptes utilisateurs et administrateurs.
- Suppression des accès devenus inutiles.
- Utilisation d'identités managées pour les services Azure.
- Vérification régulière des autorisations.

L'authentification des clients du portail peut être assurée
par une solution de gestion des identités externes adaptée.

### 5.3 Gestion des autorisations

Le contrôle des accès repose sur le principe RBAC
(Role-Based Access Control) et le moindre privilège.

Deux niveaux d'autorisation sont distingués :

- Les rôles métier, gérés par l'application.
- Les rôles d'administration des ressources Azure.

| Profil métier | Autorisations |
|---|---|
| Client | Consulter les disponibilités et gérer ses réservations |
| Agent | Gérer les réservations dans son périmètre |
| Responsable | Consulter les indicateurs et superviser son activité |

| Profil technique | Autorisations |
|---|---|
| Administrateur infrastructure | Administrer les ressources nécessaires |
| Développeur | Déployer les applications dans son environnement |
| Identité de l'API | Accéder uniquement aux ressources nécessaires |
| Opérateur de supervision | Consulter les métriques et journaux autorisés |

Les autorisations métier doivent être vérifiées côté API,
et pas uniquement dans l'interface utilisateur.

### 5.4 Sécurité réseau

L'architecture réseau applique les mesures suivantes :

- Chiffrement TLS des communications.
- Publication de l'interface via HTTPS.
- Accès interne à l'API.
- Isolation de PostgreSQL dans un réseau privé.
- Absence d'accès public direct à PostgreSQL.
- Filtrage des flux réseau.
- Connexion VPN site à site avec l'infrastructure locale.
- Limitation des communications aux flux nécessaires.

### 5.5 Gestion des secrets

Les informations sensibles ne doivent jamais être stockées
directement dans le code source ou dans le dépôt Git.

Azure Key Vault permet de centraliser :

- Les mots de passe de base de données.
- Les clés d'API.
- Les certificats et autres secrets nécessaires.

Les applications utilisent des identités managées lorsque
cela est possible pour accéder aux secrets autorisés.

Dans le prototype local, les variables sont définies dans
le fichier `.env`, exclu du dépôt Git.

### 5.6 Sécurité des conteneurs

Les mesures suivantes sont recommandées :

- Utiliser des images de base maintenues.
- Limiter les dépendances installées.
- Mettre régulièrement à jour les images.
- Analyser les vulnérabilités des images Docker.
- Ne pas intégrer de secrets dans les images.
- Exécuter les applications avec des privilèges minimaux.
- Versionner les images déployées.

### 5.7 Protection des données personnelles

GreenMove traite des données personnelles liées aux clients
et aux réservations.

Les mesures de protection doivent respecter les principes
du RGPD :

- Collecter uniquement les données nécessaires.
- Limiter l'accès aux personnes autorisées.
- Définir des durées de conservation.
- Chiffrer les données et les communications.
- Assurer la traçabilité des accès.
- Permettre l'exercice des droits des personnes concernées.
- Prévoir une procédure de gestion des violations de données.

Les ressources Cloud contenant les données personnelles
sont de préférence hébergées dans une région européenne.

La conformité doit également prendre en compte les contrats
du fournisseur et les éventuels transferts de données.

## 6. Supervision et gestion des incidents

Azure Monitor et Log Analytics permettent de centraliser
la supervision des ressources et des applications.

### 6.1 Indicateurs et alertes

| Indicateur | Seuil proposé | Action |
|---|---|---|
| Utilisation CPU | Supérieure à 80 % pendant 10 minutes | Vérifier la charge et les ressources |
| Utilisation mémoire | Supérieure à 85 % pendant 10 minutes | Analyser la consommation mémoire |
| Erreurs HTTP 5xx | Supérieures à 5 % pendant 5 minutes | Analyser les journaux applicatifs |
| Disponibilité API | Trois contrôles consécutifs en échec | Déclencher une alerte |
| Stockage PostgreSQL | Supérieur à 80 % | Anticiper une extension du stockage |
| Échec de sauvegarde | Dès détection | Vérifier la protection des données |
| Échecs d'authentification | Augmentation anormale | Analyser une éventuelle tentative d'intrusion |
| Budget Azure | 80 % du budget mensuel | Examiner les dépenses |

Ces seuils constituent des valeurs initiales qui pourront
être ajustées selon les observations du pilote.

### 6.2 Gestion des incidents

```mermaid
flowchart LR
    D[Detection]
    A[Alerte]
    Q[Qualification]
    C[Correction]
    V[Verification]
    R[Retour experience]

    D --> A --> Q --> C --> V --> R
```

Chaque incident significatif doit être documenté afin
d'identifier sa cause, son impact et les mesures permettant
d'éviter sa répétition.

## 7. Continuité et reprise d'activité

### 7.1 Objectifs RPO et RTO

| Indicateur | Objectif | Définition |
|---|---|---|
| RPO | 24 heures maximum | Perte de données maximale acceptable exprimée en durée |
| RTO | 4 heures maximum | Durée maximale acceptable pour rétablir le service |

Le RPO de 24 heures constitue un objectif initial permettant
de limiter la perte de données à une journée d'activité.

Pour les réservations, une restauration à un point dans le
temps plus récent doit être privilégiée afin de réduire
les pertes et les opérations de rapprochement.

Le RTO de 4 heures vise à limiter l'interruption des activités
de réservation et de gestion des agences.

Ces valeurs sont des objectifs de continuité et non des
garanties fournies automatiquement par les services Azure.

Leur respect doit être vérifié par des exercices de restauration.

### 7.2 Stratégie de sauvegarde

| Élément | Stratégie |
|---|---|
| PostgreSQL | Sauvegardes automatiques du service managé |
| Journaux transactionnels | Restauration à un point dans le temps |
| Rétention | 14 jours pour la politique initiale |
| Données critiques | Export complémentaire chiffré et protégé |
| Code source | Versionnement dans Git |
| Images Docker | Versionnement dans Azure Container Registry |
| Configuration | Documentation et scripts de déploiement versionnés |
| Secrets | Protection et mécanismes de récupération Key Vault |

La stratégie s'inspire du principe 3-2-1 :

- Trois copies des données.
- Deux supports ou systèmes de stockage distincts.
- Une copie isolée de l'environnement principal.

Les exports complémentaires doivent disposer de droits
d'accès et de politiques de conservation indépendants.

### 7.3 Procédure de restauration

En cas de perte ou de corruption de données :

1. Identifier l'incident et son périmètre.
2. Suspendre les écritures si nécessaire.
3. Identifier le point de restauration approprié.
4. Restaurer PostgreSQL sur une instance de récupération.
5. Vérifier l'intégrité et la cohérence des données.
6. Reconfigurer l'API vers la base restaurée.
7. Vérifier les fonctionnalités critiques.
8. Réouvrir progressivement le service.
9. Documenter l'incident et mesurer les délais réels.

### 7.4 PCA et PRA

Le Plan de Continuité d'Activité (PCA) définit les mesures
permettant de maintenir les activités essentielles pendant
un incident.

Le Plan de Reprise d'Activité (PRA) définit les procédures
permettant de restaurer les services après une interruption.

| PCA | PRA |
|---|---|
| Maintien des activités prioritaires | Restauration des données |
| Procédures temporaires en agence | Redéploiement des applications |
| Communication avec les utilisateurs | Rétablissement des communications |
| Gestion des opérations en attente | Vérification de l'intégrité du SI |

## 8. Stratégie de migration

La migration est progressive afin de réduire les risques
et de préserver la continuité des activités.

### 8.1 Trajectoire de transformation

```mermaid
flowchart LR
    A[Audit du SI]
    B[MDM et qualite des donnees]
    C[Integration des applications]
    D[Conteneurisation]
    E[Migration Cloud]
    F[Optimisation]

    A --> B --> C --> D --> E --> F
```

| Phase | Actions | Résultat attendu |
|---|---|---|
| 1. Audit | Inventorier les applications, données et dépendances | Cartographie du SI existant |
| 2. MDM | Nettoyer, normaliser et rapprocher les données | Référentiels fiables |
| 3. Intégration | Standardiser les API et les échanges | Réduction des silos applicatifs |
| 4. Conteneurisation | Construire les images et organiser les services | Déploiement reproductible |
| 5. Migration Cloud | Déployer les services Azure et migrer les données | Infrastructure hybride opérationnelle |
| 6. Optimisation | Ajuster les ressources, coûts et mesures de sécurité | Stabilisation du SI cible |

### 8.2 Migration des données

La migration des données doit respecter les étapes suivantes :

1. Inventorier les sources de données.
2. Identifier les données obsolètes et les doublons.
3. Normaliser les informations.
4. Sauvegarder les données sources.
5. Préparer la base de données cible.
6. Importer les données.
7. Vérifier les volumes et les contraintes d'intégrité.
8. Réconcilier les données sources et cibles.
9. Valider les résultats avec les responsables métier.

Une attention particulière doit être portée aux clients,
aux véhicules et aux réservations actives.

## 9. Mise en place d'une agence pilote

Avant la généralisation du nouveau système, une agence
pilote est sélectionnée.

L'objectif est de valider l'architecture dans un périmètre
limité avant son déploiement dans l'ensemble des agences.

### 9.1 Déroulement du pilote

- Sélectionner une agence représentative.
- Former les collaborateurs concernés.
- Migrer les données nécessaires.
- Déployer les nouveaux services.
- Vérifier les opérations de réservation et d'annulation.
- Surveiller les performances et la disponibilité.
- Collecter les retours des utilisateurs.
- Corriger les anomalies identifiées.
- Valider le passage à la généralisation.

### 9.2 Critères de validation

| Critère | Résultat attendu |
|---|---|
| Réservations | Création et annulation fonctionnelles |
| Disponibilité des véhicules | Informations cohérentes |
| Données clients | Absence de doublons non résolus |
| Intégrité des données | Aucune incohérence critique |
| Sécurité | Accès limités aux utilisateurs autorisés |
| Sauvegarde | Restauration réalisable |
| Continuité | Respect des objectifs RPO et RTO |
| Utilisateurs | Validation par les responsables de l'agence |

La généralisation est conditionnée à la validation
des critères critiques.

## 10. Plan de retour arrière

Un retour arrière doit être possible en cas d'incident
majeur pendant la migration.

### 10.1 Conditions de déclenchement

- Perte ou corruption de données.
- Indisponibilité prolongée du service.
- Dysfonctionnement critique des réservations.
- Incohérences importantes entre les applications.
- Incident de sécurité majeur.

### 10.2 Procédure

1. Suspendre la migration.
2. Bloquer les nouvelles écritures sur le système cible.
3. Sauvegarder les opérations réalisées depuis la bascule.
4. Identifier les données à réconcilier.
5. Réintégrer les opérations validées dans le système précédent.
6. Rediriger les utilisateurs vers l'environnement précédent.
7. Vérifier la cohérence des réservations et des données.
8. Réouvrir les services.
9. Analyser les causes de l'échec.
10. Planifier une nouvelle tentative de migration.

```mermaid
flowchart TD
    M[Migration vers Azure]
    V{Validation du service}
    G[Generalisation]
    S[Suspension des ecritures]
    R[Reconciliation des donnees]
    A[Retour au systeme precedent]
    C[Correction des anomalies]

    M --> V
    V -->|Succes| G
    V -->|Echec critique| S
    S --> R --> A --> C
    C --> M
```

Les applications historiques doivent être conservées
pendant la période de transition.

Le retour arrière ne doit pas entraîner la perte silencieuse
des réservations effectuées après la bascule.

## 11. Analyse des risques

| Risque | Probabilité | Impact | Mesure de réduction | Validation |
|---|---|---|---|---|
| Perte de données | Moyenne | Critique | Sauvegardes, restauration à un point dans le temps | Exercice de restauration |
| Interruption de service | Moyenne | Élevé | Migration progressive, pilote, retour arrière | Simulation d'incident |
| Doublons clients | Élevée | Élevé | MDM, normalisation et contraintes d'unicité | Contrôle de qualité des données |
| Fuite de données | Moyenne | Critique | TLS, RBAC, réseau privé et Key Vault | Audit des accès et des flux |
| Surcoûts Cloud | Moyenne | Élevé | Budgets, alertes et ajustement des ressources | Analyse mensuelle des dépenses |
| Perte de connectivité | Moyenne | Élevé | Supervision réseau et procédures de continuité | Simulation de coupure |
| Incompatibilité applicative | Moyenne | Élevé | Vérification des dépendances et pilote | Tests fonctionnels |
| Compromission des secrets | Faible | Critique | Key Vault, rotation et moindre privilège | Vérification des autorisations |
| Dépendance fournisseur | Moyenne | Moyen | Conteneurs, PostgreSQL et documentation | Exercice de réversibilité |

Les niveaux de probabilité et d'impact constituent une
première estimation qualitative.

Ils doivent être réévalués au cours de la migration.

## 12. Maîtrise des coûts Cloud

La démarche FinOps permet d'adapter les dépenses Cloud
aux besoins réels de GreenMove.

Les principales mesures sont :

- Définir un budget mensuel.
- Configurer des alertes de consommation.
- Identifier les ressources par environnement et par service.
- Adapter les ressources à la charge réelle.
- Supprimer les ressources inutilisées.
- Ajuster la rétention des journaux.
- Surveiller les coûts de stockage et de transfert réseau.
- Réexaminer régulièrement les dépenses.

| Ressource | Facteurs de coût |
|---|---|
| Azure Container Apps | CPU, mémoire, durée d'exécution et requêtes |
| PostgreSQL Flexible Server | Calcul, stockage et sauvegardes |
| Azure Container Registry | Stockage et niveau de service |
| Azure VPN Gateway | Niveau de service et trafic |
| Azure Key Vault | Opérations et fonctionnalités utilisées |
| Azure Monitor | Volume de journaux et durée de conservation |

Une estimation financière détaillée devra prendre en compte
la charge réelle, le nombre d'utilisateurs, la région Azure
et les niveaux de service sélectionnés.

## 13. Conclusion

L'architecture hybride proposée permet à GreenMove de moderniser
progressivement son système d'information tout en préservant
la continuité des activités.

Docker facilite la standardisation des déploiements, tandis
que les services managés Azure apportent des possibilités
d'évolution, de supervision et de sécurisation.

La migration progressive, le pilote en agence, les sauvegardes
et le plan de retour arrière permettent de maîtriser les
principaux risques de transformation.

Cette architecture constitue une trajectoire cohérente vers
un système d'information mieux intégré, sécurisé et évolutif.

## 14. Références

### Documents du projet

- [L3 — Architecture cible](03-architecture-cible.md)
- [ADR-02 — Hébergement hybride](adr/002-hebergement-hybride.md)
- [Plan de travail](../TASKS.md)

### Documentation technique

- [Azure Container Apps](https://learn.microsoft.com/fr-fr/azure/container-apps/)
- [Azure Database for PostgreSQL](https://learn.microsoft.com/fr-fr/azure/postgresql/)
- [Azure Key Vault](https://learn.microsoft.com/fr-fr/azure/key-vault/)
- [Azure Monitor](https://learn.microsoft.com/fr-fr/azure/azure-monitor/)
- [Azure Virtual Network](https://learn.microsoft.com/fr-fr/azure/virtual-network/)
- [Microsoft Entra ID](https://learn.microsoft.com/fr-fr/entra/identity/)
- [Azure VPN Gateway](https://learn.microsoft.com/fr-fr/azure/vpn-gateway/)
- [Docker Compose](https://docs.docker.com/compose/)
- [CNIL](https://www.cnil.fr/)
