// export_speedruns.js
// Eseguire con: mongosh "mongodb://localhost:27017/ninjaDB" --file export_speedruns.js

const fs = require("fs");
const path = require("path");

// Individua la cartella home
const homeDir = process.env.HOME || process.env.USERPROFILE;

if (!homeDir) {
    throw new Error("Impossibile individuare la cartella home.");
}

// Cartella Desktop
const desktopDir = path.join(homeDir, "Desktop");
const outputDir = path.join(desktopDir, "speedruns");

// Crea la cartella se non esiste
fs.mkdirSync(outputDir, { recursive: true });

// Database
const targetDb = db.getSiblingDB("ninjaDB");

// Verifica automatica del nome collection ("speedruns" in schema.js, "speedrun" negli script ETL)
const colNames = targetDb.getCollectionNames();
const SPEEDRUN_COL = colNames.includes("speedruns") ? "speedruns" : "speedrun";
print("Lettura dalla collection: " + SPEEDRUN_COL);

function escapeCSV(value) {
    if (value === null || value === undefined) return "";
    const str = String(value);
    if (/[",\n\r]/.test(str)) {
        return '"' + str.replace(/"/g, '""') + '"';
    }
    return str;
}

const speedrunsPath = path.join(outputDir, "speedruns.csv");
const speedrunnersPath = path.join(outputDir, "speedrunners.csv");
const categoriesPath = path.join(outputDir, "categories.csv");
const regionsPath = path.join(outputDir, "regions.csv");

// Stream diretto su disco per gestire milioni di documenti senza esaurire la RAM
const fdRuns = fs.openSync(speedrunsPath, "w");
fs.writeSync(
    fdRuns,
    "run_id,igdb_id,player_id,category_id,platform_id,region_id,primary_time_s,video_url,date,emulated\n",
    null,
    "utf8"
);

const playersSet = new Set();
const categoriesMap = new Map(); // category_id -> category_name
const regionsMap = new Map();    // region_id -> region_name

let count = 0;
let buffer = [];
const FLUSH_SIZE = 5000;

const cursor = targetDb.getCollection(SPEEDRUN_COL).find(
    { igdb_id: { $exists: true, $ne: null } },
    {
        _id: 1,
        igdb_id: 1,
        player_id: 1,
        category_id: 1,
        category_name: 1,
        platform_id: 1,
        region_id: 1,
        region_name: 1,
        primary_time_s: 1,
        video_url: 1,
        date: 1,
        emulated: 1
    }
).batchSize(5000);

while (cursor.hasNext()) {
    const doc = cursor.next();

    const runId = doc._id ? String(doc._id).trim() : "";
    const igdbId = doc.igdb_id;
    const playerId = doc.player_id ? String(doc.player_id).trim() : "";
    const categoryId = doc.category_id ? String(doc.category_id).trim() : "";
    const categoryName = doc.category_name ? String(doc.category_name).trim() : "";
    const platformId = doc.platform_id ? String(doc.platform_id).trim() : "";
    const regionId = doc.region_id ? String(doc.region_id).trim() : "";
    const regionName = doc.region_name ? String(doc.region_name).trim() : regionId;

    if (!runId || igdbId === null || igdbId === undefined) continue;

    if (playerId) {
        playersSet.add(playerId);
    }

    if (categoryId) {
        const existingCat = categoriesMap.get(categoryId);
        if (!existingCat || (!existingCat && categoryName)) {
            categoriesMap.set(categoryId, categoryName);
        }
    }

    if (regionId && !regionsMap.has(regionId)) {
        regionsMap.set(regionId, regionName);
    }

    const row = [
        escapeCSV(runId),
        escapeCSV(igdbId),
        escapeCSV(playerId),
        escapeCSV(categoryId),
        escapeCSV(platformId),
        escapeCSV(regionId),
        escapeCSV(doc.primary_time_s),
        escapeCSV(doc.video_url),
        escapeCSV(doc.date),
        escapeCSV(doc.emulated === null || doc.emulated === undefined ? "" : Boolean(doc.emulated))
    ].join(",");

    buffer.push(row);
    count++;

    if (buffer.length >= FLUSH_SIZE) {
        fs.writeSync(fdRuns, buffer.join("\n") + "\n", null, "utf8");
        buffer = [];
        if (count % 250000 === 0) {
            print("Speedrun esportate finora: " + count);
        }
    }
}

if (buffer.length > 0) {
    fs.writeSync(fdRuns, buffer.join("\n") + "\n", null, "utf8");
}
fs.closeSync(fdRuns);

// Scrittura speedrunners.csv (:Speedrunner)
const sortedPlayers = Array.from(playersSet).sort();
fs.writeFileSync(
    speedrunnersPath,
    ["player_id", ...sortedPlayers.map(escapeCSV)].join("\n") + "\n",
    "utf8"
);

// Scrittura categories.csv (:Category)
const sortedCategories = Array.from(categoriesMap.entries()).sort((a, b) => a[0].localeCompare(b[0]));
fs.writeFileSync(
    categoriesPath,
    [
        "category_id,name",
        ...sortedCategories.map(([cid, cname]) => `${escapeCSV(cid)},${escapeCSV(cname)}`)
    ].join("\n") + "\n",
    "utf8"
);

// Scrittura regions.csv (:Region)
const sortedRegions = Array.from(regionsMap.entries()).sort((a, b) => a[0].localeCompare(b[0]));
fs.writeFileSync(
    regionsPath,
    [
        "id,name",
        ...sortedRegions.map(([rid, rname]) => `${escapeCSV(rid)},${escapeCSV(rname)}`)
    ].join("\n") + "\n",
    "utf8"
);

print("\nESPORTAZIONE SPEEDRUN COMPLETATA");
print("Speedrun totali: " + count + " -> " + speedrunsPath);
print("Speedrunner distinti: " + sortedPlayers.length + " -> " + speedrunnersPath);
print("Categorie distinte: " + sortedCategories.length + " -> " + categoriesPath);
print("Regioni distinte: " + sortedRegions.length + " -> " + regionsPath);
