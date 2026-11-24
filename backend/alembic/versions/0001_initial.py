"""Create initial TalentDesk schema."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ENUM
from pgvector.sqlalchemy import Vector

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    user_role = ENUM("recruiter", "viewer", name="user_role", create_type=False)
    job_status = ENUM("Open", "On hold", "Closed", name="job_status", create_type=False)
    candidate_stage = ENUM("Applied", "Screened", "Interviewed", "Selected", "Joined", "Rejected", name="candidate_stage", create_type=False)
    document_status = ENUM("pending", "processing", "ready", "failed", name="document_status", create_type=False)
    for enum_type in (user_role, job_status, candidate_stage, document_status):
        enum_type.create(op.get_bind(), checkfirst=True)
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("email", sa.String(320), nullable=False, unique=True), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("role", user_role, nullable=False))
    op.create_index("ix_users_email", "users", ["email"])
    op.create_table("jobs", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(200), nullable=False), sa.Column("client_name", sa.String(200), nullable=False), sa.Column("location", sa.String(200), nullable=False), sa.Column("openings", sa.Integer(), nullable=False), sa.Column("status", job_status, nullable=False, server_default="Open"), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("candidates", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("email", sa.String(320), nullable=False, unique=True), sa.Column("phone", sa.String(40)), sa.Column("current_ctc", sa.Numeric(12, 2)), sa.Column("expected_ctc", sa.Numeric(12, 2)), sa.Column("notice_days", sa.Integer(), nullable=False), sa.Column("job_id", sa.Integer(), sa.ForeignKey("jobs.id"), nullable=False), sa.Column("stage", candidate_stage, nullable=False, server_default="Applied"), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_candidates_job_stage", "candidates", ["job_id", "stage"])
    op.execute("CREATE INDEX ix_candidates_name_trgm ON candidates USING gin (name gin_trgm_ops)")
    op.create_table("stage_events", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("candidate_id", sa.Integer(), sa.ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False), sa.Column("from_stage", candidate_stage, nullable=False), sa.Column("to_stage", candidate_stage, nullable=False), sa.Column("changed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.execute("CREATE FUNCTION prevent_stage_event_mutation() RETURNS trigger AS $$ BEGIN RAISE EXCEPTION 'stage_events is append-only'; END; $$ LANGUAGE plpgsql")
    op.execute("CREATE TRIGGER stage_events_append_only BEFORE UPDATE OR DELETE ON stage_events FOR EACH ROW EXECUTE FUNCTION prevent_stage_event_mutation()")
    op.create_table("documents", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("filename", sa.String(255), nullable=False), sa.Column("stored_path", sa.Text(), nullable=False), sa.Column("uploaded_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False), sa.Column("status", document_status, nullable=False, server_default="pending"), sa.Column("error", sa.Text()), sa.Column("page_count", sa.Integer()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("chunks", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False), sa.Column("page", sa.Integer(), nullable=False), sa.Column("chunk_index", sa.Integer(), nullable=False), sa.Column("content", sa.Text(), nullable=False), sa.Column("embedding", Vector(384), nullable=False))
    op.execute("CREATE INDEX ix_chunks_embedding_hnsw ON chunks USING hnsw (embedding vector_cosine_ops)")
    op.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO talentdesk_ro")


def downgrade() -> None:
    op.drop_index("ix_chunks_embedding_hnsw", table_name="chunks")
    op.drop_table("chunks")
    op.drop_table("documents")
    op.execute("DROP TRIGGER stage_events_append_only ON stage_events")
    op.execute("DROP FUNCTION prevent_stage_event_mutation()")
    op.drop_table("stage_events")
    op.execute("DROP INDEX ix_candidates_name_trgm")
    op.drop_index("ix_candidates_job_stage", table_name="candidates")
    op.drop_table("candidates")
    op.drop_table("jobs")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
    for enum_name in ("document_status", "candidate_stage", "job_status", "user_role"):
        sa.Enum(name=enum_name).drop(op.get_bind(), checkfirst=True)

