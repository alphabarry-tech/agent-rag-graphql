from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.adapter.postgres.database import create_engine, create_session_factory
from app.adapter.rest.chat_router import router as chat_router
from app.adapter.rest.errors import register_error_handlers
from app.adapter.rest.routes import router as document_router
from app.config import Settings

WEB_DIRECTORY = Path(__file__).parent / "adapter" / "web"
ADMIN_DIRECTORY = WEB_DIRECTORY / "static"
CHAT_DIRECTORY = WEB_DIRECTORY / "chat"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_engine(Settings().database_url)
    app.state.session_factory = create_session_factory(engine)
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="Base de connaissances", lifespan=lifespan)
    app.include_router(document_router)
    app.include_router(chat_router)
    register_error_handlers(app)
    app.mount("/admin", StaticFiles(directory=ADMIN_DIRECTORY, html=True), name="admin")
    app.mount("/assistant", StaticFiles(directory=CHAT_DIRECTORY, html=True), name="assistant")
    return app


app = create_app()
