from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Connection

from app.db.connection import get_db
from app.domains.sentinel.vulnerabilities import service

router = APIRouter(
    prefix="/vulnerabilities",
    tags=["Sentinel - Vulnerabilities"],
)


@router.get("/security-posture")
def get_security_posture(
    days: int = Query(90, ge=7, le=365),
    db: Connection = Depends(get_db),
):
    return service.get_security_posture(db, days)


@router.get("/findings-by-severity")
def get_findings_by_severity(
    include: str | None = None,
    db: Connection = Depends(get_db),
):
    if include == "active":
        return service.get_active_vulnerabilities(db)
    return service.get_findings_by_severity(db)


@router.get("/discovery-vs-remediation")
def get_discovery_vs_remediation(
    days: int = Query(90, ge=7, le=365),
    db: Connection = Depends(get_db),
):
    return service.get_discovery_vs_remediation(db, days)


@router.get("/organizations-by-exposure")
def get_organizations_by_exposure(
    days: int | None = Query(None, ge=7, le=365),
    series: str | None = None,
    db: Connection = Depends(get_db),
):
    if series == "created":
        return service.get_exposure(db, days)
    return service.get_organizations_by_exposure(db)


@router.get("/aging")
def get_vulnerability_aging(db: Connection = Depends(get_db)):
    return service.get_vulnerability_aging(db)


@router.get("/exposure")
def get_exposure(
    days: int | None = Query(None, ge=7, le=365),
    db: Connection = Depends(get_db),
):
    return service.get_exposure(db, days)


@router.get("/active")
def get_active_vulnerabilities(db: Connection = Depends(get_db)):
    return service.get_active_vulnerabilities(db)
