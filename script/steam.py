import json
import os
from datetime import datetime, timezone
from pymongo import MongoClient, UpdateOne

client = MongoClient("mongodb://localhost:27017/")
db = client["ninjaDB"]
reviews_col = db["reviews"]

STEAM_FILES = [
    "steam_indie_raw.json",
    "steam_metacritic_raw.json",
]

BATCH_SIZE = 2000
ops = []
matched = 0
modified = 0


def flush():
    global ops, matched, modified
    if ops:
        res = reviews_col.bulk_write(ops, ordered=False)
        matched += res.matched_count
        modified += res.modified_count
        ops = []


# Indice temporaneo parziale: indicizza SOLO le recensioni Steam ancora senza date
# Indice temporaneo parziale hashed: gestisce testi di qualsiasi lunghezza senza limiti di byte
print("Creazione indice temporaneo parziale su (text)...")
reviews_col.create_index(
    [("text", "hashed")],
    name="tmp_steam_missing_date_idx",
    partialFilterExpression={"source": "steam"},
)

try:
    for filepath in STEAM_FILES:
        if not os.path.exists(filepath):
            print(f"[ATTENZIONE] File non trovato: {filepath}")
            continue

        print(f"Recupero recensioni Steam mancanti da {filepath}...")
        with open(filepath, "r", encoding="utf-8") as f:
            steam_data = json.load(f)

        for key_id, game_obj in steam_data.items():
            # NESSUN filtro su game_obj.get("matched"): processiamo tutto!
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
                            {
                                "source": "steam",
                                "text": txt,
                                "date": {"$exists": False},
                            },
                            {"$set": update_fields},
                        )
                    )
                    if len(ops) >= BATCH_SIZE:
                        flush()

        del steam_data
        flush()
        print(f"  Dopo {filepath} -> abbinati finora: {matched}, aggiornati: {modified}")

finally:
    print("Rimozione indice temporaneo...")
    reviews_col.drop_index("tmp_steam_missing_date_idx")

print(f"\nRecupero completato! Abbinati: {matched} | Aggiornati: {modified}")
