// ============================================================================
// 1. READ (OP1): Legge la leaderboard di Serious Sam 3: BFE tramite chiave primaria
// ============================================================================
db.leaderboards.findOne(
  { _id: "527:7dg8pg24" },
  { _id: 0, igdb_id: 1, category_name: 1, total_runs: 1, top_runs: 1 }
);

/* PRE CREATE & POST CREATE (leaderboards resta invariata fino a 03_update.js):
{
  category_name: 'Any%',
  total_runs: 139,
  igdb_id: 527,
  top_runs: [
    {
      run_id: 'zg67novm',
      player_id: 'j2002ylx',
      primary_time_s: 321,
      date: '2025-05-01',
      video_url: 'https://www.youtube.com/watch?v=T3t7uA8t41c',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'meg714qy',
      player_id: '8l0p44r8',
      primary_time_s: 357,
      date: '2024-08-14',
      video_url: 'https://www.youtube.com/watch?v=PGN-X_HCHYs',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'y2836qjy',
      player_id: 'j2002ylx',
      primary_time_s: 387,
      date: '2025-04-30',
      video_url: 'https://www.twitch.tv/videos/2446514838',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'zg60e9jm',
      player_id: 'j0we4km8',
      primary_time_s: 396,
      date: '2025-08-31',
      video_url: 'https://www.youtube.com/watch?v=NvslFWsqVVk',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'y6pw046m',
      player_id: 'kjpr2ry8',
      primary_time_s: 452,
      date: '2019-03-24',
      video_url: 'https://www.youtube.com/watch?v=arR_PHVoSZc',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'yl5e26xz',
      player_id: 'xyqe10v8',
      primary_time_s: 454,
      date: '2025-11-26',
      video_url: 'https://www.youtube.com/watch?v=eHd9vUy_4zM',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'zx4o2lky',
      player_id: 'kjpr2ry8',
      primary_time_s: 464,
      date: '2018-09-19',
      video_url: 'https://www.youtube.com/watch?v=m0G6vKp6I4I',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'y2evnq5y',
      player_id: '8l0p44r8',
      primary_time_s: 482,
      date: '2022-08-22',
      video_url: 'https://youtu.be/TC4TKTRJQaM',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'yw25r9ny',
      player_id: 'j0we4km8',
      primary_time_s: 483,
      date: '2025-08-18',
      video_url: 'https://www.youtube.com/watch?v=orPSOVcAEc8',
      platform_id: '8gej2n93',
      emulated: false
    },
    {
      run_id: 'mk4g73xy',
      player_id: '7j4wrplx',
      primary_time_s: 485,
      date: '2017-08-17',
      video_url: 'https://www.youtube.com/watch?v=kYaEFh57qXQ',
      platform_id: '8gej2n93',
      emulated: false
    }
  ]
}
*/

// ============================================================================
// 2. READ (OP2): Legge la scheda gioco verificando contatori e Subset Pattern
// ============================================================================
db.games.findOne(
  { _id: NumberInt(527) },
  {
    _id: 1,
    "igdb.name": 1,
    "steam.total_reviews": 1,
    "steam.total_positive": 1,
    "reviews.steam_users": 1
  }
);

/* PRE CREATE (dopo il pull di pulizia: 5 elementi, total_reviews: 5931):
{
  _id: 527,
  igdb: { name: 'Serious Sam 3: BFE' },
  steam: { total_positive: 5100, total_reviews: 5931 },
  reviews: {
    steam_users: [
      { review_id: ObjectId('6b05c535a0a9224770a1b607'), bucket: 'steam_negative', voted_up: false },
      { review_id: ObjectId('6b05c535a0a9224770a1b609'), bucket: 'steam_negative', voted_up: false },
      { review_id: ObjectId('6b05c535a0a9224770a1b601'), bucket: 'steam_positive', voted_up: true },
      { review_id: ObjectId('6b05c535a0a9224770a1b602'), bucket: 'steam_positive', voted_up: true },
      { review_id: ObjectId('6b05c535a0a9224770a1b603'), bucket: 'steam_positive', voted_up: true }
    ]
  }
}

POST CREATE (dopo 01_create.js: 6 elementi, total_reviews: 5932, total_positive: 5101):
{
  _id: 527,
  igdb: { name: 'Serious Sam 3: BFE' },
  steam: { total_positive: 5101, total_reviews: 5932 },
  reviews: {
    steam_users: [
      { review_id: ObjectId('6b05c535a0a9224770a1b607'), bucket: 'steam_negative', voted_up: false },
      { review_id: ObjectId('6b05c535a0a9224770a1b609'), bucket: 'steam_negative', voted_up: false },
      { review_id: ObjectId('6b05c535a0a9224770a1b601'), bucket: 'steam_positive', voted_up: true },
      { review_id: ObjectId('6b05c535a0a9224770a1b602'), bucket: 'steam_positive', voted_up: true },
      { review_id: ObjectId('6b05c535a0a9224770a1b603'), bucket: 'steam_positive', voted_up: true },
      { review_id: ObjectId('693540000000000000000527'), bucket: 'steam_positive', voted_up: true }
    ]
  }
}
*/
