#!/usr/bin/env python3
"""
Crea le relazioni tra Speedrun e Platform in Neo4j usando
speedrun_platforms_resolved.csv.

Relazione:
    (Speedrun)-[:ON_PLATFORM]->(Platform)

I nodi Platform devono essere già importati e avere la proprietà
canonical_name. I nodi Speedrun devono essere già importati e avere
la proprietà run_id.

File richiesti nella stessa cartella:
    .env
    speedrun_platforms_resolved.csv

Dipendenze:
    pip install neo4j python-dotenv

Esempio .env:
    NEO4J_URI=bolt://localhost:7687
    NEO4J_USER=neo4j
    NEO4J_PASSWORD=la_tua_password
    NEO4J_DATABASE=neo4j
"""

import csv
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# ============================================================
# CONFIGURAZIONE
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env")

CSV_FILE = BASE_DIR / "speedrun_platforms_resolved.csv"

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "ninjaDB")

BATCH_SIZE = 2000


# ============================================================
# QUERY CYPHER
# ============================================================

CREATE_CONSTRAINTS = [
    """
    CREATE CONSTRAINT speedrun_run_id_unique IF NOT EXISTS
    FOR (s:Speedrun) REQUIRE s.run_id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT platform_canonical_name_unique IF NOT EXISTS
    FOR (p:Platform) REQUIRE p.canonical_name IS UNIQUE
    """,
]

IMPORT_RELATIONSHIPS = """
UNWIND $rows AS row
MATCH (s:Speedrun {run_id: row.run_id})
MATCH (p:Platform {canonical_name: row.canonical_name})
MERGE (s)-[:ON_PLATFORM]->(p)
RETURN count(*) AS linked
"""


# ============================================================
# LETTURA CSV A BLOCCHI
# ============================================================

def read_batches(csv_path: Path, batch_size: int):
    with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = {"run_id", "canonical_name"}
        actual_columns = set(reader.fieldnames or [])

        missing = required_columns - actual_columns
        if missing:
            raise ValueError(
                f"Colonne mancanti nel CSV: {', '.join(sorted(missing))}"
            )

        batch = []
        for row in reader:
            run_id = (row.get("run_id") or "").strip()
            canonical_name = (row.get("canonical_name") or "").strip()

            if not run_id or not canonical_name:
                continue

            batch.append({
                "run_id": run_id,
                "canonical_name": canonical_name,
            })

            if len(batch) >= batch_size:
                yield batch
                batch = []

        if batch:
            yield batch


def import_batch(tx, rows):
    result = tx.run(IMPORT_RELATIONSHIPS, rows=rows)
    summary = result.consume()
    return summary.counters.relationships_created


# ============================================================
# ESECUZIONE
# ============================================================

def main():
    if not NEO4J_PASSWORD:
        raise RuntimeError(
            "NEO4J_PASSWORD non è impostata. Controlla il file .env."
        )

    if not CSV_FILE.is_file():
        raise FileNotFoundError(f"CSV non trovato: {CSV_FILE}")

    print("Connessione a Neo4j...")
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD),
    )

    total_rows = 0
    total_created = 0

    try:
        driver.verify_connectivity()

        with driver.session(database=NEO4J_DATABASE) as session:
            print("Verifica vincoli...")
            for query in CREATE_CONSTRAINTS:
                session.run(query).consume()

            print("\nImportazione relazioni ON_PLATFORM...")

            for batch in read_batches(CSV_FILE, BATCH_SIZE):
                created = session.execute_write(import_batch, batch)

                total_rows += len(batch)
                total_created += created

                print(
                    f"Righe elaborate: {total_rows:,} | "
                    f"Nuove relazioni create: {total_created:,}"
                )

            print("\nControllo finale...")
            result = session.run("""
                MATCH (:Speedrun)-[r:ON_PLATFORM]->(:Platform)
                RETURN count(r) AS total
            """).single()

            total_relationships = result["total"]

            missing = session.run("""
                MATCH (s:Speedrun)
                WHERE NOT EXISTS {
                    MATCH (s)-[:ON_PLATFORM]->(:Platform)
                }
                RETURN count(s) AS total
            """).single()["total"]

            print("\n========== RISULTATO ==========")
            print(f"Righe CSV elaborate: {total_rows:,}")
            print(f"Nuove relazioni create: {total_created:,}")
            print(f"Relazioni ON_PLATFORM totali: {total_relationships:,}")
            print(f"Speedrun senza piattaforma collegata: {missing:,}")
            print("================================")

    finally:
        driver.close()

    print("\nImportazione completata.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nERRORE: {error}", file=sys.stderr)
        sys.exit(1)
