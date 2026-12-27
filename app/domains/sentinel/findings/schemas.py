from pydantic import BaseModel


class FindingCreate(BaseModel):
    asset_id: int
    finding_severity: str
    finding_type: str = "Vulnerability"
    finding_description: str | None = None
    finding_status: str = "Open"


class FindingUpdate(BaseModel):
    finding_severity: str | None = None
    finding_status: str | None = None
