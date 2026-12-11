"""Single place that imports every module's SQLAlchemy models, so that
Base.metadata is fully populated before Alembic autogenerates a migration
or the app creates tables. Import this module (not the individual model
files) wherever "all models must be registered" matters.

Belongs to: shared infrastructure (app/db), used by every module.

TODO: uncomment each remaining import as its module's models/*.py becomes
a real mapped class (see app/modules/<name>/models/*.py). They stay
commented out because those model classes are still placeholder stubs
that do not inherit from Base, so importing them adds nothing yet.
"""

# from app.modules.m02_sepsis_prediction.models.prediction import Prediction
# from app.modules.m05_agents_workflow.models.treatment_plan import TreatmentPlan, TreatmentStep
# from app.modules.m05_agents_workflow.models.agent_run import AgentRun, AgentStep
# from app.modules.m05_agents_workflow.models.patient_explanation import PatientExplanation
# from app.modules.m06_assistant_rag.models.assistant_message import AssistantMessage
# from app.modules.m08_dashboard.models.alert import Alert
# from app.modules.m08_dashboard.models.assignment import Assignment
# from app.modules.m08_dashboard.models.resource import Resource, ResourceReservation
# from app.modules.m08_dashboard.models.task import Task
from app.modules.m01_data_intake.models.generator_run import GeneratorRun
from app.modules.m01_data_intake.models.observation import Observation
from app.modules.m01_data_intake.models.patient_allergy import PatientAllergy
from app.modules.m03_prescription_recognition.models.medicine_scan import MedicineScan
from app.modules.m04_riskbridge.models.medication import Medication, MedicationWarning
from app.modules.m07_patient_portal.models.family_link import FamilyLink
from app.modules.m07_patient_portal.models.notification import Notification
from app.modules.m07_patient_portal.models.reminder import Reminder, ScheduledDose
from app.modules.m08_dashboard.models.patient import Bed, Patient
from app.modules.m08_dashboard.models.ward import Ward
from app.modules.m09_auth_rbac.models.email_code import EmailCode
from app.modules.m09_auth_rbac.models.password_reset_token import PasswordResetToken
from app.modules.m09_auth_rbac.models.patient_profile import PatientProfile
from app.modules.m09_auth_rbac.models.refresh_token import RefreshToken
from app.modules.m09_auth_rbac.models.staff_profile import StaffProfile
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m10_admin.models.audit_log import AuditLog
from app.modules.m10_admin.models.setting import Setting

__all__ = [
    "Ward",
    "Bed",
    "Patient",
    "User",
    "PatientProfile",
    "StaffProfile",
    "EmailCode",
    "PasswordResetToken",
    "RefreshToken",
    "AuditLog",
    "Setting",
    "Observation",
    "PatientAllergy",
    "GeneratorRun",
    "Medication",
    "MedicationWarning",
    "MedicineScan",
    "Reminder",
    "ScheduledDose",
    "Notification",
    "FamilyLink",
]
