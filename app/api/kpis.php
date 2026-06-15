<?php
// GET api/kpis.php?seuil=0.5  -> indicateurs synthétiques pour le tableau de bord.
require __DIR__ . '/db.php';
$seuil = isset($_GET['seuil']) ? (float) $_GET['seuil'] : seuil_defaut();

try {
    $pdo = db();
    $total = (int) $pdo->query("SELECT COUNT(*) AS n FROM transactions")->fetch()['n'];

    $st = $pdo->prepare(
        "SELECT COUNT(*) AS nb, COALESCE(SUM(t.amount), 0) AS expo
         FROM transaction_scores s
         JOIN transactions t ON t.id = s.transaction_id
         WHERE s.fraud_score >= :seuil"
    );
    $st->execute([':seuil' => $seuil]);
    $a = $st->fetch();

    // Taux de fraude réel (étiquettes connues) — sert au contrôle, pas à la production.
    $taux = $pdo->query("SELECT ROUND(100 * AVG(is_fraud), 4) AS t FROM transactions")->fetch()['t'];

    envoyer_json([
        'transactions'    => $total,
        'alertes'         => (int) $a['nb'],
        'exposition'      => (float) $a['expo'],
        'taux_fraude_pct' => (float) $taux,
        'seuil'           => $seuil,
    ]);
} catch (Throwable $e) {
    http_response_code(500);
    envoyer_json(['error' => $e->getMessage()]);
}
