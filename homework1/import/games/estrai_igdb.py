import requests
import time
import json
import os
from datetime import datetime, timezone, timedelta
from tqdm import tqdm

# Credenziali e Autenticazione Twitch
CLIENT_ID = 'oigwbhp26uz30jo2mj2dyg6pjqpkb1'
CLIENT_SECRET = '4bj9k4cnmo9ud6yb01rp8x61znroz8'

auth_url = f"https://id.twitch.tv/oauth2/token?client_id={CLIENT_ID}&client_secret={CLIENT_SECRET}&grant_type=client_credentials"
auth_response = requests.post(auth_url).json()
access_token = auth_response['access_token']

headers = {
    'Client-ID': CLIENT_ID,
    'Authorization': f'Bearer {access_token}',
    'Accept': 'application/json'
}

# Configurazione File JSON
json_filename = 'igdb_games.json'

# Recupera il numero totale di giochi per la barra di caricamento 
count_response = requests.post('https://api.igdb.com/v4/games/count', headers=headers)
total_games = count_response.json().get('count', 0)
print(f'Trovati {total_games} giochi su IGDB. Inizio estrazione...\n')

# Carica i dati esistenti se il file JSON è già presente per riprendere il download
if os.path.exists(json_filename):
    with open(json_filename, 'r', encoding='utf-8') as f:
        try:
            saved_games = json.load(f)
        except json.JSONDecodeError:
            saved_games = []
    offset = len(saved_games)
else:
    saved_games = []
    offset = 0

# Estrazione e Processing (creo un ciclo in quanto igdb impone un limite di 4 richieste al secondo)
print(f"Riprendo il download partendo dal gioco numero: {offset}")
limit = 500 # Massimo consentito da IGDB

# Inizializza la barra di caricamento 
with tqdm(total=total_games, initial=offset, desc="Progresso Download", unit="giochi") as pbar:
    while True:
        # query per Apicalypse (per igdb) per prendere i campi necessari 
        query = f"""
        fields name, first_release_date, genres.name, involved_companies.company.name, 
               platforms.name, similar_games;
        sort id asc;
        limit {limit};
        offset {offset};
        """
        
        response = requests.post('https://api.igdb.com/v4/games', headers=headers, data=query)
        games = response.json()
        
        if not games:
            break # Ferma il ciclo quando non ci sono più giochi
            
        processed_games = []
        for game in games:
            # FASE DI PROCESSING 
            
            # Scarta i giochi senza nome
            if 'name' not in game:
                continue
                
            # Crea una chiave che è il nome del gioco, pulito da caratteri speciali, spazi e lettere maiuscole 
            # Serve perché gli altri DB potrebbero salvare lo stesso gioco in altri modi
            game['join_key'] = ''.join(e for e in game['name'].lower() if e.isalnum())
            
            if 'first_release_date' in game:
                raw_date = game['first_release_date']
                try:
                    # Usa timedelta per supportare i timestamp negativi (pre-1970)
                    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
                    # Convertito in stringa ISO per evitare l'errore "Object of type datetime is not JSON serializable"
                    game['first_release_date'] = (epoch + timedelta(seconds=raw_date)).isoformat()
                except Exception as e:
                    nome_gioco = game.get('name', 'Sconosciuto')
                    print(f"\n[ANOMALIA DATA] Gioco: '{nome_gioco}' ({raw_date}). Dettagli: {e}")
                    game['first_release_date'] = f"DATA_ANOMALA_IGDB: {raw_date}"

            processed_games.append(game)
        
        if processed_games:
            # Crea un dizionario per rimuovere eventuali duplicati basandosi sull'id
            # in modo da simulare il comportamento di upsert=True
            games_dict = {g['id']: g for g in saved_games}
            for pg in processed_games:
                games_dict[pg['id']] = pg
            
            saved_games = list(games_dict.values())
            
            # Scrive i dati aggiornati nel file JSON ad ogni ciclo
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(saved_games, f, indent=4)
            
        offset += limit
        
        # Aggiorna la barra di caricamento 
        pbar.update(len(games))
        
        # IGDB impone Max 4 richieste al secondo quindi serve un rimando tra una richiesta e l'altra :P
        time.sleep(0.3)


query_test = "fields name, url; where id = 112875;"
response_test = requests.post('https://api.igdb.com/v4/games', headers=headers, data=query_test)
print(f"Risultato ID 112875: {response_test.json()}")

total_db = len(saved_games)
print(f"\n")
print(f"Giochi dichiarati da IGDB: {total_games}")
print(f"Giochi effettivamente salvati su JSON: {total_db}")

if total_db == total_games:
    print("Hai scaricato tutti i giochi")
else:
    mancanti = total_games - total_db
    print(f"Mancano ancora {mancanti} giochi all'appello.")