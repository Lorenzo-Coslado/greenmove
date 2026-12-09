-- Vérifie les règles métier directement dans PostgreSQL, sans l'API.
-- Tout est exécuté dans une transaction annulée : la base n'est pas modifiée.
--
--   docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < tests/check_contraintes.sql
--
-- Chaque bloc affiche "OK ..." ; une règle non respectée arrête le script en erreur.

BEGIN;

DO $$
DECLARE
    attendu text;
BEGIN
    -- Jeu de données minimal de l'énoncé
    IF (SELECT count(*) FROM client) < 5 OR (SELECT count(*) FROM vehicule) < 5
       OR (SELECT count(*) FROM reservation) < 3 THEN
        RAISE EXCEPTION 'Jeu de données incomplet';
    END IF;
    RAISE NOTICE 'OK données : 5 clients, 5 véhicules, 3 réservations minimum';

    -- Chaque INSERT/UPDATE ci-dessous doit être refusé par la contrainte indiquée
    FOR attendu IN SELECT unnest(ARRAY[
        'client_email_unique', 'client_email_normalise', 'client_email_format',
        'vehicule_immatriculation_unique', 'vehicule_tarif_positif', 'vehicule_statut_valide',
        'reservation_periode_valide', 'reservation_client_id_fkey', 'reservation_sans_chevauchement'])
    LOOP
        BEGIN
            CASE attendu
            WHEN 'client_email_unique' THEN
                INSERT INTO client (nom, prenom, email) VALUES ('X', 'Y', 'paul.martin@example.com');
            WHEN 'client_email_normalise' THEN
                INSERT INTO client (nom, prenom, email) VALUES ('X', 'Y', 'Paul.Martin@Example.com');
            WHEN 'client_email_format' THEN
                INSERT INTO client (nom, prenom, email) VALUES ('X', 'Y', 'sans-arobase');
            WHEN 'vehicule_immatriculation_unique' THEN
                INSERT INTO vehicule (immatriculation, type, tarif) VALUES ('GM-001-EV', 'voiture', 10);
            WHEN 'vehicule_tarif_positif' THEN
                INSERT INTO vehicule (immatriculation, type, tarif) VALUES ('GM-999-EV', 'voiture', 0);
            WHEN 'vehicule_statut_valide' THEN
                UPDATE vehicule SET statut = 'volé' WHERE id = 1;
            WHEN 'reservation_periode_valide' THEN
                INSERT INTO reservation (client_id, vehicule_id, debut, fin) VALUES (1, 4, '2027-01-12', '2027-01-10');
            WHEN 'reservation_client_id_fkey' THEN
                INSERT INTO reservation (client_id, vehicule_id, debut, fin) VALUES (999999, 4, '2027-01-10', '2027-01-12');
            WHEN 'reservation_sans_chevauchement' THEN   -- T05 / T10 au niveau base
                INSERT INTO reservation (client_id, vehicule_id, debut, fin) VALUES (2, 1, '2027-01-11', '2027-01-13');
            END CASE;
            RAISE EXCEPTION 'ÉCHEC % : opération acceptée alors qu''elle devait être refusée', attendu;
        EXCEPTION
            WHEN unique_violation OR check_violation OR foreign_key_violation OR exclusion_violation THEN
                IF SQLERRM NOT LIKE '%' || attendu || '%' THEN
                    RAISE EXCEPTION 'ÉCHEC % : refus par une autre règle (%)', attendu, SQLERRM;
                END IF;
                RAISE NOTICE 'OK refusé par %', attendu;
        END;
    END LOOP;

    -- Fin exclusive : 12 -> 14 sur le véhicule 1 est accepté
    INSERT INTO reservation (client_id, vehicule_id, debut, fin) VALUES (2, 1, '2027-01-12', '2027-01-14');
    RAISE NOTICE 'OK fin exclusive : réservation dès le 12 acceptée';

    -- Annulation logique : la ligne reste, datée, et libère la période
    UPDATE reservation SET statut = 'annulee' WHERE id = 1;
    IF (SELECT annulee_le IS NULL FROM reservation WHERE id = 1) THEN
        RAISE EXCEPTION 'ÉCHEC : date d''annulation non renseignée';
    END IF;
    INSERT INTO reservation (client_id, vehicule_id, debut, fin) VALUES (2, 1, '2027-01-10', '2027-01-12');
    RAISE NOTICE 'OK annulation logique : historique conservé et période libérée';

    -- MDM : identifiants sources de MASTER-001
    IF (SELECT identifiants_sources FROM client_maitre WHERE code_maitre = 'MASTER-001')
       <> 'CRM:C001, ERP:CL458, WEB:WEB23' THEN
        RAISE EXCEPTION 'ÉCHEC : table de correspondance MASTER-001';
    END IF;
    RAISE NOTICE 'OK MDM : MASTER-001 = CRM:C001, ERP:CL458, WEB:WEB23';
END;
$$;

ROLLBACK;
