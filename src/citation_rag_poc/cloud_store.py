import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from citation_rag_poc.schemas import PolicyChunk

load_dotenv()

COLLECTION_NAME = "citation_grounding_poc"
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768


class QdrantCitationStore:
    def __init__(self) -> None:
        # ye genai client
        self._genai = genai.Client()
        # ye qdrant client hain 
        self._qdrant = QdrantClient(
            url=os.environ["QDRANT_URL"],
            api_key=os.environ["QDRANT_API_KEY"],
        )
        self._ensure_collection()
   
    def _ensure_collection(self) -> None:
        if not self._qdrant.collection_exists(COLLECTION_NAME):
            self._qdrant.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
            )

    def _embed(self, text: str, task_type: str) -> list[float]:
        response = self._genai.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=text,
            config=types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=EMBEDDING_DIM,
            ),
        )
        return list(response.embeddings[0].values)

    def upsert_chunks(self, chunks: list[PolicyChunk]) -> None:
        """Policy chunks ko vectors mein badal kar Qdrant Cloud mein save karta hai."""
        points = [
            PointStruct(
                id=idx,
                vector=self._embed(chunk.text, task_type="RETRIEVAL_DOCUMENT"),
                payload=chunk.model_dump(),
            )
            for idx, chunk in enumerate(chunks, start=1)
        ]
        self._qdrant.upsert(collection_name=COLLECTION_NAME, points=points)

    def search(self, query: str, top_k: int = 3) -> list[PolicyChunk]:
        """Top-K relevant chunks unke exact source_id aur metadata ke saath laata hai."""
        query_vector = self._embed(query, task_type="RETRIEVAL_QUERY")
        response = self._qdrant.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=top_k,
        )
        return [PolicyChunk.model_validate(hit.payload) for hit in response.points]