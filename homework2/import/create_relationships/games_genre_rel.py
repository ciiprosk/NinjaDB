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

CSV_FILE = BASE_DIR / "genres_games.csv"
BATCH_SIZE = 1000


def read_relationships():
    rows = []
    with open(CSV_FILE, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required = {"name", "igdb_id"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"Colonne CSV mancanti. Richieste: {required}")

        for row_number, row in enumerate(reader, start=2):
            name = (row["name"] or "").strip()
            igdb_id_raw = (row["igdb_id"] or "").strip()
            if not name or not igdb_id_raw:
                raise ValueError(f"Valore mancante alla riga {row_number}")
            rows.append({"name": name, "igdb_id": int(igdb_id_raw)})

    if len({(r["igdb_id"], r["name"]) for r in rows}) != len(rows):
        raise ValueError("Sono presenti coppie Game-Genre duplicate")

    return rows


def import_relationships(tx, rows):
    query = """
    UNWIND $rows AS row
    OPTIONAL MATCH (g:Game {igdb_id: row.igdb_id})
    OPTIONAL MATCH (gen:Genre {name: row.name})
    WITH row, g, gen
    FOREACH (_ IN CASE WHEN g IS NOT NULL AND gen IS NOT NULL THEN [1] ELSE [] END |
        MERGE (g)-[:HAS_GENRE]->(gen)
    )
    RETURN
        count(*) AS processed,
        sum(CASE WHEN g IS NOT NULL AND gen IS NOT NULL THEN 1 ELSE 0 END) AS linked,
        sum(CASE WHEN g IS NULL THEN 1 ELSE 0 END) AS missing_games,
        sum(CASE WHEN gen IS NULL THEN 1 ELSE 0 END) AS missing_genres
    """
    return tx.run(query, rows=rows).single().data()


def main():
    rows = read_relationships()
    print(f"Relazioni lette dal CSV: {len(rows)}")

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
    try:
        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjadb") as session:
            totals = {"processed": 0, "linked": 0, "missing_games": 0, "missing_genres": 0}
            for start in range(0, len(rows), BATCH_SIZE):
                res = session.execute_write(import_relationships, rows[start:start + BATCH_SIZE])
                for k in totals:
                    totals[k] += res[k]

            total_rels = session.run("MATCH (:Game)-[r:HAS_GENRE]->(:Genre) RETURN count(r) AS total").single()["total"]
            print(f"Associazioni collegate: {totals['linked']} | Giochi mancanti: {totals['missing_games']} | Generi mancanti: {totals['missing_genres']}")
            print(f"Relazioni [:HAS_GENRE] totali nel grafo: {total_rels}")
    finally:
        driver.close()


if __name__ == "__main__":
    main()