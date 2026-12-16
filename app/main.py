"""ASGI entry point for the Database Integration & NoSQL assignment."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import error_handlers, health_router, router
from app.mongodb.connection import close_client


@asynccontextmanager
async def lifespan(app):
    try:
        yield
    finally:
        close_client()


app = FastAPI(title="DBD Project 2 – Database Integration & NoSQL",
              lifespan=lifespan, exception_handlers=error_handlers)
app.include_router(health_router)
app.include_router(router, prefix="/api")


@app.get("/", tags=["Health"])
def root() -> dict[str, str]:
    """Point visitors to the interactive API documentation."""
    return {"project": app.title, "docs": "/docs"}


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    """Report process liveness only. No databases are checked."""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    from app.config.settings import Settings

    settings = Settings()
    uvicorn.run(app, host=settings.app_host, port=settings.app_port)
