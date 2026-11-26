"""Keep immutable stage events when a candidate is deleted.

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002_preserve_stage_history"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Stage events are an append-only audit log. A cascading FK made candidate
    # deletion try to delete those rows, which the append-only trigger rejects.
    op.drop_constraint(
        "fk_stage_events_candidate_id_candidates", "stage_events", type_="foreignkey"
    )


def downgrade() -> None:
    op.create_foreign_key(
        "fk_stage_events_candidate_id_candidates",
        "stage_events",
        "candidates",
        ["candidate_id"],
        ["id"],
        ondelete="CASCADE",
    )
