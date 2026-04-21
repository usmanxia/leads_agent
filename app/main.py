from fastapi import FastAPI

from app.api.routes.leads import router as leads_router
from app.core.database import Base, engine
from app.core.logging import setup_logging
from app.core.config import get_settings
from app.workers.scheduler import start_scheduler, stop_scheduler

settings = get_settings()
setup_logging(settings.log_level)

app = FastAPI(title='Autonomous Lead Generation Agent')
app.include_router(leads_router)


@app.on_event('startup')
def startup_event() -> None:
    Base.metadata.create_all(bind=engine)
    start_scheduler()


@app.on_event('shutdown')
def shutdown_event() -> None:
    stop_scheduler()


@app.get('/healthz')
def health_check():
    return {'status': 'ok'}
