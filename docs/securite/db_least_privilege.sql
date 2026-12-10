-- Rôle d'APPLICATION à moindre privilège pour SmartConnect.
-- À exécuter en super-utilisateur :
--   psql -U postgres -h localhost -d smartconnect_db -f docs\securite\db_least_privilege.sql
-- ⚠ Remplace CHANGE_ME_APP_PASSWORD par un mot de passe fort AVANT d'exécuter, et ne commite pas la valeur réelle.

CREATE ROLE smartconnect_app WITH LOGIN PASSWORD 'CHANGE_ME_APP_PASSWORD'
    NOSUPERUSER NOCREATEDB NOCREATEROLE;

GRANT CONNECT ON DATABASE smartconnect_db TO smartconnect_app;
GRANT USAGE ON SCHEMA public TO smartconnect_app;

-- Lecture / écriture de lignes uniquement (pas de DROP, ALTER, TRUNCATE, CREATE)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO smartconnect_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO smartconnect_app;

-- La table de suivi des migrations n'a pas à être accessible à l'application
REVOKE ALL ON TABLE alembic_version FROM smartconnect_app;

-- Les futures tables créées par les migrations (propriétaire : smartconnect_user) héritent de ces droits
ALTER DEFAULT PRIVILEGES FOR ROLE smartconnect_user IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO smartconnect_app;
ALTER DEFAULT PRIVILEGES FOR ROLE smartconnect_user IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO smartconnect_app;

-- PostgreSQL < 15 : par défaut tout le monde peut créer des objets dans « public ». On l'interdit.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
