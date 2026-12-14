function normalizeTitle(title) {
    if (typeof title !== "string" || !title.trim()) {
        return null;
    }
    return title
        .normalize("NFC")
        .toLowerCase()
        .replace(/[^\p{L}\p{N}]/gu, "");
}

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

function pickPrimaryCandidate(candidates) {
    return [...candidates].sort((a, b) => {
        const scoreA = (a.has_hltb ? 2 : 0) + (a.has_metacritic ? 2 : 0) + (a.platforms_count > 1 ? 1 : 0);
        const scoreB = (b.has_hltb ? 2 : 0) + (b.has_metacritic ? 2 : 0) + (b.platforms_count > 1 ? 1 : 0);
        if (scoreB !== scoreA) return scoreB - scoreA;
        return a.igdb_id - b.igdb_id;
    })[0];
}

const d = db.getSiblingDB("ninjaDB");
const catalog = d.getCollection("gioco_merged");
const mapping = d.getCollection("speedrun_game_mapping");

// 1. Carica il catalogo IGDB in memoria
print("Caricamento catalogo IGDB...");
const catalogMap = new Map();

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
});

// 2. Cerca i no_match che contengono "/" nel titolo
const slashDocs = mapping.find({
    mapping_status: "no_match",
    speedrun_name: { $regex: "/" }
}).toArray();

print("Trovati " + slashDocs.length + " no_match con '/' da verificare...");

const bulkOps = [];
let recoveredCount = 0;

slashDocs.forEach(doc => {
    // Divide su "/" e dà priorità alla seconda parte (inglese) e poi alla prima (originale)
    const rawParts = doc.speedrun_name
        .split("/")
        .map(p => p.trim())
        .filter(Boolean);

    if (rawParts.length < 2) return;

    const orderedParts = [...rawParts.slice(1), rawParts[0]];
    let candidates = [];
    let matchedPart = null;

    for (const part of orderedParts) {
        const key = normalizeTitle(part);
        if (key && catalogMap.has(key)) {
            candidates = catalogMap.get(key);
            matchedPart = part;
            break;
        }
        const stripped = stripTrailingParens(part);
        const strippedKey = normalizeTitle(stripped);
        if (strippedKey && catalogMap.has(strippedKey)) {
            candidates = catalogMap.get(strippedKey);
            matchedPart = stripped;
            break;
        }
    }

    if (candidates.length === 0) return;

    // Disambiguazione per data / anno / edizione principale
    const sourceDate = dateOnly(doc.speedrun_release_date);
    const sourceYear = yearOnly(doc.speedrun_release_date);

    let selected = null;
    let basis = "slash_split_unique";
    let dateStatus = null;

    if (candidates.length === 1) {
        selected = candidates[0];
        const igdbDate = dateOnly(selected.release_date);
        dateStatus = !sourceDate || !igdbDate
            ? "missing"
            : sourceDate === igdbDate ? "exact" : "different";
    } else {
        const exactDateMatches = sourceDate
            ? candidates.filter(c => dateOnly(c.release_date) === sourceDate)
            : [];
        const yearMatches = sourceYear
            ? candidates.filter(c => yearOnly(c.release_date) === sourceYear)
            : [];

        if (exactDateMatches.length > 0) {
            selected = pickPrimaryCandidate(exactDateMatches);
            basis = "slash_split_exact_date";
            dateStatus = "exact";
        } else if (yearMatches.length > 0) {
            selected = pickPrimaryCandidate(yearMatches);
            basis = "slash_split_same_year";
            dateStatus = "same_year";
        } else {
            selected = pickPrimaryCandidate(candidates);
            basis = "slash_split_primary_fallback";
            dateStatus = !sourceDate ? "missing" : "different";
        }
    }

    recoveredCount++;
    bulkOps.push({
        updateOne: {
            filter: { _id: doc._id },
            update: {
                $set: {
                    mapping_status: "mapped",
                    mapping_basis: basis,
                    matched_title_part: matchedPart,
                    igdb_id: selected.igdb_id,
                    igdb_name: selected.name,
                    igdb_release_date: selected.release_date,
                    date_status: dateStatus,
                    candidate_count: candidates.length,
                    candidates: candidates.length > 1
                        ? candidates.slice(0, 10).map(c => ({
                            igdb_id: c.igdb_id,
                            name: c.name,
                            release_date: c.release_date
                        }))
                        : []
                }
            }
        }
    });
});

if (bulkOps.length > 0) {
    mapping.bulkWrite(bulkOps);
}

print("=== RIEPILOGO AGGIORNAMENTO SLASH ===");
printjson({
    slash_candidates_checked: slashDocs.length,
    newly_mapped_games: recoveredCount,
    total_mapped_now: mapping.countDocuments({ mapping_status: "mapped" }),
    total_no_match_now: mapping.countDocuments({ mapping_status: "no_match" })
});