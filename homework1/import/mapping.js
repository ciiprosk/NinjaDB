// ============================================================================
// SCRIPT UNIFICATO DI MAPPING: Speedrun.com (temp_speedrun) -> IGDB (gioco_merged)
// Output: collezione "speedrun_game_mapping" in ninjaDB
// ============================================================================

const DB_NAME = "ninjaDB";
const CATALOG_COLLECTION = "gioco_merged";
const SOURCE_COLLECTION = "temp_speedrun";
const TARGET_COLLECTION = "speedrun_game_mapping";

function normalizeTitle(title) {
    if (typeof title !== "string" || !title.trim()) {
        return null;
    }
    return title
        .normalize("NFC")
        .toLowerCase()
        .replace(/[^\p{L}\p{N}]/gu, "");
}

// Rimuove suffissi tra parentesi alla fine del titolo, es. "Elite Plus (PC/DOS)" -> "Elite Plus"
function stripTrailingParens(title) {
    if (typeof title !== "string") return null;
    const cleaned = title.replace(/\s*\([^()]*\)\s*$/, "").trim();
    return cleaned && cleaned !== title.trim() ? cleaned : null;
}

function dateOnly(value) {
    return typeof value === "string" && value.length >= 10
        ? value.substring(0, 10)
        : null;
}

function yearOnly(value) {
    return typeof value === "string" && value.length >= 4
        ? value.substring(0, 4)
        : null;
}

// Tie-breaker: sceglie l'edizione principale IGDB in caso di più edizioni dello stesso gioco
function pickPrimaryCandidate(candidates) {
    return [...candidates].sort((a, b) => {
        const scoreA = (a.has_hltb ? 2 : 0) + (a.has_metacritic ? 2 : 0) + (a.platforms_count > 1 ? 1 : 0);
        const scoreB = (b.has_hltb ? 2 : 0) + (b.has_metacritic ? 2 : 0) + (b.platforms_count > 1 ? 1 : 0);
        if (scoreB !== scoreA) return scoreB - scoreA;
        return a.igdb_id - b.igdb_id;
    })[0];
}

// Cerca i candidati in catalogMap provando:
// 1. Titolo completo (e senza parentesi finali)
// 2. Parti separate da "/" (priorità alla parte inglese dopo "/", poi quella originale prima di "/")
function findCandidatesForTitle(rawTitle, catalogMap) {
    const exactKey = normalizeTitle(rawTitle);
    if (!exactKey) {
        return { exactKey: null, candidates: [], matchMode: null, matchedPart: null };
    }

    // Tentativo 1: titolo intero
    if (catalogMap.has(exactKey)) {
        return { exactKey, candidates: catalogMap.get(exactKey), matchMode: "exact", matchedPart: null };
    }

    // Tentativo 2: titolo senza parentesi finali es. "(PC/DOS)"
    const stripped = stripTrailingParens(rawTitle);
    const strippedKey = normalizeTitle(stripped);
    if (strippedKey && catalogMap.has(strippedKey)) {
        return { exactKey, candidates: catalogMap.get(strippedKey), matchMode: "stripped", matchedPart: stripped };
    }

    // Tentativo 3: titoli bilingue con "/" es. "梦寓 / Dream Apartment"
    if (rawTitle.includes("/")) {
        const rawParts = rawTitle
            .split("/")
            .map(p => p.trim())
            .filter(Boolean);

        if (rawParts.length >= 2) {
            const orderedParts = [...rawParts.slice(1), rawParts[0]];
            for (const part of orderedParts) {
                const partKey = normalizeTitle(part);
                if (partKey && catalogMap.has(partKey)) {
                    return { exactKey, candidates: catalogMap.get(partKey), matchMode: "slash_split", matchedPart: part };
                }
                const partStripped = stripTrailingParens(part);
                const partStrippedKey = normalizeTitle(partStripped);
                if (partStrippedKey && catalogMap.has(partStrippedKey)) {
                    return { exactKey, candidates: catalogMap.get(partStrippedKey), matchMode: "slash_split", matchedPart: partStripped };
                }
            }
        }
    }

    return { exactKey, candidates: [], matchMode: null, matchedPart: null };
}

const d = db.getSiblingDB(DB_NAME);
const catalog = d.getCollection(CATALOG_COLLECTION);
const source = d.getCollection(SOURCE_COLLECTION);

if (!d.getCollectionNames().includes(SOURCE_COLLECTION)) {
    throw new Error(`Collezione '${SOURCE_COLLECTION}' non trovata in '${DB_NAME}'.`);
}

if (d.getCollectionNames().includes(TARGET_COLLECTION)) {
    d.getCollection(TARGET_COLLECTION).drop();
    print(`Vecchia '${TARGET_COLLECTION}' rimossa.`);
}

// ============================================================================
// 1. CARICAMENTO CATALOGO IGDB IN MEMORIA
// ============================================================================
print("1/2 - Caricamento catalogo IGDB in memoria...");

const catalogMap = new Map();
let catalogProcessed = 0;

catalog.find(
    { "igdb.name": { $type: "string" } },
    {
        _id: 1,
        "igdb.name": 1,
        "igdb.first_release_date": 1,
        "igdb.platforms": 1,
        hltb: 1,
        metacritic: 1
    }
).forEach(doc => {
    const key = normalizeTitle(doc.igdb.name);
    if (!key) return;

    const candidate = {
        igdb_id: doc._id,
        name: doc.igdb.name,
        release_date: doc.igdb.first_release_date || null,
        platforms_count: Array.isArray(doc.igdb.platforms) ? doc.igdb.platforms.length : 0,
        has_hltb: Boolean(doc.hltb),
        has_metacritic: Boolean(doc.metacritic)
    };

    if (!catalogMap.has(key)) {
        catalogMap.set(key, []);
    }
    catalogMap.get(key).push(candidate);
    catalogProcessed++;
});

print("Giochi IGDB caricati: " + catalogProcessed);

// ============================================================================
// 2. ESECUZIONE MAPPING COMPLETO
// ============================================================================
print("2/2 - Elaborazione giochi Speedrun.com...");

d.createCollection(TARGET_COLLECTION);
const target = d.getCollection(TARGET_COLLECTION);

const stats = {};
const basisStats = {};
let batch = [];
let processed = 0;

source.find({}).forEach(doc => {
    const name = (typeof doc.name === "string" && doc.name.trim()) ? doc.name : doc.nome;
    const releaseDate = (typeof doc.release_date === "string" && doc.release_date.trim())
        ? doc.release_date
        : doc.data_rilascio;

    const { exactKey, candidates, matchMode, matchedPart } = findCandidatesForTitle(name, catalogMap);

    let selected = null;
    let status = "no_match";
    let basis = null;
    let dateStatus = null;

    if (!exactKey) {
        status = "missing_title";
    } else if (candidates.length === 0) {
        status = "no_match";
    } else if (candidates.length === 1) {
        selected = candidates[0];
        status = "mapped";
        basis = matchMode === "exact"
            ? "unique_title"
            : matchMode === "stripped"
                ? "stripped_title_unique"
                : "slash_split_unique";

        const sourceDate = dateOnly(releaseDate);
        const igdbDate = dateOnly(selected.release_date);
        dateStatus = !sourceDate || !igdbDate
            ? "missing"
            : sourceDate === igdbDate ? "exact" : "different";
    } else {
        const sourceDate = dateOnly(releaseDate);
        const sourceYear = yearOnly(releaseDate);

        const exactDateMatches = sourceDate
            ? candidates.filter(c => dateOnly(c.release_date) === sourceDate)
            : [];
        const yearMatches = sourceYear
            ? candidates.filter(c => yearOnly(c.release_date) === sourceYear)
            : [];

        const prefix = matchMode === "slash_split" ? "slash_split_" : "";

        if (exactDateMatches.length === 1) {
            selected = exactDateMatches[0];
            status = "mapped";
            basis = prefix + (matchMode === "stripped" ? "stripped_title_and_exact_date" : "unique_title_and_exact_date");
            dateStatus = "exact";
        } else if (exactDateMatches.length > 1) {
            selected = pickPrimaryCandidate(exactDateMatches);
            status = "mapped";
            basis = prefix + "primary_edition_exact_date";
            dateStatus = "exact";
        } else if (yearMatches.length === 1) {
            selected = yearMatches[0];
            status = "mapped";
            basis = prefix + "unique_title_and_year";
            dateStatus = "same_year";
        } else if (yearMatches.length > 1) {
            selected = pickPrimaryCandidate(yearMatches);
            status = "mapped";
            basis = prefix + "primary_edition_same_year";
            dateStatus = "same_year";
        } else {
            selected = pickPrimaryCandidate(candidates);
            status = "mapped";
            basis = prefix + "primary_edition_fallback";
            dateStatus = !sourceDate ? "missing" : "different";
        }
    }

    const record = {
        _id: doc.game_id,
        speedrun_name: name || null,
        speedrun_release_date: releaseDate || null,
        normalized_key: exactKey,

        mapping_status: status,
        mapping_basis: basis,
        ...(matchedPart ? { matched_title_part: matchedPart } : {}),

        igdb_id: selected ? selected.igdb_id : null,
        igdb_name: selected ? selected.name : null,
        igdb_release_date: selected ? selected.release_date : null,

        date_status: dateStatus,
        candidate_count: candidates.length,
        candidates: candidates.length > 1
            ? candidates.slice(0, 10).map(c => ({
                igdb_id: c.igdb_id,
                name: c.name,
                release_date: c.release_date
            }))
            : []
    };

    batch.push(record);
    stats[status] = (stats[status] || 0) + 1;
    if (basis) {
        basisStats[basis] = (basisStats[basis] || 0) + 1;
    }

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

// ============================================================================
// 3. RIEPILOGO FINALE
// ============================================================================
print("=== RISULTATO MAPPATURA COMPLETA ===");
printjson({
    catalog_games_loaded: catalogProcessed,
    speedrun_games_processed: processed,
    mapped_games: target.countDocuments({ mapping_status: "mapped" }),
    no_match_games: target.countDocuments({ mapping_status: "no_match" }),
    missing_title_games: target.countDocuments({ mapping_status: "missing_title" }),
    status_breakdown: stats,
    basis_breakdown: basisStats
});