## Query
```json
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

# Output

```json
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
          "planCacheKey": "B71C7E44",
          "optimizationTimeMillis": 0,
          "optimizationTimeMicros": 338,
          "cursorType": "regular",
          "maxIndexedOrSolutionsReached": false,
          "maxIndexedAndSolutionsReached": false,
          "maxScansToExplodeReached": false,
          "prunedSimilarIndexes": false,
          "winningPlan": {
            "isCached": false,
            "stage": "SORT",
            "sortPattern": {
              "metacritic.metascore": -1,
              "metacritic.userscore": -1,
              "steam.metascore": -1,
              "steam.userscore": -1,
              "hltb.count_total": -1
            },
            "memLimit": 104857600,
            "type": "simple",
            "inputStage": {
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
                "stage": "COLLSCAN",
                "filter": {
                  "igdb.franchises": {
                    "$eq": "Final Fantasy"
                  }
                },
                "nss": "ninjaDB.games",
                "direction": "forward"
              }
            }
          },
          "rejectedPlans": []
        },
        "executionStats": {
          "executionSuccess": true,
          "nReturned": 362,
          "executionTimeMillis": 672,
          "executionTimeMicros": 672340,
          "totalKeysExamined": 0,
          "totalDocsExamined": 386544,
          "executionStages": {
            "isCached": false,
            "stage": "SORT",
            "nReturned": 362,
            "executionTimeMillisEstimate": 603,
            "works": 386908,
            "advanced": 362,
            "needTime": 386545,
            "needYield": 0,
            "saveState": 43,
            "restoreState": 42,
            "isEOF": 1,
            "sortPattern": {
              "metacritic.metascore": -1,
              "metacritic.userscore": -1,
              "steam.metascore": -1,
              "steam.userscore": -1,
              "hltb.count_total": -1
            },
            "memLimit": 104857600,
            "type": "simple",
            "totalDataSizeSorted": 135849,
            "usedDisk": false,
            "spills": 0,
            "spilledRecords": 0,
            "spilledBytes": 0,
            "spilledDataStorageSize": 0,
            "peakTrackedMemBytes": 135849,
            "inputStage": {
              "stage": "PROJECTION_DEFAULT",
              "nReturned": 362,
              "executionTimeMillisEstimate": 566,
              "works": 386545,
              "advanced": 362,
              "needTime": 386182,
              "needYield": 0,
              "saveState": 43,
              "restoreState": 42,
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
                "stage": "COLLSCAN",
                "filter": {
                  "igdb.franchises": {
                    "$eq": "Final Fantasy"
                  }
                },
                "nReturned": 362,
                "executionTimeMillisEstimate": 535,
                "works": 386545,
                "advanced": 362,
                "needTime": 386182,
                "needYield": 0,
                "saveState": 43,
                "restoreState": 42,
                "isEOF": 1,
                "nss": "ninjaDB.games",
                "direction": "forward",
                "docsExamined": 386544,
                "seeks": 0
              }
            }
          }
        }
      },
      "nReturned": 362,
      "executionTimeMillisEstimate": 671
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
      "executionTimeMillisEstimate": 671,
      "expressionEvaluationPeakMemoryBytes": 0
    }
  ],
  "queryShapeHash": "630B490BEDEE2A9F96109454D958D7E3CCEDEAB07A9FB77BC614389C5D314F58",
  "peakTrackedMemBytes": 135849,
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

## Commento

Come si può notare nell'output di explain prima della creazione dell'indice, MongoDB è costretto a eseguire una scansione completa dell'intera collezione (```COLLSCAN```), esaminando tutti i 386.544 documenti di games (```totalKeysExamined```: 0) per individuare i soli 362 titoli appartenenti al franchise Final Fantasy, completando l'esecuzione in 672 ms prima di procedere all'ordinamento in memoria (```SORT```).
