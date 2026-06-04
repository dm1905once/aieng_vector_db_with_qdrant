import os
import json
import uuid
from typing import Any, Generator
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

load_dotenv()
client = QdrantClient(host="localhost", port=6333)

COLLECTION_NAME='arxiv_papers'

if not client.collection_exists(collection_name=f"{COLLECTION_NAME}"):
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=1536, distance=Distance.COSINE)
    )

## Helper functions

def stream_json(file_path) -> Generator[Any, Any, None]:
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)

def load_vectors_to_qdrant(file_path, batch_size=500) -> None:
    batch = []
    total_records = 0

    for record in stream_json(file_path):
        if "embedding" in record:
            payload = {k: v for k, v in record.items() if k != "vector" or k != "id"}

            point = PointStruct(
                id=uuid.uuid5(namespace=uuid.NAMESPACE_DNS, name=record["id"]),
                vector=record.get("embedding", None),
                payload=payload
            )
            batch.append(point)

            if len(batch) >= batch_size:
                client.upsert(COLLECTION_NAME, points=batch)
                total_records += len(batch)
                batch = []

        if batch:
            client.upsert(COLLECTION_NAME, points=batch)
            total_records += len(batch)
            batch = []

# Load collection
if client.get_collection(COLLECTION_NAME).points_count == 0:
    load_vectors_to_qdrant(os.getenv("PATH_TO_DATASET"), 500)