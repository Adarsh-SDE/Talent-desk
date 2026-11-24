"""Initial schema: users, jobs, candidates, stage_events, documents, chunks.

Revision ID: 0001_initial
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from app.db.models.enums import (
    CandidateStage,
    DocumentStatus,
    JobStatus,
    UserRole,
    enum_values,
)
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _enum(enum_class: type, name: str) -> postgresql.ENUM:
    return postgresql.ENUM(*enum_values(enum_class), name=name, create_type=False)


def _create_enums() -> None:
    bind = op.get_bind()
    for name, enum_class in (
        ("userrole", UserRole),
        ("jobstatus", JobStatus),
        ("candidatestage", CandidateStage),
        ("documentstatus", DocumentStatus),
    ):
        postgresql.ENUM(*enum_values(enum_class), name=name).create(bind, checkfirst=True)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    _create_enums()

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column(
            "role",
            _enum(UserRole, "userrole"),
            server_default=UserRole.VIEWER.value,
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("client_name", sa.String(200), nullable=False),
        sa.Column("location", sa.String(200), nullable=False, server_default=""),
        sa.Column("openings", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "status",
            _enum(JobStatus, "jobstatus"),
            server_default=JobStatus.OPEN.value,
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )

    op.create_table(
        "candidates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("phone", sa.String(50)),
        sa.Column("current_ctc", sa.Numeric(12, 2)),
        sa.Column("expected_ctc", sa.Numeric(12, 2)),
        sa.Column("notice_days", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "job_id",
            sa.Integer(),
            sa.ForeignKey("jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "stage",
            _enum(CandidateStage, "candidatestage"),
            server_default=CandidateStage.APPLIED.value,
            nullable=False,
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_candidates_name", "candidates", ["name"])
    op.create_index("ix_candidates_job_id_stage", "candidates", ["job_id", "stage"])
    op.execute(
        "CREATE INDEX ix_candidates_name_trgm ON candidates USING gin (name gin_trgm_ops)"
    )

    op.create_table(
        "stage_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "candidate_id",
            sa.Integer(),
            sa.ForeignKey("candidates.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("from_stage", _enum(CandidateStage, "candidatestage")),
        sa.Column("to_stage", _enum(CandidateStage, "candidatestage"), nullable=False),
        sa.Column(
            "changed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_stage_events_candidate_id", "stage_events", ["candidate_id"])
    op.execute(
        """
        CREATE FUNCTION td_stage_events_append_only() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'stage_events is append-only';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER stage_events_no_update
        BEFORE UPDATE ON stage_events
        FOR EACH ROW EXECUTE FUNCTION td_stage_events_append_only();
        """
    )
    op.execute(
        """
        CREATE TRIGGER stage_events_no_delete
        BEFORE DELETE ON stage_events
        FOR EACH ROW EXECUTE FUNCTION td_stage_events_append_only();
        """
    )

    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("stored_path", sa.String(500), nullable=False),
        sa.Column("uploaded_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "status",
            _enum(DocumentStatus, "documentstatus"),
            server_default=DocumentStatus.PENDING.value,
            nullable=False,
        ),
        sa.Column("error", sa.Text()),
        sa.Column("page_count", sa.Integer()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_documents_status", "documents", ["status"])

    op.create_table(
        "chunks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "document_id",
            sa.Integer(),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
    )
    op.create_index("ix_chunks_document_id", "chunks", ["document_id"])
    op.execute(
        "CREATE INDEX ix_chunks_embedding_hnsw ON chunks "
        "USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS stage_events_no_delete ON stage_events")
    op.execute("DROP TRIGGER IF EXISTS stage_events_no_update ON stage_events")
    op.execute("DROP FUNCTION IF EXISTS td_stage_events_append_only()")
    op.drop_table("chunks")
    op.drop_table("documents")
    op.drop_table("stage_events")
    op.drop_table("candidates")
    op.drop_table("jobs")
    op.drop_table("users")
    for name in ("documentstatus", "candidatestage", "jobstatus", "userrole"):
        postgresql.ENUM(name=name).drop(op.get_bind(), checkfirst=True)
