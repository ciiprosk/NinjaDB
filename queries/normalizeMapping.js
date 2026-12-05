function normalizeTitle(title) {
    if (typeof title !== "string" || !title.trim()) {
        return null;
    }

    return title
        .normalize("NFC")
        .toLowerCase()
        .replace(/[^\p{L}\p{N}]/gu, "");
}

function dateOnly(value) {
    return typeof value === "string" && value.length >= 10
        ? value.substring(0, 10)
        : null;
}

const d = db.getSiblingDB("Progetto_Clean");

const catalog = d.getCollection("gioco_merged");
const source = d.getCollection("temp_speedrun");

const targetName = "speedrun_game_mapping";

if (d.getName() !== "Progetto_Clean") {
    throw new Error("Database errato.");
}

if (!d.getCollectionNames().includes("temp_speedrun")) {
    throw new Error("temp_speedrun non trovata.");
}

if (d.getCollectionNames().includes(targetName)) {
    throw new Error(
        "speedrun_game_mapping esiste già. Non verrà sovrascritta."
    );
}

if (source.countDocuments({}) !== 49665) {
    throw new Error("Numero di documenti temp_speedrun inatteso.");
}

// ========================================
// 1. CARICO I TITOLI IGDB IN MEMORIA
// ========================================

print("Caricamento catalogo IGDB...");

const catalogMap = new Map();

let catalogProcessed = 0;

catalog.find(
    { "igdb.name": { $type: "string" } },
    {
        _id: 1,
        "igdb.name": 1,
        "igdb.first_release_date": 1
    }
).forEach(doc => {

    const key = normalizeTitle(doc.igdb.name);

    if (!key) return;

    const candidate = {
        igdb_id: doc._id,
        name: doc.igdb.name,
        release_date: doc.igdb.first_release_date || null
    };

    if (!catalogMap.has(key)) {
        catalogMap.set(key, []);
    }

    catalogMap.get(key).push(candidate);
    catalogProcessed++;
});

print("Giochi IGDB caricati: " + catalogProcessed);

// ========================================
// 2. CREO LA MAPPATURA DEFINITIVA
// ========================================

d.createCollection(targetName);

const target = d.getCollection(targetName);

const stats = {};
let batch = [];
let processed = 0;

function increment(status) {
    stats[status] = (stats[status] || 0) + 1;
}

print("Elaborazione giochi Speedrun...");

source.find({}).forEach(doc => {

    const name =
        (typeof doc.name === "string" && doc.name.trim())
            ? doc.name
            : doc.nome;

    const releaseDate =
        (typeof doc.release_date === "string" &&
         doc.release_date.trim())
            ? doc.release_date
            : doc.data_rilascio;

    const key = normalizeTitle(name);

    const candidates = key
        ? (catalogMap.get(key) || [])
        : [];

    let selected = null;
    let status;
    let basis = null;
    let dateStatus = null;

    // Titolo mancante
    if (!key) {
        status = "missing_title";
    }

    // Nessun candidato IGDB
    else if (candidates.length === 0) {
        status = "no_match";
    }

    // Un solo candidato
    else if (candidates.length === 1) {
        selected = candidates[0];
        status = "mapped";
        basis = "unique_title";

        const sourceDate = dateOnly(releaseDate);
        const igdbDate = dateOnly(selected.release_date);

        dateStatus = !sourceDate || !igdbDate
            ? "missing"
            : sourceDate === igdbDate
                ? "exact"
                : "different";
    }

    // Più candidati: utilizzo la data come criterio aggiuntivo
    else {

        const sourceDate = dateOnly(releaseDate);

        if (!sourceDate) {
            status = "ambiguous_source_date_missing";
        } else {

            const exactMatches = candidates.filter(candidate =>
                dateOnly(candidate.release_date) === sourceDate
            );

            if (exactMatches.length === 1) {
                selected = exactMatches[0];
                status = "mapped";
                basis = "unique_title_and_exact_date";
                dateStatus = "exact";
            } else if (exactMatches.length > 1) {
                status = "ambiguous_multiple_date_matches";
            } else if (
                candidates.every(candidate =>
                    !dateOnly(candidate.release_date)
                )
            ) {
                status = "ambiguous_candidate_dates_missing";
            } else {
                status = "ambiguous_no_exact_date_match";
            }
        }
    }

    const record = {
        _id: doc.game_id,
        speedrun_name: name || null,
        speedrun_release_date: releaseDate || null,
        normalized_key: key,

        mapping_status: status,
        mapping_basis: basis,

        igdb_id: selected ? selected.igdb_id : null,
        igdb_name: selected ? selected.name : null,
        igdb_release_date: selected
            ? selected.release_date
            : null,

        date_status: dateStatus,
        candidate_count: candidates.length,

        // Conserviamo i candidati ambigui per eventuali verifiche future.
        candidates: status.startsWith("ambiguous")
            ? candidates.slice(0, 20)
            : []
    };

    batch.push(record);
    increment(status);

    if (batch.length >= 1000) {
        target.insertMany(batch);
        processed += batch.length;
        batch = [];
    }
});

if (batch.length > 0) {
    target.insertMany(batch);
    processed += batch.length;
}

// ========================================
// 3. RIEPILOGO E VERIFICHE
// ========================================

print("=== RISULTATO MAPPATURA ===");

printjson({
    catalog_games_loaded: catalogProcessed,
    speedrun_games_processed: processed,
    mapping_documents: target.countDocuments({}),
    mapped_games: target.countDocuments({
        mapping_status: "mapped"
    }),
    unresolved_games: target.countDocuments({
        mapping_status: { $ne: "mapped" }
    }),
    status_breakdown: stats
});
