from typing import Any
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch
from app.core.config import settings
from app.db.mongo_tools import get_mongo_db
from functools import lru_cache

COLLECTION_RESUMES = "user_resumes"
COLLECTION_JDS = "job_descriptions"
COLLECTION_RUBRICS = "interview_rubrics"


@lru_cache(maxsize=1)
def _get_embeddings() -> GoogleGenerativeAIEmbeddings:
    return GoogleGenerativeAIEmbeddings(
        model=settings.GEMINI_EMBED_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
        output_dimensionality=768,
    )

def get_vector_store() -> MongoDBAtlasVectorSearch:
    db = get_mongo_db()
    collection = db["rag_chunks"]
    return MongoDBAtlasVectorSearch(
        collection=collection,
        embedding=_get_embeddings(),
        index_name="vector_index",
        text_key="text",
        embedding_key="embedding",
    )


def init_vector_collections() -> None:
    """Ensures the rag_chunks collection exists in MongoDB."""
    db = get_mongo_db()
    if "rag_chunks" not in db.list_collection_names():
        db.create_collection("rag_chunks")


def upsert_chunks(
    collection_name: str,
    user_id: str,
    chunks: list[dict[str, Any]],
) -> int:
    """
    Replaces stale chunks for this user + source scope and inserts fresh
    LangChain Documents with Gemini 768-dim embeddings into MongoDB Atlas.
    """
    if not chunks:
        return 0

    db = get_mongo_db()
    delete_filter: dict[str, Any] = {
        "user_id": user_id,
        "collection_type": collection_name,
    }
    app_id = chunks[0].get("metadata", {}).get("application_id")
    if app_id:
        delete_filter["application_id"] = str(app_id)

    db["rag_chunks"].delete_many(delete_filter)

    docs: list[Document] = []
    for chunk in chunks:
        meta = dict(chunk.get("metadata", {}))
        meta["user_id"] = str(user_id)
        meta["collection_type"] = collection_name
        meta["citation"] = chunk.get("citation", "")
        if "application_id" in meta:
            meta["application_id"] = str(meta["application_id"])

        docs.append(Document(page_content=chunk["text"], metadata=meta))

    store = get_vector_store()
    store.add_documents(docs)
    return len(docs)


def hybrid_search(
    collection_name: str,
    user_id: str,
    query: str,
    top_k: int = 4,
    application_id: str | None = None,
) -> list[dict[str, Any]]:
    """
    Runs pre-filtered MongoDB Atlas Vector Search scoped strictly to `user_id`
    and `collection_type` (and optional `application_id`).
    """
    pre_filter: dict[str, Any] = {
        "user_id": {"$eq": str(user_id)},
        "collection_type": {"$eq": collection_name},
    }
    if application_id:
        pre_filter["application_id"] = {"$eq": str(application_id)}

    store = get_vector_store()
    results = store.similarity_search_with_score(
        query=query,
        k=top_k,
        pre_filter=pre_filter,
    )

    formatted: list[dict[str, Any]] = []
    for doc, score in results:
        formatted.append(
            {
                "text": doc.page_content,
                "score": round(float(score), 4),
                "citation": doc.metadata.get("citation", ""),
                "metadata": doc.metadata,
            }
        )
    return formatted