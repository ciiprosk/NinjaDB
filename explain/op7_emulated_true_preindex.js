{
  explainVersion: '1',
  queryPlanner: {
    namespace: 'ninjaDB.speedruns',
    indexFilterSet: false,
    parsedQuery: {
      '$and': [
        {
          category_id: {
            '$eq': 'wk6jz5rd'
          }
        },
        {
          emulated: {
            '$eq': true
          }
        },
        {
          igdb_id: {
            '$eq': 1026
          }
        },
        {
          platform_id: {
            '$eq': '83exk6l5'
          }
        },
        {
          primary_time_s: {
            '$gt': 0
          }
        }
      ]
    },
    queryHash: 'D4FA769F',
    planCacheKey: 'D4FA769F',
    optimizationTimeMillis: 0,
    maxIndexedOrSolutionsReached: false,
    maxIndexedAndSolutionsReached: false,
    maxScansToExplodeReached: false,
    winningPlan: {
      stage: 'PROJECTION_SIMPLE',
      transformBy: {
        _id: 1,
        emulated: 1,
        primary_time_s: 1,
        player_id: 1,
        date: 1,
        video_url: 1
      },
      inputStage: {
        stage: 'SORT',
        sortPattern: {
          primary_time_s: 1
        },
        memLimit: 104857600,
        limitAmount: 5,
        type: 'simple',
        inputStage: {
          stage: 'COLLSCAN',
          filter: {
            '$and': [
              {
                category_id: {
                  '$eq': 'wk6jz5rd'
                }
              },
              {
                emulated: {
                  '$eq': true
                }
              },
              {
                igdb_id: {
                  '$eq': 1026
                }
              },
              {
                platform_id: {
                  '$eq': '83exk6l5'
                }
              },
              {
                primary_time_s: {
                  '$gt': 0
                }
              }
            ]
          },
          direction: 'forward'
        }
      }
    },
    rejectedPlans: []
  },
  executionStats: {
    executionSuccess: true,
    nReturned: 5,
    executionTimeMillis: 2137,
    totalKeysExamined: 0,
    totalDocsExamined: 3711182,
    executionStages: {
      stage: 'PROJECTION_SIMPLE',
      nReturned: 5,
      executionTimeMillisEstimate: 203,
      works: 3711189,
      advanced: 5,
      needTime: 3711183,
      needYield: 0,
      saveState: 3711,
      restoreState: 3711,
      isEOF: 1,
      transformBy: {
        _id: 1,
        emulated: 1,
        primary_time_s: 1,
        player_id: 1,
        date: 1,
        video_url: 1
      },
      inputStage: {
        stage: 'SORT',
        nReturned: 5,
        executionTimeMillisEstimate: 195,
        works: 3711189,
        advanced: 5,
        needTime: 3711183,
        needYield: 0,
        saveState: 3711,
        restoreState: 3711,
        isEOF: 1,
        sortPattern: {
          primary_time_s: 1
        },
        memLimit: 104857600,
        limitAmount: 5,
        type: 'simple',
        totalDataSizeSorted: 1662,
        usedDisk: false,
        spills: 0,
        spilledDataStorageSize: 0,
        inputStage: {
          stage: 'COLLSCAN',
          filter: {
            '$and': [
              {
                category_id: {
                  '$eq': 'wk6jz5rd'
                }
              },
              {
                emulated: {
                  '$eq': true
                }
              },
              {
                igdb_id: {
                  '$eq': 1026
                }
              },
              {
                platform_id: {
                  '$eq': '83exk6l5'
                }
              },
              {
                primary_time_s: {
                  '$gt': 0
                }
              }
            ]
          },
          nReturned: 2685,
          executionTimeMillisEstimate: 182,
          works: 3711183,
          advanced: 2685,
          needTime: 3708497,
          needYield: 0,
          saveState: 3711,
          restoreState: 3711,
          isEOF: 1,
          direction: 'forward',
          docsExamined: 3711182
        }
      }
    }
  },
  command: {
    find: 'speedruns',
    filter: {
      igdb_id: 1026,
      platform_id: '83exk6l5',
      category_id: 'wk6jz5rd',
      emulated: true,
      primary_time_s: {
        '$gt': 0
      }
    },
    sort: {
      primary_time_s: 1
    },
    projection: {
      _id: 1,
      emulated: 1,
      primary_time_s: 1,
      player_id: 1,
      date: 1,
      video_url: 1
    },
    limit: 5,
    '$db': 'ninjaDB'
  },
  serverInfo: {
    host: 'omar-silano-ThinkPad-T14s-Gen-1',
    port: 27017,
    version: '7.0.48',
    gitVersion: '6937736f0539a5d4c8edb2970255b9369cb385a5'
  },
  serverParameters: {
    internalQueryFacetBufferSizeBytes: 104857600,
    internalQueryFacetMaxOutputDocSizeBytes: 104857600,
    internalLookupStageIntermediateDocumentMaxSizeBytes: 104857600,
    internalDocumentSourceGroupMaxMemoryBytes: 104857600,
    internalQueryMaxBlockingSortMemoryUsageBytes: 104857600,
    internalQueryProhibitBlockingMergeOnMongoS: 0,
    internalQueryMaxAddToSetBytes: 104857600,
    internalDocumentSourceSetWindowFieldsMaxMemoryBytes: 104857600,
    internalQueryFrameworkControl: 'forceClassicEngine'
  },
  ok: 1
}
