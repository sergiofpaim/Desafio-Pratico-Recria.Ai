import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.controller import router as events_router
from app.infra.database import init_db
from app.infra.logging_config import configure_logging


def startup() -> None:
    configure_logging()
    logging.getLogger(__name__).info("application_startup")
    init_db()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    startup()
    yield


def create_app() -> FastAPI:
    application = FastAPI(title="Teste Prático - Recria.ai", lifespan=lifespan)
    application.include_router(events_router)
    return application


app = create_app()
