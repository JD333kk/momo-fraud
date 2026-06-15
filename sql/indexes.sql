-- indexes.sql — à exécuter APRÈS l'import des données (load_paysim.py).
-- Construire les index en une seule passe sur la table déjà remplie est
-- beaucoup plus rapide que de les maintenir pendant 6 M+ insertions.
USE momo_fraud;

ALTER TABLE transactions
  ADD INDEX idx_type        (type),
  ADD INDEX idx_step        (step),
  ADD INDEX idx_is_fraud    (is_fraud),
  ADD INDEX idx_type_fraud  (type, is_fraud),
  ADD INDEX idx_name_orig   (name_orig),
  ADD INDEX idx_name_dest   (name_dest);

ALTER TABLE transaction_scores
  ADD INDEX idx_fraud_score (fraud_score);
