from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.copilot_routes import router as copilot_router
from app.api.rag_routes import router as rag_router
from app.core.config import settings
from app.rag.qdrant_store import init_qdrant_collections


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_qdrant_collections()
    yield


app = FastAPI(
    title="CareerLens AI Microservice (v2.0)",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(rag_router)
app.include_router(copilot_router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "careerlens-ai-service",
        "qdrant_mode": settings.QDRANT_URL,
    }