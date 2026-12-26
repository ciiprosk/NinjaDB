
// Seleziona il database
use("ninjaDB");

// Moduli per la gestione dei file
const fs = require("fs");
const path = require("path");

// Cartella di destinazione relativa alla directory di lavoro
const homeDir = process.env.HOME || process.env.USERPROFILE;

if (!homeDir) {
    throw new Error("Impossibile individuare la cartella home.");
}

const desktopDir = path.join(homeDir, "Desktop");
const outputDir = path.join(desktopDir, "franchise_collections");

// Crea la cartella se non esiste
fs.mkdirSync(outputDir, { recursive: true });

// Funzione per estrarre i nomi distinti da un campo
function extractNames(field) {
    return db.games.aggregate([
        {
            $unwind: {
                path: `$igdb.${field}`,
                preserveNullAndEmptyArrays: false
            }
        },
        {
            $match: {
                [`igdb.${field}`]: { $type: "string" }
            }
        },
        {
            $project: {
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
                _id: "$name"
            }
        },
        {
            $sort: {
                _id: 1
            }
        }
    ]).toArray().map(doc => doc._id);
}

// Funzione per convertire i nomi in formato CSV
function toCSV(names) {
    const escapeCSV = value =>
        '"' + String(value).replace(/"/g, '""') + '"';

    return [
        "name",
        ...names.map(escapeCSV)
    ].join("\n");
}

// Estrazione dei nomi
const franchises = extractNames("franchises");
const collections = extractNames("collections");

// Percorsi dei file
const franchisePath = path.join(outputDir, "franchises.csv");
const collectionPath = path.join(outputDir, "collections.csv");

// Scrittura dei CSV
fs.writeFileSync(franchisePath, toCSV(franchises), "utf8");
fs.writeFileSync(collectionPath, toCSV(collections), "utf8");

// Riepilogo
print("ESTRAZIONE COMPLETATA");
print("----------------------");
print("Franchise distinti: " + franchises.length);
print("Collection distinte: " + collections.length);
print("");
print("File creati:");
print(franchisePath);
print(collectionPath);
