from fastapi import FastAPI

from app.api.routes.query import router as query_router
from app.api.routes.health import router as health_router
from app.api.routes.documents import router as documents_router


app = FastAPI(
    title="Enterprise Policy Intelligence API"
)


app.include_router(query_router)
app.include_router(health_router)
app.include_router(documents_router)