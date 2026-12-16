
use("ninjaDB");

const fs = require("fs");
const path = require("path");
const outputDir = path.join(__dirname, "franchise_collections");
fs.mkdirSync(outputDir, { recursive: true });

// Estrae le associazioni nome-entità / ID gioco
function extractAssociations(field, mergeAdventure = false) {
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
        ...(mergeAdventure ? [
            {
                $set: {
                    name: {
                        $cond: [
                            { $toLower: "$name" },
                            "Adventure",
                            "$name"
                        ]
                    }
                }
            }
        ] : []),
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

// Conversione in CSV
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

// Estrazione
const franchises = extractAssociations("franchises", false);
const collections = extractAssociations("collections", true);

// Scrittura file
fs.writeFileSync(
    path.join(outputDir, "franchises_games.csv"),
    toCSV(franchises),
    "utf8"
);

fs.writeFileSync(
    path.join(outputDir , "collections_games.csv"),
    toCSV(collections),
    "utf8"
);

// Riepilogo
print("ESTRAZIONE COMPLETATA");
print("----------------------");
print("Associazioni Franchise-Gioco: " + franchises.length);
print("Associazioni Collection-Gioco: " + collections.length);
print("Franchise distinti: " + new Set(franchises.map(x => x.name)).size);
print("Collection distinte: " + new Set(collections.map(x => x.name)).size);
print("");
print("File creati:");
print(path.join(outputDir, "franchises_games.csv"));
print(path.join(outputDir, "collections_games.csv"));
