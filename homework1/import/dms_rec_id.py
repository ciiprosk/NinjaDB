import asyncio
import aiohttp
import json
from collections import defaultdict
import os

FILE_IN = "steam_metacritic_raw.json"
FILE_OUT = "data/steam_metacritic_con_id.json" 
CONCURRENCY_LIMIT = 5 

async def fetch_steam_ids_for_app(session, sem, appid, target_reviews):
    print(f"Avvio elaborazione AppID {appid}...")
    targets = {}
    for rev in target_reviews:
        text_snippet = rev.get("review_text", "")[:50].strip()
        ts = rev.get("timestamp")
        targets[(ts, text_snippet)] = rev 

    filters = ["all", "recent"]
    
    for f in filters:
        if not targets:
            break 
            
        cursor = "*"
        for pagina in range(20): 
            if not targets:
                break
                
            url = f"https://store.steampowered.com/appreviews/{appid}"
            params = {
                "json": 1,
                "filter": f,
                "language": "all",
                "purchase_type": "all",
                "num_per_page": 100,
                "cursor": cursor
            }
            
            async with sem:
                try:
                    # Timeout forzato e corretto per aiohttp
                    timeout = aiohttp.ClientTimeout(total=5)
                    async with session.get(url, params=params, timeout=timeout) as resp:
                        if resp.status != 200 or resp.content_type != 'application/json':
                            break
                        data = await resp.json()
                except Exception as e:
                    print(f"  [!] Errore o Timeout su AppID {appid}: {e}")
                    break

            steam_reviews = data.get("reviews", [])
            if not steam_reviews:
                break
            
            for sr in steam_reviews:
                s_ts = sr.get("timestamp_created")
                s_text = sr.get("review", "")[:50].strip()
                chiave = (s_ts, s_text)
                
                if chiave in targets:
                    targets[chiave]["steamid"] = sr.get("author", {}).get("steamid", "")
                    targets[chiave]["recommendationid"] = str(sr.get("recommendationid", ""))
                    del targets[chiave]
            
            new_cursor = data.get("cursor")
            if not new_cursor or new_cursor == cursor:
                break
            cursor = new_cursor

    return appid, len(target_reviews) - len(targets)

async def process_dataset():
    print(f"Caricamento di {FILE_IN} in memoria...")
    with open(FILE_IN, 'r', encoding='utf-8') as f:
        dataset = json.load(f)

    app_reviews_map = defaultdict(list)
    for game_id, data in dataset.items():
        if "appid" in data and "reviews_text" in data:
            appid = data["appid"]
            for rev in data["reviews_text"]:
                app_reviews_map[appid].append(rev)

    total_apps = len(app_reviews_map)
    print(f"Inizio ricerca per {total_apps} giochi unici...\n")

    age_cookies = {
        'birthtime': '283993201',
        'lastagecheckage': '1-January-1990',
        'wants_mature_content': '1'
    }

    sem = asyncio.Semaphore(CONCURRENCY_LIMIT)
    # Evitiamo di creare tutte le 6000 task in un colpo solo passando a sessioni più leggere
    async with aiohttp.ClientSession(cookies=age_cookies) as session:
        tasks = [fetch_steam_ids_for_app(session, sem, appid, target_reviews) for appid, target_reviews in app_reviews_map.items()]
        
        tot_trovati = 0
        completati = 0
        for task in asyncio.as_completed(tasks):
            appid, trovati = await task
            tot_trovati += trovati
            completati += 1
            
            print(f"✅ [{completati}/{total_apps}] AppID {appid} completato -> {trovati} match trovati")

    tot_cercati = sum(len(revs) for revs in app_reviews_map.values())
    print(f"\n--- RICERCA COMPLETATA ---")
    print(f"Match totali trovati: {tot_trovati} su {tot_cercati} recensioni.")

    print(f"Salvataggio del file aggiornato in {FILE_OUT}...")
    os.makedirs(os.path.dirname(FILE_OUT), exist_ok=True)
    with open(FILE_OUT, 'w', encoding='utf-8') as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)
    print("Salvataggio completato con successo.")

if __name__ == "__main__":
    asyncio.run(process_dataset())