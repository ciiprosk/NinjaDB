import json
import os
import re
from datetime import datetime, timezone
from pymongo import MongoClient, UpdateOne

client = MongoClient("mongodb://localhost:27017/")
db = client["ninjaDB"]
reviews_col = db["reviews"]

# Metti qui i nomi/percorsi esatti dei tuoi file
STEAM_FILES = [
    "steam_indie_raw.json",          # <-- sostituisci col nome reale del 2° file Steam se diverso
    "steam_metacritic_raw.json",
]
METACRITIC_REVIEWS_FILE = "kaggle_reviews.json"

BATCH_SIZE = 2000
ops = []
total_matched = 0
total_modified = 0


def make_join_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


def flush() -> None:
    global ops, total_matched, total_modified
    if ops:
        result = reviews_col.bulk_write(ops, ordered=False)
        total_matched += result.matched_count
        total_modified += result.modified_count
        ops = []


def stream_json_array(filepath: str, chunk_size: int = 1024 * 1024):
    """Legge un array JSON gigante a pezzi da 1MB senza caricarlo in RAM."""
    decoder = json.JSONDecoder()
    buf = ""
    with open(filepath, "r", encoding="utf-8") as f:
        in_array = False
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            buf += chunk
            while True:
                buf = buf.lstrip()
                if not buf:
                    break
                if not in_array:
                    if buf[0] == "[":
                        in_array = True
                        buf = buf[1:]
                        continue
                    else:
                        # Caso JSONL (un oggetto JSON per riga)
                        line, sep, rest = buf.partition("\n")
                        if not sep:
                            break
                        buf = rest
                        line = line.strip()
                        if line:
                            yield json.loads(line)
                        continue
                if buf[0] == ",":
                    buf = buf[1:]
                    continue
                if buf[0] == "]":
                    return
                try:
                    obj, idx = decoder.raw_decode(buf)
                    yield obj
                    buf = buf[idx:]
                except json.JSONDecodeError:
                    # Oggetto incompleto: leggi il prossimo chunk da 1MB
                    break


print("Creazione indice temporaneo...")
reviews_col.create_index([("source", 1), ("game.join_key", 1)], name="tmp_enrich_idx")

try:
    # ---------------------------------------------------------
    # BLOCCO 1: Steam
    # ---------------------------------------------------------
    for filepath in STEAM_FILES:
        if not os.path.exists(filepath):
            print(f"[ATTENZIONE] File non trovato, salto: {filepath}")
            continue

        print(f"Elaborazione file Steam: {filepath}...")
        with open(filepath, "r", encoding="utf-8") as f:
            steam_data = json.load(f)

        for _, game_obj in steam_data.items():
            if not game_obj.get("matched"):
                continue
            title = game_obj.get("name") or game_obj.get("title", "")
            if not title:
                continue
            jkey = make_join_key(title)

            for rev in game_obj.get("reviews_text", []):
                txt = rev.get("review_text")
                if not txt:
                    continue
                update_fields = {}
                ts = rev.get("timestamp")
                if ts is not None:
                    try:
                        update_fields["date"] = datetime.fromtimestamp(float(ts), tz=timezone.utc)
                    except (ValueError, TypeError, OSError):
                        pass
                pt_min = rev.get("playtime_forever")
                if pt_min is not None:
                    try:
                        update_fields["playtime_forever_hours"] = round(float(pt_min) / 60, 1)
                    except (ValueError, TypeError):
                        pass

                if update_fields:
                    ops.append(
                        UpdateOne(
                            {"source": "steam", "game.join_key": jkey, "text": txt},
                            {"$set": update_fields},
                        )
                    )
                    if len(ops) >= BATCH_SIZE:
                        flush()
        del steam_data  # libera subito la RAM prima di passare al file successivo

    flush()
    print(f"Fine Steam -> Trovati: {total_matched}, aggiornati: {total_modified}")

    # ---------------------------------------------------------
    # BLOCCO 2: Metacritic in streaming (zero consumo RAM)
    # ---------------------------------------------------------
    if not os.path.exists(METACRITIC_REVIEWS_FILE):
        print(f"[ATTENZIONE] File non trovato: {METACRITIC_REVIEWS_FILE}")
    else:
        print(f"Elaborazione in streaming di {METACRITIC_REVIEWS_FILE}...")
        processed = 0
        for rev in stream_json_array(METACRITIC_REVIEWS_FILE):
            processed += 1
            date_str = rev.get("date")
            txt = rev.get("quote")
            title = rev.get("title", "")

            if date_str and txt and title:
                try:
                    dt = datetime.strptime(date_str[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    jkey = make_join_key(title)
                    ops.append(
                        UpdateOne(
                            {
                                "source": "metacritic",
                                "game.join_key": jkey,
                                "text": txt,
                                "date": {"$exists": False},
                            },
                            {"$set": {"date": dt}},
                        )
                    )
                    if len(ops) >= BATCH_SIZE:
                        flush()
                except ValueError:
                    pass

            if processed % 50000 == 0:
                print(f"  Lette {processed} recensioni Metacritic (aggiornati finora: {total_modified})...")

        flush()

finally:
    print("Rimozione indice temporaneo...")
    reviews_col.drop_index("tmp_enrich_idx")

print(f"\nCompletato! Trovati: {total_matched} | Modificati: {total_modified}")
