from fastapi import APIRouter

from app.domains.sentinel.assets.router import router as assets_router
from app.domains.sentinel.events.router import router as events_router
from app.domains.sentinel.findings.router import router as findings_router
from app.domains.sentinel.organizations.router import router as organizations_router
from app.domains.sentinel.vulnerabilities.router import router as vulnerabilities_router


router = APIRouter(
    prefix="/sentinel/v1",
    tags=["Sentinel - V1"]
)

router.include_router(organizations_router)
router.include_router(assets_router)
router.include_router(findings_router)
router.include_router(events_router)
router.include_router(vulnerabilities_router)
