import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
    raise ValueError("Controllare le credenziali nel file .env")

CSV_FILE = BASE_DIR / "speedruns.csv"
BATCH_SIZE = 5000


def iter_batches(batch_size):
    with open(CSV_FILE, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        batch = []
        for row in reader:
            run_id = (row.get("run_id") or "").strip()
            igdb_id_raw = (row.get("igdb_id") or "").strip()
            if not run_id or not igdb_id_raw:
                continue

            batch.append({
                "run_id": run_id,
                "igdb_id": int(igdb_id_raw),
                "player_id": (row.get("player_id") or "").strip() or None,
                "category_id": (row.get("category_id") or "").strip() or None,
                "region_id": (row.get("region_id") or "").strip() or None,
                "platform_id": (row.get("platform_id") or "").strip() or None,
            })
            if len(batch) >= batch_size:
                yield batch
                batch = []
        if batch:
            yield batch


def import_relationships(tx, rows):
    query = """
    UNWIND $rows AS row
    MATCH (s:Speedrun {run_id: row.run_id})

    OPTIONAL MATCH (g:Game {igdb_id: row.igdb_id})
    FOREACH (_ IN CASE WHEN g IS NOT NULL THEN [1] ELSE [] END |
        MERGE (g)-[:HAS_SPEEDRUN]->(s)
    )

    WITH row, s
    OPTIONAL MATCH (sr:Speedrunner {player_id: row.player_id})
    FOREACH (_ IN CASE WHEN sr IS NOT NULL THEN [1] ELSE [] END |
        MERGE (s)-[:PERFORMED_BY]->(sr)
    )

    WITH row, s
    OPTIONAL MATCH (c:Category {category_id: row.category_id})
    FOREACH (_ IN CASE WHEN c IS NOT NULL THEN [1] ELSE [] END |
        MERGE (s)-[:IN_CATEGORY]->(c)
    )

    WITH row, s
    OPTIONAL MATCH (r:Region {id: row.region_id})
    FOREACH (_ IN CASE WHEN r IS NOT NULL THEN [1] ELSE [] END |
        MERGE (s)-[:IN_REGION]->(r)
    )

    WITH row, s
    OPTIONAL MATCH (p:Platform)
    WHERE row.platform_id IS NOT NULL
      AND (p.canonical_name = row.platform_id OR row.platform_id IN p.speedrun_names)
    FOREACH (_ IN CASE WHEN p IS NOT NULL THEN [1] ELSE [] END |
        MERGE (s)-[:ON_PLATFORM]->(p)
    )

    RETURN count(*) AS processed
    """
    return tx.run(query, rows=rows).single()["processed"]


def main():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
    try:
        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjadb") as session:
            total = 0
            for batch in iter_batches(BATCH_SIZE):
                total += session.execute_write(import_relationships, batch)
                if total % 50000 == 0:
                    print(f"Relazioni speedrun elaborate: {total}...")

            print(f"Importazione relazioni speedrun completata! Righe elaborate: {total}")
    finally:
        driver.close()


if __name__ == "__main__":
    main()