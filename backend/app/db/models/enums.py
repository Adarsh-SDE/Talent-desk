from enum import StrEnum
from typing import Any

from sqlalchemy import Enum as SAEnum


def enum_values(enum_type: Any) -> list[str]:
    """Persist enum values (e.g. 'On hold') rather than Python member names."""
    return [member.value for member in enum_type]


class UserRole(StrEnum):
    RECRUITER = "recruiter"
    VIEWER = "viewer"


class JobStatus(StrEnum):
    OPEN = "Open"
    ON_HOLD = "On hold"
    CLOSED = "Closed"


class CandidateStage(StrEnum):
    APPLIED = "Applied"
    SCREENED = "Screened"
    INTERVIEWED = "Interviewed"
    SELECTED = "Selected"
    JOINED = "Joined"
    REJECTED = "Rejected"


class DocumentStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


# Single shared SQLAlchemy enum type per Python enum, used by models and migrations.
user_role_db = SAEnum(UserRole, name="userrole", values_callable=enum_values)
job_status_db = SAEnum(JobStatus, name="jobstatus", values_callable=enum_values)
candidate_stage_db = SAEnum(CandidateStage, name="candidatestage", values_callable=enum_values)
document_status_db = SAEnum(DocumentStatus, name="documentstatus", values_callable=enum_values)
