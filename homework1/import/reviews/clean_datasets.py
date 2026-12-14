#!/usr/bin/env python3
"""
Script di scrematura (ETL) SENZA PERDITA DI RECENSIONI:
- Conserva TUTTE le recensioni di kaggle_reviews.
- Conserva TUTTE le recensioni dei file Steam (inclusi giochi indie) senza alcun taglio.
"""

import csv
import json
import re
from pathlib import Path

INPUT_DIR = Path(".")
OUTPUT_DIR = Path("cleaned_data")


def make_join_key(title) -> str:
    if not isinstance(title, str):
        return ""
    return re.sub(r"[^a-z0-9]", "", title.lower())


def to_int(val):
    if val is None or val == "":
        return None
    try:
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return None


def to_float(val):
    if val is None or val == "":
        return None
    try:
        return float(str(val).strip())
    except (ValueError, TypeError):
        return None


def normalize_review_score(score_raw):
    if score_raw is None:
        return None
    s = str(score_raw).strip()
    if not s:
        return None
    if "/" in s:
        parts = s.split("/")
        if len(parts) == 2:
            num = to_float(parts[0])
            den = to_float(parts[1])
            if num is not None and den and den > 0:
                return round((num / den) * 100)
    s_clean = s.replace("%", "").strip()
    val = to_float(s_clean)
    if val is not None:
        if 0 < val <= 10 and "." in s_clean:
            return round(val * 10)
        return round(val)
    return None


def load_records(path: Path) -> list[dict]:
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    raw = path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return []

    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            if data and all(isinstance(v, dict) for v in data.values()):
                return list(data.values())
            return [data]
    except json.JSONDecodeError:
        docs = []
        for line in raw.splitlines():
            line = line.strip()
            if line:
                docs.append(json.loads(line))
        return docs
    return []


def clean_kaggle_metacritic(records: list[dict]) -> list[dict]:
    cleaned = []
    for r in records:
        join_key = make_join_key(r.get("Name"))
        if not join_key:
            continue
        cleaned.append({
            "join_key": join_key,
            "metacritic_score": to_int(r.get("Metacritic score")),
            "median_playtime_forever": to_int(r.get("Median playtime forever")),
            "peak_ccu": to_int(r.get("Peak CCU")),
        })
    return cleaned


def clean_kaggle_games(records: list[dict]) -> list[dict]:
    cleaned = []
    for r in records:
        join_key = make_join_key(r.get("title"))
        if not join_key:
            continue
        cleaned.append({
            "join_key": join_key,
            "title": r.get("title"),
            "release_date": r.get("releaseDate"),
            "esrb_rating": r.get("rating"),
            "genres": [g.strip() for g in str(r.get("genres") or "").split(",") if g.strip()],
            "platforms": [p.strip() for p in str(r.get("platforms") or "").split(",") if p.strip()],
            "metascore": to_int(r.get("metascore")),
            "metascore_count": to_int(r.get("metascore_count")),
            "userscore": to_float(r.get("userscore")),
            "userscore_count": to_int(r.get("userscore_count")),
            "developers": [d.strip() for d in str(r.get("developer") or "").split(",") if d.strip()],
            "publishers": [p.strip() for p in str(r.get("publisher") or "").split(",") if p.strip()],
        })
    return cleaned


def clean_kaggle_reviews(records: list[dict]) -> list[dict]:
    cleaned = []
    for r in records:
        join_key = make_join_key(r.get("title"))
        if not join_key:
            continue
        cleaned.append({
            "join_key": join_key,
            "quote": r.get("quote"),
            "score": normalize_review_score(r.get("score")),
            "date": r.get("date"),
            "platform": r.get("platform"),
            "author": r.get("author"),
            "publication_name": r.get("publicationName"),
        })
    return cleaned


def clean_steam_metacritic(records: list[dict]) -> list[dict]:
    cleaned = []
    for r in records:
        join_key = make_join_key(r.get("title"))
        if not join_key:
            continue
        cleaned.append({
            "join_key": join_key,
            "metascore": to_int(r.get("metascore")),
        })
    return cleaned


def clean_steam_indie_reviews(records: list[dict]) -> tuple[list[dict], list[dict]]:
    """Restituisce (statistiche_per_gioco, TUTTE_le_singole_recensioni_steam)."""
    stats_cleaned = []
    all_reviews_cleaned = []

    for r in records:
        join_key = make_join_key(r.get("name") or r.get("title"))
        if not join_key:
            continue

        stats_cleaned.append({
            "join_key": join_key,
            "total_positive": to_int(r.get("total_positive")),
            "total_negative": to_int(r.get("total_negative")),
            "total_reviews": to_int(r.get("total_reviews")),
        })

        # Estrae TUTTE le recensioni presenti nell'array senza tagliarle
        raw_reviews = r.get("reviews") or r.get("reviews_text") or []
        if isinstance(raw_reviews, list):
            for rev in raw_reviews:
                if not isinstance(rev, dict):
                    continue
                all_reviews_cleaned.append({
                    "join_key": join_key,
                    "voted_up": bool(rev.get("voted_up")),
                    "review_text": rev.get("review_text"),
                    "playtime_forever_hours": to_float(rev.get("playtime_forever_hours")),
                })

    return stats_cleaned, all_reviews_cleaned


def clean_hltb(records: list[dict]) -> list[dict]:
    cleaned = []
    for r in records:
        join_key = make_join_key(r.get("game_game_name"))
        if not join_key:
            continue
        doc = {
            "join_key": join_key,
            "game_count_playing": to_int(r.get("game_count_playing")),
            "game_count_backlog": to_int(r.get("game_count_backlog")),
            "game_count_comp": to_int(r.get("game_count_comp")),
            "game_count_retired": to_int(r.get("game_count_retired")),
            "game_count_total": to_int(r.get("game_count_total")),
            "game_comp_main": to_int(r.get("game_comp_main")),
            "game_comp_main_med": to_int(r.get("game_comp_main_med")),
            "game_comp_plus": to_int(r.get("game_comp_plus")),
            "game_comp_plus_med": to_int(r.get("game_comp_plus_med")),
            "game_comp_100": to_int(r.get("game_comp_100")),
            "game_comp_100_med": to_int(r.get("game_comp_100_med")),
        }
        for k, v in r.items():
            if k.startswith("platform_comp_"):
                doc[k] = to_float(v)
        cleaned.append(doc)
    return cleaned


def process_all():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    candidates = sorted(
        list(INPUT_DIR.glob("*.json"))
        + list(INPUT_DIR.glob("*.jsonl"))
        + list(INPUT_DIR.glob("*.csv"))
    )

    all_steam_reviews = []

    for path in candidates:
        name = path.name.lower()

        if "kaggle_metacritic" in name:
            records = load_records(path)
            cleaned = clean_kaggle_metacritic(records)
            out_path = OUTPUT_DIR / "kaggle_metacritic_clean.json"
        elif "kaggle_games" in name:
            records = load_records(path)
            cleaned = clean_kaggle_games(records)
            out_path = OUTPUT_DIR / "kaggle_games_clean.json"
        elif "kaggle_reviews" in name:
            records = load_records(path)
            cleaned = clean_kaggle_reviews(records)
            out_path = OUTPUT_DIR / "kaggle_reviews_clean.json"
        elif "steam_metacritic" in name:
            records = load_records(path)
            cleaned = clean_steam_metacritic(records)
            out_path = OUTPUT_DIR / "steam_metacritic_clean.json"
        elif "steam" in name:
            records = load_records(path)
            cleaned, rev_list = clean_steam_indie_reviews(records)
            all_steam_reviews.extend(rev_list)
            out_path = OUTPUT_DIR / f"{path.stem}_stats_clean.json"
        elif "hltb" in name or "time_to_beat" in name:
            records = load_records(path)
            cleaned = clean_hltb(records)
            out_path = OUTPUT_DIR / "hltb_clean.json"
        else:
            continue

        with out_path.open("w", encoding="utf-8") as f:
            json.dump(cleaned, f, ensure_ascii=False, indent=2)
        print(f"Elaborato {path.name} -> {out_path.name} ({len(cleaned)} record)")

    if all_steam_reviews:
        rev_out = OUTPUT_DIR / "steam_reviews_all_clean.json"
        with rev_out.open("w", encoding="utf-8") as f:
            json.dump(all_steam_reviews, f, ensure_ascii=False, indent=2)
        print(f"✅ Estratte TUTTE le {len(all_steam_reviews)} singole recensioni Steam in {rev_out.name}")


if __name__ == "__main__":
    process_all()