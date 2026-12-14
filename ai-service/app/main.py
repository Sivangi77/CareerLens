import json
import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.api.agent_routes import router as agent_router
from app.api.copilot_routes import router as copilot_router
from app.api.rag_routes import router as rag_router
from app.core.config import settings
from app.rag.mongo_vector_store import init_vector_collections
from app.api.parse_routes import router as parse_router

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("careerlens.ai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_vector_collections()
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

@app.middleware("http")
async def structured_latency_logger(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - t0) * 1000, 2)
    logger.info(
        json.dumps(
            {
                "event": "http_request",
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            }
        )
    )
    return response


app.include_router(rag_router)
app.include_router(copilot_router)
app.include_router(agent_router)
app.include_router(parse_router)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "careerlens-ai-service",
        "vector_store": "mongodb_atlas",
    }