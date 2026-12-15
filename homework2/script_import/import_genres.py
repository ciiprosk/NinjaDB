# scritp per il recupero di generi da mongodb
from neo4j import GraphDatabase

URI = ""
AUTH = ()

with GraphDatabase.driver(URI, auth=AUTH) as driver:
    driver.verify_connectivity()

driver = GraphDatabase.driver(URI, auth=AUTH)
session = driver.session(database="<database-name>")

session.close()
driver.close()

summary = driver.execute_query("""
    MERGE 
    """,
    name="Alice", friendName="David",
    database_="<database-name>",
).summary
print("Created {nodes_created} nodes in {time} ms.".format(
    nodes_created=summary.counters.nodes_created,
    time=summary.result_available_after
))
