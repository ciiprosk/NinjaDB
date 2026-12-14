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
          "planCacheKey": "C47F4955",
          "optimizationTimeMillis": 0,
          "optimizationTimeMicros": 248,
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
              "stage": "FETCH",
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
              "inputStage": {
                "stage": "IXSCAN",
                "nss": "ninjaDB.games",
                "keyPattern": {
                  "igdb.franchises": 1
                },
                "indexName": "idx_games_igdb_franchises",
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
                    "[MinKey, MaxKey]"
                  ]
                }
              }
            }
          },
          "rejectedPlans": []
        },
        "executionStats": {
          "executionSuccess": true,
          "nReturned": 29470,
          "executionTimeMillis": 2442,
          "executionTimeMicros": 2442313,
          "totalKeysExamined": 392579,
          "totalDocsExamined": 386544,
          "executionStages": {
            "isCached": false,
            "stage": "PROJECTION_DEFAULT",
            "nReturned": 29470,
            "executionTimeMillisEstimate": 2070,
            "works": 392580,
            "advanced": 29470,
            "needTime": 363109,
            "needYield": 0,
            "saveState": 142,
            "restoreState": 141,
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
              "stage": "FETCH",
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
              "executionTimeMillisEstimate": 1906,
              "works": 392580,
              "advanced": 29470,
              "needTime": 363109,
              "needYield": 0,
              "saveState": 142,
              "restoreState": 141,
              "isEOF": 1,
              "nss": "ninjaDB.games",
              "docsExamined": 386544,
              "alreadyHasObj": 0,
              "inputStage": {
                "stage": "IXSCAN",
                "nReturned": 386544,
                "executionTimeMillisEstimate": 719,
                "works": 392580,
                "advanced": 386544,
                "needTime": 6035,
                "needYield": 0,
                "saveState": 142,
                "restoreState": 141,
                "isEOF": 1,
                "nss": "ninjaDB.games",
                "keyPattern": {
                  "igdb.franchises": 1
                },
                "indexName": "idx_games_igdb_franchises",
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
                    "[MinKey, MaxKey]"
                  ]
                },
                "keysExamined": 392579,
                "seeks": 1,
                "dupsTested": 392579,
                "dupsDropped": 6035,
                "peakTrackedMemBytes": 3616638
              }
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
        "low": 2223,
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
        "low": 2248,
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
        "low": 2431,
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
        "low": 2431,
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
        "low": 2439,
        "unsigned": false
      },
      "peakTrackedMemBytes": {
        "high": 0,
        "low": 11042,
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
        "low": 2439,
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
    "low": 6997035,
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

## Commenti

Come si può notare nell'output successivo alla creazione dell'indice multikey ```{ "igdb.franchises": 1 }```, il piano di esecuzione sostituisce la scansione lineare con un accesso tramite indice (```IXSCAN``` seguito da ```FETCH```), leggendo 392.579 chiavi ed esaminando comunque tutti i 386.544 documenti (```totalKeysExamined```: 392.579, ```totalDocsExamined```: 386.544).

_Nota: l'indice creato è un indice multikey in quanto igdb.franchises è un array di stringhe_

Dal confronto tra il prima e il dopo la creazione dell'indice si nota che, a differenza di un filtro su una singola saga specifica, un filtro di esistenza globale (`$exists: true, $ne: []`) richiede di scorrere l'intero intervallo delle chiavi dell'indice multikey (`[MinKey, MaxKey]`) e di accedere comunque a tutti i documenti per valutare i campi non indicizzati, portando il tempo di esecuzione da 1.169 ms a 2.442 ms.