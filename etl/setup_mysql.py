#!/usr/bin/env python3
"""
setup_mysql.py — Mise en place complète de la base en UNE commande, depuis Python.

Crée la base et les tables, charge le CSV PaySim par paquets, puis construit les index.
Conçu pour contourner les imports phpMyAdmin qui échouent : on utilise le connecteur
Python qui fonctionne déjà chez toi.

Usage (depuis le dossier du projet) :
    python etl/setup_mysql.py --csv data/paysim.csv
    # si root a un mot de passe :
    python etl/setup_mysql.py --csv data/paysim.csv --password TONMOTDEPASSE
"""
from __future__ import annotations
import argparse, os, re, sys, time
import polars as pl
import mysql.connector

RENAME = {
    "step": "step", "type": "type", "amount": "amount",
    "nameOrig": "name_orig", "oldbalanceOrg": "oldbalance_orig", "newbalanceOrig": "newbalance_orig",
    "nameDest": "name_dest", "oldbalanceDest": "oldbalance_dest", "newbalanceDest": "newbalance_dest",
    "isFraud": "is_fraud", "isFlaggedFraud": "is_flagged_fraud",
}
COLUMNS = list(RENAME.values())

INSERT_SQL = (
    "INSERT INTO transactions "
    "(step, type, amount, name_orig, oldbalance_orig, newbalance_orig, "
    " name_dest, oldbalance_dest, newbalance_dest, is_fraud, is_flagged_fraud) "
    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
)

TABLES = [
    """CREATE TABLE transactions (
        id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
        step INT UNSIGNED NOT NULL,
        type ENUM('CASH_IN','CASH_OUT','DEBIT','PAYMENT','TRANSFER') NOT NULL,
        amount DECIMAL(15,2) NOT NULL,
        name_orig VARCHAR(16) NOT NULL,
        oldbalance_orig DECIMAL(15,2) NOT NULL,
        newbalance_orig DECIMAL(15,2) NOT NULL,
        name_dest VARCHAR(16) NOT NULL,
        oldbalance_dest DECIMAL(15,2) NOT NULL,
        newbalance_dest DECIMAL(15,2) NOT NULL,
        is_fraud TINYINT(1) NOT NULL DEFAULT 0,
        is_flagged_fraud TINYINT(1) NOT NULL DEFAULT 0,
        PRIMARY KEY (id)
    ) ENGINE=InnoDB""",
    """CREATE TABLE transaction_scores (
        transaction_id BIGINT UNSIGNED NOT NULL,
        fraud_score DECIMAL(7,6) NOT NULL,
        scored_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (transaction_id),
        CONSTRAINT fk_scores_tx FOREIGN KEY (transaction_id)
            REFERENCES transactions(id) ON DELETE CASCADE
    ) ENGINE=InnoDB""",
]

INDEXES = [
    "ALTER TABLE transactions ADD INDEX idx_type (type), "
    "ADD INDEX idx_step (step), ADD INDEX idx_is_fraud (is_fraud), "
    "ADD INDEX idx_type_fraud (type, is_fraud), "
    "ADD INDEX idx_name_orig (name_orig), ADD INDEX idx_name_dest (name_dest)",
    "ALTER TABLE transaction_scores ADD INDEX idx_fraud_score (fraud_score)",
]


def read_clean(csv_path: str) -> pl.DataFrame:
    df = pl.read_csv(csv_path)
    missing = [c for c in RENAME if c not in df.columns]
    if missing:
        sys.exit(f"Colonnes manquantes : {missing}\nColonnes trouvées : {df.columns}")
    df = df.rename(RENAME).select(COLUMNS)
    return df.with_columns(
        pl.col("step").cast(pl.Int32),
        pl.col("amount").cast(pl.Float64),
        pl.col("oldbalance_orig").cast(pl.Float64),
        pl.col("newbalance_orig").cast(pl.Float64),
        pl.col("oldbalance_dest").cast(pl.Float64),
        pl.col("newbalance_dest").cast(pl.Float64),
        pl.col("is_fraud").cast(pl.Int8),
        pl.col("is_flagged_fraud").cast(pl.Int8),
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", nargs="?", default="data/paysim.csv", const="data/paysim.csv",
                    help="Chemin du CSV PaySim (défaut : data/paysim.csv)")
    ap.add_argument("--host", default=os.getenv("DB_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "3306")))
    ap.add_argument("--user", default=os.getenv("DB_USER", "root"))
    ap.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    ap.add_argument("--database", default=os.getenv("DB_NAME", "momo_fraud"))
    ap.add_argument("--batch-size", type=int, default=20_000)
    args = ap.parse_args()

    if not os.path.exists(args.csv):
        sys.exit(f"Fichier introuvable : {args.csv}")
    if not re.fullmatch(r"[A-Za-z0-9_]+", args.database):
        sys.exit("Nom de base invalide (lettres, chiffres et _ uniquement).")

    print(f"Connexion à MySQL {args.host}:{args.port}…")
    conn = mysql.connector.connect(host=args.host, port=args.port,
                                   user=args.user, password=args.password)
    cur = conn.cursor()

    print("Réinitialisation de la base et création des tables…")
    cur.execute(f"DROP DATABASE IF EXISTS {args.database}")
    cur.execute(f"CREATE DATABASE {args.database} CHARACTER SET utf8mb4")
    cur.execute(f"USE {args.database}")
    for stmt in TABLES:
        cur.execute(stmt)
    conn.commit()

    print(f"Lecture de {args.csv}…")
    t0 = time.time()
    df = read_clean(args.csv)
    n = df.height
    print(f"  {n:,} lignes lues en {time.time() - t0:.1f}s")

    cur.execute("SET unique_checks=0")
    cur.execute("SET foreign_key_checks=0")
    print(f"Insertion par paquets de {args.batch_size:,}…")
    t0 = time.time()
    inserted = 0
    try:
        for offset in range(0, n, args.batch_size):
            batch = df.slice(offset, args.batch_size)
            cur.executemany(INSERT_SQL, batch.rows())
            conn.commit()
            inserted += batch.height
            print(f"  {inserted:,}/{n:,} ({inserted / n * 100:.1f}%)", end="\r")
    except mysql.connector.Error as e:
        sys.exit(f"\nErreur d'insertion : {e}\n"
                 "Astuce : relance avec un paquet plus petit, ex. --batch-size 5000.")
    print()
    cur.execute("SET foreign_key_checks=1")
    cur.execute("SET unique_checks=1")

    print("Création des index…")
    for stmt in INDEXES:
        cur.execute(stmt)
    conn.commit()

    cur.close()
    conn.close()
    print(f"\nTerminé : base '{args.database}' prête — {inserted:,} lignes chargées "
          f"en {time.time() - t0:.1f}s.")


if __name__ == "__main__":
    main()