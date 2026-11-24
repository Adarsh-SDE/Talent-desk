from enum import StrEnum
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


