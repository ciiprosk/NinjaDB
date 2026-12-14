const d = db.getSiblingDB("ninjaDB");

print("=== 1. AGGIORNAMENTO VALIDATORE $jsonSchema SU reviews ===");
const info = d.getCollectionInfos({ name: "reviews" })[0];
const validator = info.options.validator;
validator.$jsonSchema.properties.game.properties.game_type = {
  enum: ["Indie", "Mainstream"],
  description: "Coorte produttiva del gioco: Indie o Mainstream"
};

printjson(d.runCommand({
  collMod: "reviews",
  validator: validator
}));

print("\n=== 2. CONVERSIONE game.game_type DA ARRAY A STRINGA ===");
printjson(d.reviews.updateMany(
  { "game.game_type": { $type: "array" } },
  [
    {
      $set: {
        "game.game_type": { $ifNull: [{ $first: "$game.game_type" }, "Mainstream"] }
      }
    }
  ]
));

print("\n=== 3. CREAZIONE INDICI SU reviews ===");
// Indice composto per lookup su igdb_id + filtri su source e ordinamento per data
printjson(d.reviews.createIndex({ "game.igdb_id": 1, source: 1, date: -1 }));
// Indice scalare per aggregazioni globali Indie vs Mainstream per fonte
printjson(d.reviews.createIndex({ "game.game_type": 1, source: 1 }));

print("\n=== 4. VERIFICA FINALE ===");
print("Violazioni schema:", d.reviews.countDocuments({ $nor: [validator] }));
printjson(d.reviews.aggregate([
  { $group: { _id: "$game.game_type", count: { $sum: 1 } } }
]).toArray());
