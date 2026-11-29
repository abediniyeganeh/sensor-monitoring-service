import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.logger_config import configure_logging
from app.routers import readings, sensors

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("Sensor Monitoring Service started")
    yield
    logger.info("Sensor Monitoring Service stopped")


app = FastAPI(
    title="Sensor Monitoring Service",
    description="An API for storing and monitoring sensor measurements.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(readings.router)
app.include_router(sensors.router)


@app.get("/", tags=["Health"])
def root():
    return {"message": "Sensor Monitoring Service is running."}
