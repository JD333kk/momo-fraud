<?php
// GET api/alerts.php?seuil=0.5&limit=100  -> file des transactions les plus risquées.
require __DIR__ . '/db.php';
$seuil = isset($_GET['seuil']) ? (float) $_GET['seuil'] : seuil_defaut();
$limit = isset($_GET['limit']) ? max(1, min(500, (int) $_GET['limit'])) : 100;

try {
    $pdo = db();
    // $limit est un entier validé -> interpolation sûre (LIMIT n'accepte pas de paramètre lié).
    $st = $pdo->prepare(
        "SELECT t.id, t.step, t.type, t.amount, t.name_orig, t.name_dest,
                t.is_fraud, ROUND(s.fraud_score, 4) AS score
         FROM transaction_scores s
         JOIN transactions t ON t.id = s.transaction_id
         WHERE s.fraud_score >= :seuil
         ORDER BY s.fraud_score DESC
         LIMIT $limit"
    );
    $st->execute([':seuil' => $seuil]);
    envoyer_json($st->fetchAll());
} catch (Throwable $e) {
    http_response_code(500);
    envoyer_json(['error' => $e->getMessage()]);
}
