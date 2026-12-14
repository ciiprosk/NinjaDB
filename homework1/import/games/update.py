# update_igdb_incremental.py
#
# Aggiorna in modo incrementale i campi IGDB di un set di giochi già scremato.
# - Legge gli ID da JSON locale oppure da MongoDB
# - Fetcha da IGDB solo i campi previsti dallo schema (capitolo 2)
# - Applica le trasformazioni inline (array di oggetti -> array di stringhe)
# - Salva igdb_updates.json (solo campi aggiornati)
# - Opzionale: applica $set in MongoDB via pymongo (upsert=False)
#
# Idempotente: se interrotto, riprende dal checkpoint; $set non crea duplicati.

import os
import sys
import json
import time
import requests
from datetime import datetime, timezone, timedelta
from tqdm import tqdm

# ============================================================================
# CONFIGURAZIONE
# ============================================================================

CLIENT_ID = 'oigwbhp26uz30jo2mj2dyg6pjqpkb1'
CLIENT_SECRET = '5n923ji6n8qx2qra3rhapnjm7z7qah'

# Sorgente degli ID da aggiornare: "json" oppure "mongo"
SOURCE_MODE = "json"

JSON_INPUT   = "igdb_games.json"       # file già scremato (modalità "json")
JSON_UPDATES = "igdb_updates.json"     # output incrementale (checkpoint incluso)

# Configurazione MongoDB (usata solo se SOURCE_MODE == "mongo" o APPLY_TO_MONGO == True)
MONGO_URI        = "mongodb://localhost:27017"
MONGO_DB         = "igdb"
MONGO_COLLECTION = "games"
MONGO_ID_FIELD   = "id"        # campo usato per il match; usa "_id" se i tuoi doc usano _id

# Applica gli update a MongoDB alla fine (via pymongo). Se False, restano solo nel JSON.
APPLY_TO_MONGO = False

# Se True, aggiorna TUTTI gli ID presenti nella sorgente.
# Se False, aggiorna solo quelli a cui manca almeno uno dei campi target.
UPDATE_ALL = True

# Campi che consideriamo "target" per il filtro UPDATE_ALL == False
TARGET_FIELDS = ["themes", "collections", "franchises", "characters",
                 "developers", "similar_games", "genres", "platforms"]

# ============================================================================
# AUTENTICAZIONE TWITCH
# ============================================================================

def get_access_token():
    url = (
        f"https://id.twitch.tv/oauth2/token"
        f"?client_id={CLIENT_ID}&client_secret={CLIENT_SECRET}"
        f"&grant_type=client_credentials"
    )
    r = requests.post(url, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def build_headers(token):
    return {
        "Client-ID": CLIENT_ID,
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }


# ============================================================================
# HTTP CON RETRY E BACKOFF
# ============================================================================

def igdb_post(url, headers, data, max_retries=6):
    """POST con retry esponenziale su 429/5xx. Ritorna la response o None."""
    for attempt in range(max_retries):
        try:
            r = requests.post(url, headers=headers, data=data, timeout=60)
        except requests.RequestException as e:
            wait = 2 ** attempt
            print(f"\n[NET] {e} — retry tra {wait}s")
            time.sleep(wait)
            continue

        if r.status_code == 200:
            return r
        if r.status_code == 429:
            wait = 2 ** attempt
            print(f"\n[429] Rate limit — attendo {wait}s "
                  f"(tentativo {attempt + 1}/{max_retries})")
            time.sleep(wait)
            continue
        if 500 <= r.status_code < 600:
            wait = 2 ** attempt
            print(f"\n[{r.status_code}] Errore server — retry tra {wait}s")
            time.sleep(wait)
            continue

        # Errori non recuperabili (400, 401, 403, ...)
        print(f"\n[ERRORE {r.status_code}] {r.text[:300]}")
        return r

    return None


# ============================================================================
# LETTURA ID DALLA SORGENTE
# ============================================================================

def load_ids_from_json(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if UPDATE_ALL:
        ids = [g["id"] for g in data if "id" in g]
    else:
        ids = []
        for g in data:
            if "id" not in g:
                continue
            needs_update = False
            for field in TARGET_FIELDS:
                if field not in g or not g.get(field):
                    needs_update = True
                    break
            if needs_update:
                ids.append(g["id"])
    return ids


def load_ids_from_mongo():
    try:
        from pymongo import MongoClient
    except ImportError:
        sys.exit("pymongo non installato: `pip install pymongo`")

    client = MongoClient(MONGO_URI)
    coll = client[MONGO_DB][MONGO_COLLECTION]

    projection = {MONGO_ID_FIELD: 1}
    if not UPDATE_ALL:
        for f in TARGET_FIELDS:
            projection[f] = 1

    cursor = coll.find({}, projection)

    ids = []
    for doc in cursor:
        gid = doc.get(MONGO_ID_FIELD)
        if gid is None:
            continue
        if UPDATE_ALL:
            ids.append(gid)
        else:
            missing = any(f not in doc or not doc.get(f) for f in TARGET_FIELDS)
            if missing:
                ids.append(gid)
    return ids


# ============================================================================
# TRASFORMAZIONI
# ============================================================================

STATUS_MAP = {  # non più usato nello schema finale, tenuto per reference
    0: "Released", 2: "Alpha", 3: "Beta", 4: "Early Access",
    5: "Offline", 6: "Cancelled", 7: "Rumored", 8: "Delisted",
}


def iso_from_unix(ts):
    """Converte timestamp Unix in ISO 8601 UTC. Supporta date pre-1970."""
    try:
        epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
        return (epoch + timedelta(seconds=int(ts))).isoformat()
    except Exception:
        return None


def normalize_join_key(name):
    return "".join(c for c in name.lower() if c.isalnum())


def transform_game(g, chars_by_game):
    """Costruisce il documento di update con i soli campi dello schema."""
    gid = g["id"]
    name = g.get("name", "")
    out = {
        "id": gid,
        "name": name,
        "join_key": normalize_join_key(name),
        "genres":       [x["name"] for x in g.get("genres", []) if "name" in x],
        "platforms":    [x["name"] for x in g.get("platforms", []) if "name" in x],
        "themes":       [x["name"] for x in g.get("themes", []) if "name" in x],
        "collections":  [x["name"] for x in g.get("collections", []) if "name" in x],
        "franchises":   [x["name"] for x in g.get("franchises", []) if "name" in x],
        "developers":   [
            ic["company"]["name"]
            for ic in g.get("involved_companies", [])
            if ic.get("company", {}).get("name")
        ],
        "similar_games": list(g.get("similar_games", [])),
        "characters": [c["name"] for c in chars_by_game.get(gid, [])],
    }
    if "first_release_date" in g:
        iso = iso_from_unix(g["first_release_date"])
        if iso is not None:
            out["first_release_date"] = iso
    return out


# ============================================================================
# CHECKPOINT
# ============================================================================

def load_updates(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            arr = json.load(f)
        return {g["id"]: g for g in arr}
    except (json.JSONDecodeError, KeyError):
        return {}


def save_updates(path, updates_by_id):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(list(updates_by_id.values()), f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


# ============================================================================
# FETCH DI UN BLOCCO
# ============================================================================

def fetch_block(headers, ids_chunk):
    """Ritorna (games_by_id, chars_by_game). chars_by_game è None se fallisce."""
    ids_string = ",".join(map(str, ids_chunk))
    chunk_set = set(ids_chunk)

    # --- 1) Giochi ---
    query_games = f"""
    fields id, name, first_release_date,
           genres.name, platforms.name, themes.name,
           collections.name, franchises.name,
           involved_companies.company.name,
           similar_games;
    where id = ({ids_string});
    sort id asc;
    limit 500;
    """
    r = igdb_post("https://api.igdb.com/v4/games", headers, query_games)
    if r is None or r.status_code != 200:
        return None, None
    games = r.json()
    if not isinstance(games, list):
        return None, None

    games_by_id = {g["id"]: g for g in games if "id" in g}

    time.sleep(0.35)

    # --- 2) Personaggi (paginati) ---
    chars_by_game = {cid: [] for cid in ids_chunk}
    offset = 0
    while True:
        query_chars = f"""
        fields id, name, games;
        where games = ({ids_string});
        sort id asc;
        limit 500;
        offset {offset};
        """
        rc = igdb_post("https://api.igdb.com/v4/characters", headers, query_chars)
        if rc is None or rc.status_code != 200:
            # Fallimento: NON restituiamo characters parziali, altrimenti
            # il $set cancellerebbe i personaggi già presenti in DB.
            print(f"\n[WARN] Characters fallito per il blocco — salto il blocco")
            return None, None

        chars = rc.json()
        if not isinstance(chars, list) or len(chars) == 0:
            break

        for c in chars:
            info = {"id": c.get("id"), "name": c.get("name", "Unknown")}
            for gid in c.get("games", []):
                if gid in chunk_set:
                    chars_by_game[gid].append(info)

        if len(chars) < 500:
            break
        offset += 500
        time.sleep(0.35)

    return games_by_id, chars_by_game


# ============================================================================
# APPLICAZIONE A MONGODB
# ============================================================================

def apply_to_mongo(updates_by_id):
    try:
        from pymongo import MongoClient, UpdateOne
    except ImportError:
        sys.exit("pymongo non installato: `pip install pymongo`")

    if not updates_by_id:
        print("Nessun update da applicare.")
        return

    client = MongoClient(MONGO_URI)
    coll = client[MONGO_DB][MONGO_COLLECTION]

    ops = [
        UpdateOne({MONGO_ID_FIELD: doc["id"]}, {"$set": doc}, upsert=False)
        for doc in updates_by_id.values()
    ]
    print(f"\nApplico {len(ops)} update a MongoDB...")
    result = coll.bulk_write(ops, ordered=False)
    print(f"  matched: {result.matched_count}")
    print(f"  modified: {result.modified_count}")
    print(f"  upserted: {result.upserted_count}")


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("Autenticazione Twitch...")
    token = get_access_token()
    headers = build_headers(token)

    print(f"Carico gli ID da: {SOURCE_MODE}")
    if SOURCE_MODE == "json":
        all_ids = load_ids_from_json(JSON_INPUT)
    elif SOURCE_MODE == "mongo":
        all_ids = load_ids_from_mongo()
    else:
        sys.exit(f"SOURCE_MODE non valido: {SOURCE_MODE}")

    print(f"ID totali da aggiornare: {len(all_ids)}")

    # Checkpoint: salta gli ID già presenti nel file di update
    updates_by_id = load_updates(JSON_UPDATES)
    print(f"Già presenti nel checkpoint: {len(updates_by_id)}")

    ids_todo = [i for i in all_ids if i not in updates_by_id]
    print(f"Da processare in questa sessione: {len(ids_todo)}\n")

    if not ids_todo:
        print("Niente da fare. Il checkpoint è già completo.")
        if APPLY_TO_MONGO:
            apply_to_mongo(updates_by_id)
        return

    limit = 500
    save_interval = 10

    with tqdm(total=len(ids_todo), desc="Aggiornamento", unit="giochi") as pbar:
        for i in range(0, len(ids_todo), limit):
            chunk = ids_todo[i:i + limit]
            games_by_id, chars_by_game = fetch_block(headers, chunk)

            if games_by_id is None:
                print(f"\n[SKIP] Blocco {i // limit} non recuperabile, "
                      f"verrà ritentato alla prossima esecuzione.")
                # NON avanzare la pbar per quel blocco, ma continua col prossimo
                continue

            # Trasforma e accumula
            for gid in chunk:
                if gid not in games_by_id:
                    # Gioco non restituito (forse cancellato da IGDB): salta
                    continue
                doc = transform_game(games_by_id[gid], chars_by_game)
                updates_by_id[gid] = doc

            pbar.update(len(chunk))

            if ((i // limit) + 1) % save_interval == 0:
                save_updates(JSON_UPDATES, updates_by_id)
                print(f"\n  Checkpoint salvato ({len(updates_by_id)} giochi)")

    save_updates(JSON_UPDATES, updates_by_id)
    print(f"\nSalvataggio finale: {JSON_UPDATES} ({len(updates_by_id)} giochi)")

    # Statistiche finali
    total_chars = sum(len(u.get("characters", [])) for u in updates_by_id.values())
    total_devs  = sum(len(u.get("developers", [])) for u in updates_by_id.values())
    print(f"  Personaggi totali: {total_chars}")
    print(f"  Studi di produzione totali: {total_devs}")

    if APPLY_TO_MONGO:
        apply_to_mongo(updates_by_id)
    else:
        print("\nAPPLY_TO_MONGO = False: gli update restano in", JSON_UPDATES)
        print("Per applicarli poi:")
        print("  - imposta APPLY_TO_MONGO = True e rilancia (idempotente), oppure")
        print("  - usa mongosh/Compass con il file", JSON_UPDATES)


if __name__ == "__main__":
    main()