"""add module 1 data intake and module 8 patients/beds

Adds the minimal Module 8 tables Module 1 needs (beds, patients) plus
Module 1's own tables (observations, patient_allergies, generator_runs),
and a dedicated patient_mrn_seq sequence so MRNs ("SAL-000123") can be
allocated atomically under concurrent admissions without a race.

Revision ID: e4cf8919bcd8
Revises: c89b2df3c5ed
Create Date: 2026-12-11 15:48:44.631415

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e4cf8919bcd8'
down_revision: Union[str, Sequence[str], None] = 'c89b2df3c5ed'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE SEQUENCE patient_mrn_seq START WITH 1 INCREMENT BY 1")
    op.create_table('beds',
    sa.Column('ward_id', sa.UUID(), nullable=False),
    sa.Column('label', sa.String(length=40), nullable=False),
    sa.Column('is_icu', sa.Boolean(), nullable=False),
    sa.Column('is_occupied', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['ward_id'], ['wards.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('ward_id', 'label', name='uq_beds_ward_label')
    )
    op.create_table('patients',
    sa.Column('mrn', sa.String(length=20), nullable=False),
    sa.Column('full_name', sa.String(length=120), nullable=False),
    sa.Column('date_of_birth', sa.Date(), nullable=False),
    sa.Column('sex', sa.Enum('MALE', 'FEMALE', 'OTHER', name='patient_sex'), nullable=False),
    sa.Column('weight_kg', sa.Float(), nullable=True),
    sa.Column('ward_id', sa.UUID(), nullable=False),
    sa.Column('bed_id', sa.UUID(), nullable=True),
    sa.Column('admitted_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('admission_reason', sa.Text(), nullable=True),
    sa.Column('attending_doctor_id', sa.UUID(), nullable=True),
    sa.Column('status', sa.Enum('ADMITTED', 'DISCHARGED', name='patient_status'), nullable=False),
    sa.Column('discharged_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('is_simulated', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['attending_doctor_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['bed_id'], ['beds.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['ward_id'], ['wards.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('bed_id'),
    sa.UniqueConstraint('mrn'),
    sa.UniqueConstraint('user_id')
    )
    op.create_table('generator_runs',
    sa.Column('scenario', sa.String(length=60), nullable=False),
    sa.Column('patient_id', sa.UUID(), nullable=False),
    sa.Column('speed_factor', sa.Float(), nullable=False),
    sa.Column('interval_minutes', sa.Integer(), nullable=False),
    sa.Column('sim_start', sa.DateTime(timezone=True), nullable=False),
    sa.Column('seed', sa.Integer(), nullable=True),
    sa.Column('source_path', sa.String(length=300), nullable=True),
    sa.Column('status', sa.Enum('RUNNING', 'FINISHED', 'STOPPED', 'FAILED', name='generator_run_status'), nullable=False),
    sa.Column('started_by', sa.UUID(), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('readings_sent', sa.Integer(), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ),
    sa.ForeignKeyConstraint(['started_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('patient_allergies',
    sa.Column('patient_id', sa.UUID(), nullable=False),
    sa.Column('substance', sa.String(length=120), nullable=False),
    sa.Column('rxcui', sa.String(length=20), nullable=True),
    sa.Column('reaction', sa.String(length=200), nullable=True),
    sa.Column('severity', sa.Enum('MILD', 'MODERATE', 'SEVERE', name='allergy_severity'), nullable=True),
    sa.Column('status', sa.Enum('ACTIVE', 'RESOLVED', name='allergy_status'), nullable=False),
    sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('recorded_by', sa.UUID(), nullable=True),
    sa.Column('fhir_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ),
    sa.ForeignKeyConstraint(['recorded_by'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('observations',
    sa.Column('patient_id', sa.UUID(), nullable=False),
    sa.Column('category', sa.Enum('VITAL_SIGNS', 'LABORATORY', 'ASSESSMENT', name='observation_category'), nullable=False),
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('value_num', sa.Float(), nullable=True),
    sa.Column('value_text', sa.String(length=60), nullable=True),
    sa.Column('unit', sa.String(length=30), nullable=True),
    sa.Column('effective_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('received_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('source', sa.Enum('MANUAL', 'DEVICE', 'GENERATOR', 'FHIR_API', 'PHYSIONET_REPLAY', name='observation_source'), nullable=False),
    sa.Column('entered_by_user_id', sa.UUID(), nullable=True),
    sa.Column('device_id', sa.String(length=60), nullable=True),
    sa.Column('generator_run_id', sa.UUID(), nullable=True),
    sa.Column('status', sa.Enum('FINAL', 'ENTERED_IN_ERROR', name='observation_status'), nullable=False),
    sa.Column('error_reason', sa.Text(), nullable=True),
    sa.Column('flags', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('panel_id', sa.UUID(), nullable=False),
    sa.Column('fhir_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['entered_by_user_id'], ['users.id'], ),
    sa.ForeignKeyConstraint(['generator_run_id'], ['generator_runs.id'], ),
    sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('patient_id', 'code', 'effective_at', 'source', name='uq_observations_dedupe')
    )
    op.create_index('ix_observations_patient_effective', 'observations', ['patient_id', 'effective_at'], unique=False)
    op.create_index('ix_observations_patient_name_effective', 'observations', ['patient_id', 'name', 'effective_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_observations_patient_name_effective', table_name='observations')
    op.drop_index('ix_observations_patient_effective', table_name='observations')
    op.drop_table('observations')
    op.drop_table('patient_allergies')
    op.drop_table('generator_runs')
    op.drop_table('patients')
    op.drop_table('beds')
    op.execute("DROP SEQUENCE patient_mrn_seq")
    # Postgres native enum TYPEs outlive their table (op.drop_table only
    # drops the column, not the type) - drop them explicitly or a re-upgrade
    # fails on "type already exists".
    for enum_name in (
        "observation_category",
        "observation_source",
        "observation_status",
        "allergy_severity",
        "allergy_status",
        "generator_run_status",
        "patient_status",
        "patient_sex",
    ):
        op.execute(f"DROP TYPE {enum_name}")
