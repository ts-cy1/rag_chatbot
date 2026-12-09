import chromadb

from vector_store import DB_PATH, COLLECTION_NAME


client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

collection = client.get_collection(
    name=COLLECTION_NAME
)

print("Collection name:", collection.name)

print("Total stored nodes:", collection.count())

results = collection.get(
    limit=1,
    include=["documents", "embeddings", "metadatas"]
)

print("\n--- STORED DOCUMENT ---")
print(results["documents"][0])

print("\n--- EMBEDDING DIMENSIONS ---")
print(len(results["embeddings"][0]))

print("\n--- METADATA ---")
print(results["metadatas"][0])