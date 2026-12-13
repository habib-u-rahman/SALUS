"""Application entry point: creates the FastAPI app, wires up CORS, registers
every API router under settings.API_PREFIX, manages startup/shutdown via a
lifespan context manager (scheduler, demo generator, live WebSocket hub,
risk-scoring subscription), serves the authenticated dashboard WebSocket,
and reports liveness + database connectivity on GET /health.

Belongs to: all modules (this is the composition root that wires the whole
backend together). Each router is imported from its own module folder
under app/modules/ rather than a shared routes package.
"""

import asyncio
import json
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
from app.modules.m02_sepsis_prediction.services.scoring import register_event_handlers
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
from app.modules.m08_dashboard.routes.dashboard import router as dashboard_router
from app.modules.m08_dashboard.routes.patients import router as patients_router
from app.modules.m08_dashboard.routes.patients import wards_router
from app.modules.m08_dashboard.routes.tasks import router as tasks_router
from app.modules.m08_dashboard.websocket.auth import POLICY_VIOLATION, authenticate_websocket
from app.modules.m08_dashboard.websocket.manager import manager
from app.modules.m09_auth_rbac.routes.auth import router as auth_router
from app.modules.m09_auth_rbac.routes.users import router as users_router
from app.modules.m10_admin.routes.account_requests import router as account_requests_router
from app.modules.m10_admin.routes.admin import router as admin_router
from app.modules.m10_admin.routes.system import router as admin_system_router
from app.scheduler.jobs import schedule_jobs


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: configure logging, subscribe Module 2 risk scoring to new
    readings, bind the WebSocket hub to this event loop, start the
    scheduler (dose reminders, scoring sweep, health check - see
    app/scheduler/jobs.py).
    Shutdown: stop the scheduler and cancel any demo generator run still
    in flight (see generator/runner.py) so nothing keeps sleeping/writing
    after the app itself has stopped.
    """
    configure_logging()
    register_event_handlers()
    loop = asyncio.get_running_loop()
    generator_runner.set_main_loop(loop)
    manager.bind_loop(loop)
    scheduler = None
    if settings.SCHEDULER_ENABLED:
        scheduler = AsyncIOScheduler()
        schedule_jobs(scheduler)
        scheduler.start()
    yield
    if scheduler is not None:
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


@app.middleware("http")
async def no_store_cache_headers(request, call_next):
    """Every response here carries another user's medical/account data if
    the browser's HTTP cache ever serves it back for a reused URL (GET
    /portal/home, say) after a different user logs in on the same
    browser - the cache key is the URL, not the Authorization header.
    Without this, that's a real cross-patient data leak, not just a
    staleness bug."""
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response

for router in (
    auth_router,
    users_router,
    admin_router,
    account_requests_router,
    admin_system_router,
    dashboard_router,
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
    """Live channel for dashboards. Connect with ?token=<access token>.
    The server pushes alert, reading, risk-score and generator events for
    the patients this user may see; the client may send "ping"."""
    client = await authenticate_websocket(websocket)
    if client is None:
        await websocket.close(code=POLICY_VIOLATION)
        return
    await websocket.accept()
    await manager.connect(client)
    try:
        await websocket.send_text(json.dumps({"type": "connected", "patient_id": None,
                                              "data": {"role": client.role}}))
        while True:
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_text(json.dumps({"type": "pong", "patient_id": None, "data": {}}))
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(client)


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
