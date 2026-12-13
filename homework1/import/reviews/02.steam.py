# fetch_steam.py
# legge la lista di indie spyyy e interroga le api ufficiali di steamper scaricare il punteggio
# complessivo e un campione delle recensioni testuali piu recenti per ogni giocho
# salva i dati in data/raw/steam_indie_raw.json (oggetto-di-oggetti)
import requests
import json
import os
import time
import argparse
from config import (
    STEAM_REVIEWS, STEAM_HEADERS, DATA_RAW,
    SLEEP_STEAM, SAVE_EVERY, STEAM_REVIEWS_LIMIT,
)

TOP_APPIDS = f"{DATA_RAW}/steam_indie_appids.json"
STEAM_RAW_FILE = f"{DATA_RAW}/steam_indie_raw.json"


def get_reviews(appid, n=STEAM_REVIEWS_LIMIT):
    """Recupera riepilogo + n recensioni testuali per un appid."""
    try:
        r = requests.get(
            STEAM_REVIEWS,
            params={"appid": appid, "json": 1, "num_per_page": n,
                    "language": "all", "filter": "recent"},
            headers=STEAM_HEADERS, timeout=20,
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
            "steamid":  (rv.get("author") or {}).get("steamid"),       # ← consigliato come fallback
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
        return None, f"error: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(TOP_APPIDS):
        print(f"❌ manca {TOP_APPIDS}")
        print("   Esegui prima: py download_steamspy.py")
        return

    with open(TOP_APPIDS, encoding="utf-8") as f:
        top = json.load(f)

    if args.reset and os.path.exists(STEAM_RAW_FILE):
        os.remove(STEAM_RAW_FILE)

    results = {}
    if os.path.exists(STEAM_RAW_FILE):
        with open(STEAM_RAW_FILE, encoding="utf-8") as f:
            results = json.load(f)

    done = len(results)
    print(f"📦 cache: {done} processati, totale disponibili: {len(top)}")

    if args.status:
        return

    todo = [g for g in top if str(g["appid"]) not in results][:args.limit]
    if not todo:
        print("✅ niente da fare")
        return

    print(f"🎯 processo {len(todo)} giochi\n")

    for i, g in enumerate(todo, 1):
        appid = g["appid"]
        name = g["name"]
        data, err = get_reviews(appid)
        time.sleep(SLEEP_STEAM)

        if not data:
            results[str(appid)] = {"matched": False, "reason": err, "appid": appid, "name": name}
            print(f"[{i}/{len(todo)}] ⚠️  {name} (appid {appid}): {err}")
            continue

        results[str(appid)] = {"matched": True, "name": name, **data}
        n_txt = len(data["reviews_text"])
        print(f"[{i}/{len(todo)}] ✓ {name} → {data['review_score_desc']} "
              f"({data['total_reviews']} rec., {n_txt} testi)")

        if i % SAVE_EVERY == 0:
            with open(STEAM_RAW_FILE, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(f"   💾 salvato ({i})")

    with open(STEAM_RAW_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    ok = sum(1 for v in results.values() if v.get("matched"))
    print(f"\n✅ fatto. Match: {ok}/{len(results)}")


if __name__ == "__main__":
    main()