
import requests
import time

url = "https://www.speedrun.com/api/v1/users"

params = {
    "max": 200,
    "offset": 0
}

headers = {
    "User-Agent": "SpeedrunDataCollector/1.0"
}

inizio = time.time()

try:
    response = requests.get(
        url,
        params=params,
        headers=headers,
        timeout=30
    )

    print("Status HTTP:", response.status_code)

    if response.status_code != 200:
        print("Risposta API:", response.text[:1000])
    else:
        risultato = response.json()
        utenti = risultato.get("data", [])
        paginazione = risultato.get("pagination", {})

        print("Utenti ricevuti:", len(utenti))
        print("Dati paginazione:", paginazione)
        print("Tempo:", round(time.time() - inizio, 2), "secondi")

        print("\nPrimi 5 utenti:")
        for utente in utenti[:5]:
            print(
                utente["id"],
                utente["names"]["international"]
            )

except requests.RequestException as e:
    print("Errore:", e)
