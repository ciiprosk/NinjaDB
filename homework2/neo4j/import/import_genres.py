import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
    raise ValueError("Controllare le credenziali nel file .env")

CSV_FILE = BASE_DIR / "genres.csv"
BATCH_SIZE = 1000


def read_genres():
    genres = []
    with open(CSV_FILE, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or "name" not in reader.fieldnames:
            raise ValueError("Colonna CSV mancante. Richiesta: {'name'}")

        for row_number, row in enumerate(reader, start=2):
            name = (row["name"] or "").strip()
            if not name:
                raise ValueError(f"Genere senza nome alla riga {row_number}")
            genres.append({"name": name})

    names = [g["name"] for g in genres]
    if len(names) != len(set(names)):
        raise ValueError("Sono presenti generi duplicati nel CSV")

    return genres


def import_genres(tx, genres):
    query = """
    UNWIND $genres AS genre
    MERGE (:Genre {name: genre.name})
    """
    tx.run(query, genres=genres).consume()


def main():
    genres = read_genres()
    print(f"Generi letti dal CSV: {len(genres)}")

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
    try:
        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjadb") as session:
            session.run("""
                CREATE CONSTRAINT genre_name_unique IF NOT EXISTS
                FOR (g:Genre)
                REQUIRE g.name IS UNIQUE
            """).consume()

            for start in range(0, len(genres), BATCH_SIZE):
                session.execute_write(import_genres, genres[start:start + BATCH_SIZE])

            total = session.run("MATCH (g:Genre) RETURN count(g) AS total").single()["total"]
            print(f"Importazione completata! Nodi :Genre in Neo4j: {total}")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
