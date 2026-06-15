-- schema.sql — Phase 1 : base du projet de détection de fraude mobile money
-- Cible : MySQL 8 / MariaDB 10.4+
-- Ordre d'exécution : 1) schema.sql  2) load_paysim.py  3) indexes.sql  4) analysis.sql

CREATE DATABASE IF NOT EXISTS momo_fraud
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE momo_fraud;

DROP TABLE IF EXISTS transaction_scores;
DROP TABLE IF EXISTS transactions;

-- Table principale : une ligne = une transaction mobile money (jeu PaySim).
-- Chargée SANS index secondaires : on les ajoute après l'import (indexes.sql)
-- car insérer 6 M+ lignes dans une table non indexée est nettement plus rapide.
CREATE TABLE transactions (
  id                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  step              INT UNSIGNED   NOT NULL,            -- heure simulée (1..744)
  type              ENUM('CASH_IN','CASH_OUT','DEBIT','PAYMENT','TRANSFER') NOT NULL,
  amount            DECIMAL(15,2)  NOT NULL,            -- montant de l'opération
  name_orig         VARCHAR(16)    NOT NULL,            -- compte émetteur
  oldbalance_orig   DECIMAL(15,2)  NOT NULL,            -- solde émetteur avant
  newbalance_orig   DECIMAL(15,2)  NOT NULL,            -- solde émetteur après
  name_dest         VARCHAR(16)    NOT NULL,            -- compte destinataire
  oldbalance_dest   DECIMAL(15,2)  NOT NULL,            -- solde destinataire avant
  newbalance_dest   DECIMAL(15,2)  NOT NULL,            -- solde destinataire après
  is_fraud          TINYINT(1)     NOT NULL DEFAULT 0,  -- étiquette de fraude (vérité terrain)
  is_flagged_fraud  TINYINT(1)     NOT NULL DEFAULT 0,  -- alerte de la règle métier existante
  PRIMARY KEY (id)
) ENGINE=InnoDB;

-- Table des scores : alimentée en phase 2 par le modèle de ML (scoring par lot).
-- Séparée de `transactions` pour garder la donnée brute immuable.
CREATE TABLE transaction_scores (
  transaction_id  BIGINT UNSIGNED NOT NULL,
  fraud_score     DECIMAL(7,6)    NOT NULL,             -- probabilité de fraude [0,1]
  scored_at       TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (transaction_id),
  CONSTRAINT fk_scores_tx FOREIGN KEY (transaction_id)
    REFERENCES transactions(id) ON DELETE CASCADE
) ENGINE=InnoDB;
