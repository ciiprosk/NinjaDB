
use("ninjaDB");

const fs = require("fs");
const path = require("path");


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

const outputDir = path.join(desktopDir, "franchise_collections");
fs.mkdirSync(outputDir, { recursive: true });


// ==========================================
// ESTRAZIONE ASSOCIAZIONI
// ==========================================

function extractAssociations(field) {

    return db.games.aggregate([
        {
            $unwind: `$igdb.${field}`
        },
        {
            $match: {
                [`igdb.${field}`]: { $type: "string" }
            }
        },
        {
            $project: {
                igdb_id: "$_id",
                name: {
                    $trim: { input: `$igdb.${field}` }
                }
            }
        },
        {
            $match: {
                name: { $ne: "" }
            }
        },
        {
            $group: {
                _id: {
                    name: "$name",
                    igdb_id: "$igdb_id"
                }
            }
        },
        {
            $project: {
                _id: 0,
                name: "$_id.name",
                igdb_id: "$_id.igdb_id"
            }
        },
        {
            $sort: {
                name: 1,
                igdb_id: 1
            }
        }
    ]).toArray();
}


// ==========================================
// CONVERSIONE IN CSV
// ==========================================

function toCSV(rows) {

    const escapeCSV = value =>
        '"' + String(value).replace(/"/g, '""') + '"';

    return [
        "name,igdb_id",
        ...rows.map(row =>
            `${escapeCSV(row.name)},${escapeCSV(row.igdb_id)}`
        )
    ].join("\n");
}


// ==========================================
// ESTRAZIONE
// ==========================================

const franchises = extractAssociations("franchises");

const collections = extractAssociations("collections");


// ==========================================
// SCRITTURA FILE
// ==========================================

fs.writeFileSync(
    path.join(outputDir, "franchises_games.csv"),
    toCSV(franchises),
    "utf8"
);

fs.writeFileSync(
    path.join(outputDir, "collections_games.csv"),
    toCSV(collections),
    "utf8"
);


// ==========================================
// RIEPILOGO
// ==========================================

print("ESTRAZIONE COMPLETATA");
print("----------------------");

print("Associazioni Franchise-Gioco: " + franchises.length);

print("Associazioni Collection-Gioco: " + collections.length);

print(
    "Franchise distinti: " +
    new Set(franchises.map(x => x.name)).size
);

print(
    "Collection distinte: " +
    new Set(collections.map(x => x.name)).size
);

print("");

print("Prime 20 Collection:");

printjson(
    [...new Set(collections.map(x => x.name))].slice(0, 20)
);

print("");

print("File creati:");

print(path.join(outputDir, "franchises_games.csv"));

print(path.join(outputDir, "collections_games.csv"));
