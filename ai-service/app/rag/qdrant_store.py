import uuid
from functools import lru_cache
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client import QdrantClient, models
from app.core.config import settings
from app.rag.sparse import text_to_sparse_vector

COLLECTIONS = ("user_resumes", "job_descriptions", "prep_knowledge_base")


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    if settings.QDRANT_URL.strip().lower() == "local":
        return QdrantClient(path="./qdrant_storage")
    return QdrantClient(
        url=settings.QDRANT_URL,
        api_key=settings.QDRANT_API_KEY or None,
    )


@lru_cache(maxsize=1)
def get_embedder() -> GoogleGenerativeAIEmbeddings:
    return GoogleGenerativeAIEmbeddings(
        model=settings.GEMINI_EMBED_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
        output_dimensionality=settings.EMBEDDING_DIM,
    )

def init_qdrant_collections() -> None:
    """
    Idempotently creates the 3 hybrid collections and user_id payload indexes.
    """
    client = get_qdrant_client()
    existing = {c.name for c in client.get_collections().collections}

    for name in COLLECTIONS:
        if name not in existing:
            client.create_collection(
                collection_name=name,
                vectors_config={
                    "dense": models.VectorParams(
                        size=settings.EMBEDDING_DIM,
                        distance=models.Distance.COSINE,
                    )
                },
                sparse_vectors_config={
                    "bm25": models.SparseVectorParams(
                        modifier=models.Modifier.IDF,
                    )
                },
            )

        # Ensure strict tenant-filtering index on user_id (and application_id)
        client.create_payload_index(
            collection_name=name,
            field_name="user_id",
            field_schema=models.PayloadSchemaType.KEYWORD,
        )
        client.create_payload_index(
            collection_name=name,
            field_name="application_id",
            field_schema=models.PayloadSchemaType.KEYWORD,
        )


def upsert_chunks(
    collection_name: str,
    user_id: str,
    chunks: list[dict],
    delete_filter: models.Filter | None = None,
) -> int:
    """
    Replaces old chunks matching `delete_filter` (if provided) and upserts new
    dense + sparse hybrid points into Qdrant.
    Each chunk dict must contain: {"text": str, "citation": str, "metadata": dict}
    """
    if collection_name not in COLLECTIONS:
        raise ValueError(f"Unknown collection: {collection_name}")

    client = get_qdrant_client()
    if delete_filter is not None:
        client.delete(
            collection_name=collection_name,
            points_selector=models.FilterSelector(filter=delete_filter),
        )

    if not chunks:
        return 0

    embedder = get_embedder()
    texts = [c["text"] for c in chunks]
    dense_vectors = embedder.embed_documents(texts)

    points: list[models.PointStruct] = []
    for chunk, dense_vec in zip(chunks, dense_vectors):
        sparse_vec = text_to_sparse_vector(chunk["text"])
        payload = {
            "user_id": user_id,
            "text": chunk["text"],
            "citation": chunk["citation"],
            **chunk.get("metadata", {}),
        }
        points.append(
            models.PointStruct(
                id=str(uuid.uuid4()),
                vector={
                    "dense": dense_vec,
                    "bm25": sparse_vec,
                },
                payload=payload,
            )
        )

    client.upsert(collection_name=collection_name, points=points)
    return len(points)


def hybrid_search(
    collection_name: str,
    user_id: str,
    query: str,
    limit: int = 5,
    application_id: str | None = None,
    include_shared_kb: bool = False,
) -> list[dict]:
    """
    Runs Hybrid Search (Dense semantic + BM25 sparse fused with RRF)
    strictly scoped to `user_id` (plus optional `user_id == 'global'` for prep_knowledge_base).
    """
    client = get_qdrant_client()
    embedder = get_embedder()

    query_dense = embedder.embed_query(query)
    query_sparse = text_to_sparse_vector(query)

    if include_shared_kb:
        must_conditions = [
            models.FieldCondition(
                key="user_id",
                match=models.MatchAny(any=[user_id, "global"]),
            )
        ]
    else:
        must_conditions = [
            models.FieldCondition(
                key="user_id",
                match=models.MatchValue(value=user_id),
            )
        ]

    if application_id:
        must_conditions.append(
            models.FieldCondition(
                key="application_id",
                match=models.MatchValue(value=application_id),
            )
        )

    tenant_filter = models.Filter(must=must_conditions)

    results = client.query_points(
        collection_name=collection_name,
        prefetch=[
            models.Prefetch(
                query=query_dense,
                using="dense",
                filter=tenant_filter,
                limit=limit * 2,
            ),
            models.Prefetch(
                query=query_sparse,
                using="bm25",
                filter=tenant_filter,
                limit=limit * 2,
            ),
        ],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=limit,
        with_payload=True,
    )

    hits: list[dict] = []
    for point in results.points:
        payload = point.payload or {}
        hits.append(
            {
                "id": str(point.id),
                "score": round(float(point.score), 4),
                "text": payload.get("text", ""),
                "citation": payload.get("citation", f"[{collection_name}]"),
                "collection": collection_name,
                "metadata": {
                    k: v
                    for k, v in payload.items()
                    if k not in ("text", "citation", "user_id")
                },
            }
        )
    return hits