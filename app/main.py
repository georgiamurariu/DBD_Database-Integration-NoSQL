"""ASGI entry point for the Database Integration & NoSQL assignment."""

from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(title="DBD Project 2 – Database Integration & NoSQL")
app.include_router(router, prefix="/api")


@app.get("/")
def root() -> dict[str, str]:
    """Point visitors to the interactive API documentation."""
    return {"project": app.title, "docs": "/docs"}


@app.get("/health")
def health() -> dict[str, str]:
    """Report process liveness only. No databases are checked."""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    from app.config.settings import Settings

    settings = Settings()
    uvicorn.run(app, host=settings.app_host, port=settings.app_port)
