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

## Output dopo inserimento di dell'indice igdb.franchises

```{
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
          "optimizationTimeMillis": 3,
          "optimizationTimeMicros": 3259,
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
                "stage": "FETCH",
                "nss": "ninjaDB.games",
                "inputStage": {
                  "stage": "IXSCAN",
                  "nss": "ninjaDB.games",
                  "keyPattern": {
                    "igdb.franchises": 1
                  },
                  "indexName": "igdb.franchises_1",
                  "isMultiKey": true,
                  "multiKeyPaths": {
                    "igdb.franchises": [
                      "igdb.franchises"
                    ]
                  },
                  "isUnique": false,
                  "isSparse": false,
                  "isPartial": false,
                  "indexVersion": 2,
                  "direction": "forward",
                  "indexBounds": {
                    "igdb.franchises": [
                      "[\"Final Fantasy\", \"Final Fantasy\"]"
                    ]
                  }
                }
              }
            }
          },
          "rejectedPlans": []
        },
        "executionStats": {
          "executionSuccess": true,
          "nReturned": 362,
          "executionTimeMillis": 9,
          "executionTimeMicros": 9563,
          "totalKeysExamined": 362,
          "totalDocsExamined": 362,
          "executionStages": {
            "isCached": false,
            "stage": "SORT",
            "nReturned": 362,
            "executionTimeMillisEstimate": 1,
            "works": 726,
            "advanced": 362,
            "needTime": 363,
            "needYield": 0,
            "saveState": 5,
            "restoreState": 4,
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
              "executionTimeMillisEstimate": 1,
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
                "executionTimeMillisEstimate": 1,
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
                  "executionTimeMillisEstimate": 1,
                  "works": 363,
                  "advanced": 362,
                  "needTime": 0,
                  "needYield": 0,
                  "saveState": 5,
                  "restoreState": 4,
                  "isEOF": 1,
                  "nss": "ninjaDB.games",
                  "keyPattern": {
                    "igdb.franchises": 1
                  },
                  "indexName": "igdb.franchises_1",
                  "isMultiKey": true,
                  "multiKeyPaths": {
                    "igdb.franchises": [
                      "igdb.franchises"
                    ]
                  },
                  "isUnique": false,
                  "isSparse": false,
                  "isPartial": false,
                  "indexVersion": 2,
                  "direction": "forward",
                  "indexBounds": {
                    "igdb.franchises": [
                      "[\"Final Fantasy\", \"Final Fantasy\"]"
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
        }
      },
      "nReturned": 362,
      "executionTimeMillisEstimate": 9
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
      "executionTimeMillisEstimate": 9,
      "expressionEvaluationPeakMemoryBytes": 0
    }
  ],
  "queryShapeHash": "630B490BEDEE2A9F96109454D958D7E3CCEDEAB07A9FB77BC614389C5D314F58",
  "peakTrackedMemBytes": 139255,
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

## Commenti

Come si può notare nell'output successivo alla creazione dell'indice multikey ```{ "igdb.franchises": 1 }```, il piano di esecuzione sostituisce la scansione lineare con un accesso diretto tramite indice (```IXSCAN``` seguito da ```FETCH```), leggendo esclusivamente le 362 chiavi e i 362 documenti effettivamente restituiti (```keysExamined```: 362, ```docsExamined```: 362). 

_Nota: l'indice creato è un indice multikey in quanto igdb.franchises è un array di stringhe_

Dal confronto tra il prima e il dopo la craezione dell'indice si nota una riduzione drastica dei documenti ispezionati (da 386.544 a 362) e un abbattimento del tempo di esecuzione da 1.335 ms a 9 ms, data la dimensione ridotta del sottoinsieme filtrato.
