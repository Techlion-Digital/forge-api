from fastapi import APIRouter

from app.domains.sentinel.organizations.routes import router as organizations_router
from app.domains.sentinel.assets.routes import router as assets_router
from app.domains.sentinel.findings.routes import router as findings_router

router = APIRouter(
    prefix="/sentinel/v1",
    tags=["Sentinel - V1"]    
)

router.include_router(organizations_router)
router.include_router(assets_router)
router.include_router(findings_router)