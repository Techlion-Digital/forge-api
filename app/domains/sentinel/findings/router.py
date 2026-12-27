from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Connection

from app.db.connection import get_db
from app.domains.sentinel.findings import service
from app.domains.sentinel.findings.schemas import FindingCreate, FindingUpdate

router = APIRouter(
    prefix="/findings",
    tags=["Sentinel - Findings"],
)


@router.get("")
def get_findings(
    status: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Connection = Depends(get_db),
):
    return service.list_findings(db, status, limit)


@router.post("")
def post_finding(payload: FindingCreate, db: Connection = Depends(get_db)):
    return service.create_finding(db, payload.model_dump())


@router.patch("/{finding_id}")
def patch_finding(finding_id: int, payload: FindingUpdate, db: Connection = Depends(get_db)):
    return service.update_finding(db, finding_id, payload.model_dump(exclude_none=True))


@router.delete("/{finding_id}")
def delete_finding(finding_id: int, db: Connection = Depends(get_db)):
    return service.delete_finding(db, finding_id)
