from pydantic import BaseModel


class AssetCreate(BaseModel):
    organization_id: int
    name: str
    hostname: str
    security_status: str = "healthy"


class AssetUpdate(BaseModel):
    security_status: str
