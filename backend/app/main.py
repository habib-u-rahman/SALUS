"""Application entry point: creates the FastAPI app, wires up CORS, registers
every API router under settings.API_PREFIX, manages startup/shutdown via a
lifespan context manager, exposes a stub realtime WebSocket endpoint, and
reports liveness + database connectivity on GET /health.

Belongs to: all modules (this is the composition root that wires the whole
backend together). Each router is imported from its own module folder
under app/modules/ rather than a shared routes package.
"""

import asyncio
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.db.session import SessionLocal
from app.modules.m01_data_intake.generator import runner as generator_runner
from app.modules.m01_data_intake.routes.allergies import router as allergies_router
from app.modules.m01_data_intake.routes.fhir_api import router as fhir_router
from app.modules.m01_data_intake.routes.generator import router as generator_router
from app.modules.m01_data_intake.routes.observations import router as observations_router
from app.modules.m02_sepsis_prediction.routes.predictions import router as predictions_router
from app.modules.m03_prescription_recognition.routes.prescriptions import (
    router as prescriptions_router,
)
from app.modules.m04_riskbridge.routes.medications import router as medications_router
from app.modules.m05_agents_workflow.routes.treatment_plans import router as treatment_plans_router
from app.modules.m06_assistant_rag.routes.assistant import router as assistant_router
from app.modules.m07_patient_portal.routes.family import router as family_router
from app.modules.m07_patient_portal.routes.medicines import router as medicines_router
from app.modules.m07_patient_portal.routes.notifications import router as notifications_router
from app.modules.m07_patient_portal.routes.portal import router as portal_router
from app.modules.m07_patient_portal.routes.reminders import router as reminders_router
from app.modules.m07_patient_portal.routes.scans import router as scans_router
from app.modules.m07_patient_portal.routes.warnings import router as portal_warnings_router
from app.modules.m08_dashboard.routes.alerts import router as alerts_router
from app.modules.m08_dashboard.routes.patients import router as patients_router
from app.modules.m08_dashboard.routes.patients import wards_router
from app.modules.m08_dashboard.routes.tasks import router as tasks_router
from app.modules.m09_auth_rbac.routes.auth import router as auth_router
from app.modules.m09_auth_rbac.routes.users import router as users_router
from app.modules.m10_admin.routes.account_requests import router as account_requests_router
from app.modules.m10_admin.routes.admin import router as admin_router
from app.scheduler.jobs import schedule_jobs


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: configure logging, start the scheduler (Module 7's dose
    reminders - see app/scheduler/jobs.py), load ML models.
    Shutdown: stop the scheduler, release resources, and cancel any demo
    generator run still in flight (see generator/runner.py) so nothing
    keeps sleeping/writing after the app itself has stopped.

    TODO: once the ML model loaders are real, start/stop them here too.
    """
    configure_logging()
    generator_runner.set_main_loop(asyncio.get_running_loop())
    scheduler = AsyncIOScheduler()
    schedule_jobs(scheduler)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)
    await generator_runner.stop_all()


app = FastAPI(title="SALUS API", lifespan=lifespan)

register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth_router,
    users_router,
    admin_router,
    account_requests_router,
    patients_router,
    wards_router,
    observations_router,
    allergies_router,
    fhir_router,
    generator_router,
    predictions_router,
    alerts_router,
    medications_router,
    treatment_plans_router,
    prescriptions_router,
    assistant_router,
    portal_router,
    medicines_router,
    scans_router,
    portal_warnings_router,
    reminders_router,
    notifications_router,
    family_router,
    tasks_router,
):
    app.include_router(router, prefix=settings.API_PREFIX)


@app.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket) -> None:
    """Stub realtime channel for alert/reading push to doctor & nurse dashboards.

    TODO: authenticate the connection (see
    app/modules/m08_dashboard/websocket/auth.py) and register it with
    ConnectionManager (app/modules/m08_dashboard/websocket/manager.py)
    instead of just accepting and echoing.
    """
    await websocket.accept()
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass


@app.get("/health")
async def health() -> dict:
    """Liveness probe that also reports whether the database is reachable."""
    db_status = "ok"
    try:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
    except Exception:
        db_status = "unreachable"
    return {"status": "ok", "database": db_status}
