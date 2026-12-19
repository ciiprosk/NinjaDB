#!/usr/bin/env python3
"""
Importa speedruns, speedrunners e categorie da CSV in Neo4j.

Relazioni create:
    (Game)-[:HAS_SPEEDRUN]->(Speedrun)
    (Speedrun)-[:PERFORMED_BY]->(Speedrunner)
    (Speedrun)-[:IN_CATEGORY]->(Category)

Prerequisito:
    I nodi Game devono essere già presenti e avere la proprietà igdb_id.

Installazione dipendenza:
    python -m pip install neo4j

Configurazione consigliata tramite variabili d'ambiente:
    NEO4J_URI=bolt://localhost:7687
    NEO4J_USER=neo4j
    NEO4J_PASSWORD=la_tua_password
    NEO4J_DATABASE=neo4j

I tre CSV devono trovarsi nella cartella indicata da CSV_DIR.
"""

import csv
import os
import sys
from pathlib import Path
from datetime import date
from neo4j import GraphDatabase
from dotenv import load_dotenv


# ============================================================
# CONFIGURAZIONE
# ============================================================

# ============================================================
# CONFIGURAZIONE
# ============================================================

# Carica il file .env dalla cartella dello script
load_dotenv(Path(__file__).resolve().parent / ".env")

SPEEDRUNS_FILE = "speedruns.csv"
SPEEDRUNNERS_FILE = "speedrunners.csv"
CATEGORIES_FILE = "categories.csv"

CSV_DIR = Path(__file__).resolve().parent

SPEEDRUNS_FILE = CSV_DIR / SPEEDRUNS_FILE
SPEEDRUNNERS_FILE = CSV_DIR / SPEEDRUNNERS_FILE
CATEGORIES_FILE = CSV_DIR / CATEGORIES_FILE

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

BATCH_SIZE = 2000

# ============================================================
# FUNZIONI DI SUPPORTO
# ============================================================

def required_file(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"File non trovato: {path}")


def clean(value):
    """Converte stringhe vuote o composte da spazi in None."""
    if value is None:
        return None
    value = value.strip()
    return value if value else None


def parse_int(value, field_name):
    value = clean(value)
    if value is None:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"Valore non intero in {field_name}: {value}") from exc


def parse_float(value, field_name):
    value = clean(value)
    if value is None:
        return None
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"Valore non numerico in {field_name}: {value}") from exc


def parse_bool(value):
    value = clean(value)
    if value is None:
        return None

    normalized = value.lower()
    if normalized in ("true", "1", "yes"):
        return True
    if normalized in ("false", "0", "no"):
        return False

    raise ValueError(f"Valore booleano non riconosciuto: {value}")


def parse_date(value):
    value = clean(value)
    if value is None:
        return None
    # Il driver Neo4j converte datetime.date nel tipo DATE di Neo4j.
    return date.fromisoformat(value)


def read_batches(csv_path: Path, batch_size: int):
    """Legge un CSV a blocchi, senza caricare tutto il file in memoria."""
    with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        batch = []

        for row in reader:
            batch.append(row)
            if len(batch) >= batch_size:
                yield batch
                batch = []

        if batch:
            yield batch


def run_batches(session, query, rows, label):
    total = 0

    for batch in read_batches(rows, BATCH_SIZE):
        result = session.execute_write(
            lambda tx, data=batch: tx.run(query, rows=data).consume()
        )
        total += len(batch)
        print(f"{label}: {total:,} righe elaborate")

    return total


# ============================================================
# QUERY CYPHER
# ============================================================

CREATE_CONSTRAINTS = [
    """
    CREATE CONSTRAINT speedrun_run_id_unique IF NOT EXISTS
    FOR (s:Speedrun) REQUIRE s.run_id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT speedrunner_player_id_unique IF NOT EXISTS
    FOR (p:Speedrunner) REQUIRE p.player_id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT category_category_id_unique IF NOT EXISTS
    FOR (c:Category) REQUIRE c.category_id IS UNIQUE
    """,
]

IMPORT_SPEEDRUNNERS = """
UNWIND $rows AS row
WITH row
WHERE row.player_id IS NOT NULL AND trim(row.player_id) <> ''
MERGE (:Speedrunner {player_id: row.player_id})
"""

IMPORT_CATEGORIES = """
UNWIND $rows AS row
WITH row
WHERE row.category_id IS NOT NULL AND trim(row.category_id) <> ''
MERGE (c:Category {category_id: row.category_id})
SET c.name = row.name
"""

IMPORT_SPEEDRUNS = """
UNWIND $rows AS row
WITH row
WHERE row.run_id IS NOT NULL AND trim(row.run_id) <> ''
  AND row.igdb_id IS NOT NULL
  AND row.player_id IS NOT NULL AND trim(row.player_id) <> ''
  AND row.category_id IS NOT NULL AND trim(row.category_id) <> ''

MATCH (g:Game {igdb_id: row.igdb_id})
MATCH (p:Speedrunner {player_id: row.player_id})
MATCH (c:Category {category_id: row.category_id})

MERGE (s:Speedrun {run_id: row.run_id})
SET
    s.primary_time_s = row.primary_time_s,
    s.video_url = row.video_url,
    s.date = row.date,
    s.emulated = row.emulated,
    s.region_id = row.region_id

MERGE (g)-[:HAS_SPEEDRUN]->(s)
MERGE (s)-[:PERFORMED_BY]->(p)
MERGE (s)-[:IN_CATEGORY]->(c)
"""


# ============================================================
# PREPARAZIONE DEI DATI
# ============================================================

def prepare_speedrunner_rows(batch):
    prepared = []
    for row in batch:
        player_id = clean(row.get("player_id"))
        if player_id:
            prepared.append({"player_id": player_id})
    return prepared


def prepare_category_rows(batch):
    prepared = []
    for row in batch:
        category_id = clean(row.get("category_id"))
        if category_id:
            prepared.append({
                "category_id": category_id,
                "name": clean(row.get("name")),
            })
    return prepared


def prepare_speedrun_rows(batch):
    prepared = []

    for row in batch:
        run_id = clean(row.get("run_id"))
        igdb_id = parse_int(row.get("igdb_id"), "igdb_id")
        player_id = clean(row.get("player_id"))
        category_id = clean(row.get("category_id"))

        if not all((run_id, igdb_id is not None, player_id, category_id)):
            continue

        prepared.append({
            "run_id": run_id,
            "igdb_id": igdb_id,
            "player_id": player_id,
            "category_id": category_id,
            "primary_time_s": parse_float(
                row.get("primary_time_s"), "primary_time_s"
            ),
            "video_url": clean(row.get("video_url")),
            "date": parse_date(row.get("date")),
            "emulated": parse_bool(row.get("emulated")),
            "region_id": clean(row.get("region_id")),
        })

    return prepared


def import_prepared_batches(session, csv_path, prepare, query, label):
    total = 0

    for raw_batch in read_batches(csv_path, BATCH_SIZE):
        rows = prepare(raw_batch)

        if rows:
            session.execute_write(
                lambda tx, data=rows: tx.run(query, rows=data).consume()
            )

        total += len(raw_batch)
        print(f"{label}: {total:,} righe lette")

    return total


# ============================================================
# ESECUZIONE
# ============================================================

def main():
    if not NEO4J_PASSWORD:
        raise RuntimeError(
            "Password Neo4j mancante. Imposta la variabile NEO4J_PASSWORD."
        )

    for file_path in (
        SPEEDRUNS_FILE,
        SPEEDRUNNERS_FILE,
        CATEGORIES_FILE,
    ):
        required_file(file_path)

    print("Connessione a Neo4j...")
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD),
    )

    try:
        driver.verify_connectivity()

        with driver.session(database=NEO4J_DATABASE) as session:
            print("\nCreazione vincoli...")
            for query in CREATE_CONSTRAINTS:
                session.run(query).consume()
            print("Vincoli verificati/creati.")

            print("\nImportazione Speedrunner...")
            import_prepared_batches(
                session,
                SPEEDRUNNERS_FILE,
                prepare_speedrunner_rows,
                IMPORT_SPEEDRUNNERS,
                "Speedrunner",
            )

            print("\nImportazione Category...")
            import_prepared_batches(
                session,
                CATEGORIES_FILE,
                prepare_category_rows,
                IMPORT_CATEGORIES,
                "Category",
            )

            print("\nImportazione Speedrun e relazioni...")
            import_prepared_batches(
                session,
                SPEEDRUNS_FILE,
                prepare_speedrun_rows,
                IMPORT_SPEEDRUNS,
                "Speedrun",
            )

            print("\nControllo dei conteggi...")
            checks = {
                "Speedrun": "MATCH (n:Speedrun) RETURN count(n) AS total",
                "Speedrunner": "MATCH (n:Speedrunner) RETURN count(n) AS total",
                "Category": "MATCH (n:Category) RETURN count(n) AS total",
                "HAS_SPEEDRUN": "MATCH ()-[r:HAS_SPEEDRUN]->() RETURN count(r) AS total",
                "PERFORMED_BY": "MATCH ()-[r:PERFORMED_BY]->() RETURN count(r) AS total",
                "IN_CATEGORY": "MATCH ()-[r:IN_CATEGORY]->() RETURN count(r) AS total",
            }

            for name, query in checks.items():
                record = session.run(query).single()
                print(f"{name}: {record['total']:,}")

            missing_games = session.run("""
                MATCH (s:Speedrun)
                WHERE NOT EXISTS {
                    MATCH (:Game)-[:HAS_SPEEDRUN]->(s)
                }
                RETURN count(s) AS total
            """).single()["total"]

            print(
                "Speedrun senza relazione HAS_SPEEDRUN: "
                f"{missing_games:,}"
            )

        print("\nImportazione terminata.")

    finally:
        driver.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nERRORE: {error}", file=sys.stderr)
        sys.exit(1)
