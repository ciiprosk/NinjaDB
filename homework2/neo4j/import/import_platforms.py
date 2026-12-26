
import csv
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# Caricamento configurazione .env
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env")

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
    raise ValueError("Controllare le credenziali nel file .env")


# Percorso CSV
CSV_FILE = BASE_DIR /"platform_mapping_final.csv"

# Conversione dei valori CSV in liste
def convert_to_list(value):
    if not value or not value.strip():
        return []

    return [item.strip() for item in value.split(" | ") if item.strip()]


# Lettura CSV
def read_platforms():
    platforms = []

    with open(CSV_FILE, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            canonical_name = (row["canonical_name"] or "").strip()

            if not canonical_name:
                raise ValueError("Trovata piattaforma senza canonical_name")

            platforms.append({
                "canonical_name": canonical_name,
                "igdb_names": convert_to_list(row["igdb_names"]),
                "speedrun_names": convert_to_list(row["speedrun_names"]),
                "peripherals": convert_to_list(row["peripherals"])
            })

    names = [p["canonical_name"] for p in platforms]

    if len(names) != len(set(names)):
        raise ValueError("Sono presenti canonical_name duplicati nel CSV")

    return platforms


# Importazione in Neo4j
def import_platforms(tx, platforms):
    query = """
    UNWIND $platforms AS platform

    MERGE (p:Platform {canonical_name: platform.canonical_name})

    SET
        p.igdb_names = platform.igdb_names,
        p.speedrun_names = platform.speedrun_names,
        p.peripherals = platform.peripherals
    """

    tx.run(query, platforms=platforms).consume()


def main():
    platforms = read_platforms()
    print(f"Piattaforme lette dal CSV: {len(platforms)}")

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    try:
        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjaDB") as session:

            session.run("""
                CREATE CONSTRAINT platform_canonical_name_unique IF NOT EXISTS
                FOR (p:Platform)
                REQUIRE p.canonical_name IS UNIQUE
            """).consume()

            session.execute_write(import_platforms, platforms)

            result = session.run("""
                MATCH (p:Platform)
                RETURN count(p) AS total
            """)

            print("Importazione completata!")
            print(f"Nodi Platform presenti in Neo4j: {result.single()['total']}")

    finally:
        driver.close()


if __name__ == "__main__":
    main()
