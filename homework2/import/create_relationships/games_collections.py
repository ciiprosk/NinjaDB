
import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# --------------------------------------------------
# CONFIGURAZIONE
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

# Carica il file .env due livelli sopra la cartella dello script
load_dotenv(BASE_DIR.parent.parent / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

DATABASE = "ninjaDB"

CSV_PATH = BASE_DIR / "collections_games.csv"

BATCH_SIZE = 1000


# --------------------------------------------------
# QUERY CYPHER
# --------------------------------------------------

QUERY = """
UNWIND $rows AS row

OPTIONAL MATCH (g:Game {igdb_id: toInteger(row.igdb_id)})
OPTIONAL MATCH (c:Collection {name: trim(row.name)})

WITH row, g, c

FOREACH (_ IN CASE
    WHEN g IS NOT NULL AND c IS NOT NULL THEN [1]
    ELSE []
END |
    MERGE (g)-[r:BELONGS_TO_COLLECTION]->(c)
    SET r.source = 'MongoDB'
)

RETURN
    count(*) AS processed,
    count(CASE WHEN g IS NULL THEN 1 END) AS missing_games,
    count(CASE WHEN c IS NULL THEN 1 END) AS missing_collections,
    count(CASE WHEN g IS NOT NULL AND c IS NOT NULL THEN 1 END) AS matched_pairs
"""


# --------------------------------------------------
# IMPORTAZIONE
# --------------------------------------------------

def import_collections_relationships():

    if not CSV_PATH.exists():
        raise FileNotFoundError(f"CSV non trovato: {CSV_PATH}")

    if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
        raise ValueError(
            "Credenziali Neo4j mancanti. "
            "Controlla NEO4J_URI, NEO4J_USERNAME e NEO4J_PASSWORD nel file .env"
        )

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    driver.verify_connectivity()
    print("Connessione a Neo4j stabilita.")

    total_processed = 0
    total_missing_games = 0
    total_missing_collections = 0
    total_matched_pairs = 0

    try:
        with open(CSV_PATH, mode="r", encoding="utf-8-sig", newline="") as file:

            reader = csv.DictReader(file)

            required_columns = {"name", "igdb_id"}
            if not required_columns.issubset(set(reader.fieldnames or [])):
                raise ValueError(
                    f"Il CSV deve contenere le colonne: {required_columns}"
                )

            batch = []

            with driver.session(database=DATABASE) as session:

                for row in reader:

                    name = (row.get("name") or "").strip()
                    igdb_id = (row.get("igdb_id") or "").strip()

                    if not name or not igdb_id:
                        continue

                    batch.append({
                        "name": name,
                        "igdb_id": igdb_id
                    })

                    if len(batch) >= BATCH_SIZE:

                        result = session.execute_write(
                            lambda tx: tx.run(
                                QUERY,
                                rows=batch
                            ).single()
                        )

                        total_processed += result["processed"]
                        total_missing_games += result["missing_games"]
                        total_missing_collections += result["missing_collections"]
                        total_matched_pairs += result["matched_pairs"]

                        print(
                            f"Processate {total_processed} righe..."
                        )

                        batch = []

                # Ultimo batch
                if batch:

                    result = session.execute_write(
                        lambda tx: tx.run(
                            QUERY,
                            rows=batch
                        ).single()
                    )

                    total_processed += result["processed"]
                    total_missing_games += result["missing_games"]
                    total_missing_collections += result["missing_collections"]
                    total_matched_pairs += result["matched_pairs"]

        print("\n--- RISULTATO IMPORTAZIONE ---")
        print(f"Righe processate: {total_processed}")
        print(f"Coppie Game-Collection trovate: {total_matched_pairs}")
        print(f"Game mancanti: {total_missing_games}")
        print(f"Collection mancanti: {total_missing_collections}")

    finally:
        driver.close()
        print("\nConnessione Neo4j chiusa.")


if __name__ == "__main__":
    import_collections_relationships()
