# download_steamspy.py
import requests, json, time, os, argparse
from config import DATA_RAW

URL   = "https://steamspy.com/api.php"
OUT   = f"{DATA_RAW}/steam_top_appids.json"
CACHE = f"{DATA_RAW}/steamspy_cache"
SLEEP = 65

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-page", type=int, default=0,
                    help="pagina di partenza (default 0)")
    ap.add_argument("--pages", type=int, default=20,
                    help="quante pagine scaricare da from-page (default 20)")
    args = ap.parse_args()

    os.makedirs(CACHE, exist_ok=True)
    start = args.from_page
    end = start + args.pages  # esclusivo

    # 1) Scarica solo le pagine richieste (usa cache se già presente)
    for page in range(start, end):
        f = f"{CACHE}/page_{page}.json"
        if os.path.exists(f):
            print(f"📦 pagina {page} già in cache")
            continue

        print(f"📥 scarico pagina {page}...")
        r = requests.get(URL, params={"request": "all", "page": page}, timeout=60)
        r.raise_for_status()
        data = r.json()
        if not data:
            print(f"   pagina {page} vuota → fine catalogo")
            break
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        print(f"   ✅ {len(data)} giochi")
        if page < end - 1:
            print(f"   ⏳ {SLEEP}s...")
            time.sleep(SLEEP)

    # 2) Ricostruisci il JSON leggendo TUTTE le pagine in cache
    all_games = []
    page_files = sorted(
        [x for x in os.listdir(CACHE) if x.startswith("page_") and x.endswith(".json")],
        key=lambda x: int(x.split("_")[1].split(".")[0]),
    )
    for fname in page_files:
        with open(f"{CACHE}/{fname}", encoding="utf-8") as fh:
            all_games.extend(json.load(fh).values())
    print(f"\n📦 totale giochi dalle {len(page_files)} pagine in cache: {len(all_games)}")

    # 3) Ordina per recensioni totali
    all_games.sort(key=lambda g: g.get("positive",0)+g.get("negative",0), reverse=True)

    top = [
        {
            "appid": g["appid"],
            "name": g.get("name"),
            "positive": g.get("positive", 0),
            "negative": g.get("negative", 0),
            "total_reviews": g.get("positive",0)+g.get("negative",0),
        }
        for g in all_games if g.get("appid")
    ]
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(top, fh, indent=2, ensure_ascii=False)

    print(f"\n✅ {len(top)} appid in {OUT}")
    print("🏆 Top 5:")
    for g in top[:5]:
        print(f"   {g['name']}: {g['total_reviews']} rec.")

if __name__ == "__main__":
    main()