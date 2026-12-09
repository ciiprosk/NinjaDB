## Query

```
db.games.aggregate([
  // 1. Filtra direttamente i giochi appartenenti al franchise "Final Fantasy"
  {
    $match: {
      "igdb.franchises": "Final Fantasy"
    }
  },
  // 2. Ordina per score critica/utenti (Metacritic poi Steam) e infine per engagement HLTB
  {
    $sort: {
      "metacritic.metascore": -1,
      "metacritic.userscore": -1,
      "steam.metascore": -1,
      "steam.userscore": -1,
      "hltb.count_total": -1
    }
  },
  // 3. Proietta e formatta i campi per il confronto
  {
    $project: {
      _id: 0,
      igdb_id: "$_id",
      titolo: "$igdb.name",
      data_uscita: "$igdb.first_release_date",
      franchises: "$igdb.franchises",
      metacritic_metascore: "$metacritic.metascore",
      metacritic_userscore: "$metacritic.userscore",
      steam_metascore: "$steam.metascore",
      steam_userscore: "$steam.userscore",
      steam_positive_ratio: { $round: ["$steam.positive_ratio", 2] },
      hltb_engagement: { $ifNull: ["$hltb.count_total", 0] }
    }
  }
]);
```

## Output

```
{
  "explainVersion": "1",
  "stages": [
    {
      "$cursor": {
        "queryPlanner": {
          "namespace": "ninjaDB.games",
          "parsedQuery": {
            "igdb.franchises": {
              "$eq": "Final Fantasy"
            }
          },
          "indexFilterSet": false,
          "queryHash": "7491C849",
          "planCacheShapeHash": "7491C849",
          "planCacheKey": "983296C3",
          "optimizationTimeMillis": 0,
          "optimizationTimeMicros": 353,
          "cursorType": "regular",
          "maxIndexedOrSolutionsReached": false,
          "maxIndexedAndSolutionsReached": false,
          "maxScansToExplodeReached": false,
          "prunedSimilarIndexes": false,
          "winningPlan": {
            "isCached": false,
            "stage": "PROJECTION_DEFAULT",
            "transformBy": {
              "_id": 1,
              "hltb.count_total": 1,
              "igdb.first_release_date": 1,
              "igdb.franchises": 1,
              "igdb.name": 1,
              "metacritic.metascore": 1,
              "metacritic.userscore": 1,
              "steam.metascore": 1,
              "steam.positive_ratio": 1,
              "steam.userscore": 1
            },
            "inputStage": {
              "stage": "FETCH",
              "nss": "ninjaDB.games",
              "inputStage": {
                "stage": "IXSCAN",
                "nss": "ninjaDB.games",
                "keyPattern": {
                  "igdb.franchises": 1,
                  "metacritic.metascore": -1,
                  "metacritic.userscore": -1,
                  "steam.metascore": -1,
                  "steam.userscore": -1,
                  "hltb.count_total": -1
                },
                "indexName": "idx_esr_completo",
                "isMultiKey": true,
                "multiKeyPaths": {
                  "igdb.franchises": [
                    "igdb.franchises"
                  ],
                  "metacritic.metascore": [],
                  "metacritic.userscore": [],
                  "steam.metascore": [],
                  "steam.userscore": [],
                  "hltb.count_total": []
                },
                "isUnique": false,
                "isSparse": false,
                "isPartial": false,
                "indexVersion": 2,
                "direction": "forward",
                "indexBounds": {
                  "igdb.franchises": [
                    "[\"Final Fantasy\", \"Final Fantasy\"]"
                  ],
                  "metacritic.metascore": [
                    "[MaxKey, MinKey]"
                  ],
                  "metacritic.userscore": [
                    "[MaxKey, MinKey]"
                  ],
                  "steam.metascore": [
                    "[MaxKey, MinKey]"
                  ],
                  "steam.userscore": [
                    "[MaxKey, MinKey]"
                  ],
                  "hltb.count_total": [
                    "[MaxKey, MinKey]"
                  ]
                }
              }
            }
          },
          "rejectedPlans": []
        },
        "executionStats": {
          "executionSuccess": true,
          "nReturned": 362,
          "executionTimeMillis": 3,
          "executionTimeMicros": 3280,
          "totalKeysExamined": 362,
          "totalDocsExamined": 362,
          "executionStages": {
            "isCached": false,
            "stage": "PROJECTION_DEFAULT",
            "nReturned": 362,
            "executionTimeMillisEstimate": 0,
            "works": 363,
            "advanced": 362,
            "needTime": 0,
            "needYield": 0,
            "saveState": 5,
            "restoreState": 4,
            "isEOF": 1,
            "transformBy": {
              "_id": 1,
              "hltb.count_total": 1,
              "igdb.first_release_date": 1,
              "igdb.franchises": 1,
              "igdb.name": 1,
              "metacritic.metascore": 1,
              "metacritic.userscore": 1,
              "steam.metascore": 1,
              "steam.positive_ratio": 1,
              "steam.userscore": 1
            },
            "peakTrackedMemBytes": 0,
            "inputStage": {
              "stage": "FETCH",
              "nReturned": 362,
              "executionTimeMillisEstimate": 0,
              "works": 363,
              "advanced": 362,
              "needTime": 0,
              "needYield": 0,
              "saveState": 5,
              "restoreState": 4,
              "isEOF": 1,
              "nss": "ninjaDB.games",
              "docsExamined": 362,
              "alreadyHasObj": 0,
              "inputStage": {
                "stage": "IXSCAN",
                "nReturned": 362,
                "executionTimeMillisEstimate": 0,
                "works": 363,
                "advanced": 362,
                "needTime": 0,
                "needYield": 0,
                "saveState": 5,
                "restoreState": 4,
                "isEOF": 1,
                "nss": "ninjaDB.games",
                "keyPattern": {
                  "igdb.franchises": 1,
                  "metacritic.metascore": -1,
                  "metacritic.userscore": -1,
                  "steam.metascore": -1,
                  "steam.userscore": -1,
                  "hltb.count_total": -1
                },
                "indexName": "idx_esr_completo",
                "isMultiKey": true,
                "multiKeyPaths": {
                  "igdb.franchises": [
                    "igdb.franchises"
                  ],
                  "metacritic.metascore": [],
                  "metacritic.userscore": [],
                  "steam.metascore": [],
                  "steam.userscore": [],
                  "hltb.count_total": []
                },
                "isUnique": false,
                "isSparse": false,
                "isPartial": false,
                "indexVersion": 2,
                "direction": "forward",
                "indexBounds": {
                  "igdb.franchises": [
                    "[\"Final Fantasy\", \"Final Fantasy\"]"
                  ],
                  "metacritic.metascore": [
                    "[MaxKey, MinKey]"
                  ],
                  "metacritic.userscore": [
                    "[MaxKey, MinKey]"
                  ],
                  "steam.metascore": [
                    "[MaxKey, MinKey]"
                  ],
                  "steam.userscore": [
                    "[MaxKey, MinKey]"
                  ],
                  "hltb.count_total": [
                    "[MaxKey, MinKey]"
                  ]
                },
                "keysExamined": 362,
                "seeks": 1,
                "dupsTested": 362,
                "dupsDropped": 0,
                "peakTrackedMemBytes": 3406
              }
            }
          }
        }
      },
      "nReturned": 362,
      "executionTimeMillisEstimate": 2
    },
    {
      "$project": {
        "igdb_id": "$_id",
        "titolo": "$igdb.name",
        "data_uscita": "$igdb.first_release_date",
        "franchises": "$igdb.franchises",
        "metacritic_metascore": "$metacritic.metascore",
        "metacritic_userscore": "$metacritic.userscore",
        "steam_metascore": "$steam.metascore",
        "steam_userscore": "$steam.userscore",
        "steam_positive_ratio": {
          "$round": [
            "$steam.positive_ratio",
            {
              "$const": 2
            }
          ]
        },
        "hltb_engagement": {
          "$ifNull": [
            "$hltb.count_total",
            {
              "$const": 0
            }
          ]
        },
        "_id": false
      },
      "nReturned": 362,
      "executionTimeMillisEstimate": 2,
      "expressionEvaluationPeakMemoryBytes": 0
    }
  ],
  "queryShapeHash": "630B490BEDEE2A9F96109454D958D7E3CCEDEAB07A9FB77BC614389C5D314F58",
  "peakTrackedMemBytes": 3406,
  "serverInfo": {
    "host": "MSI",
    "port": 27017,
    "version": "9.0.4",
    "gitVersion": "64ade602b836c9adeffba7fa038c887ffab56196"
  },
  "serverParameters": {
    "internalQueryFacetMaxOutputDocSizeBytes": 104857600,
    "internalLookupStageIntermediateDocumentMaxSizeBytes": 104857600,
    "internalQueryProhibitBlockingMergeOnMongoS": 0,
    "internalQueryFrameworkControl": "trySbeRestricted",
    "internalQueryPlannerIgnoreIndexWithCollationForRegex": 1
  },
  "command": {
    "aggregate": "games",
    "pipeline": [
      {
        "$match": {
          "igdb.franchises": "Final Fantasy"
        }
      },
      {
        "$sort": {
          "metacritic.metascore": -1,
          "metacritic.userscore": -1,
          "steam.metascore": -1,
          "steam.userscore": -1,
          "hltb.count_total": -1
        }
      },
      {
        "$project": {
          "_id": 0,
          "igdb_id": "$_id",
          "titolo": "$igdb.name",
          "data_uscita": "$igdb.first_release_date",
          "franchises": "$igdb.franchises",
          "metacritic_metascore": "$metacritic.metascore",
          "metacritic_userscore": "$metacritic.userscore",
          "steam_metascore": "$steam.metascore",
          "steam_userscore": "$steam.userscore",
          "steam_positive_ratio": {
            "$round": [
              "$steam.positive_ratio",
              2
            ]
          },
          "hltb_engagement": {
            "$ifNull": [
              "$hltb.count_total",
              0
            ]
          }
        }
      }
    ],
    "cursor": {},
    "$db": "ninjaDB"
  },
  "ok": 1
}

```

### Commento

È stato scartato l'indice composto ```{ "igdb.franchises": 1, "metacritic.metascore": -1, "metacritic.userscore": -1, "steam.metascore": -1, "steam.userscore": -1, "hltb.count_total": -1 }``` (Equality + Sort), poiché avrebbe aumentato inutilmente l'occupazione in RAM e il costo di scrittura a fronte di un abbattimento dei tempi di soli altri 6 ms (dovuto all'azzeramendo del sort) quando l'indice originale ```{ "igdb.franchises": 1 } ``` abbatte già il tempo del 99%

Al contrario, per curiosità, ho provato un altro index ```db.games.createIndex({ "metacritic.metascore": -1, "igdb.franchises": 1 });``` (mettendo prima il voto e poi il franchise (contrario alla regola ESR). È stato scartato in quanto peggiora ulteriormente il tempo rispetto perfino al test senza inserimento indici, riportando un ```executionTimeMillis```: 1599 dovuto al fatto che MongoDB è costretto a scorrere praticamente l'intero indice da cima a fondo e a recuperare continuamente i documenti dal disco per verificarne il franchise.
