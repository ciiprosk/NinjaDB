## Query

```json
db.leaderboards.findOne(
  {
    igdb_id: 19565,
    category_name: "Any%"
  },
  {
    _id: 0,
    igdb_id: 1,
    category_name: 1,
    total_runs: 1,
    top_runs: 1
  }
);
```

## Output
```json
{
  "explainVersion": "1",
  "queryPlanner": {
    "namespace": "ninjaDB.leaderboards",
    "parsedQuery": {
      "$and": [
        {
          "category_name": {
            "$eq": "Any%"
          }
        },
        {
          "igdb_id": {
            "$eq": 19565
          }
        }
      ]
    },
    "indexFilterSet": false,
    "queryHash": "BE4390E6",
    "planCacheShapeHash": "BE4390E6",
    "planCacheKey": "401B5990",
    "optimizationTimeMillis": 0,
    "optimizationTimeMicros": 959,
    "maxIndexedOrSolutionsReached": false,
    "maxIndexedAndSolutionsReached": false,
    "maxScansToExplodeReached": false,
    "prunedSimilarIndexes": false,
    "winningPlan": {
      "isCached": false,
      "stage": "LIMIT",
      "limitAmount": 1,
      "inputStage": {
        "stage": "PROJECTION_SIMPLE",
        "transformBy": {
          "_id": 0,
          "igdb_id": 1,
          "category_name": 1,
          "total_runs": 1,
          "top_runs": 1
        },
        "inputStage": {
          "stage": "COLLSCAN",
          "filter": {
            "$and": [
              {
                "category_name": {
                  "$eq": "Any%"
                }
              },
              {
                "igdb_id": {
                  "$eq": 19565
                }
              }
            ]
          },
          "nss": "ninjaDB.leaderboards",
          "direction": "forward"
        }
      }
    },
    "rejectedPlans": []
  },
  "executionStats": {
    "executionSuccess": true,
    "nReturned": 1,
    "executionTimeMillis": 116,
    "executionTimeMicros": 116544,
    "totalKeysExamined": 0,
    "totalDocsExamined": 34051,
    "executionStages": {
      "isCached": false,
      "stage": "LIMIT",
      "nReturned": 1,
      "executionTimeMillisEstimate": 113,
      "works": 34052,
      "advanced": 1,
      "needTime": 34050,
      "needYield": 0,
      "saveState": 7,
      "restoreState": 7,
      "isEOF": 1,
      "limitAmount": 1,
      "inputStage": {
        "stage": "PROJECTION_SIMPLE",
        "nReturned": 1,
        "executionTimeMillisEstimate": 113,
        "works": 34051,
        "advanced": 1,
        "needTime": 34050,
        "needYield": 0,
        "saveState": 7,
        "restoreState": 7,
        "isEOF": 0,
        "transformBy": {
          "_id": 0,
          "igdb_id": 1,
          "category_name": 1,
          "total_runs": 1,
          "top_runs": 1
        },
        "inputStage": {
          "stage": "COLLSCAN",
          "filter": {
            "$and": [
              {
                "category_name": {
                  "$eq": "Any%"
                }
              },
              {
                "igdb_id": {
                  "$eq": 19565
                }
              }
            ]
          },
          "nReturned": 1,
          "executionTimeMillisEstimate": 105,
          "works": 34051,
          "advanced": 1,
          "needTime": 34050,
          "needYield": 0,
          "saveState": 7,
          "restoreState": 7,
          "isEOF": 0,
          "nss": "ninjaDB.leaderboards",
          "direction": "forward",
          "docsExamined": 34051,
          "seeks": 0
        }
      }
    }
  },
  "queryShapeHash": "B70550DEB6241B6EF741C75860DACA7560BECF5DA4FBE0279051844319A4E1C6",
  "command": {
    "find": "leaderboards",
    "filter": {
      "igdb_id": 19565,
      "category_name": "Any%"
    },
    "projection": {
      "_id": 0,
      "igdb_id": 1,
      "category_name": 1,
      "total_runs": 1,
      "top_runs": 1
    },
    "limit": 1,
    "$db": "ninjaDB"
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
  "ok": 1
}
```

## Output dopo inserimento db.leaderboards.createIndex({ igdb_id: 1, category_name: 1 })

```json
{
  "explainVersion": "1",
  "queryPlanner": {
    "namespace": "ninjaDB.leaderboards",
    "parsedQuery": {
      "$and": [
        {
          "category_name": {
            "$eq": "Any%"
          }
        },
        {
          "igdb_id": {
            "$eq": 19565
          }
        }
      ]
    },
    "indexFilterSet": false,
    "queryHash": "BE4390E6",
    "planCacheShapeHash": "BE4390E6",
    "planCacheKey": "28178177",
    "optimizationTimeMillis": 0,
    "optimizationTimeMicros": 236,
    "maxIndexedOrSolutionsReached": false,
    "maxIndexedAndSolutionsReached": false,
    "maxScansToExplodeReached": false,
    "prunedSimilarIndexes": false,
    "winningPlan": {
      "isCached": false,
      "stage": "LIMIT",
      "limitAmount": 1,
      "inputStage": {
        "stage": "PROJECTION_SIMPLE",
        "transformBy": {
          "_id": 0,
          "igdb_id": 1,
          "category_name": 1,
          "total_runs": 1,
          "top_runs": 1
        },
        "inputStage": {
          "stage": "FETCH",
          "nss": "ninjaDB.leaderboards",
          "inputStage": {
            "stage": "IXSCAN",
            "nss": "ninjaDB.leaderboards",
            "keyPattern": {
              "igdb_id": 1,
              "category_name": 1
            },
            "indexName": "idx_leaderboard_igdb_id_category_name",
            "isMultiKey": false,
            "multiKeyPaths": {
              "igdb_id": [],
              "category_name": []
            },
            "isUnique": false,
            "isSparse": false,
            "isPartial": false,
            "indexVersion": 2,
            "direction": "forward",
            "indexBounds": {
              "igdb_id": [
                "[19565, 19565]"
              ],
              "category_name": [
                "[\"Any%\", \"Any%\"]"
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
    "nReturned": 1,
    "executionTimeMillis": 3,
    "executionTimeMicros": 3643,
    "totalKeysExamined": 1,
    "totalDocsExamined": 1,
    "executionStages": {
      "isCached": false,
      "stage": "LIMIT",
      "nReturned": 1,
      "executionTimeMillisEstimate": 2,
      "works": 2,
      "advanced": 1,
      "needTime": 0,
      "needYield": 0,
      "saveState": 0,
      "restoreState": 0,
      "isEOF": 1,
      "limitAmount": 1,
      "inputStage": {
        "stage": "PROJECTION_SIMPLE",
        "nReturned": 1,
        "executionTimeMillisEstimate": 2,
        "works": 1,
        "advanced": 1,
        "needTime": 0,
        "needYield": 0,
        "saveState": 0,
        "restoreState": 0,
        "isEOF": 0,
        "transformBy": {
          "_id": 0,
          "igdb_id": 1,
          "category_name": 1,
          "total_runs": 1,
          "top_runs": 1
        },
        "inputStage": {
          "stage": "FETCH",
          "nReturned": 1,
          "executionTimeMillisEstimate": 2,
          "works": 1,
          "advanced": 1,
          "needTime": 0,
          "needYield": 0,
          "saveState": 0,
          "restoreState": 0,
          "isEOF": 0,
          "nss": "ninjaDB.leaderboards",
          "docsExamined": 1,
          "alreadyHasObj": 0,
          "inputStage": {
            "stage": "IXSCAN",
            "nReturned": 1,
            "executionTimeMillisEstimate": 2,
            "works": 1,
            "advanced": 1,
            "needTime": 0,
            "needYield": 0,
            "saveState": 0,
            "restoreState": 0,
            "isEOF": 0,
            "nss": "ninjaDB.leaderboards",
            "keyPattern": {
              "igdb_id": 1,
              "category_name": 1
            },
            "indexName": "idx_leaderboard_igdb_id_category_name",
            "isMultiKey": false,
            "multiKeyPaths": {
              "igdb_id": [],
              "category_name": []
            },
            "isUnique": false,
            "isSparse": false,
            "isPartial": false,
            "indexVersion": 2,
            "direction": "forward",
            "indexBounds": {
              "igdb_id": [
                "[19565, 19565]"
              ],
              "category_name": [
                "[\"Any%\", \"Any%\"]"
              ]
            },
            "keysExamined": 1,
            "seeks": 1,
            "dupsTested": 0,
            "dupsDropped": 0,
            "peakTrackedMemBytes": 0
          }
        }
      }
    }
  },
  "queryShapeHash": "B70550DEB6241B6EF741C75860DACA7560BECF5DA4FBE0279051844319A4E1C6",
  "command": {
    "find": "leaderboards",
    "filter": {
      "igdb_id": 19565,
      "category_name": "Any%"
    },
    "projection": {
      "_id": 0,
      "igdb_id": 1,
      "category_name": 1,
      "total_runs": 1,
      "top_runs": 1
    },
    "limit": 1,
    "$db": "ninjaDB"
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
  "ok": 1
}
```

## Output dopo cancellazione di { igdb_id: 1, category_name: 1 } e inserimento di { category_name: 1, igdb_id: 1 }

```json
{
  "explainVersion": "1",
  "queryPlanner": {
    "namespace": "ninjaDB.leaderboards",
    "parsedQuery": {
      "$and": [
        {
          "category_name": {
            "$eq": "Any%"
          }
        },
        {
          "igdb_id": {
            "$eq": 19565
          }
        }
      ]
    },
    "indexFilterSet": false,
    "queryHash": "BE4390E6",
    "planCacheShapeHash": "BE4390E6",
    "planCacheKey": "28178177",
    "optimizationTimeMillis": 0,
    "optimizationTimeMicros": 233,
    "maxIndexedOrSolutionsReached": false,
    "maxIndexedAndSolutionsReached": false,
    "maxScansToExplodeReached": false,
    "prunedSimilarIndexes": false,
    "winningPlan": {
      "isCached": false,
      "stage": "LIMIT",
      "limitAmount": 1,
      "inputStage": {
        "stage": "PROJECTION_SIMPLE",
        "transformBy": {
          "_id": 0,
          "igdb_id": 1,
          "category_name": 1,
          "total_runs": 1,
          "top_runs": 1
        },
        "inputStage": {
          "stage": "FETCH",
          "nss": "ninjaDB.leaderboards",
          "inputStage": {
            "stage": "IXSCAN",
            "nss": "ninjaDB.leaderboards",
            "keyPattern": {
              "category_name": 1,
              "igdb_id": 1
            },
            "indexName": "idx_leaderboards_category_igdb",
            "isMultiKey": false,
            "multiKeyPaths": {
              "category_name": [],
              "igdb_id": []
            },
            "isUnique": false,
            "isSparse": false,
            "isPartial": false,
            "indexVersion": 2,
            "direction": "forward",
            "indexBounds": {
              "category_name": [
                "[\"Any%\", \"Any%\"]"
              ],
              "igdb_id": [
                "[19565, 19565]"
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
    "nReturned": 1,
    "executionTimeMillis": 2,
    "executionTimeMicros": 2325,
    "totalKeysExamined": 1,
    "totalDocsExamined": 1,
    "executionStages": {
      "isCached": false,
      "stage": "LIMIT",
      "nReturned": 1,
      "executionTimeMillisEstimate": 0,
      "works": 2,
      "advanced": 1,
      "needTime": 0,
      "needYield": 0,
      "saveState": 0,
      "restoreState": 0,
      "isEOF": 1,
      "limitAmount": 1,
      "inputStage": {
        "stage": "PROJECTION_SIMPLE",
        "nReturned": 1,
        "executionTimeMillisEstimate": 0,
        "works": 1,
        "advanced": 1,
        "needTime": 0,
        "needYield": 0,
        "saveState": 0,
        "restoreState": 0,
        "isEOF": 0,
        "transformBy": {
          "_id": 0,
          "igdb_id": 1,
          "category_name": 1,
          "total_runs": 1,
          "top_runs": 1
        },
        "inputStage": {
          "stage": "FETCH",
          "nReturned": 1,
          "executionTimeMillisEstimate": 0,
          "works": 1,
          "advanced": 1,
          "needTime": 0,
          "needYield": 0,
          "saveState": 0,
          "restoreState": 0,
          "isEOF": 0,
          "nss": "ninjaDB.leaderboards",
          "docsExamined": 1,
          "alreadyHasObj": 0,
          "inputStage": {
            "stage": "IXSCAN",
            "nReturned": 1,
            "executionTimeMillisEstimate": 0,
            "works": 1,
            "advanced": 1,
            "needTime": 0,
            "needYield": 0,
            "saveState": 0,
            "restoreState": 0,
            "isEOF": 0,
            "nss": "ninjaDB.leaderboards",
            "keyPattern": {
              "category_name": 1,
              "igdb_id": 1
            },
            "indexName": "idx_leaderboards_category_igdb",
            "isMultiKey": false,
            "multiKeyPaths": {
              "category_name": [],
              "igdb_id": []
            },
            "isUnique": false,
            "isSparse": false,
            "isPartial": false,
            "indexVersion": 2,
            "direction": "forward",
            "indexBounds": {
              "category_name": [
                "[\"Any%\", \"Any%\"]"
              ],
              "igdb_id": [
                "[19565, 19565]"
              ]
            },
            "keysExamined": 1,
            "seeks": 1,
            "dupsTested": 0,
            "dupsDropped": 0,
            "peakTrackedMemBytes": 0
          }
        }
      }
    }
  },
  "queryShapeHash": "B70550DEB6241B6EF741C75860DACA7560BECF5DA4FBE0279051844319A4E1C6",
  "command": {
    "find": "leaderboards",
    "filter": {
      "igdb_id": 19565,
      "category_name": "Any%"
    },
    "projection": {
      "_id": 0,
      "igdb_id": 1,
      "category_name": 1,
      "total_runs": 1,
      "top_runs": 1
    },
    "limit": 1,
    "$db": "ninjaDB"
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
  "ok": 1
}
```

## Output dopo cancellazione di { category_name: 1, igdb_id: 1 } e inserimento di indici separati { igdb_id: 1 } e { category_name: 1 }

```json
{
  "explainVersion": "1",
  "queryPlanner": {
    "namespace": "ninjaDB.leaderboards",
    "parsedQuery": {
      "$and": [
        {
          "category_name": {
            "$eq": "Any%"
          }
        },
        {
          "igdb_id": {
            "$eq": 19565
          }
        }
      ]
    },
    "indexFilterSet": false,
    "queryHash": "BE4390E6",
    "planCacheShapeHash": "BE4390E6",
    "planCacheKey": "28178177",
    "optimizationTimeMillis": 11,
    "optimizationTimeMicros": 11618,
    "maxIndexedOrSolutionsReached": false,
    "maxIndexedAndSolutionsReached": false,
    "maxScansToExplodeReached": false,
    "prunedSimilarIndexes": false,
    "winningPlan": {
      "isCached": false,
      "stage": "LIMIT",
      "limitAmount": 1,
      "inputStage": {
        "stage": "PROJECTION_SIMPLE",
        "transformBy": {
          "_id": 0,
          "igdb_id": 1,
          "category_name": 1,
          "total_runs": 1,
          "top_runs": 1
        },
        "inputStage": {
          "stage": "FETCH",
          "filter": {
            "category_name": {
              "$eq": "Any%"
            }
          },
          "nss": "ninjaDB.leaderboards",
          "inputStage": {
            "stage": "IXSCAN",
            "nss": "ninjaDB.leaderboards",
            "keyPattern": {
              "igdb_id": 1
            },
            "indexName": "idx_leaderboards_igdb_only",
            "isMultiKey": false,
            "multiKeyPaths": {
              "igdb_id": []
            },
            "isUnique": false,
            "isSparse": false,
            "isPartial": false,
            "indexVersion": 2,
            "direction": "forward",
            "indexBounds": {
              "igdb_id": [
                "[19565, 19565]"
              ]
            }
          }
        }
      }
    },
    "rejectedPlans": [
      {
        "isCached": false,
        "stage": "LIMIT",
        "limitAmount": 1,
        "inputStage": {
          "stage": "PROJECTION_SIMPLE",
          "transformBy": {
            "_id": 0,
            "igdb_id": 1,
            "category_name": 1,
            "total_runs": 1,
            "top_runs": 1
          },
          "inputStage": {
            "stage": "FETCH",
            "filter": {
              "igdb_id": {
                "$eq": 19565
              }
            },
            "nss": "ninjaDB.leaderboards",
            "inputStage": {
              "stage": "IXSCAN",
              "nss": "ninjaDB.leaderboards",
              "keyPattern": {
                "category_name": 1
              },
              "indexName": "idx_leaderboards_category_only",
              "isMultiKey": false,
              "multiKeyPaths": {
                "category_name": []
              },
              "isUnique": false,
              "isSparse": false,
              "isPartial": false,
              "indexVersion": 2,
              "direction": "forward",
              "indexBounds": {
                "category_name": [
                  "[\"Any%\", \"Any%\"]"
                ]
              }
            }
          }
        }
      }
    ]
  },
  "executionStats": {
    "executionSuccess": true,
    "nReturned": 1,
    "executionTimeMillis": 11,
    "executionTimeMicros": 11843,
    "totalKeysExamined": 2,
    "totalDocsExamined": 2,
    "executionStages": {
      "isCached": false,
      "stage": "LIMIT",
      "nReturned": 1,
      "executionTimeMillisEstimate": 0,
      "works": 3,
      "advanced": 1,
      "needTime": 1,
      "needYield": 0,
      "saveState": 1,
      "restoreState": 1,
      "isEOF": 1,
      "limitAmount": 1,
      "inputStage": {
        "stage": "PROJECTION_SIMPLE",
        "nReturned": 1,
        "executionTimeMillisEstimate": 0,
        "works": 2,
        "advanced": 1,
        "needTime": 1,
        "needYield": 0,
        "saveState": 1,
        "restoreState": 1,
        "isEOF": 0,
        "transformBy": {
          "_id": 0,
          "igdb_id": 1,
          "category_name": 1,
          "total_runs": 1,
          "top_runs": 1
        },
        "inputStage": {
          "stage": "FETCH",
          "filter": {
            "category_name": {
              "$eq": "Any%"
            }
          },
          "nReturned": 1,
          "executionTimeMillisEstimate": 0,
          "works": 2,
          "advanced": 1,
          "needTime": 1,
          "needYield": 0,
          "saveState": 1,
          "restoreState": 1,
          "isEOF": 0,
          "nss": "ninjaDB.leaderboards",
          "docsExamined": 2,
          "alreadyHasObj": 0,
          "inputStage": {
            "stage": "IXSCAN",
            "nReturned": 2,
            "executionTimeMillisEstimate": 0,
            "works": 2,
            "advanced": 2,
            "needTime": 0,
            "needYield": 0,
            "saveState": 1,
            "restoreState": 1,
            "isEOF": 0,
            "nss": "ninjaDB.leaderboards",
            "keyPattern": {
              "igdb_id": 1
            },
            "indexName": "idx_leaderboards_igdb_only",
            "isMultiKey": false,
            "multiKeyPaths": {
              "igdb_id": []
            },
            "isUnique": false,
            "isSparse": false,
            "isPartial": false,
            "indexVersion": 2,
            "direction": "forward",
            "indexBounds": {
              "igdb_id": [
                "[19565, 19565]"
              ]
            },
            "keysExamined": 2,
            "seeks": 1,
            "dupsTested": 0,
            "dupsDropped": 0,
            "peakTrackedMemBytes": 0
          }
        }
      }
    }
  },
  "queryShapeHash": "B70550DEB6241B6EF741C75860DACA7560BECF5DA4FBE0279051844319A4E1C6",
  "command": {
    "find": "leaderboards",
    "filter": {
      "igdb_id": 19565,
      "category_name": "Any%"
    },
    "projection": {
      "_id": 0,
      "igdb_id": 1,
      "category_name": 1,
      "total_runs": 1,
      "top_runs": 1
    },
    "limit": 1,
    "$db": "ninjaDB"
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
  "ok": 1
}
```

## Commenti
Come si può vedere dall'output precedente alla creazione manuale di alcun indice, MongoDB esegue una scansione completa della collezione ```leaderboards``` (```COLLSCAN```), leggendo tutti i ```34.051``` documenti presenti (```totalKeysExamined```: 0, ```totalDocsExamined```: 34051)) per individuare l'unico documento relativo alla categoria ```"Any%"``` di ```Marvel's Spider-Man``` (```nReturned```: 1), impiegando ```116 ms```.

Come si può vedere dall'output successivo alla creazione dell'indice composto ```{ igdb_id: 1, category_name: 1 }```, il piano di esecuzione sostituisce la scansione lineare con un accesso diretto tramite indice (```IXSCAN``` seguito da ```FETCH```), esaminando esattamente 1 sola chiave nell'indice e recuperando 1 solo documento dal disco (```totalKeysExamined```: 1, ```totalDocsExamined```: 1). Dal confronto con il piano precedente emerge una riduzione totale delle letture superflue (da ```34.051``` a ```1``` documento) e un abbattimento del tempo di esecuzione da ```116 ms``` a ```3 ms```.

### Indici scartati

Indice invertito ```{ category_name: 1, igdb_id: 1 }```: Come si può vedere dall'output, per la ricerca esatta su entrambi i campi produce le medesime statistiche (```keysExamined```: 1, ```docsExamined```: 1, ```executionTimeMillis```: 2 ms), ma è stato scartato perché antepone un campo generico (```category_name```, condiviso da migliaia di giochi) all'identificativo del gioco (```igdb_id```), impedendo all'indice di essere riutilizzato per recuperare tutte le categorie di un singolo titolo tramite prefisso senza passare per ```category_name```.

Indici singoli separati ```{ igdb_id: 1 }``` e ```{ category_name: 1 }```: Come si può vedere dall'output, il Query Planner utilizza solo l'indice più selettivo (```idx_leaderboards_igdb_only```, scartando ```idx_leaderboards_category_only``` nei ```rejectedPlans```), scorrendo le chiavi relative al gioco (```keysExamined```: 2) e dovendole caricare tutte dal disco (```docsExamined```: 2) per filtrare a posteriori la categoria ```"Any%"``` nello stage ```FETCH```, (con un tempo complessivo di ```11 ms```), risultando meno efficiente rispetto all'indice composto che isola direttamente l'unico documento cercato.
