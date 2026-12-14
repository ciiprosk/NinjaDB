#!/usr/bin/env python3
"""
Estrae dal dump IGDB completo i giochi con piattaforma Nintendo Switch 2 (ID 508)
e i principali giochi del 2025-2026, ordinandoli con priorità a Switch 2.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

INPUT_DIR = Path(".")
OUT_PATH = Path("final_data/games_2025_2026_switch2.jsonl")
SWITCH_2_ID = 508


def get_year(val) -> int | None:
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        try:
            return datetime.fromtimestamp(int(val), tz=timezone.utc).year
        except (ValueError, OSError):
            return None
    m = re.search(r"\b(2025|2026)\b", str(val))
    return int(m.group(1)) if m else None


def iter_json_stream(path: Path, chunk_size: int = 1024 * 1024):
    decoder = json.JSONDecoder()
    buffer = ""
    in_array = False

    with path.open("r", encoding="utf-8-sig") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            buffer += chunk
            while True:
                buffer = buffer.lstrip()
                if not buffer:
                    break
                if not in_array and buffer.startswith("["):
                    in_array = True
                    buffer = buffer[1:].lstrip()
                    continue
                if in_array and buffer.startswith(","):
                    buffer = buffer[1:].lstrip()
                    continue
                if in_array and buffer.startswith("]"):
                    return
                try:
                    obj, idx = decoder.raw_decode(buffer)
                    buffer = buffer[idx:]
                    if isinstance(obj, dict):
                        yield obj
                except json.JSONDecodeError:
                    break


def check_switch2(platforms_raw) -> bool:
    if not isinstance(platforms_raw, list):
        return False
    for p in platforms_raw:
        if p == SWITCH_2_ID or str(p) == str(SWITCH_2_ID):
            return True
        if isinstance(p, dict):
            if p.get("id") == SWITCH_2_ID or "switch 2" in str(p.get("name", "")).lower():
                return True
        elif isinstance(p, str) and "switch 2" in p.lower():
            return True
    return False


def extract_recent():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    igdb_files = sorted(INPUT_DIR.glob("*igdb*.json*")) or sorted(INPUT_DIR.glob("games_new_only.jsonl"))
    if not igdb_files:
        print("Nessun file IGDB trovato!")
        return

    igdb_path = igdb_files[0]
    print(f"Lettura streaming da: {igdb_path.name} ...")

    extracted = []
    sw2_count = 0

    for doc in iter_json_stream(igdb_path):
        rel_date = doc.get("release_date") or doc.get("first_release_date")
        year = get_year(rel_date)
        platforms_raw = doc.get("platforms") or []
        has_switch2 = check_switch2(platforms_raw)

        # Prende TUTTI i giochi Switch 2 (ID 508) + i giochi popolari del 2025/2026
        if not has_switch2 and year not in (2025, 2026):
            continue

        pop = (
            (10000 if has_switch2 else 0)
            + (doc.get("total_rating_count") or 0) * 10
            + (doc.get("rating_count") or 0) * 10
            + (doc.get("hypes") or 0) * 5
            + (doc.get("follows") or 0) * 3
            + (50 if doc.get("collections") else 0)
        )

        # Scarta i micro-giochi non Switch 2 privi di hype/voti
        if not has_switch2 and pop < 50:
            continue

        if has_switch2:
            sw2_count += 1

        doc["_extracted_year"] = year
        doc["_has_switch2"] = has_switch2
        doc["_priority"] = pop
        extracted.append(doc)

    extracted.sort(key=lambda d: d["_priority"], reverse=True)

    with OUT_PATH.open("w", encoding="utf-8") as f_out:
        for doc in extracted:
            f_out.write(json.dumps(doc, ensure_ascii=False) + "\n")

    print(f"Trovati {sw2_count} giochi Nintendo Switch 2 (ID 508) su {len(extracted)} totali estratti.")
    print("Top 15 in cima alla lista per lo scraper:")
    for i, g in enumerate(extracted[:15], 1):
        print(f"  {i}. {g.get('name')} ({g.get('_extracted_year')}) [Switch 2: {g.get('_has_switch2')}]")


if __name__ == "__main__":
    extract_recent()
