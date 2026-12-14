const d = db.getSiblingDB("ninjaDB");

print("=== 1. RIMOZIONE DEI 6 RECORD ANOMALI IN speedruns ===");
const res = d.speedruns.deleteMany({
  _id: { $in: ["mrpl4l2z", "zxr363qz", "z54p0pgm", "m34qnqwz", "y44o2ony", "y4o6w83z"] }
});
printjson(res);

print("\n=== 2. VERIFICA FINALE SU TUTTE E 4 LE COLLEZIONI DI ninjaDB ===");
for (const collName of ["games", "reviews", "speedruns", "leaderboards"]) {
  const info = d.getCollectionInfos({ name: collName })[0];
  const violazioni = d.getCollection(collName).countDocuments({ $nor: [info.options.validator] });
  const totale = d.getCollection(collName).countDocuments({});
  print(`${collName.padEnd(14)} -> Documenti: ${totale.toString().padEnd(8)} | Violazioni $jsonSchema: ${violazioni}`);
}
