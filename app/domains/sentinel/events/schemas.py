from pydantic import BaseModel


class SecurityEventCreate(BaseModel):
    asset_id: int
    event_type: str = "scan"
    event_severity: str = "Low"
    event_description: str | None = None
