"""Importa le speedrun da MongoDB a Neo4j.

Versione adattata per importare anche in assenza preventiva di nodi :Game e :Platform:
salva igdb_id e platform_name come proprietà temporanee su :Speedrun e crea le
relazioni [:HAS_SPEEDRUN] e [:ON_PLATFORM] solo se i nodi di destinazione esistono già.

Crea/aggiorna:
- :Speedrun
- :Speedrunner
- :Category
- relazioni PERFORMED_BY, IN_CATEGORY (e HAS_SPEEDRUN, ON_PLATFORM se disponibili).
"""

import os
from datetime import date, datetime
from itertools import islice
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase
from pymongo import MongoClient


# -----------------------------------------------------------------------------
# Configurazione
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "ninjaDB")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "speedruns")

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
# Impostare nel .env il nome del database Neo4j interno, ad esempio neo4j o ninjadb.
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

BATCH_SIZE = int(os.getenv("BATCH_SIZE", "500"))


# -----------------------------------------------------------------------------
# Normalizzazione dei dati MongoDB
# -----------------------------------------------------------------------------
def parse_date(value):
    """Converte una data ISO (YYYY-MM-DD) in datetime.date per Neo4j."""
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def normalize_player_ids(value):
    """Supporta sia un player_id singolo sia una lista (team run)."""
    if value is None or value == "":
        return []
    values = value if isinstance(value, (list, tuple, set)) else [value]
    result = []
    for item in values:
        if item is None or item == "":
            continue
        if isinstance(item, dict):
            raise ValueError(
                "player_id contiene un oggetto; questo script si aspetta un ID "
                "stringa o una lista di ID."
            )
        result.append(str(item))
    return sorted(set(result))


def load_platform_aliases(session):
    """Costruisce la mappa alias Speedrun.com -> canonical_name Neo4j (se presente)."""
    records = session.run(
        """
        MATCH (p:Platform)
        RETURN p.canonical_name AS canonical_name,
               p.speedrun_names AS speedrun_names
        """
    )

    aliases = {}
    platform_count = 0

    for record in records:
        canonical = record["canonical_name"]
        if not canonical:
            continue
        platform_count += 1
        names = [canonical] + (record["speedrun_names"] or [])

        for name in names:
            if not name:
                continue
            alias = str(name).strip()
            existing = aliases.get(alias)
            if existing is not None and existing != canonical:
                raise ValueError(
                    f"Alias piattaforma ambiguo {alias!r}: associato sia a "
                    f"{existing!r} sia a {canonical!r}. Correggere il mapping."
                )
            aliases[alias] = canonical

    if platform_count == 0:
        print(
            "AVVISO: Nessun nodo :Platform trovato in Neo4j. "
            "Le relazioni [:ON_PLATFORM] verranno saltate e platform_name verrà "
            "salvato su :Speedrun per il collegamento successivo.",
            flush=True,
        )

    return aliases


def transform_speedrun(doc, platform_aliases):
    """Trasforma un documento MongoDB in una riga pronta per Cypher."""
    run_id = doc.get("_id")
    igdb_id = doc.get("igdb_id")
    category_id = doc.get("category_id")
    primary_time = doc.get("primary_time_s")

    if run_id is None:
        raise ValueError("Documento speedrun senza _id.")
    if igdb_id is None:
        raise ValueError(f"Speedrun {run_id}: manca igdb_id.")
    if category_id is None or category_id == "":
        raise ValueError(f"Speedrun {run_id}: manca category_id.")
    if primary_time is None:
        raise ValueError(f"Speedrun {run_id}: manca primary_time_s.")

    platform_name = doc.get("platform_name")
    platform_name = str(platform_name).strip() if platform_name else None
    platform_canonical_name = None

    if platform_name and platform_aliases:
        platform_canonical_name = platform_aliases.get(platform_name)
        if platform_canonical_name is None:
            raise ValueError(
                f"Speedrun {run_id}: la piattaforma {platform_name!r} non è "
                "presente negli alias dei nodi :Platform. Aggiornare "
                "platform_mapping_final.csv e reimportare le piattaforme."
            )

    props = {
        "primary_time_s": float(primary_time),
        # Salviamo igdb_id su :Speedrun per poter collegare [:HAS_SPEEDRUN] in seguito
        "igdb_id": igdb_id,
    }

    if platform_name:
        # Salviamo platform_name su :Speedrun per poter collegare [:ON_PLATFORM] in seguito
        props["platform_name"] = platform_name

    video_url = doc.get("video_url")
    if video_url:
        props["video_url"] = str(video_url)

    emulated = doc.get("emulated")
    if emulated is not None:
        if not isinstance(emulated, bool):
            raise ValueError(
                f"Speedrun {run_id}: emulated deve essere booleano, ricevuto {emulated!r}."
            )
        props["emulated"] = emulated

    # Conserviamo l'ID regione originale e, se presente, il nome leggibile.
    region_id = doc.get("region_id")
    if region_id not in (None, ""):
        props["region_id"] = str(region_id)

    region_name = doc.get("region_name") or doc.get("region")
    if region_name:
        props["region"] = str(region_name)

    # Conserviamo anche gli ID originari Speedrun.com per tracciabilità.
    if doc.get("game_id") not in (None, ""):
        props["speedrun_game_id"] = str(doc["game_id"])
    if doc.get("platform_id") not in (None, ""):
        props["speedrun_platform_id"] = str(doc["platform_id"])

    category_name = doc.get("category_name")
    if category_name:
        category_name = str(category_name).strip()

    return {
        "run_id": str(run_id),
        "igdb_id": igdb_id,
        "props": props,
        "run_date": parse_date(doc.get("date")),
        "player_ids": normalize_player_ids(doc.get("player_id")),
        "category_id": str(category_id),
        "category_name": category_name,
        "platform_canonical_name": platform_canonical_name,
    }


# -----------------------------------------------------------------------------
# Vincoli e importazione Neo4j
# -----------------------------------------------------------------------------
def create_constraints(session):
    statements = [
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
    for statement in statements:
        session.run(statement).consume()


def import_batch(tx, rows):
    result = tx.run(
        """
        UNWIND $rows AS row

        MERGE (s:Speedrun {run_id: row.run_id})
        SET s += row.props
        SET s.date = row.run_date

        OPTIONAL MATCH (g:Game {igdb_id: row.igdb_id})
        FOREACH (game IN CASE WHEN g IS NULL THEN [] ELSE [g] END |
            MERGE (game)-[:HAS_SPEEDRUN]->(s)
        )

        MERGE (c:Category {category_id: row.category_id})
        SET c.name = coalesce(row.category_name, c.name)
        MERGE (s)-[:IN_CATEGORY]->(c)

        FOREACH (player_id IN row.player_ids |
            MERGE (sp:Speedrunner {player_id: player_id})
            MERGE (s)-[:PERFORMED_BY]->(sp)
        )

        OPTIONAL MATCH (platform:Platform {
            canonical_name: row.platform_canonical_name
        })
        FOREACH (p IN CASE WHEN platform IS NULL THEN [] ELSE [platform] END |
            MERGE (s)-[:ON_PLATFORM]->(p)
        )

        RETURN count(DISTINCT s) AS imported
        """,
        rows=rows,
    )
    record = result.single()
    return record["imported"] if record else 0


def main():
    if not NEO4J_PASSWORD:
        raise ValueError("Impostare NEO4J_PASSWORD nel file .env.")
    if BATCH_SIZE <= 0:
        raise ValueError("BATCH_SIZE deve essere maggiore di zero.")

    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
    )

    total_imported = 0
    total_without_player = 0
    total_without_platform = 0

    try:
        mongo_client.admin.command("ping")
        mongo_collection = mongo_client[MONGO_DB][MONGO_COLLECTION]
        total_documents = mongo_collection.count_documents({})

        print(f"Documenti in MongoDB: {total_documents:,}")
        print("Connessione a Neo4j...")
        driver.verify_connectivity()

        with driver.session(database=NEO4J_DATABASE) as session:
            create_constraints(session)
            platform_aliases = load_platform_aliases(session)
            print(f"Alias piattaforme disponibili: {len(platform_aliases):,}")

            cursor = mongo_collection.find({}).batch_size(BATCH_SIZE)
            processed = 0

            while True:
                documents = list(islice(cursor, BATCH_SIZE))
                if not documents:
                    break

                rows = []
                for doc in documents:
                    try:
                        row = transform_speedrun(doc, platform_aliases)
                    except Exception as exc:
                        raise ValueError(
                            f"Errore nella preparazione della speedrun "
                            f"{doc.get('_id')!r}: {exc}"
                        ) from exc
                    rows.append(row)

                imported = session.execute_write(import_batch, rows)
                if imported != len(rows):
                    raise RuntimeError(
                        f"Batch incompleto: preparate {len(rows)} run, "
                        f"importate {imported}."
                    )

                total_imported += imported
                total_without_player += sum(not row["player_ids"] for row in rows)
                total_without_platform += sum(
                    not row["platform_canonical_name"] for row in rows
                )
                processed += len(rows)

                percent = (processed / total_documents * 100) if total_documents else 100
                print(
                    f"Importate {processed:,}/{total_documents:,} "
                    f"speedrun ({percent:.1f}%)",
                    flush=True,
                )

        print("\nImportazione completata.")
        print(f"Speedrun elaborate: {total_imported:,}")
        print(f"Speedrun senza player_id: {total_without_player:,}")
        print(f"Speedrun senza collegamento [:ON_PLATFORM]: {total_without_platform:,}")

    finally:
        driver.close()
        mongo_client.close()


if __name__ == "__main__":
    main()