import csv
import os
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent.parent
load_dotenv(ROOT_DIR / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "ninjadb")

CSV_FILE = BASE_DIR / "genres_games.csv"
BATCH_SIZE = 2000


def read_relationships():
    rows = []
    with open(CSV_FILE, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required = {"name", "igdb_id"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(
                "Il CSV deve contenere le colonne: name, igdb_id"
            )

        for row_number, row in enumerate(reader, start=2):
            genre_name = (row["name"] or "").strip()
            igdb_id = (row["igdb_id"] or "").strip()

            if not genre_name or not igdb_id:
                raise ValueError(
                    f"Valore mancante per name o igdb_id alla riga {row_number}"
                )

            try:
                igdb_id = int(igdb_id)
            except ValueError:
                raise ValueError(
                    f"igdb_id non numerico alla riga {row_number}: {igdb_id}"
                )

            rows.append({"name": genre_name, "igdb_id": igdb_id})

    # Evita di elaborare più volte la stessa coppia gioco-genere.
    unique_rows = {
        (row["igdb_id"], row["name"]): row
        for row in rows
    }
    if len(unique_rows) != len(rows):
        print(
            f"Nota: rimossi {len(rows) - len(unique_rows)} duplicati "
            "dallo stesso abbinamento gioco-genere."
        )

    return list(unique_rows.values())


def create_game_genre_relationships(tx, rows):
    query = """
    UNWIND $rows AS row
    MATCH (g:Game {igdb_id: row.igdb_id})
    MATCH (genre:Genre {name: row.name})
    MERGE (g)-[:HAS_GENRE]->(genre)
    RETURN count(*) AS matched_pairs
    """
    result = tx.run(query, rows=rows)
    record = result.single()
    return record["matched_pairs"] if record else 0


def count_unmatched_pairs(tx, rows):
    query = """
    UNWIND $rows AS row
    OPTIONAL MATCH (g:Game {igdb_id: row.igdb_id})
    OPTIONAL MATCH (genre:Genre {name: row.name})
    WITH g, genre
    RETURN
        sum(CASE WHEN g IS NULL THEN 1 ELSE 0 END) AS missing_games,
        sum(CASE WHEN genre IS NULL THEN 1 ELSE 0 END) AS missing_genres
    """
    record = tx.run(query, rows=rows).single()
    return record["missing_games"], record["missing_genres"]


def main():
    if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
        raise ValueError(
            "Controllare NEO4J_URI, NEO4J_USERNAME e NEO4J_PASSWORD nel file .env"
        )

    if not CSV_FILE.exists():
        raise FileNotFoundError(f"File non trovato: {CSV_FILE}")

    rows = read_relationships()
    print(f"Abbinamenti gioco-genere letti dal CSV: {len(rows)}")

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    total_matched = 0
    missing_games = 0
    missing_genres = 0

    try:
        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database=NEO4J_DATABASE) as session:
            for start in range(0, len(rows), BATCH_SIZE):
                batch = rows[start:start + BATCH_SIZE]

                matched = session.execute_write(
                    create_game_genre_relationships, batch
                )
                total_matched += matched

                missing_g, missing_gen = session.execute_read(
                    count_unmatched_pairs, batch
                )
                missing_games += missing_g
                missing_genres += missing_gen

                print(
                    f"Elaborate {min(start + BATCH_SIZE, len(rows))}"
                    f"/{len(rows)} righe..."
                )

            total_relationships = session.run(
                "MATCH (:Game)-[r:HAS_GENRE]->(:Genre) "
                "RETURN count(r) AS total"
            ).single()["total"]

            print("\nImportazione completata.")
            print(f"Coppie gioco-genere abbinate: {total_matched}")
            print(f"Righe con Game mancante: {missing_games}")
            print(f"Righe con Genre mancante: {missing_genres}")
            print(
                "Relazioni HAS_GENRE totali presenti in Neo4j: "
                f"{total_relationships}"
            )

    finally:
        driver.close()


if __name__ == "__main__":
    main()
