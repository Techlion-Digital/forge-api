from fastapi import APIRouter

from app.domains.sentinel.organizations.router import router as organizations_router
from app.domains.sentinel.vulnerabilities.router import router as vulnerabilities_router


router = APIRouter(
    prefix="/sentinel/v1",
    tags=["Sentinel - V1"]
)

router.include_router(organizations_router)
router.include_router(vulnerabilities_router)
