db.speedruns.createIndex(
  {
    igdb_id: 1,
    platform_id: 1,
    category_id: 1,
    emulated: 1,
    primary_time_s: 1
  },
  {
    name: "idx_speedrun_emulations"
  }
)
