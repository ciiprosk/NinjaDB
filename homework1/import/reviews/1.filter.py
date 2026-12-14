# filter_master.py
import json
from config import MASTER_FILE

with open(MASTER_FILE, encoding="utf-8") as f:
    games = json.load(f)

# 1) Piattaforme "mainstream" che Metacritic/Steam coprono davvero
ALLOWED_PLATFORMS = {
    "PC (Microsoft Windows)",
    "Mac", "Linux",
    "PlayStation", "PlayStation 2", "PlayStation 3",
    "PlayStation 4", "PlayStation 5",
    "PlayStation Portable", "PlayStation Vita",
    "Xbox", "Xbox 360", "Xbox One", "Xbox Series X|S",
    "Nintendo Switch", "Nintendo Switch 2",
    "Wii", "Wii U",
    "Nintendo 64", "GameCube",
    "Game Boy", "Game Boy Advance", "Game Boy Color",
    "Nintendo DS", "Nintendo 3DS",
    "Super Nintendo Entertainment System",
    "Nintendo Entertainment System",
    "Sega Genesis", "Sega Saturn", "Dreamcast",
    "SteamVR", "Oculus VR",
}

# 2) Keyword da scartare (DLC, bundle, pack, ecc.)
SKIP_KEYWORDS = [
    "dlc", "pack", "expansion", "bundle", "edition",
    "season pass", "supporter", "soundtrack", "artbook",
    "skin", "costume", "weapon", "map pack", "mod",
    "beta", "demo", "trial", "early access",
]

# 3) Range di anni (Metacritic copre giochi dal 1995-1996 in poi)
MIN_YEAR = 1995
MAX_YEAR = 2026


def get_year(release_date):
    """Estrae l'anno da una data ISO, gestendo stringhe e dict MongoDB $date."""
    if not release_date:
        return None

    # Caso 1: dict MongoDB {"$date": "2020-12-10T00:00:00.000Z"}
    if isinstance(release_date, dict):
        release_date = release_date.get("$date")
        if not release_date:
            return None

    # Caso 2: stringa ISO "2020-12-10T00:00:00.000Z"
    if isinstance(release_date, str):
        try:
            return int(release_date[:4])
        except (ValueError, TypeError):
            return None

    return None


filtered = []
skipped = {
    "keyword": 0,
    "no_date": 0,
    "bad_year": 0,
    "no_platform": 0,
    "platform": 0,
}

for g in games:
    name_lower = g["name"].lower()

    # Scarta DLC/pack/bundle/ecc.
    if any(kw in name_lower for kw in SKIP_KEYWORDS):
        skipped["keyword"] += 1
        continue

    # Scarta senza data
    year = get_year(g.get("release_date"))
    if year is None:
        skipped["no_date"] += 1
        continue

    # Scarta anni fuori range
    if year < MIN_YEAR or year > MAX_YEAR:
        skipped["bad_year"] += 1
        continue

    # Scarta senza piattaforme
    platforms = g.get("platforms", [])
    if not platforms:
        skipped["no_platform"] += 1
        continue

    # Tieni solo se ALMENO UNA piattaforma è mainstream
    if not any(p in ALLOWED_PLATFORMS for p in platforms):
        skipped["platform"] += 1
        continue

    filtered.append(g)

with open(MASTER_FILE, "w", encoding="utf-8") as f:
    json.dump(filtered, f, indent=2, ensure_ascii=False)

print(f"✅ Filtrati: {len(games)} → {len(filtered)} giochi")
print(f"   Scartati per keyword (DLC/pack):   {skipped['keyword']}")
print(f"   Scartati senza data:                {skipped['no_date']}")
print(f"   Scartati anno fuori range:          {skipped['bad_year']}")
print(f"   Scartati senza piattaforme:         {skipped['no_platform']}")
print(f"   Scartati piattaforme non mainstream: {skipped['platform']}")