#!/usr/bin/env python3
"""
Merge integrale SENZA PERDITA DI DATI:
Genera 3 collezioni collegate via join_key:
  1. final_data/games.json              (Schede gioco con blocchi metacritic, opencritic, steam, hltb)
  2. final_data/opencritic_reviews.json (TUTTE le recensioni della stampa)
  3. final_data/steam_reviews.json      (TUTTE le recensioni degli utenti Steam / Indie)
"""

import json
import re
from collections import defaultdict
from pathlib import Path

CLEAN_DIR = Path("cleaned_data")
FINAL_DIR = Path("final_data")


def make_join_key(title) -> str:
    if not isinstance(title, str):
        return ""
    return re.sub(r"[^a-z0-9]", "", title.lower())


def flatten_igdb_list(items) -> list[str]:
    if not isinstance(items, list):
        return []
    out = []
    for x in items:
        if isinstance(x, dict) and x.get("name"):
            out.append(str(x["name"]).strip())
        elif isinstance(x, str) and x.strip():
            out.append(x.strip())
    return out


def load_json_if_exists(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_igdb_catalog() -> dict[str, dict]:
    games_by_key = {}
    igdb_files = list(Path(".").glob("*igdb*.json*")) + list(Path(".").glob("games_new_only.jsonl"))
    if not igdb_files:
        return games_by_key

    igdb_path = igdb_files[0]
    print(f"1. Caricamento catalogo IGDB da: {igdb_path.name} ...")

    raw_docs = []
    if igdb_path.suffix == ".jsonl":
        with igdb_path.open("r", encoding="utf-8-sig") as f:
            for line in f:
                if line.strip():
                    raw_docs.append(json.loads(line))
    else:
        with igdb_path.open("r", encoding="utf-8-sig") as f:
            data = json.load(f)
            raw_docs = data if isinstance(data, list) else list(data.values())

    for doc in raw_docs:
        jk = doc.get("igdb_slug") or doc.get("join_key") or make_join_key(doc.get("name"))
        if not jk:
            continue
        games_by_key[jk] = {
            "_id": jk,
            "join_key": jk,
            "igdb_id": doc.get("igdb_id") or doc.get("id"),
            "title": doc.get("name"),
            "release_date": doc.get("release_date") or doc.get("first_release_date"),
            "esrb_rating": None,
            "genres": flatten_igdb_list(doc.get("genres")),
            "platforms": flatten_igdb_list(doc.get("platforms")),
            "themes": flatten_igdb_list(doc.get("themes")),
            "collections": flatten_igdb_list(doc.get("collections")),
            "characters": flatten_igdb_list(doc.get("characters")),
            "developers": flatten_igdb_list(doc.get("companies") or doc.get("involved_companies")),
            "publishers": [],
            "metacritic": None,
            "opencritic": None,
            "steam": None,
            "hltb": doc.get("hltb") if isinstance(doc.get("hltb"), dict) else None,
        }
    print(f"   -> {len(games_by_key)} giochi caricati da IGDB.")
    return games_by_key


def ensure_game(games_by_key: dict, jk: str, fallback_title: str = None) -> dict:
    if jk not in games_by_key:
        games_by_key[jk] = {
            "_id": jk,
            "join_key": jk,
            "igdb_id": None,
            "title": fallback_title or jk,
            "release_date": None,
            "esrb_rating": None,
            "genres": [],
            "platforms": [],
            "themes": [],
            "collections": [],
            "characters": [],
            "developers": [],
            "publishers": [],
            "metacritic": None,
            "opencritic": None,
            "steam": None,
            "hltb": None,
        }
    return games_by_key[jk]


def merge_all():
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    games_by_key = load_igdb_catalog()

    # 1. kaggle_games -> anagrafica + blocco metacritic
    for g in load_json_if_exists(CLEAN_DIR / "kaggle_games_clean.json"):
        jk = g.get("join_key")
        if not jk:
            continue
        game = ensure_game(games_by_key, jk, g.get("title"))
        if not game["title"] and g.get("title"):
            game["title"] = g["title"]
        if not game["release_date"] and g.get("release_date"):
            game["release_date"] = g["release_date"]
        if g.get("esrb_rating"):
            game["esrb_rating"] = g["esrb_rating"]

        game["genres"] = sorted(set(game["genres"]) | set(g.get("genres", [])))
        game["platforms"] = sorted(set(game["platforms"]) | set(g.get("platforms", [])))
        game["developers"] = sorted(set(game["developers"]) | set(g.get("developers", [])))
        game["publishers"] = sorted(set(game["publishers"]) | set(g.get("publishers", [])))

        if game["metacritic"] is None:
            game["metacritic"] = {
                "metascore": g.get("metascore"),
                "metascore_count": g.get("metascore_count"),
                "userscore": g.get("userscore"),
                "userscore_count": g.get("userscore_count"),
            }
        else:
            for k in ("metascore", "metascore_count", "userscore", "userscore_count"):
                if game["metacritic"].get(k) is None and g.get(k) is not None:
                    game["metacritic"][k] = g.get(k)

    # 2. Blocco STEAM (statistiche store)
    def get_steam_block(game: dict) -> dict:
        if game["steam"] is None:
            game["steam"] = {
                "metascore": None,
                "userscore": None,
                "peak_ccu": None,
                "median_playtime_forever": None,
                "total_positive": None,
                "total_negative": None,
                "total_reviews": None,
                "positive_ratio": None,
                "is_metacritic_fallback": False,
            }
        return game["steam"]

    for r in load_json_if_exists(CLEAN_DIR / "kaggle_metacritic_clean.json"):
        jk = r.get("join_key")
        if not jk:
            continue
        game = ensure_game(games_by_key, jk)
        steam = get_steam_block(game)
        if r.get("metacritic_score") is not None:
            steam["metascore"] = r["metacritic_score"]
        if r.get("peak_ccu") is not None:
            steam["peak_ccu"] = r["peak_ccu"]
        if r.get("median_playtime_forever") is not None:
            steam["median_playtime_forever"] = r["median_playtime_forever"]

    for r in load_json_if_exists(CLEAN_DIR / "steam_metacritic_clean.json"):
        jk = r.get("join_key")
        if not jk or r.get("metascore") is None:
            continue
        game = ensure_game(games_by_key, jk)
        steam = get_steam_block(game)
        if steam["metascore"] is None:
            steam["metascore"] = r["metascore"]

    for sp in CLEAN_DIR.glob("*_stats_clean.json"):
        for r in load_json_if_exists(sp):
            jk = r.get("join_key")
            if not jk:
                continue
            game = ensure_game(games_by_key, jk)
            steam = get_steam_block(game)
            pos = r.get("total_positive")
            neg = r.get("total_negative")
            tot = r.get("total_reviews")
            steam["total_positive"] = pos
            steam["total_negative"] = neg
            steam["total_reviews"] = tot
            if pos is not None and tot and tot > 0:
                steam["positive_ratio"] = round((pos / tot) * 100, 2)

    # 3. Blocco OPENCRITIC + salvataggio di TUTTE le recensioni stampa
    reviews_data = load_json_if_exists(CLEAN_DIR / "kaggle_reviews_clean.json")
    reviews_by_game = defaultdict(list)
    all_opencritic_reviews = []

    for rev in reviews_data:
        jk = rev.get("join_key")
        if not jk:
            continue
        ensure_game(games_by_key, jk)
        all_opencritic_reviews.append(rev)
        if rev.get("score") is not None:
            reviews_by_game[jk].append(rev["score"])

    for jk, scores in reviews_by_game.items():
        games_by_key[jk]["opencritic"] = {
            "average_score": round(sum(scores) / len(scores), 2),
            "reviews_count": len(scores),
        }

    # 4. TUTTE le recensioni utenti Steam (collegate ai rispettivi giochi)
    all_steam_reviews = load_json_if_exists(CLEAN_DIR / "steam_reviews_all_clean.json")
    for srev in all_steam_reviews:
        jk = srev.get("join_key")
        if jk:
            ensure_game(games_by_key, jk)

    # 5. Blocco HLTB
    hltb_grouped = defaultdict(list)
    for r in load_json_if_exists(CLEAN_DIR / "hltb_clean.json"):
        jk = r.get("join_key")
        if jk:
            hltb_grouped[jk].append(r)

    for jk, rows in hltb_grouped.items():
        game = ensure_game(games_by_key, jk)
        first = rows[0]
        plat_stats = [
            {k: v for k, v in row.items() if k.startswith("platform_comp_") and v is not None}
            for row in rows
        ]
        plat_stats = [p for p in plat_stats if p]
        game["hltb"] = {
            "count_playing": first.get("game_count_playing"),
            "count_backlog": first.get("game_count_backlog"),
            "count_comp": first.get("game_count_comp"),
            "count_retired": first.get("game_count_retired"),
            "count_total": first.get("game_count_total"),
            "comp_main": first.get("game_comp_main"),
            "comp_main_med": first.get("game_comp_main_med"),
            "comp_plus": first.get("game_comp_plus"),
            "comp_plus_med": first.get("game_comp_plus_med"),
            "comp_100": first.get("game_comp_100"),
            "comp_100_med": first.get("game_comp_100_med"),
            "platform_breakdown": plat_stats,
        }

    # 6. Fallback Metacritic -> Steam se mancano recensioni/voti Steam
    for game in games_by_key.values():
        mc = game["metacritic"]
        st = game["steam"]
        has_steam = st is not None and (
            (st.get("total_reviews") is not None and st.get("total_reviews") > 0)
            or st.get("metascore") is not None
        )
        if not has_steam and mc is not None:
            if mc.get("metascore") is not None or mc.get("userscore") is not None:
                steam_block = get_steam_block(game)
                steam_block["metascore"] = mc.get("metascore")
                steam_block["userscore"] = mc.get("userscore")
                steam_block["is_metacritic_fallback"] = True

    # Salvataggio dei 3 file finali
    final_games = list(games_by_key.values())
    with (FINAL_DIR / "games.json").open("w", encoding="utf-8") as f:
        json.dump(final_games, f, ensure_ascii=False, indent=2)
    print(f"✅ Creato final_data/games.json ({len(final_games)} giochi)")

    if all_opencritic_reviews:
        with (FINAL_DIR / "opencritic_reviews.json").open("w", encoding="utf-8") as f:
            json.dump(all_opencritic_reviews, f, ensure_ascii=False, indent=2)
        print(f"✅ Creato final_data/opencritic_reviews.json ({len(all_opencritic_reviews)} recensioni stampa)")

    if all_steam_reviews:
        with (FINAL_DIR / "steam_reviews.json").open("w", encoding="utf-8") as f:
            json.dump(all_steam_reviews, f, ensure_ascii=False, indent=2)
        print(f"✅ Creato final_data/steam_reviews.json ({len(all_steam_reviews)} recensioni Steam/Indie)")


if __name__ == "__main__":
    merge_all()