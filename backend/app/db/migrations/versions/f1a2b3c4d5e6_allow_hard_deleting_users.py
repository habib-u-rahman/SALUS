"""allow hard-deleting users: cascade/null out dependent rows

Revision ID: f1a2b3c4d5e6
Revises: 68ef7ced2a55
Create Date: 2026-12-13 00:00:00.000000

Lets an admin permanently delete a User row without hitting a foreign-key
violation. Every other table that points at users.id falls into one of two
buckets:

- Rows that only exist to record who did something to someone else's data
  (who recorded an observation, who prescribed/added a medication, who
  reviewed a staff application, who acknowledged an alert, ...): the data
  itself is clinically/operationally important and must survive the user
  being deleted, so these columns become nullable (if they weren't
  already) with ON DELETE SET NULL.
- Rows that only make sense *because* that user exists (a notification
  addressed to them, a family-link they own): there is nothing useful left
  once the user is gone, so these get ON DELETE CASCADE.
"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'f1a2b3c4d5e6'
down_revision: Union[str, Sequence[str], None] = '68ef7ced2a55'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (table, column) -> already nullable before this migration
SET_NULL_ALREADY_NULLABLE = [
    ('patient_allergies', 'recorded_by'),
    ('observations', 'entered_by_user_id'),
    ('medications', 'prescriber_user_id'),
    ('audit_logs', 'actor_user_id'),
    ('settings', 'updated_by'),
    ('staff_profiles', 'reviewed_by'),
    ('patients', 'attending_doctor_id'),
    ('patients', 'user_id'),
    ('alerts', 'acknowledged_by'),
    ('alerts', 'escalated_by'),
    ('alerts', 'resolved_by'),
    ('family_links', 'removed_by'),
    ('scheduled_doses', 'logged_by_user_id'),
]

# (table, column) -> currently NOT NULL; made nullable so it can be SET NULL
SET_NULL_NEEDS_NULLABLE = [
    ('generator_runs', 'started_by'),
    ('medications', 'added_by_user_id'),
    ('reminders', 'created_by'),
    ('medicine_scans', 'uploaded_by'),
]

# (table, column) -> delete the row along with the user
CASCADE = [
    ('notifications', 'user_id'),
    ('family_links', 'owner_user_id'),
]


def upgrade() -> None:
    for table, column in SET_NULL_ALREADY_NULLABLE:
        op.drop_constraint(f'{table}_{column}_fkey', table, type_='foreignkey')
        op.create_foreign_key(
            f'{table}_{column}_fkey', table, 'users', [column], ['id'], ondelete='SET NULL'
        )

    for table, column in SET_NULL_NEEDS_NULLABLE:
        op.drop_constraint(f'{table}_{column}_fkey', table, type_='foreignkey')
        op.alter_column(table, column, nullable=True)
        op.create_foreign_key(
            f'{table}_{column}_fkey', table, 'users', [column], ['id'], ondelete='SET NULL'
        )

    for table, column in CASCADE:
        op.drop_constraint(f'{table}_{column}_fkey', table, type_='foreignkey')
        op.create_foreign_key(
            f'{table}_{column}_fkey', table, 'users', [column], ['id'], ondelete='CASCADE'
        )


def downgrade() -> None:
    for table, column in CASCADE:
        op.drop_constraint(f'{table}_{column}_fkey', table, type_='foreignkey')
        op.create_foreign_key(f'{table}_{column}_fkey', table, 'users', [column], ['id'])

    for table, column in SET_NULL_NEEDS_NULLABLE:
        op.drop_constraint(f'{table}_{column}_fkey', table, type_='foreignkey')
        op.alter_column(table, column, nullable=False)
        op.create_foreign_key(f'{table}_{column}_fkey', table, 'users', [column], ['id'])

    for table, column in SET_NULL_ALREADY_NULLABLE:
        op.drop_constraint(f'{table}_{column}_fkey', table, type_='foreignkey')
        op.create_foreign_key(f'{table}_{column}_fkey', table, 'users', [column], ['id'])
