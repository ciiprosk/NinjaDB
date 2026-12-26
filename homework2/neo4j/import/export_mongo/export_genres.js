// export_genres.js
// Eseguire con: mongosh "mongodb://localhost:27017/ninjaDB" export_genres.js

const fs = require("fs");
const path = require("path");


// Individua la cartella home
const homeDir = process.env.HOME || process.env.USERPROFILE;

if (!homeDir) {
    throw new Error("Impossibile individuare la cartella home.");
}

// Cartella Desktop
const desktopDir = path.join(homeDir, "Desktop");
const outputDir = path.join(desktopDir, "genres");
const genresPath = path.join(outputDir, "genres.csv");
const genresGamesPath = path.join(outputDir, "genres_games.csv");


function escapeCSV(value) {
    if (value === null || value === undefined) return "";
    const str = String(value);
    if (/[",\n\r]/.test(str)) {
        return '"' + str.replace(/"/g, '""') + '"';
    }
    return str;
}


const targetDb = db.getSiblingDB("ninjaDB");

fs.mkdirSync(outputDir, { recursive: true });


// 1. Estrazione nodi distinti (:Genre)
const distinctGenres = targetDb.games.aggregate([
    { $unwind: { path: "$igdb.genres", preserveNullAndEmptyArrays: false } },
    { $match: { "igdb.genres": { $type: "string" } } },
    { $project: { name: { $trim: { input: "$igdb.genres" } } } },
    { $match: { name: { $ne: "" } } },
    { $group: { _id: "$name" } },
    { $sort: { _id: 1 } }
]).toArray().map(doc => doc._id);


fs.writeFileSync(
    genresPath,
    ["name", ...distinctGenres.map(escapeCSV)].join("\n") + "\n",
    "utf8"
);

// 2. Estrazione relazioni (:Game)-[:HAS_GENRE]->(:Genre)
const associations = targetDb.games.aggregate([
    { $unwind: { path: "$igdb.genres", preserveNullAndEmptyArrays: false } },
    { $match: { "igdb.genres": { $type: "string" } } },
    {
        $project: {
            igdb_id: "$_id",
            name: { $trim: { input: "$igdb.genres" } }
        }
    },
    { $match: { name: { $ne: "" } } },
    { $group: { _id: { name: "$name", igdb_id: "$igdb_id" } } },
    { $project: { _id: 0, name: "$_id.name", igdb_id: "$_id.igdb_id" } },
    { $sort: { name: 1, igdb_id: 1 } }
]).toArray();


fs.writeFileSync(
    genresGamesPath,
    [
        "name,igdb_id",
        ...associations.map(r => `${escapeCSV(r.name)},${escapeCSV(r.igdb_id)}`)
    ].join("\n") + "\n",
    "utf8"
);

print("ESPORTAZIONE GENERI COMPLETATA");
print("Generi distinti: " + distinctGenres.length + " -> " + genresPath);
print("Associazioni Game-Genre: " + associations.length + " -> " + genresGamesPath);
