from fastapi import APIRouter

from app.domains.sentinel.organizations.router import router as organizations_router
from app.domains.sentinel.assets.router import router as assets_router
from app.domains.sentinel.findings.router import router as findings_router

router = APIRouter(
    prefix="/sentinel/v1",
    tags=["Sentinel - V1"]    
)

router.include_router(organizations_router)
router.include_router(assets_router)
router.include_router(findings_router)