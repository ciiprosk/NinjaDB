## Query

```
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

## Placeholder funzione explain

```
const res = db.leaderboards.find(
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
).explain("executionStats");

require('child_process').execSync('clip', { input: EJSON.stringify(res, null, 2) });
print("Explain copiato negli appunti! Premi Ctrl+V per incollarlo.");
```

## Output

```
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
    "optimizationTimeMillis": 1,
    "optimizationTimeMicros": 1068,
    "maxIndexedOrSolutionsReached": false,
    "maxIndexedAndSolutionsReached": false,
    "maxScansToExplodeReached": false,
    "prunedSimilarIndexes": false,
    "winningPlan": {
      "isCached": false,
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
    },
    "rejectedPlans": []
  },
  "executionStats": {
    "executionSuccess": true,
    "nReturned": 1,
    "executionTimeMillis": 434,
    "executionTimeMicros": 434480,
    "totalKeysExamined": 0,
    "totalDocsExamined": 107928,
    "executionStages": {
      "isCached": false,
      "stage": "PROJECTION_SIMPLE",
      "nReturned": 1,
      "executionTimeMillisEstimate": 416,
      "works": 107929,
      "advanced": 1,
      "needTime": 107927,
      "needYield": 0,
      "saveState": 22,
      "restoreState": 22,
      "isEOF": 1,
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
        "executionTimeMillisEstimate": 405,
        "works": 107929,
        "advanced": 1,
        "needTime": 107927,
        "needYield": 0,
        "saveState": 22,
        "restoreState": 22,
        "isEOF": 1,
        "nss": "ninjaDB.leaderboards",
        "direction": "forward",
        "docsExamined": 107928,
        "seeks": 0
      }
    }
  },
  "queryShapeHash": "1580A422748F6AFD341F0F2FE0022A1867B46F41A847AF640233A5B01E77C302",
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

## output dopo inserimento db.leaderboards.createIndex({ igdb_id: 1, category_name: 1 })

```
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
    "optimizationTimeMicros": 858,
    "maxIndexedOrSolutionsReached": false,
    "maxIndexedAndSolutionsReached": false,
    "maxScansToExplodeReached": false,
    "prunedSimilarIndexes": false,
    "winningPlan": {
      "isCached": false,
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
          "indexName": "igdb_id_1_category_name_1",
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
    },
    "rejectedPlans": []
  },
  "executionStats": {
    "executionSuccess": true,
    "nReturned": 1,
    "executionTimeMillis": 1,
    "executionTimeMicros": 1370,
    "totalKeysExamined": 1,
    "totalDocsExamined": 1,
    "executionStages": {
      "isCached": false,
      "stage": "PROJECTION_SIMPLE",
      "nReturned": 1,
      "executionTimeMillisEstimate": 0,
      "works": 2,
      "advanced": 1,
      "needTime": 0,
      "needYield": 0,
      "saveState": 0,
      "restoreState": 0,
      "isEOF": 1,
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
        "works": 2,
        "advanced": 1,
        "needTime": 0,
        "needYield": 0,
        "saveState": 0,
        "restoreState": 0,
        "isEOF": 1,
        "nss": "ninjaDB.leaderboards",
        "docsExamined": 1,
        "alreadyHasObj": 0,
        "inputStage": {
          "stage": "IXSCAN",
          "nReturned": 1,
          "executionTimeMillisEstimate": 0,
          "works": 2,
          "advanced": 1,
          "needTime": 0,
          "needYield": 0,
          "saveState": 0,
          "restoreState": 0,
          "isEOF": 1,
          "nss": "ninjaDB.leaderboards",
          "keyPattern": {
            "igdb_id": 1,
            "category_name": 1
          },
          "indexName": "igdb_id_1_category_name_1",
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
  },
  "queryShapeHash": "1580A422748F6AFD341F0F2FE0022A1867B46F41A847AF640233A5B01E77C302",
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

```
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
    "optimizationTimeMicros": 445,
    "maxIndexedOrSolutionsReached": false,
    "maxIndexedAndSolutionsReached": false,
    "maxScansToExplodeReached": false,
    "prunedSimilarIndexes": false,
    "winningPlan": {
      "isCached": false,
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
          "indexName": "category_name_1_igdb_id_1",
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
    },
    "rejectedPlans": []
  },
  "executionStats": {
    "executionSuccess": true,
    "nReturned": 1,
    "executionTimeMillis": 0,
    "executionTimeMicros": 771,
    "totalKeysExamined": 1,
    "totalDocsExamined": 1,
    "executionStages": {
      "isCached": false,
      "stage": "PROJECTION_SIMPLE",
      "nReturned": 1,
      "executionTimeMillisEstimate": 0,
      "works": 2,
      "advanced": 1,
      "needTime": 0,
      "needYield": 0,
      "saveState": 0,
      "restoreState": 0,
      "isEOF": 1,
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
        "works": 2,
        "advanced": 1,
        "needTime": 0,
        "needYield": 0,
        "saveState": 0,
        "restoreState": 0,
        "isEOF": 1,
        "nss": "ninjaDB.leaderboards",
        "docsExamined": 1,
        "alreadyHasObj": 0,
        "inputStage": {
          "stage": "IXSCAN",
          "nReturned": 1,
          "executionTimeMillisEstimate": 0,
          "works": 2,
          "advanced": 1,
          "needTime": 0,
          "needYield": 0,
          "saveState": 0,
          "restoreState": 0,
          "isEOF": 1,
          "nss": "ninjaDB.leaderboards",
          "keyPattern": {
            "category_name": 1,
            "igdb_id": 1
          },
          "indexName": "category_name_1_igdb_id_1",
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
  },
  "queryShapeHash": "1580A422748F6AFD341F0F2FE0022A1867B46F41A847AF640233A5B01E77C302",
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

```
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
    "optimizationTimeMillis": 73,
    "optimizationTimeMicros": 73688,
    "maxIndexedOrSolutionsReached": false,
    "maxIndexedAndSolutionsReached": false,
    "maxScansToExplodeReached": false,
    "prunedSimilarIndexes": false,
    "winningPlan": {
      "isCached": false,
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
          "indexName": "igdb_id_1",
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
    },
    "rejectedPlans": [
      {
        "isCached": false,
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
            "indexName": "category_name_1",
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
    ]
  },
  "executionStats": {
    "executionSuccess": true,
    "nReturned": 1,
    "executionTimeMillis": 73,
    "executionTimeMicros": 73906,
    "totalKeysExamined": 12,
    "totalDocsExamined": 12,
    "executionStages": {
      "isCached": false,
      "stage": "PROJECTION_SIMPLE",
      "nReturned": 1,
      "executionTimeMillisEstimate": 0,
      "works": 14,
      "advanced": 1,
      "needTime": 11,
      "needYield": 0,
      "saveState": 1,
      "restoreState": 1,
      "isEOF": 1,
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
        "works": 14,
        "advanced": 1,
        "needTime": 11,
        "needYield": 0,
        "saveState": 1,
        "restoreState": 1,
        "isEOF": 1,
        "nss": "ninjaDB.leaderboards",
        "docsExamined": 12,
        "alreadyHasObj": 0,
        "inputStage": {
          "stage": "IXSCAN",
          "nReturned": 12,
          "executionTimeMillisEstimate": 0,
          "works": 13,
          "advanced": 12,
          "needTime": 0,
          "needYield": 0,
          "saveState": 1,
          "restoreState": 1,
          "isEOF": 1,
          "nss": "ninjaDB.leaderboards",
          "keyPattern": {
            "igdb_id": 1
          },
          "indexName": "igdb_id_1",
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
          "keysExamined": 12,
          "seeks": 1,
          "dupsTested": 0,
          "dupsDropped": 0,
          "peakTrackedMemBytes": 0
        }
      }
    }
  },
  "queryShapeHash": "1580A422748F6AFD341F0F2FE0022A1867B46F41A847AF640233A5B01E77C302",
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
Come si può vedere dall'output prima della creazione di indici secondari, MongoDB esegue una scansione completa della collezione leaderboards (COLLSCAN), leggendo tutti i 107.928 documenti presenti (totalKeysExamined: 0, totalDocsExamined: 107928) per individuare l'unico documento relativo alla categoria "Any%" di Marvel's Spider-Man (nReturned: 1), impiegando 434 ms.

Come si può vedere dall'output successivo alla creazione dell'indice composto { igdb_id: 1, category_name: 1 }, il piano di esecuzione sostituisce la scansione lineare con un accesso diretto tramite indice (IXSCAN seguito da FETCH), esaminando esattamente 1 sola chiave nell'indice e recuperando 1 solo documento dal disco (totalKeysExamined: 1, totalDocsExamined: 1). Dal confronto con il piano precedente emerge una riduzione totale delle letture superflue (da 107.928 a 1 documento) e un abbattimento del tempo di esecuzione da 434 ms a 1 ms.

### Indici scartati

Indice composto invertito { category_name: 1, igdb_id: 1 }: Come si può vedere dall'output, per la ricerca esatta su entrambi i campi produce le medesime statistiche (keysExamined: 1, docsExamined: 1), ma è stato scartato perché antepone un campo a bassa selettività (category_name, condiviso da migliaia di giochi) all'identificativo del gioco (igdb_id), impedendo all'indice di essere riutilizzato per recuperare tutte le categorie di un singolo titolo tramite prefisso.

Indici singoli separati { igdb_id: 1 } e { category_name: 1 }: Come si può vedere dall'output, il Query Planner utilizza solo l'indice più selettivo (igdb_id_1, scartando category_name_1 nei rejectedPlans), trovando tutte le 12 leaderboard del gioco (keysExamined: 12) e dovendole caricare tutte dal disco (docsExamined: 12) per filtrare a posteriori la categoria "Any%" nello stage FETCH, risultando meno efficiente rispetto all'indice composto che isola direttamente l'unico documento cercato.
