-- =====================================================================
-- GreenMove 360 : schéma et données de test du prototype de réservation
-- Exécuté une seule fois par PostgreSQL 16 au premier démarrage
-- (monté dans /docker-entrypoint-initdb.d par compose.yaml).
-- Données 100 % fictives.
-- =====================================================================

-- Nécessaire pour combiner "=" (entier) et "&&" (période) dans une
-- contrainte d'exclusion GiST.
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- ---------------------------------------------------------------------
-- Référentiel clients
-- L'id est l'identifiant maître (MASTER-xxx dans la démarche MDM).
-- ---------------------------------------------------------------------
CREATE TABLE client (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom         VARCHAR(100) NOT NULL,
    prenom      VARCHAR(100) NOT NULL,
    email       VARCHAR(255) NOT NULL,
    telephone   VARCHAR(20)  NOT NULL DEFAULT '',   -- texte : garde le 0 initial
    cree_le     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT client_email_unique     UNIQUE (email),
    CONSTRAINT client_nom_non_vide     CHECK (btrim(nom) <> ''),
    CONSTRAINT client_prenom_non_vide  CHECK (btrim(prenom) <> ''),
    -- l'email est stocké normalisé : l'unicité porte donc sur la forme normalisée
    CONSTRAINT client_email_normalise  CHECK (email = lower(btrim(email))),
    CONSTRAINT client_email_format     CHECK (email ~ '^[^@\s]+@[^@\s]+$')
);

-- ---------------------------------------------------------------------
-- Référentiel véhicules (flotte)
-- ---------------------------------------------------------------------
CREATE TABLE vehicule (
    id               INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    immatriculation  VARCHAR(20)  NOT NULL,
    type             VARCHAR(20)  NOT NULL,
    statut           VARCHAR(20)  NOT NULL DEFAULT 'en_service',
    tarif            NUMERIC(8,2) NOT NULL,               -- tarif journalier en euros
    CONSTRAINT vehicule_immatriculation_unique UNIQUE (immatriculation),
    CONSTRAINT vehicule_type_valide   CHECK (type IN ('voiture', 'velo', 'trottinette')),
    CONSTRAINT vehicule_statut_valide CHECK (statut IN ('en_service', 'maintenance', 'hors_service')),
    CONSTRAINT vehicule_tarif_positif CHECK (tarif > 0)
);

-- ---------------------------------------------------------------------
-- Réservations
-- Période [debut, fin) : la date de fin est exclusive.
-- Annulation logique : statut = 'annulee', la ligne est conservée.
-- ---------------------------------------------------------------------
CREATE TABLE reservation (
    id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id    INTEGER     NOT NULL REFERENCES client (id)   ON DELETE RESTRICT,
    vehicule_id  INTEGER     NOT NULL REFERENCES vehicule (id) ON DELETE RESTRICT,
    debut        DATE        NOT NULL,
    fin          DATE        NOT NULL,
    statut       VARCHAR(10) NOT NULL DEFAULT 'active',
    cree_le      TIMESTAMPTZ NOT NULL DEFAULT now(),
    annulee_le   TIMESTAMPTZ,
    CONSTRAINT reservation_periode_valide CHECK (fin > debut),
    CONSTRAINT reservation_statut_valide  CHECK (statut IN ('active', 'annulee')),
    -- Deux réservations actives d'un même véhicule ne peuvent pas se chevaucher.
    -- '[)' : le 12 est libre pour une réservation 10 -> 12 (T05, T06, T10).
    CONSTRAINT reservation_sans_chevauchement
        EXCLUDE USING gist (
            vehicule_id WITH =,
            daterange(debut, fin, '[)') WITH &&
        ) WHERE (statut = 'active')
);

CREATE INDEX reservation_client_idx ON reservation (client_id);

-- Historique : date d'annulation renseignée automatiquement (l'API n'a
-- qu'à passer statut = 'annulee') ; une annulation est définitive.
CREATE FUNCTION reservation_historiser_annulation() RETURNS trigger AS $$
BEGIN
    IF OLD.statut = 'annulee' AND NEW.statut <> 'annulee' THEN
        RAISE EXCEPTION 'Une réservation annulée ne peut pas être réactivée.'
            USING ERRCODE = 'check_violation';
    END IF;
    IF NEW.statut = 'annulee' AND OLD.statut = 'active' THEN
        NEW.annulee_le := now();
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER reservation_annulation
    BEFORE UPDATE OF statut ON reservation
    FOR EACH ROW EXECUTE FUNCTION reservation_historiser_annulation();

-- ---------------------------------------------------------------------
-- MDM : correspondance entre l'identifiant maître et les identifiants
-- des applications sources (CRM agence, portail web, ERP).
-- Conserve la provenance et la validation humaine du rapprochement.
-- ---------------------------------------------------------------------
CREATE TABLE client_correspondance (
    id             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id      INTEGER      NOT NULL REFERENCES client (id) ON DELETE RESTRICT,
    systeme_source VARCHAR(10)  NOT NULL,
    id_source      VARCHAR(50)  NOT NULL,
    regle          VARCHAR(100) NOT NULL,      -- critère de rapprochement utilisé
    valide_par     VARCHAR(100),               -- responsable Data (NULL = en attente)
    valide_le      TIMESTAMPTZ,
    CONSTRAINT correspondance_source_unique UNIQUE (systeme_source, id_source),
    CONSTRAINT correspondance_systeme_valide CHECK (systeme_source IN ('CRM', 'WEB', 'ERP')),
    CONSTRAINT correspondance_validation_complete
        CHECK ((valide_par IS NULL) = (valide_le IS NULL))
);

-- Vue des fiches maîtres au format MASTER-001
CREATE VIEW client_maitre AS
SELECT 'MASTER-' || lpad(c.id::text, 3, '0') AS code_maitre,
       c.id, c.nom, c.prenom, c.email, c.telephone,
       coalesce(string_agg(cc.systeme_source || ':' || cc.id_source, ', '
                           ORDER BY cc.systeme_source), '') AS identifiants_sources
FROM client c
LEFT JOIN client_correspondance cc ON cc.client_id = c.id
GROUP BY c.id;

-- =====================================================================
-- Données de test (identiques au mode simulation de l'interface)
-- =====================================================================

INSERT INTO client (nom, prenom, email, telephone) VALUES
    ('Martin',  'Paul', 'paul.martin@example.com',  '0600000001'),
    ('Durand',  'Léa',  'lea.durand@example.com',   '0600000002'),
    ('Bernard', 'Hugo', 'hugo.bernard@example.com', '0600000003'),
    ('Petit',   'Emma', 'emma.petit@example.com',   '0600000004'),
    ('Moreau',  'Nina', 'nina.moreau@example.com',  '0600000005');

INSERT INTO vehicule (immatriculation, type, statut, tarif) VALUES
    ('GM-001-EV', 'voiture',     'en_service',  45.00),
    ('GM-002-EV', 'voiture',     'en_service',  50.00),
    ('GM-003-VE', 'velo',        'maintenance', 15.00),
    ('GM-004-VE', 'velo',        'en_service',  12.00),
    ('GM-005-TR', 'trottinette', 'en_service',   8.00);

-- La réservation 1 occupe le véhicule 1 du 10 au 12 janvier 2027 (T05 -> 409).
-- Le véhicule 4 reste libre sur cette période (T06 -> 201, id 4).
INSERT INTO reservation (client_id, vehicule_id, debut, fin) VALUES
    (1, 1, '2027-01-10', '2027-01-12'),
    (2, 2, '2027-01-15', '2027-01-18'),
    (3, 5, '2027-02-01', '2027-02-03');

-- Exemple MDM de l'énoncé : C001 (CRM), WEB23 (web) et CL458 (ERP)
-- désignent la même personne, rapprochée sur MASTER-001 après validation.
INSERT INTO client_correspondance (client_id, systeme_source, id_source, regle, valide_par, valide_le) VALUES
    (1, 'CRM', 'C001',  'email normalisé identique',             'Responsable Data', '2027-01-05 10:00+01'),
    (1, 'WEB', 'WEB23', 'email normalisé identique',             'Responsable Data', '2027-01-05 10:00+01'),
    (1, 'ERP', 'CL458', 'téléphone normalisé + nom identiques',  'Responsable Data', '2027-01-05 10:00+01');
