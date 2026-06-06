import os
import json
import uuid
import re
from typing import Any, Generator

from PIL.ImageChops import offset
from dotenv import load_dotenv
from fastapi import FastAPI
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.http.models import Filter, FieldCondition, MatchValue, MatchText
from qdrant_client.models import Distance, VectorParams, PointStruct
from models import SearchResponse, SearchRequest, SearchResult

load_dotenv()
app = FastAPI()
client = QdrantClient(host="localhost", port=6333, timeout=120)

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

def search_by_paper_id(paper_id: str):
    # Search for paper ID #1311.5068
    record, offset = client.scroll(
        collection_name=COLLECTION_NAME,
        scroll_filter=Filter(
            must=[FieldCondition(key="id", match=MatchValue(value=paper_id))]
        ),
        limit=1,
        with_vectors=True,
        with_payload=True
    )

    if len(record) == 0:
        raise IndexError("The point was not found")
    else:
        target_embedding = record[0].payload["embedding"]

        points = client.query_points(
            collection_name=COLLECTION_NAME,
            query=target_embedding,
            limit=5,
            with_payload=True,
            with_vectors=False
        ).points

        results = []
        for point in points:
            results.append(point.payload["id"])

        print(results)

def search_by_natural_language(prompt: str):
    openai = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("BASE_URL")
    )

    response = openai.embeddings.create(
        input=prompt.replace("\n", ""),
        model="text-embedding-ada-002"
    )

    target_embedding = response.data[0].embedding
    points = client.query_points(
        collection_name=COLLECTION_NAME,
        query=target_embedding,
        limit=5,
        with_payload=True,
        with_vectors=False
    ).points

    results = []
    for point in points:
        results.append(point.payload["id"])

    print(results)



def extract_author_name(prompt: str) -> str|None:
    author_name = re.search(r"(?<=by\s)+([A-Za-z\s\-]+)", prompt)
    if author_name:
        return author_name.group()
    else:
        return None


def search_by_natural_language_filter_by_author(prompt):
    openai = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("BASE_URL")
    )
    response = openai.embeddings.create(
        input=prompt.replace("\n", ""),
        model="text-embedding-ada-002"
    )
    target_embedding = response.data[0].embedding

    author_name = extract_author_name(prompt)
    filter = None
    if author_name:
        filter=Filter(
            must=[
                FieldCondition(key="authors", match=MatchText(text=author_name))
            ]
        )

    points = client.query_points(
        collection_name=COLLECTION_NAME,
        query=target_embedding,
        query_filter=filter,
        limit=3,
        with_payload=True,
        with_vectors=False
    ).points

    results = []
    for point in points:
        results.append(point.payload["id"])

    print(results)



def search_via_api(prompt: str, top_results: int | None) -> SearchResponse:
    openai = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("BASE_URL")
    )
    response = openai.embeddings.create(
        input=prompt.replace("\n", ""),
        model="text-embedding-ada-002"
    )
    target_embedding = response.data[0].embedding

    author_name = extract_author_name(prompt)
    filter = None
    if author_name:
        filter=Filter(
            must=[
                FieldCondition(key="authors", match=MatchText(text=author_name))
            ]
        )

    points = client.query_points(
        collection_name=COLLECTION_NAME,
        query=target_embedding,
        query_filter=filter,
        limit=top_results,
        with_payload=True,
        with_vectors=False
    ).points

    results = []
    for point in points:
        search_result = SearchResult(id=point.payload["id"], payload=point.payload, score=point.score)
        results.append(search_result)

    return SearchResponse(results=results)


#Phase 1
if client.get_collection(COLLECTION_NAME).points_count == 0:
    load_vectors_to_qdrant(os.getenv("PATH_TO_DATASET"), 500)

# Phase 2
# search_by_paper_id("1311.5068")

#Phase 3
#search_by_natural_language("the attention mechanism in deep learning")

#Phase 4
#search_by_natural_language_filter_by_author("Mentions of point clouds by Tian-Xing Xu")

#Phase 5
@app.post("/search", response_model=SearchResponse)
def search(request: SearchRequest):
    return search_via_api(request.query, request.top_n)
