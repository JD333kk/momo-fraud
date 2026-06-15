-- analysis.sql — Exploration de la base (phase 1).
-- À lancer une fois les données chargées et les index créés.
-- Chaque requête répond à une question utile pour la suite (feature engineering + modèle).
USE momo_fraud;

-- 1. Volume total, nombre de fraudes et taux de fraude global.
SELECT
  COUNT(*)                                   AS total_transactions,
  SUM(is_fraud)                              AS total_fraudes,
  ROUND(100 * SUM(is_fraud) / COUNT(*), 4)   AS taux_fraude_pct
FROM transactions;

-- 2. Répartition par type d'opération (volume et montants).
SELECT
  type,
  COUNT(*)               AS nb_transactions,
  ROUND(SUM(amount), 0)  AS montant_total,
  ROUND(AVG(amount), 0)  AS montant_moyen
FROM transactions
GROUP BY type
ORDER BY nb_transactions DESC;

-- 3. Fraude par type : confirme que la fraude ne touche que TRANSFER et CASH_OUT.
SELECT
  type,
  COUNT(*)                                   AS nb_transactions,
  SUM(is_fraud)                              AS nb_fraudes,
  ROUND(100 * SUM(is_fraud) / COUNT(*), 4)   AS taux_fraude_pct
FROM transactions
GROUP BY type
ORDER BY nb_fraudes DESC;

-- 4. Montants : transactions frauduleuses vs légitimes.
SELECT
  is_fraud,
  COUNT(*)               AS nb,
  ROUND(AVG(amount), 0)  AS montant_moyen,
  ROUND(MIN(amount), 0)  AS montant_min,
  ROUND(MAX(amount), 0)  AS montant_max
FROM transactions
GROUP BY is_fraud;

-- 5. Exposition financière : montant total emporté par la fraude.
SELECT
  ROUND(SUM(amount), 0)  AS pertes_frauduleuses,
  ROUND(AVG(amount), 0)  AS perte_moyenne_par_fraude
FROM transactions
WHERE is_fraud = 1;

-- 6. Efficacité de la règle métier existante (is_flagged_fraud) face à la vérité terrain.
SELECT
  is_fraud,
  is_flagged_fraud,
  COUNT(*) AS nb
FROM transactions
GROUP BY is_fraud, is_flagged_fraud
ORDER BY is_fraud DESC, is_flagged_fraud DESC;

-- 7. Signal clé : la fraude vide souvent le compte émetteur
--    (solde après = 0 alors que le solde avant était positif).
SELECT
  is_fraud,
  COUNT(*) AS nb,
  ROUND(100 * AVG(newbalance_orig = 0 AND oldbalance_orig > 0), 2) AS pct_compte_vide
FROM transactions
WHERE type IN ('TRANSFER','CASH_OUT')
GROUP BY is_fraud;

-- 8. Incohérence du solde émetteur : old - amount != new (indice de manipulation).
SELECT
  is_fraud,
  COUNT(*) AS nb,
  ROUND(100 * AVG(ABS(oldbalance_orig - amount - newbalance_orig) > 0.01), 2) AS pct_incoherent
FROM transactions
WHERE type IN ('TRANSFER','CASH_OUT')
GROUP BY is_fraud;

-- 9. Rythme temporel : fraude par heure de la journée (step modulo 24).
SELECT
  step % 24                                  AS heure,
  COUNT(*)                                   AS nb_transactions,
  SUM(is_fraud)                              AS nb_fraudes,
  ROUND(100 * SUM(is_fraud) / COUNT(*), 4)   AS taux_fraude_pct
FROM transactions
GROUP BY step % 24
ORDER BY heure;

-- 10. Comptes destinataires recevant le plus de transactions frauduleuses.
SELECT
  name_dest,
  COUNT(*)               AS nb_fraudes,
  ROUND(SUM(amount), 0)  AS montant_recu
FROM transactions
WHERE is_fraud = 1
GROUP BY name_dest
ORDER BY nb_fraudes DESC
LIMIT 20;
