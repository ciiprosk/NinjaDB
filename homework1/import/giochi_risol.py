import json
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
FILE_PATH = SCRIPT_DIR / "giochi_risolti.jsonl"
TEMP_PATH = SCRIPT_DIR / "giochi_risolti.tmp.jsonl"

aggiornati = 0
totale = 0

with FILE_PATH.open("r", encoding="utf-8") as fin, TEMP_PATH.open("w", encoding="utf-8") as fout:
    for line in fin:
        if not line.strip():
            continue
        record = json.loads(line)
        totale += 1

        modificato = False
        if "nome" in record:
            record["name"] = record.pop("nome")
            modificato = True
        if "data_rilascio" in record:
            record["release_date"] = record.pop("data_rilascio")
            modificato = True

        if modificato:
            aggiornati += 1

        fout.write(json.dumps(record, ensure_ascii=False) + "\n")

TEMP_PATH.replace(FILE_PATH)
print(f"Fatto! Aggiornati {aggiornati} record su {totale} in '{FILE_PATH.name}'.")