<?php
// GET api/transaction.php?id=123  -> détail d'une transaction + signaux explicatifs.
require __DIR__ . '/db.php';
$id = isset($_GET['id']) ? (int) $_GET['id'] : 0;

try {
    $pdo = db();
    $st = $pdo->prepare(
        "SELECT t.*, ROUND(s.fraud_score, 6) AS score
         FROM transactions t
         LEFT JOIN transaction_scores s ON s.transaction_id = t.id
         WHERE t.id = :id"
    );
    $st->execute([':id' => $id]);
    $row = $st->fetch();

    if (!$row) {
        http_response_code(404);
        envoyer_json(['error' => 'Transaction introuvable']);
        exit;
    }

    // Signaux qui expliquent le score (cohérents avec le feature engineering).
    $old = (float) $row['oldbalance_orig'];
    $new = (float) $row['newbalance_orig'];
    $amt = (float) $row['amount'];
    $row['compte_vide']  = ($new == 0 && $old > 0) ? 1 : 0;
    $row['err_orig']     = round($old - $amt - $new, 2);
    $row['ratio_solde']  = round($amt / ($old + 1), 3);

    envoyer_json($row);
} catch (Throwable $e) {
    http_response_code(500);
    envoyer_json(['error' => $e->getMessage()]);
}
