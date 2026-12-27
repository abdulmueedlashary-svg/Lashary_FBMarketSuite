"""
Automation Job Data Model
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, Optional


class JobStatus(Enum):
    QUEUED = "queued"
    STARTING = "starting"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class AutomationJob:
    """Represents an execution job instance."""
    job_id: str
    job_type: str  # "vehicle_listing", "property_listing", "like_comment", "scraping", "get_cookies"
    account_id: str
    status: JobStatus = JobStatus.QUEUED
    progress_percent: int = 0
    message: str = "Queued"
    parameters: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: Optional[str] = None
    error_details: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "job_type": self.job_type,
            "account_id": self.account_id,
            "status": self.status.value,
            "progress_percent": self.progress_percent,
            "message": self.message,
            "parameters": self.parameters,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "error_details": self.error_details,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AutomationJob":
        status_val = JobStatus(data.get("status", "queued"))
        return cls(
            job_id=data.get("job_id", ""),
            job_type=data.get("job_type", "listing"),
            account_id=data.get("account_id", ""),
            status=status_val,
            progress_percent=data.get("progress_percent", 0),
            message=data.get("message", ""),
            parameters=data.get("parameters", {}),
            created_at=data.get("created_at", datetime.now(timezone.utc).isoformat()),
            completed_at=data.get("completed_at"),
            error_details=data.get("error_details"),
        )
