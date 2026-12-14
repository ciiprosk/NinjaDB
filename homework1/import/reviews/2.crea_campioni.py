# sample_master.py
import json
import random
import os
from config import MASTER_FILE, DATA_RAW

SAMPLE_SIZE = 5000   # cambia qui per test più piccoli/grandi
RANDOM_SEED = 42     # per riproducibilità

BACKUP_FILE = f"{DATA_RAW}/games_master_filtered.json"


def main():
    if not os.path.exists(MASTER_FILE):
        print(f"❌ File non trovato: {MASTER_FILE}")
        return

    # Backup del master filtrato (solo se non esiste)
    if not os.path.exists(BACKUP_FILE):
        with open(MASTER_FILE, encoding="utf-8") as f:
            data = f.read()
        with open(BACKUP_FILE, "w", encoding="utf-8") as f:
            f.write(data)
        print(f"💾 Backup salvato in: {BACKUP_FILE}")
    else:
        print(f"💾 Backup già esistente: {BACKUP_FILE}")

    with open(MASTER_FILE, encoding="utf-8") as f:
        games = json.load(f)

    print(f"📦 Master filtrato: {len(games)} giochi")

    n = min(SAMPLE_SIZE, len(games))
    random.seed(RANDOM_SEED)
    sample = random.sample(games, n)

    with open(MASTER_FILE, "w", encoding="utf-8") as f:
        json.dump(sample, f, indent=2, ensure_ascii=False)

    print(f"✅ Campione creato: {n} giochi in {MASTER_FILE}")
    print(f"   (master completo salvato in {BACKUP_FILE})")


if __name__ == "__main__":
    main()