## Query

```js
db.games.aggregate([
  // 1. Esclude i giochi privi di franchise valorizzato
  {
    $match: {
      "igdb.franchises": { $exists: true, $ne: [] }
    }
  },
  // 2. Scompone l'array dei franchise per raggruppare per singola saga
  {
    $unwind: "$igdb.franchises"
  },
  // 3. Raggruppa per saga, conta i giochi e calcola score ed engagement medi
  {
    $group: {
      _id: "$igdb.franchises",
      numero_giochi: { $sum: 1 },
      media_metacritic_metascore: { $avg: "$metacritic.metascore" },
      media_metacritic_userscore: { $avg: "$metacritic.userscore" },
      media_steam_positive_ratio: { $avg: "$steam.positive_ratio" },
      media_opencritic_score: { $avg: "$opencritic.average_score" },
      media_hltb_engagement: { $avg: "$hltb.count_total" }
    }
  },
  // 4. Filtra saghe con almeno 3 titoli e almeno un voto Metacritic
  {
    $match: {
      numero_giochi: { $gte: 3 },
      media_metacritic_metascore: { $ne: null }
    }
  },
  // 5. Ordina per score medio decrescente
  {
    $sort: {
      media_metacritic_metascore: -1,
      media_metacritic_userscore: -1,
      media_hltb_engagement: -1
    }
  },
  // 6. Proietta e arrotonda le medie
  {
    $project: {
      _id: 0,
      saga: "$_id",
      numero_giochi: 1,
      media_metacritic_metascore: { $round: ["$media_metacritic_metascore", 2] },
      media_metacritic_userscore: { $round: ["$media_metacritic_userscore", 2] },
      media_steam_positive_ratio: { $round: ["$media_steam_positive_ratio", 2] },
      media_opencritic_score: { $round: ["$media_opencritic_score", 2] },
      media_hltb_engagement: { $round: ["$media_hltb_engagement", 0] }
    }
  },
  // 7. Limita alle prime 15 saghe
  {
    $limit: 15
  }
]);
```

## Output

```json
{
  "explainVersion": "1",
  "stages": [
    {
      "$cursor": {
        "queryPlanner": {
          "namespace": "ninjaDB.games",
          "parsedQuery": {
            "$and": [
              {
                "igdb.franchises": {
                  "$exists": true
                }
              },
              {
                "igdb.franchises": {
                  "$not": {
                    "$eq": []
                  }
                }
              }
            ]
          },
          "indexFilterSet": false,
          "queryHash": "542AE341",
          "planCacheShapeHash": "542AE341",
          "planCacheKey": "1D996B8F",
          "optimizationTimeMillis": 0,
          "optimizationTimeMicros": 223,
          "cursorType": "regular",
          "maxIndexedOrSolutionsReached": false,
          "maxIndexedAndSolutionsReached": false,
          "maxScansToExplodeReached": false,
          "prunedSimilarIndexes": false,
          "winningPlan": {
            "isCached": false,
            "stage": "PROJECTION_DEFAULT",
            "transformBy": {
              "hltb.count_total": 1,
              "igdb.franchises": 1,
              "metacritic.metascore": 1,
              "metacritic.userscore": 1,
              "opencritic.average_score": 1,
              "steam.positive_ratio": 1,
              "_id": 0
            },
            "inputStage": {
              "stage": "COLLSCAN",
              "filter": {
                "$and": [
                  {
                    "igdb.franchises": {
                      "$exists": true
                    }
                  },
                  {
                    "igdb.franchises": {
                      "$not": {
                        "$eq": []
                      }
                    }
                  }
                ]
              },
              "nss": "ninjaDB.games",
              "direction": "forward"
            }
          },
          "rejectedPlans": []
        },
        "executionStats": {
          "executionSuccess": true,
          "nReturned": 29470,
          "executionTimeMillis": 1169,
          "executionTimeMicros": 1169627,
          "totalKeysExamined": 0,
          "totalDocsExamined": 386544,
          "executionStages": {
            "isCached": false,
            "stage": "PROJECTION_DEFAULT",
            "nReturned": 29470,
            "executionTimeMillisEstimate": 873,
            "works": 386545,
            "advanced": 29470,
            "needTime": 357074,
            "needYield": 0,
            "saveState": 68,
            "restoreState": 67,
            "isEOF": 1,
            "transformBy": {
              "hltb.count_total": 1,
              "igdb.franchises": 1,
              "metacritic.metascore": 1,
              "metacritic.userscore": 1,
              "opencritic.average_score": 1,
              "steam.positive_ratio": 1,
              "_id": 0
            },
            "peakTrackedMemBytes": 0,
            "inputStage": {
              "stage": "COLLSCAN",
              "filter": {
                "$and": [
                  {
                    "igdb.franchises": {
                      "$exists": true
                    }
                  },
                  {
                    "igdb.franchises": {
                      "$not": {
                        "$eq": []
                      }
                    }
                  }
                ]
              },
              "nReturned": 29470,
              "executionTimeMillisEstimate": 729,
              "works": 386545,
              "advanced": 29470,
              "needTime": 357074,
              "needYield": 0,
              "saveState": 68,
              "restoreState": 67,
              "isEOF": 1,
              "nss": "ninjaDB.games",
              "direction": "forward",
              "docsExamined": 386544,
              "seeks": 0
            }
          }
        }
      },
      "nReturned": {
        "high": 0,
        "low": 29470,
        "unsigned": false
      },
      "executionTimeMillisEstimate": {
        "high": 0,
        "low": 971,
        "unsigned": false
      }
    },
    {
      "$unwind": {
        "path": "$igdb.franchises"
      },
      "nReturned": {
        "high": 0,
        "low": 35505,
        "unsigned": false
      },
      "executionTimeMillisEstimate": {
        "high": 0,
        "low": 1000,
        "unsigned": false
      }
    },
    {
      "$group": {
        "_id": "$igdb.franchises",
        "numero_giochi": {
          "$sum": {
            "$const": 1
          }
        },
        "media_metacritic_metascore": {
          "$avg": "$metacritic.metascore"
        },
        "media_metacritic_userscore": {
          "$avg": "$metacritic.userscore"
        },
        "media_steam_positive_ratio": {
          "$avg": "$steam.positive_ratio"
        },
        "media_opencritic_score": {
          "$avg": "$opencritic.average_score"
        },
        "media_hltb_engagement": {
          "$avg": "$hltb.count_total"
        },
        "$willBeMerged": false
      },
      "nReturned": {
        "high": 0,
        "low": 2577,
        "unsigned": false
      },
      "executionTimeMillisEstimate": {
        "high": 0,
        "low": 1169,
        "unsigned": false
      },
      "maxAccumulatorMemoryUsageBytes": {
        "numero_giochi": {
          "high": 0,
          "low": 597864,
          "unsigned": false
        },
        "media_metacritic_metascore": {
          "high": 0,
          "low": 536016,
          "unsigned": false
        },
        "media_metacritic_userscore": {
          "high": 0,
          "low": 536016,
          "unsigned": false
        },
        "media_steam_positive_ratio": {
          "high": 0,
          "low": 536016,
          "unsigned": false
        },
        "media_opencritic_score": {
          "high": 0,
          "low": 536016,
          "unsigned": false
        },
        "media_hltb_engagement": {
          "high": 0,
          "low": 536016,
          "unsigned": false
        }
      },
      "totalOutputDataSizeBytes": {
        "high": 0,
        "low": 1649984,
        "unsigned": false
      },
      "usedDisk": false,
      "spills": {
        "high": 0,
        "low": 0,
        "unsigned": false
      },
      "spilledDataStorageSize": {
        "high": 0,
        "low": 0,
        "unsigned": false
      },
      "spilledBytes": {
        "high": 0,
        "low": 0,
        "unsigned": false
      },
      "spilledRecords": {
        "high": 0,
        "low": 0,
        "unsigned": false
      },
      "peakTrackedMemBytes": {
        "high": 0,
        "low": 3368843,
        "unsigned": false
      }
    },
    {
      "$match": {
        "$and": [
          {
            "numero_giochi": {
              "$gte": 3
            }
          },
          {
            "media_metacritic_metascore": {
              "$not": {
                "$eq": null
              }
            }
          }
        ]
      },
      "nReturned": {
        "high": 0,
        "low": 734,
        "unsigned": false
      },
      "executionTimeMillisEstimate": {
        "high": 0,
        "low": 1169,
        "unsigned": false
      },
      "expressionEvaluationPeakMemoryBytes": {
        "high": 0,
        "low": 512,
        "unsigned": false
      }
    },
    {
      "$sort": {
        "sortKey": {
          "media_metacritic_metascore": -1,
          "media_metacritic_userscore": -1,
          "media_hltb_engagement": -1
        },
        "limit": {
          "high": 0,
          "low": 15,
          "unsigned": false
        }
      },
      "totalDataSizeSortedBytesEstimate": {
        "high": 0,
        "low": 10910,
        "unsigned": false
      },
      "usedDisk": false,
      "spills": {
        "high": 0,
        "low": 0,
        "unsigned": false
      },
      "spilledBytes": {
        "high": 0,
        "low": 0,
        "unsigned": false
      },
      "spilledRecords": {
        "high": 0,
        "low": 0,
        "unsigned": false
      },
      "spilledDataStorageSize": {
        "high": 0,
        "low": 0,
        "unsigned": false
      },
      "nReturned": {
        "high": 0,
        "low": 15,
        "unsigned": false
      },
      "executionTimeMillisEstimate": {
        "high": 0,
        "low": 1169,
        "unsigned": false
      },
      "peakTrackedMemBytes": {
        "high": 0,
        "low": 11034,
        "unsigned": false
      }
    },
    {
      "$project": {
        "numero_giochi": true,
        "saga": "$_id",
        "media_metacritic_metascore": {
          "$round": [
            "$media_metacritic_metascore",
            {
              "$const": 2
            }
          ]
        },
        "media_metacritic_userscore": {
          "$round": [
            "$media_metacritic_userscore",
            {
              "$const": 2
            }
          ]
        },
        "media_steam_positive_ratio": {
          "$round": [
            "$media_steam_positive_ratio",
            {
              "$const": 2
            }
          ]
        },
        "media_opencritic_score": {
          "$round": [
            "$media_opencritic_score",
            {
              "$const": 2
            }
          ]
        },
        "media_hltb_engagement": {
          "$round": [
            "$media_hltb_engagement",
            {
              "$const": 0
            }
          ]
        },
        "_id": false
      },
      "nReturned": {
        "high": 0,
        "low": 15,
        "unsigned": false
      },
      "executionTimeMillisEstimate": {
        "high": 0,
        "low": 1169,
        "unsigned": false
      },
      "expressionEvaluationPeakMemoryBytes": {
        "high": 0,
        "low": 0,
        "unsigned": false
      }
    }
  ],
  "queryShapeHash": "B7676A91267B777BCC00B748D033FCACEFE8F46FEEE2DDD97ADE7305BFC0DB82",
  "peakTrackedMemBytes": {
    "high": 0,
    "low": 3380389,
    "unsigned": false
  },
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
          "igdb.franchises": {
            "$exists": true,
            "$ne": []
          }
        }
      },
      {
        "$unwind": "$igdb.franchises"
      },
      {
        "$group": {
          "_id": "$igdb.franchises",
          "numero_giochi": {
            "$sum": 1
          },
          "media_metacritic_metascore": {
            "$avg": "$metacritic.metascore"
          },
          "media_metacritic_userscore": {
            "$avg": "$metacritic.userscore"
          },
          "media_steam_positive_ratio": {
            "$avg": "$steam.positive_ratio"
          },
          "media_opencritic_score": {
            "$avg": "$opencritic.average_score"
          },
          "media_hltb_engagement": {
            "$avg": "$hltb.count_total"
          }
        }
      },
      {
        "$match": {
          "numero_giochi": {
            "$gte": 3
          },
          "media_metacritic_metascore": {
            "$ne": null
          }
        }
      },
      {
        "$sort": {
          "media_metacritic_metascore": -1,
          "media_metacritic_userscore": -1,
          "media_hltb_engagement": -1
        }
      },
      {
        "$project": {
          "_id": 0,
          "saga": "$_id",
          "numero_giochi": 1,
          "media_metacritic_metascore": {
            "$round": [
              "$media_metacritic_metascore",
              2
            ]
          },
          "media_metacritic_userscore": {
            "$round": [
              "$media_metacritic_userscore",
              2
            ]
          },
          "media_steam_positive_ratio": {
            "$round": [
              "$media_steam_positive_ratio",
              2
            ]
          },
          "media_opencritic_score": {
            "$round": [
              "$media_opencritic_score",
              2
            ]
          },
          "media_hltb_engagement": {
            "$round": [
              "$media_hltb_engagement",
              0
            ]
          }
        }
      },
      {
        "$limit": 15
      }
    ],
    "cursor": {},
    "$db": "ninjaDB"
  },
  "ok": 1
}
```

## Commento

Come si può notare nell'output di explain prima della creazione dell'indice, MongoDB è costretto a eseguire una scansione completa dell'intera collezione (```COLLSCAN```), esaminando tutti i 386.544 documenti di games (```totalKeysExamined```: 0) per individuare i 29.470 titoli con il campo franchise valorizzato, completando l'esecuzione in 1.169 ms.