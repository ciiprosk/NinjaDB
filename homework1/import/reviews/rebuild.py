#!/usr/bin/env python3
"""
Pipeline ETL a BASSO CONSUMO DI RAM (Streaming + JSONL):
- Non carica in memoria le recensioni (le scrive su disco riga per riga).
- Legge IGDB in streaming senza saturare la RAM.
- Mantiene la distinzione Originali vs Remake (titolo_anno).
"""

import csv
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

INPUT_DIR = Path(".")
FINAL_DIR = Path("final_data")


def extract_year(date_val) -> str:
    if date_val is None or date_val == "":
        return ""
    if isinstance(date_val, (int, float)):
        try:
            return str(datetime.fromtimestamp(int(date_val), tz=timezone.utc).year)
        except (ValueError, OSError):
            return ""
    m = re.search(r"\b(19\d{2}|20\d{2})\b", str(date_val))
    return m.group(1) if m else ""


def clean_title_slug(title) -> str:
    if not isinstance(title, str):
        return ""
    return re.sub(r"[^a-z0-9]", "", title.lower())


def make_versioned_key(title, date_val=None) -> tuple[str, str, str]:
    slug = clean_title_slug(title)
    if not slug:
        return "", "", ""
    year = extract_year(date_val)
    jk = f"{slug}_{year}" if year else slug
    return jk, slug, year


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
            num, den = to_float(parts[0]), to_float(parts[1])
            if num is not None and den and den > 0:
                return round((num / den) * 100)
    s_clean = s.replace("%", "").strip()
    val = to_float(s_clean)
    if val is not None:
        if 0 < val <= 10 and "." in s_clean:
            return round(val * 10)
        return round(val)
    return None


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


def iter_records(path: Path):
    """Generatore in streaming: legge un record alla volta senza riempire la RAM."""
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                yield row
        return

    if path.suffix.lower() == ".jsonl":
        with path.open("r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)
        return

    # Per file .json standard
    with path.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)
        if isinstance(data, list):
            for item in data:
                yield item
        elif isinstance(data, dict):
            if data and all(isinstance(v, dict) for v in data.values()):
                for item in data.values():
                    yield item
            else:
                yield data


def run_light_pipeline():
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    games_by_key = {}
    slug_to_keys = defaultdict(list)

    def register_game(jk: str, slug: str, year: str, title: str, release_date=None, igdb_id=None) -> dict:
        if jk not in games_by_key:
            games_by_key[jk] = {
                "_id": jk,
                "join_key": jk,
                "base_slug": slug,
                "release_year": int(year) if year else None,
                "igdb_id": igdb_id,
                "title": title,
                "release_date": release_date,
                "esrb_rating": None,
                "genres": [],
                "platforms": [],
                "themes": [],
                "collections": [],
                "characters": [],
                "developers": [],
                "publishers": [],
                "metacritic": None,
                "metacritic_reviews_summary": None,
                "steam": None,
                "hltb": None,
            }
            if (year, jk) not in slug_to_keys[slug]:
                slug_to_keys[slug].append((year or "0000", jk))
        return games_by_key[jk]

    def resolve_key(title, date_val=None, prefer_newest: bool = False) -> str:
        jk, slug, year = make_versioned_key(title, date_val)
        if not slug:
            return ""
        if jk in games_by_key or year:
            return jk
        candidates = sorted(slug_to_keys.get(slug, []), key=lambda x: x[0], reverse=prefer_newest)
        return candidates[0][1] if candidates else slug

    # 1. Carica IGDB in streaming (solo i campi essenziali, niente bloat)
    igdb_files = list(INPUT_DIR.glob("*igdb*.json*")) + list(INPUT_DIR.glob("games_new_only.jsonl"))
    if igdb_files:
        print(f"1. Lettura streaming IGDB: {igdb_files[0].name} ...")
        for doc in iter_records(igdb_files[0]):
            title = doc.get("name")
            rel_date = doc.get("release_date") or doc.get("first_release_date")
            jk, slug, year = make_versioned_key(title, rel_date)
            if not jk:
                continue
            g = register_game(jk, slug, year, title, rel_date, doc.get("igdb_id") or doc.get("id"))
            g["genres"] = sorted(set(g["genres"]) | set(flatten_igdb_list(doc.get("genres"))))
            g["platforms"] = sorted(set(g["platforms"]) | set(flatten_igdb_list(doc.get("platforms"))))
            g["themes"] = sorted(set(g["themes"]) | set(flatten_igdb_list(doc.get("themes"))))
            g["collections"] = sorted(set(g["collections"]) | set(flatten_igdb_list(doc.get("collections"))))
            g["characters"] = sorted(set(g["characters"]) | set(flatten_igdb_list(doc.get("characters"))))
            g["developers"] = sorted(set(g["developers"]) | set(flatten_igdb_list(doc.get("companies") or doc.get("involved_companies"))))
        print(f"   -> {len(games_by_key)} giochi in memoria.")

    # 2. kaggle_games
    for p in INPUT_DIR.glob("*kaggle_games*"):
        print(f"2. Elaborazione {p.name}...")
        for r in iter_records(p):
            title, rel_date = r.get("title"), r.get("releaseDate")
            jk, slug, year = make_versioned_key(title, rel_date)
            if not jk:
                continue
            g = register_game(jk, slug, year, title, rel_date)
            if not g["release_date"] and rel_date:
                g["release_date"] = rel_date
            if r.get("rating"):
                g["esrb_rating"] = r.get("rating")
            g["genres"] = sorted(set(g["genres"]) | {x.strip() for x in str(r.get("genres") or "").split(",") if x.strip()})
            g["platforms"] = sorted(set(g["platforms"]) | {x.strip() for x in str(r.get("platforms") or "").split(",") if x.strip()})
            g["developers"] = sorted(set(g["developers"]) | {x.strip() for x in str(r.get("developer") or "").split(",") if x.strip()})
            g["publishers"] = sorted(set(g["publishers"]) | {x.strip() for x in str(r.get("publisher") or "").split(",") if x.strip()})
            g["metacritic"] = {
                "metascore": to_int(r.get("metascore")),
                "metascore_count": to_int(r.get("metascore_count")),
                "userscore": to_float(r.get("userscore")),
                "userscore_count": to_int(r.get("userscore_count")),
            }

    def get_steam(game: dict) -> dict:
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

    # 3. kaggle_metacritic
    for p in INPUT_DIR.glob("*kaggle_metacritic*"):
        print(f"3. Elaborazione {p.name}...")
        for r in iter_records(p):
            title, rel_date = r.get("Name"), r.get("Release date")
            jk = resolve_key(title, rel_date, prefer_newest=True)
            if not jk:
                continue
            _, slug, year = make_versioned_key(title, rel_date)
            g = register_game(jk, slug, year, title, rel_date)
            st = get_steam(g)
            if to_int(r.get("Metacritic score")) is not None:
                st["metascore"] = to_int(r.get("Metacritic score"))
            if to_int(r.get("Peak CCU")) is not None:
                st["peak_ccu"] = to_int(r.get("Peak CCU"))
            if to_int(r.get("Median playtime forever")) is not None:
                st["median_playtime_forever"] = to_int(r.get("Median playtime forever"))

    # 4 & 5. Recensioni scritte DIRETTAMENTE SU DISCO (reviews.jsonl) senza occupare RAM!
    reviews_out_path = FINAL_DIR / "reviews.jsonl"
    critic_sum = defaultdict(int)
    critic_cnt = defaultdict(int)
    user_sum = defaultdict(int)
    user_cnt = defaultdict(int)
    total_reviews_written = 0

    with reviews_out_path.open("w", encoding="utf-8") as rev_file:
        # Steam files
        for p in INPUT_DIR.glob("*steam*"):
            if p.is_dir():
                continue
            print(f"4. Streaming Steam: {p.name}...")
            for r in iter_records(p):
                title = r.get("name") or r.get("title")
                jk = resolve_key(title, r.get("release_date"), prefer_newest=True)
                if not jk:
                    continue
                _, slug, year = make_versioned_key(title, r.get("release_date"))
                g = register_game(jk, slug, year, title)
                st = get_steam(g)

                if "steam_metacritic" in p.name.lower():
                    if to_int(r.get("metascore")) is not None and st["metascore"] is None:
                        st["metascore"] = to_int(r.get("metascore"))
                else:
                    pos, neg, tot = to_int(r.get("total_positive")), to_int(r.get("total_negative")), to_int(r.get("total_reviews"))
                    st["total_positive"], st["total_negative"], st["total_reviews"] = pos, neg, tot
                    if pos is not None and tot and tot > 0:
                        st["positive_ratio"] = round((pos / tot) * 100, 2)

                    for rev in (r.get("reviews") or r.get("reviews_text") or []):
                        if isinstance(rev, dict):
                            doc = {
                                "join_key": jk,
                                "source": "steam",
                                "voted_up": bool(rev.get("voted_up")),
                                "review_text": rev.get("review_text"),
                                "playtime_forever_hours": to_float(rev.get("playtime_forever_hours")),
                            }
                            rev_file.write(json.dumps(doc, ensure_ascii=False) + "\n")
                            total_reviews_written += 1

        # Kaggle reviews
        for p in INPUT_DIR.glob("*kaggle_reviews*"):
            print(f"5. Streaming Recensioni: {p.name}...")
            for r in iter_records(p):
                title = r.get("title")
                jk = resolve_key(title, None, prefer_newest=False)
                if not jk:
                    continue
                _, slug, _ = make_versioned_key(title)
                register_game(jk, slug, "", title)

                pub = (r.get("publicationName") or "").strip()
                score = normalize_review_score(r.get("score"))
                source = "metacritic_critic" if pub else "metacritic_user"
                if score is not None:
                    if pub:
                        critic_sum[jk] += score
                        critic_cnt[jk] += 1
                    else:
                        user_sum[jk] += score
                        user_cnt[jk] += 1

                doc = {
                    "join_key": jk,
                    "source": source,
                    "publication_name": pub or None,
                    "author": r.get("author"),
                    "platform": r.get("platform"),
                    "score": score,
                    "quote": r.get("quote"),
                    "date": r.get("date"),
                }
                rev_file.write(json.dumps(doc, ensure_ascii=False) + "\n")
                total_reviews_written += 1

    print(f"✅ Scritte {total_reviews_written} recensioni in {reviews_out_path} (RAM usata: ~0 MB)")

    # 6. HLTB
    hltb_grouped = defaultdict(list)
    for p in list(INPUT_DIR.glob("*hltb*")) + list(INPUT_DIR.glob("*time_to_beat*")):
        if p.is_dir():
            continue
        print(f"6. Elaborazione {p.name}...")
        for r in iter_records(p):
            title = r.get("game_game_name")
            jk = resolve_key(title, r.get("game_release_world"), prefer_newest=False)
            if jk:
                _, slug, year = make_versioned_key(title, r.get("game_release_world"))
                register_game(jk, slug, year, title)
                hltb_grouped[jk].append(r)

    for jk, rows in hltb_grouped.items():
        first = rows[0]
        plat_stats = [
            {k: to_float(v) for k, v in row.items() if k.startswith("platform_comp_") and to_float(v) is not None}
            for row in rows
        ]
        games_by_key[jk]["hltb"] = {
            "count_playing": to_int(first.get("game_count_playing")),
            "count_backlog": to_int(first.get("game_count_backlog")),
            "count_comp": to_int(first.get("game_count_comp")),
            "count_retired": to_int(first.get("game_count_retired")),
            "count_total": to_int(first.get("game_count_total")),
            "comp_main": to_int(first.get("game_comp_main")),
            "comp_main_med": to_int(first.get("game_comp_main_med")),
            "comp_plus": to_int(first.get("game_comp_plus")),
            "comp_plus_med": to_int(first.get("game_comp_plus_med")),
            "comp_100": to_int(first.get("game_comp_100")),
            "comp_100_med": to_int(first.get("game_comp_100_med")),
            "platform_breakdown": [p for p in plat_stats if p],
        }

    # 7. Riepilogo recensioni + Fallback + Scrittura games.jsonl riga per riga
    games_out_path = FINAL_DIR / "games.jsonl"
    print(f"7. Scrittura finale {games_out_path}...")
    with games_out_path.open("w", encoding="utf-8") as g_file:
        for jk, g in games_by_key.items():
            c_n, u_n = critic_cnt.get(jk, 0), user_cnt.get(jk, 0)
            if c_n or u_n:
                g["metacritic_reviews_summary"] = {
                    "critic_avg": round(critic_sum[jk] / c_n, 2) if c_n else None,
                    "critic_count": c_n,
                    "user_avg": round(user_sum[jk] / u_n, 2) if u_n else None,
                    "user_count": u_n,
                }

            mc, st = g["metacritic"], g["steam"]
            has_steam = st is not None and ((st.get("total_reviews") or 0) > 0 or st.get("metascore") is not None)
            if not has_steam and mc is not None and (mc.get("metascore") is not None or mc.get("userscore") is not None):
                st_block = get_steam(g)
                st_block["metascore"] = mc.get("metascore")
                st_block["userscore"] = mc.get("userscore")
                st_block["is_metacritic_fallback"] = True

            g_file.write(json.dumps(g, ensure_ascii=False) + "\n")

    print(f"✅ Completato! {len(games_by_key)} giochi salvati in {games_out_path}")


if __name__ == "__main__":
    run_light_pipeline()
