import json
from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
collection = client["ninjaDB"]["speedruns"]

pipeline = [
    {
        "$group": {
            "_id": None,
            "regions": {"$addToSet": "$region_id"},
            "platforms": {"$addToSet": "$platform_id"},
            "players": {"$addToSet": "$player_id"}
        }
    },
    {
        "$project": {
            "_id": 0,
            "regions": {
                "$filter": {
                    "input": "$regions",
                    "as": "id",
                    "cond": {"$ne": ["$$id", None]}
                }
            },
            "platforms": {
                "$filter": {
                    "input": "$platforms",
                    "as": "id",
                    "cond": {"$ne": ["$$id", None]}
                }
            },
            "players": {
                "$filter": {
                    "input": "$players",
                    "as": "id",
                    "cond": {"$ne": ["$$id", None]}
                }
            }
        }
    }
]

result = next(collection.aggregate(pipeline, allowDiskUse=True), {})

with open("speedrun_ids.json", "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)

print("File speedrun_ids.json creato!")
print("Regions:", len(result.get("regions", [])))
print("Platforms:", len(result.get("platforms", [])))
print("Players:", len(result.get("players", [])))

client.close()
