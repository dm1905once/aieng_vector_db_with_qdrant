import json
import uuid
from typing import Any, Generator
from qdrant_client.models import PointStruct

def stream_json(file_path) -> Generator[Any, Any, None]:
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)

def load_vectors_to_qdrant(client, file_path, batch_size=500) -> None:
    batch = []
    total_records = 0

    for record in stream_json(file_path):
        # Intermediary payload pre-processing is omitted

        point = PointStruct(
            id=uuid.uuid5(namespace=uuid.NAMESPACE_DNS, name=record["id"]),
            vector=record.get("embedding", None),
            payload=record.get("payload")
        )
        batch.append(point)

        if len(batch) >= batch_size:
            client.upsert(..., points=batch)
            total_records += len(batch)
            batch = []

    if batch:
        client.upsert(...)
        total_records += len(batch)
        batch = []
