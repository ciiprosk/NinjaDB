import pandas as pd
import requests
import json
import os
import time
import re
import argparse
from config import (
    STEAM_SEARCH, STEAM_REVIEWS, STEAM_HEADERS, DATA_RAW,
    SLEEP_STEAM, SAVE_EVERY, STEAM_REVIEWS_LIMIT,
)

CSV_FILE = "kaggle/games.csv"
OUT_FILE = f"{DATA_RAW}/steam_metacritic_raw.json"
SEARCH_CACHE_FILE = f"{DATA_RAW}/steam_search_cache.json"
STEAMSPY_FILE = f"{DATA_RAW}/steam_top_appids.json"


def normalize(s: str) -> str:
    """Normalizza la stringa per un confronto accurato tra Metacritic e Steam."""
    if not isinstance(s, str):
        return ""
    s = s.lower()
    s = re.sub(r"[™®©:;,.!?&'\"\-–—()\[\]/]", " ", s)
    return " ".join(s.split())


def search_appid_api(name):
    """Interroga l'API di ricerca di Steam."""
    try:
        r = requests.get(
            STEAM_SEARCH,
            params={"term": name, "l": "english", "cc": "US"},
            headers=STEAM_HEADERS,
            timeout=15,
        )
        if r.status_code == 429:
            return None, "rate_limit"
        r.raise_for_status()
        items = r.json().get("items", [])
        if not items:
            return None, "not_found"

        norm_name = normalize(name)
        for item in items:
            if normalize(item.get("name", "")) == norm_name:
                return item.get("id"), None
        
        return items[0].get("id"), None
    except Exception as e:
        return None, f"search_error: {e}"


def get_reviews(appid, n=STEAM_REVIEWS_LIMIT):
    """Recupera punteggio complessivo e recensioni testuali da Steam."""
    try:
        r = requests.get(
            STEAM_REVIEWS,
            params={
                "appid": appid,
                "json": 1,
                "num_per_page": n,
                "language": "all",
                "filter": "recent",
            },
            headers=STEAM_HEADERS,
            timeout=20,
        )
        if r.status_code == 429:
            return None, "rate_limit"
        r.raise_for_status()
        resp = r.json().get("response", {})
        s = resp.get("query_summary", {})
        if not s:
            return None, "no_summary"

        reviews = []
        for rv in resp.get("reviews", [])[:n]:
                reviews.append({
                "username": (rv.get("author") or {}).get("personaname"),   # ← NUOVO
                "steamid":  (rv.get("author") or {}).get("steamid"),       # ← consigliato
                "voted_up": rv.get("voted_up"),
                "review_text": (rv.get("review") or "")[:500],
                "votes_up": rv.get("votes_up", 0),
                "playtime_forever": rv.get("author", {}).get("playtime_forever", 0),
                "timestamp": rv.get("timestamp_created"),
            })

        return {
            "appid": appid,
            "review_score": s.get("review_score"),
            "review_score_desc": s.get("review_score_desc"),
            "total_positive": s.get("total_positive"),
            "total_negative": s.get("total_negative"),
            "total_reviews": s.get("total_reviews"),
            "reviews_text": reviews,
        }, None
    except Exception as e:
        return None, f"review_error: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--reset", action="store_true", help="Reset dei risultati delle recensioni")
    ap.add_argument("--pc-only", action="store_true", help="Filtra solo i giochi PC di Metacritic")
    args = ap.parse_args()

    os.makedirs(DATA_RAW, exist_ok=True)

    if not os.path.exists(CSV_FILE):
        print(f"❌ Impossibile trovare il file: {CSV_FILE}")
        return

    # 1. Carica Cache 1: SteamSpy (se presente)
    steamspy_map = {}
    if os.path.exists(STEAMSPY_FILE):
        with open(STEAMSPY_FILE, encoding="utf-8") as f:
            steamspy_data = json.load(f)
            for item in steamspy_data:
                norm_n = normalize(item.get("name"))
                if norm_n and norm_n not in steamspy_map:
                    steamspy_map[norm_n] = item.get("appid")
        print(f"📦 SteamSpy cache caricata: {len(steamspy_map)} AppID pronti in RAM.")

    # 2. Carica Cache 2: Ricerche salvate in precedenza
    search_cache = {}
    if os.path.exists(SEARCH_CACHE_FILE):
        with open(SEARCH_CACHE_FILE, encoding="utf-8") as f:
            search_cache = json.load(f)
        print(f"📦 Search cache caricata: {len(search_cache)} ricerche salvate.")

    # 3. Carica il CSV di Metacritic
    df = pd.read_csv(CSV_FILE)
    if args.pc_only:
        df = df[df["platforms"].str.contains("PC", case=False, na=False)].copy()

    # 4. Carica o resetta la Cache dei Risultati Finale
    if args.reset and os.path.exists(OUT_FILE):
        os.remove(OUT_FILE)

    results = {}
    if os.path.exists(OUT_FILE):
        with open(OUT_FILE, encoding="utf-8") as f:
            results = json.load(f)

    done = len(results)
    print(f"📦 Cache risultati esistente: {done} titoli già processati.")

    # 5. Seleziona i titoli da processare
    todo = [
        {"meta_id": str(row["id"]), "title": row["title"], "metascore": row.get("metascore")}
        for _, row in df.iterrows()
        if str(row["id"]) not in results
    ][:args.limit]

    if not todo:
        print("✅ Tutti i giochi selezionati sono già stati processati!")
        return

    print(f"🎯 Elaborazione di {len(todo)} giochi da Metacritic...\n")

    for i, g in enumerate(todo, 1):
        meta_id = g["meta_id"]
        title = g["title"]
        norm_title = normalize(title)

        appid = None
        source = ""

        # Controllo Livello 1: SteamSpy Cache
        if norm_title in steamspy_map:
            appid = steamspy_map[norm_title]
            source = "steamspy"
        # Controllo Livello 2: Search Cache
        elif norm_title in search_cache:
            appid = search_cache[norm_title]
            source = "search_cache"
        # Controllo Livello 3: Chiamata API dal vivo
        else:
            res_appid, err_search = search_appid_api(title)
            time.sleep(SLEEP_STEAM)

            if err_search == "rate_limit":
                print(f"[{i}/{len(todo)}] ⚠️ Rate Limit su search per '{title}'. Pausa...")
                time.sleep(15)
                continue

            # Salviamo l'esito nella search cache (anche se None per non ri-cercare i not_found)
            search_cache[norm_title] = res_appid
            appid = res_appid
            source = "steam_api"

            # Salvataggio incrementale della cache delle ricerche
            with open(SEARCH_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(search_cache, f, indent=2, ensure_ascii=False)

        # Se l'AppID non è stato trovato in nessuno dei livelli
        if not appid:
            results[meta_id] = {
                "matched": False,
                "title": title,
                "reason": "not_found",
                "metascore": g["metascore"]
            }
            print(f"[{i}/{len(todo)}] ❌ {title} -> AppID non trovato ({source})")
            continue

        # Recupera le recensioni da Steam per l'AppID individuato
        rev_data, err_rev = get_reviews(appid)
        time.sleep(SLEEP_STEAM)

        if not rev_data:
            results[meta_id] = {
                "matched": False,
                "title": title,
                "steam_appid": appid,
                "reason": err_rev,
                "metascore": g["metascore"]
            }
            print(f"[{i}/{len(todo)}] ⚠️ {title} (AppID {appid}) -> Errore recensioni ({err_rev})")
            continue

        results[meta_id] = {
            "matched": True,
            "metacritic_id": int(meta_id),
            "title": title,
            "metascore": g["metascore"],
            **rev_data
        }

        print(f"[{i}/{len(todo)}] ✓ {title} (AppID {appid} via {source}) -> {rev_data['review_score_desc']} "
              f"({rev_data['total_reviews']} rec., Metascore: {g['metascore']})")

        if i % SAVE_EVERY == 0:
            with open(OUT_FILE, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(f"   💾 Salvataggio intermedio risultati...")

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    ok = sum(1 for v in results.values() if v.get("matched"))
    print(f"\n✅ Completato! Giochi abbinati: {ok}/{len(results)}")


if __name__ == "__main__":
    main()