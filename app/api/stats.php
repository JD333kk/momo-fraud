<?php
// GET api/stats.php?seuil=0.5  -> volume et montant des alertes par type d'opération.
require __DIR__ . '/db.php';
$seuil = isset($_GET['seuil']) ? (float) $_GET['seuil'] : seuil_defaut();

try {
    $pdo = db();
    $st = $pdo->prepare(
        "SELECT t.type, COUNT(*) AS nb, ROUND(SUM(t.amount), 0) AS montant
         FROM transaction_scores s
         JOIN transactions t ON t.id = s.transaction_id
         WHERE s.fraud_score >= :seuil
         GROUP BY t.type
         ORDER BY montant DESC"
    );
    $st->execute([':seuil' => $seuil]);
    envoyer_json($st->fetchAll());
} catch (Throwable $e) {
    http_response_code(500);
    envoyer_json(['error' => $e->getMessage()]);
}
