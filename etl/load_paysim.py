#!/usr/bin/env python3
"""
load_paysim.py — Ingestion par paquets du jeu PaySim (6,3 M+ lignes) dans MySQL/MariaDB.

Lit le CSV PaySim avec Polars, normalise les colonnes en snake_case, puis insère
en lots dans la table `transactions` (phase 1 du projet de détection de fraude).

Pré-requis :
  - Avoir exécuté sql/schema.sql (crée la base et la table, sans index secondaires).
  - Télécharger PaySim sur Kaggle : "Synthetic Financial Datasets For Fraud Detection".
  - pip install -r requirements.txt
  - Renseigner les identifiants MySQL dans .env (voir .env.example).

Usage :
  python etl/load_paysim.py --csv data/PS_20174392719_1491204439457_log.csv
"""
from __future__ import annotations
import argparse
import os
import sys
import time

import polars as pl
import mysql.connector
from dotenv import load_dotenv

# Colonnes PaySim d'origine -> colonnes de la table (snake_case).
# Attention : PaySim mélange "oldbalanceOrg" (sans i) et "newbalanceOrig" (avec i).
RENAME = {
    "step": "step",
    "type": "type",
    "amount": "amount",
    "nameOrig": "name_orig",
    "oldbalanceOrg": "oldbalance_orig",
    "newbalanceOrig": "newbalance_orig",
    "nameDest": "name_dest",
    "oldbalanceDest": "oldbalance_dest",
    "newbalanceDest": "newbalance_dest",
    "isFraud": "is_fraud",
    "isFlaggedFraud": "is_flagged_fraud",
}
COLUMNS = list(RENAME.values())

INSERT_SQL = (
    "INSERT INTO transactions "
    "(step, type, amount, name_orig, oldbalance_orig, newbalance_orig, "
    " name_dest, oldbalance_dest, newbalance_dest, is_fraud, is_flagged_fraud) "
    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
)


def read_clean(csv_path: str) -> pl.DataFrame:
    """Lit le CSV PaySim et renvoie un DataFrame typé, colonnes en snake_case."""
    df = pl.read_csv(csv_path)
    missing = [c for c in RENAME if c not in df.columns]
    if missing:
        sys.exit(
            f"Colonnes manquantes dans le CSV : {missing}\n"
            f"Colonnes trouvées : {df.columns}"
        )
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
    load_dotenv()
    ap = argparse.ArgumentParser(description="Ingestion PaySim -> MySQL")
    ap.add_argument("--csv", required=True, help="Chemin du CSV PaySim")
    ap.add_argument("--host", default=os.getenv("DB_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "3306")))
    ap.add_argument("--user", default=os.getenv("DB_USER", "root"))
    ap.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    ap.add_argument("--database", default=os.getenv("DB_NAME", "momo_fraud"))
    ap.add_argument("--batch-size", type=int, default=50_000)
    args = ap.parse_args()

    if not os.path.exists(args.csv):
        sys.exit(f"Fichier introuvable : {args.csv}")

    print(f"Lecture de {args.csv} avec Polars…")
    t0 = time.time()
    df = read_clean(args.csv)
    n = df.height
    print(f"  {n:,} lignes lues en {time.time() - t0:.1f}s")

    conn = mysql.connector.connect(
        host=args.host, port=args.port, user=args.user,
        password=args.password, database=args.database,
    )
    cur = conn.cursor()
    # Accélère l'insertion en masse.
    cur.execute("SET autocommit=0")
    cur.execute("SET unique_checks=0")
    cur.execute("SET foreign_key_checks=0")

    print(f"Insertion par paquets de {args.batch_size:,}…")
    t0 = time.time()
    inserted = 0
    for offset in range(0, n, args.batch_size):
        batch = df.slice(offset, args.batch_size)
        cur.executemany(INSERT_SQL, batch.rows())
        conn.commit()
        inserted += batch.height
        print(f"  {inserted:,}/{n:,} ({inserted / n * 100:.1f}%)", end="\r")
    print()

    cur.execute("SET foreign_key_checks=1")
    cur.execute("SET unique_checks=1")
    cur.close()
    conn.close()
    print(f"Terminé : {inserted:,} lignes en {time.time() - t0:.1f}s")
    print("Étape suivante : mysql momo_fraud < sql/indexes.sql")


if __name__ == "__main__":
    main()
