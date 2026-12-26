import csv
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


# ==========================================
# CONFIGURAZIONE .env
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env")
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not all([NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD]):
    raise ValueError("Controllare le credenziali nel file .env")


# ==========================================
# PERCORSO CSV E CONFIGURAZIONE
# ==========================================

CSV_FILE = BASE_DIR / "games.csv"
BATCH_SIZE = 1000

INTEGER_COLUMNS = {
    "hltb_count_backlog",
    "hltb_count_retired",
    "hltb_count_comp",
    "hltb_count_total",
    "hltb_comp_main_med",
    "hltb_plus_med",
    "hltb_comp_100_med",
    "metacritic_score",
    "metacritic_score_count",
    "metacritic_user_score_count",
    "steam_total_positive",
    "steam_total_negative",
    "steam_total_reviews",
    "opencritic_reviews_count",
}

FLOAT_COLUMNS = {
    "metacritic_user_score",
    "steam_positive_ratio",
    "opencritic_average_score",
}

REQUIRED_COLUMNS = {
    "igdb_id",
    "title",
    "release_date",
    *INTEGER_COLUMNS,
    *FLOAT_COLUMNS,
}


# ==========================================
# CONVERSIONE DEI VALORI CSV
# ==========================================

def convert_to_int(value, column, row_number):
    value = (value or "").strip()

    if not value:
        return None

    try:
        number = float(value)
    except ValueError as exc:
        raise ValueError(
            f"Valore non numerico nella colonna '{column}', "
            f"riga {row_number}: {value}"
        ) from exc

    if not number.is_integer():
        raise ValueError(
            f"Valore non intero nella colonna '{column}', "
            f"riga {row_number}: {value}"
        )

    return int(number)


def convert_to_float(value, column, row_number):
    value = (value or "").strip()

    if not value:
        return None

    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(
            f"Valore non numerico nella colonna '{column}', "
            f"riga {row_number}: {value}"
        ) from exc


def convert_release_date(value, row_number):
    value = (value or "").strip()

    if not value:
        return None

    # Nel CSV la data è in formato ISO 8601.
    # In Neo4j verrà salvata come DATE, senza la componente oraria.
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError as exc:
        raise ValueError(
            f"Data non valida alla riga {row_number}: {value}"
        ) from exc


# ==========================================
# LETTURA E VALIDAZIONE CSV
# ==========================================

def read_games():
    games = []

    with open(
        CSV_FILE,
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(
            set(reader.fieldnames)
        ):
            missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
            raise ValueError(
                f"Colonne CSV mancanti. Richieste: {missing}"
            )

        missing_titles = 0

        for row_number, row in enumerate(reader, start=2):
            igdb_id_value = (row["igdb_id"] or "").strip()

            if not igdb_id_value:
                raise ValueError(
                    f"Gioco senza igdb_id alla riga {row_number}"
                )

            try:
                igdb_id = int(igdb_id_value)
            except ValueError as exc:
                raise ValueError(
                    f"igdb_id non valido alla riga {row_number}: "
                    f"{igdb_id_value}"
                ) from exc

            if igdb_id < 0:
                raise ValueError(
                    f"igdb_id negativo alla riga {row_number}: {igdb_id}"
                )

            title = (row["title"] or "").strip() or None

            if title is None:
                missing_titles += 1

            properties = {}

            for column in INTEGER_COLUMNS:
                properties[column] = convert_to_int(
                    row[column], column, row_number
                )

            for column in FLOAT_COLUMNS:
                properties[column] = convert_to_float(
                    row[column], column, row_number
                )

            games.append({
                "igdb_id": igdb_id,
                "title": title,
                "release_date": convert_release_date(
                    row["release_date"], row_number
                ),
                "properties": properties,
            })

    # Controllo degli ID duplicati nel CSV.
    ids = [game["igdb_id"] for game in games]

    if len(ids) != len(set(ids)):
        raise ValueError("Sono presenti igdb_id duplicati nel CSV")

    if missing_titles:
        print(
            f"ATTENZIONE: giochi senza titolo nel CSV: {missing_titles}. "
            "I nodi verranno comunque importati."
        )

    return games


# ==========================================
# IMPORTAZIONE IN NEO4J
# ==========================================

def import_games(tx, games):
    query = """
    UNWIND $games AS game

    MERGE (g:Game {
        igdb_id: game.igdb_id
    })

    SET
        g.title = game.title,
        g.release_date = CASE
            WHEN game.release_date IS NULL THEN null
            ELSE date(game.release_date)
        END

    SET g += game.properties

    RETURN count(g) AS processed
    """

    result = tx.run(query, games=games)
    return result.single()["processed"]


# ==========================================
# MAIN
# ==========================================

def main():

    games = read_games()

    print(f"Giochi letti dal CSV: {len(games)}")

    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
    )

    try:
        driver.verify_connectivity()
        print("Connessione a Neo4j riuscita!")

        with driver.session(database="ninjaDB") as session:

            # ==========================================
            # CREAZIONE VINCOLO DI UNICITÀ
            # ==========================================

            session.run("""
                CREATE CONSTRAINT game_igdb_id_unique
                IF NOT EXISTS
                FOR (g:Game)
                REQUIRE g.igdb_id IS UNIQUE
            """).consume()

            print("Vincolo game_igdb_id_unique verificato!")

            # ==========================================
            # IMPORTAZIONE A GRUPPI DI 1000
            # ==========================================

            total = len(games)
            processed_total = 0

            for start in range(0, total, BATCH_SIZE):
                batch = games[start:start + BATCH_SIZE]

                processed = session.execute_write(
                    import_games,
                    batch
                )

                processed_total += processed

                print(
                    f"Importati: {min(start + len(batch), total)}/{total}"
                )

            # ==========================================
            # VERIFICA FINALE
            # ==========================================

            result = session.run("""
                MATCH (g:Game)
                RETURN count(g) AS total
            """)

            total_in_neo4j = result.single()["total"]

            print("\n================================")
            print("IMPORTAZIONE COMPLETATA!")
            print("================================")
            print(f"Giochi letti dal CSV: {total}")
            print(f"Giochi elaborati durante l'importazione: {processed_total}")
            print(f"Nodi Game complessivi in Neo4j: {total_in_neo4j}")

            if processed_total != total:
                raise RuntimeError(
                    "Verifica finale non superata: il numero di giochi "
                    "elaborati non coincide con quello del CSV."
                )

    finally:
        driver.close()


if __name__ == "__main__":
    main()
