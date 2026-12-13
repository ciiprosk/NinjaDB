# download_indie_steamspy.py
import requests, json, os, time
from config import DATA_RAW

OUT = f"{DATA_RAW}/steam_indie_appids.json"
URL = "https://steamspy.com/api.php"

def main():
    print("📥 Scarico i giochi taggati 'Indie' da SteamSpy...")
    
    # Chiediamo a SteamSpy tutti i giochi con il tag "Indie"
    r = requests.get(URL, params={"request": "tag", "tag": "Indie"}, timeout=60)
    r.raise_for_status()
    data = r.json()
    
    all_games = []
    for appid, g in data.items():
        all_games.append({
            "appid": int(appid),
            "name": g.get("name"),
            "positive": g.get("positive", 0),
            "negative": g.get("negative", 0),
            "total_reviews": g.get("positive", 0) + g.get("negative", 0)
        })
        
    # Ordiniamoli per recensioni totali (dal più recensito al meno recensito)
    all_games.sort(key=lambda x: x["total_reviews"], reverse=True)
    
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(all_games, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Salvati {len(all_games)} giochi Indie in {OUT}")

if __name__ == "__main__":
    main()