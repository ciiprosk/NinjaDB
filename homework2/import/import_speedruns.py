import csv
import os
from datetime import date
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

SPEEDRUNNERS_CSV = BASE_DIR / "speedrunners.csv"
CATEGORIES_CSV = BASE_DIR / "categories.csv"
REGIONS_CSV = BASE_DIR / "regions.csv"
SPEEDRUNS_CSV = BASE_DIR / "speedruns.csv"

NODE_BATCH_SIZE = 1000
RUN_BATCH_SIZE = 5000


def parse_optional_date(value):
    if value is None or not str(value).strip():
        return None
    try:
        return date.fromisoformat(str(value).strip()[:10])
    except ValueError:
        return None


def parse_optional_bool(value):
    if value is None or not str(value).strip():
        return None
    v = str(value).strip().lower()
    if v in ("true", "1", "yes"):
        return True
    if v in ("false", "0", "no"):
        return False
    return None


def read_simple_csv(path, key_col, val_col=None):
    if not path.exists():
        return []
    rows = []
    with open(path, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            k = (row.get(key_col) or "").strip()
            if not k:
                continue
            item = {key_col: k}
            if val_col:
                v = (row.get(val_col) or "").strip()
                item[val_col] = v if v else None
            rows.append(item)
    return rows


def iter_speedrun_nodes(batch_size):
    with open(SPEEDRUNS_CSV, mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        batch = []
        for row in reader:
            run_id = (row.get("run_id") or "").strip()
            time_raw = (row.get("primary_time_s") or "").strip()
            if not run_id or not time_raw:
                continue

            batch.append({
                "run_id": run_id,
                "primary_time_s": float(time_raw),
                "video_url": (row.get("video_url") or "").strip() or None,
                "date": parse_optional_date(row.get("date")),
                "emulated": parse_optional_bool(row.get("emulated")),
            })
            if len(batch) >= batch_size:
                yield batch
                batch = []
        if batch:
            yield batch


def main():
    speedrunners = read_simple_csv(SPEEDRUNNERS_CSV, "player_id")
    categories = read_simple_csv(CATEGORIES_CSV, "category_id", "name")
    regions = read_simple_csv(REGIONS_CSV, "id", "name")

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))
    try:
        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjadb") as session:
            for c in [
                "CREATE CONSTRAINT speedrun_run_id_unique IF NOT EXISTS FOR (s:Speedrun) REQUIRE s.run_id IS UNIQUE",
                "CREATE CONSTRAINT speedrunner_player_id_unique IF NOT EXISTS FOR (sr:Speedrunner) REQUIRE sr.player_id IS UNIQUE",
                "CREATE CONSTRAINT category_id_unique IF NOT EXISTS FOR (c:Category) REQUIRE c.category_id IS UNIQUE",
                "CREATE CONSTRAINT region_id_unique IF NOT EXISTS FOR (r:Region) REQUIRE r.id IS UNIQUE",
            ]:
                session.run(c).consume()

            for i in range(0, len(speedrunners), NODE_BATCH_SIZE):
                session.execute_write(
                    lambda tx, b: tx.run("UNWIND $b AS r MERGE (:Speedrunner {player_id: r.player_id})", b=b).consume(),
                    speedrunners[i:i + NODE_BATCH_SIZE],
                )
            for i in range(0, len(categories), NODE_BATCH_SIZE):
                session.execute_write(
                    lambda tx, b: tx.run(
                        "UNWIND $b AS r MERGE (c:Category {category_id: r.category_id}) SET c.name = coalesce(r.name, c.name)",
                        b=b,
                    ).consume(),
                    categories[i:i + NODE_BATCH_SIZE],
                )
            for i in range(0, len(regions), NODE_BATCH_SIZE):
                session.execute_write(
                    lambda tx, b: tx.run(
                        "UNWIND $b AS r MERGE (reg:Region {id: r.id}) SET reg.name = coalesce(r.name, reg.name)",
                        b=b,
                    ).consume(),
                    regions[i:i + NODE_BATCH_SIZE],
                )

            total = 0
            for batch in iter_speedrun_nodes(RUN_BATCH_SIZE):
                session.execute_write(
                    lambda tx, b: tx.run("""
                        UNWIND $b AS r
                        MERGE (s:Speedrun {run_id: r.run_id})
                        SET s.primary_time_s = r.primary_time_s,
                            s.video_url = r.video_url,
                            s.date = r.date,
                            s.emulated = r.emulated
                    """, b=b).consume(),
                    batch,
                )
                total += len(batch)
                if total % 50000 == 0:
                    print(f"Nodi :Speedrun elaborati: {total}...")

            print(f"Importazione nodi completata! Totale righe speedruns.csv: {total}")
    finally:
        driver.close()


if __name__ == "__main__":
    main()