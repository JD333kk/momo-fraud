<?php
// Configuration de la base. Valeurs par défaut = réglages XAMPP (root, sans mot de passe).
// Modifie ici si tes identifiants MySQL diffèrent.
return [
    'host'  => getenv('DB_HOST') ?: '127.0.0.1',
    'port'  => getenv('DB_PORT') ?: '3306',
    'user'  => getenv('DB_USER') ?: 'root',
    'pass'  => getenv('DB_PASSWORD') !== false ? getenv('DB_PASSWORD') : '',
    'name'  => getenv('DB_NAME') ?: 'momo_fraud',
    'seuil' => 0.5,   // score au-delà duquel une transaction devient une alerte
];
