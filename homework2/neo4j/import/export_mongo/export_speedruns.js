
/*
 * NinjaDB - Export Speedruns for Neo4j
 *
 * Database: ninjaDB
 * Collection: speedruns
 *
 * File generati:
 *   1. speedruns.csv
 *   2. speedrunners.csv
 *   3. categories.csv
 *
 * I CSV sono esportati progressivamente tramite cursori.
 */

// ======================================================
// 1. CONFIGURAZIONE
// ======================================================

const fs = require("fs");
const path = require("path");

// Individua la cartella home
const homeDir = process.env.HOME || process.env.USERPROFILE;

if (!homeDir) {
    throw new Error("Impossibile individuare la cartella home.");
}

// Cartella Desktop
const desktopDir = path.join(homeDir, "Desktop");
const OUTPUT_DIR = path.join(desktopDir, "speedruns");

const DB_NAME = "ninjaDB";
const COLLECTION_NAME = "speedruns";

const BATCH_SIZE = 5000;

// Crea la cartella se non esiste
fs.mkdirSync(OUTPUT_DIR, { recursive: true });
// ======================================================
// 2. LIBRERIE E COLLECTION
// ======================================================
const collection = db
    .getSiblingDB(DB_NAME)
    .getCollection(COLLECTION_NAME);

// ======================================================
// 3. FUNZIONI DI SUPPORTO
// ======================================================

// Conversione dei valori in formato CSV.
// I valori null o mancanti diventano celle vuote.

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

// Scrittura progressiva del CSV.
// Non mantiene tutti i documenti in memoria.

function writeCSV(fileName, headers, cursor, mapper) {

    const filePath = path.join(OUTPUT_DIR, fileName);
    const fd = fs.openSync(filePath, "w");

    let buffer = headers.join(",") + "\n";
    let count = 0;

    try {

        cursor.forEach(doc => {

            const row = mapper(doc).map(escapeCSV);

            buffer += row.join(",") + "\n";
            count++;

            if (count % BATCH_SIZE === 0) {

                fs.writeSync(fd, buffer);
                buffer = "";

                print(
                    fileName +
                    ": " +
                    count +
                    " record esportati"
                );
            }
        });

        if (buffer.length > 0) {
            fs.writeSync(fd, buffer);
        }

    } finally {
        fs.closeSync(fd);
    }

    print("\nFile creato: " + filePath);
    print("Record esportati: " + count);

    return count;
}

// ======================================================
// 4. ESPORTAZIONE SPEEDRUN
// ======================================================

print("\n========== SPEEDRUN ==========");

const speedrunFields = [
    "run_id",
    "game_id",
    "igdb_id",
    "player_id",
    "category_id",
    "category_name",
    "primary_time_s",
    "video_url",
    "date",
    "platform_id",
    "emulated",
    "region_id"
];

const speedrunProjection = {
    _id: 1,
    game_id: 1,
    igdb_id: 1,
    player_id: 1,
    category_id: 1,
    category_name: 1,
    primary_time_s: 1,
    video_url: 1,
    date: 1,
    platform_id: 1,
    emulated: 1,
    region_id: 1
};

const speedrunCursor = collection
    .find({}, speedrunProjection)
    .batchSize(BATCH_SIZE);

const speedrunCount = writeCSV(
    "speedruns.csv",
    speedrunFields,
    speedrunCursor,
    doc => [
        doc._id,
        doc.game_id,
        doc.igdb_id,
        doc.player_id,
        doc.category_id,
        doc.category_name,
        doc.primary_time_s,
        doc.video_url,
        doc.date,
        doc.platform_id,
        doc.emulated,
        doc.region_id
    ]
);

// ======================================================
// 5. ESPORTAZIONE SPEEDRUNNERS DISTINTI
// ======================================================

print("\n========== SPEEDRUNNERS ==========");

const playersCursor = collection.aggregate(
    [
        {
            $match: {
                player_id: {
                    $exists: true,
                    $ne: null
                }
            }
        },
        {
            $group: {
                _id: "$player_id"
            }
        },
        {
            $sort: {
                _id: 1
            }
        }
    ],
    {
        allowDiskUse: true,
        cursor: {
            batchSize: BATCH_SIZE
        }
    }
);

const playerCount = writeCSV(
    "speedrunners.csv",
    ["player_id"],
    playersCursor,
    doc => [
        doc._id
    ]
);

// ======================================================
// 6. ESPORTAZIONE CATEGORIE DISTINTE
// ======================================================

print("\n========== CATEGORIES ==========");

const categoriesCursor = collection.aggregate(
    [
        {
            $match: {
                category_id: {
                    $exists: true,
                    $ne: null
                }
            }
        },
        {
            $group: {
                _id: "$category_id",
                game_id: {
                    $first: "$game_id"
                },
                category_name: {
                    $first: "$category_name"
                }
            }
        },
        {
            $sort: {
                _id: 1
            }
        }
    ],
    {
        allowDiskUse: true,
        cursor: {
            batchSize: BATCH_SIZE
        }
    }
);

const categoryCount = writeCSV(
    "categories.csv",
    [
        "category_id",
        "game_id",
        "name"
    ],
    categoriesCursor,
    doc => [
        doc._id,
        doc.game_id,
        doc.category_name
    ]
);

// ======================================================
// 7. RIEPILOGO FINALE
// ======================================================

print("\n======================================");
print("ESPORTAZIONE COMPLETATA");
print("======================================");

print("Speedrun: " + speedrunCount);
print("Speedrunner: " + playerCount);
print("Categorie: " + categoryCount);

print("Cartella di destinazione:");
print(OUTPUT_DIR);

print("\nFile generati:");
print("- speedruns.csv");
print("- speedrunners.csv");
print("- categories.csv");

print("======================================");
