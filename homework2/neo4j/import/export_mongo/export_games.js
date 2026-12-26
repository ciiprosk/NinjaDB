
/*
 * NinjaDB - Export Games for Neo4j
 *
 * Esporta i nodi Game da MongoDB in formato CSV.
 *
 * Uso:
 *   mongosh "<MONGODB_URI>" --file export_games.js
 *
 * 
 */

// ======================================================
// CONFIGURAZIONE
// ======================================================


// Seleziona il database
use("ninjaDB");

// Moduli per la gestione dei file
const fs = require("fs");
const path = require("path");

// Individua la cartella home
const homeDir = process.env.HOME || process.env.USERPROFILE;

if (!homeDir) {
    throw new Error("Impossibile individuare la cartella home.");
}

// Cartella Desktop
const desktopDir = path.join(homeDir, "Desktop");

const OUTPUT_DIR = path.join(desktopDir, "games");
const OUTPUT_FILE = "games.csv";

// Nome del database e collection
const DB_NAME = "ninjaDB";
const COLLECTION_NAME = "games";

// ======================================================
// FUNZIONI DI SUPPORTO
// ======================================================

// Recupera un campo annidato, restituendo stringa vuota
// quando il valore non è presente.
function getValue(obj, path) {
    return path.split(".").reduce(
        (current, key) =>
            current !== null && current !== undefined
                ? current[key]
                : undefined,
        obj
    ) ?? "";
}

// Converte un valore in formato CSV.
function escapeCSV(value) {
    if (value === null || value === undefined) {
        return "";
    }

    const stringValue = String(value);

    if (/[",\n\r]/.test(stringValue)) {
        return '"' + stringValue.replace(/"/g, '""') + '"';
    }

    return stringValue;
}

// ======================================================
// CAMPI DA ESPORTARE
// ======================================================

const fields = [
    ["igdb_id", "_id"],
    ["title", "igdb.name"],
    ["release_date", "igdb.first_release_date"],

    ["hltb_count_backlog", "hltb.count_backlog"],
    ["hltb_count_retired", "hltb.count_retired"],
    ["hltb_count_comp", "hltb.count_comp"],
    ["hltb_count_total", "hltb.count_total"],
    ["hltb_comp_main_med", "hltb.comp_main_med"],
    ["hltb_plus_med", "hltb.comp_plus_med"],
    ["hltb_comp_100_med", "hltb.comp_100_med"],

    ["metacritic_score", "metacritic.metascore"],
    ["metacritic_score_count", "metacritic.metascore_count"],
    ["metacritic_user_score", "metacritic.userscore"],
    ["metacritic_user_score_count", "metacritic.userscore_count"],

    ["steam_positive_ratio", "steam.positive_ratio"],
    ["steam_total_positive", "steam.total_positive"],
    ["steam_total_negative", "steam.total_negative"],
    ["steam_total_reviews", "steam.total_reviews"],

    ["opencritic_average_score", "opencritic.average_score"],
    ["opencritic_reviews_count", "opencritic.reviews_count"]
];

// ======================================================
// ESPORTAZIONE
// ======================================================

const collection = db.getSiblingDB(DB_NAME)
    .getCollection(COLLECTION_NAME);

const outputPath = path.join(OUTPUT_DIR, OUTPUT_FILE);

// Verifica e crea la cartella se non esiste.
fs.mkdirSync(OUTPUT_DIR, { recursive: true });

const header = fields.map(([column]) => column).join(",");

const output = [header];

let exportedCount = 0;

collection.find({}).forEach(game => {
    const row = fields.map(([column, source]) => {
        const value = source === "_id"
            ? game._id
            : getValue(game, source);

        return escapeCSV(value);
    });

    output.push(row.join(","));
    exportedCount++;
});

fs.writeFileSync(
    outputPath,
    output.join("\n") + "\n",
    "utf8"
);

print("Esportazione completata!");
print("Giochi esportati: " + exportedCount);
print("File creato: " + outputPath);
