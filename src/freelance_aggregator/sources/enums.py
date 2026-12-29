from enum import StrEnum


class SourceType(StrEnum):
    SYNTHETIC = "synthetic"
    API = "api"
    HTML = "html"
    RSS = "rss"
    TELEGRAM = "telegram"


class SourcePermissionStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class SourceRunStatus(StrEnum):
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
