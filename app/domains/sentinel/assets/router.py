from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Connection

from app.db.connection import get_db
from app.domains.sentinel.assets import service
from app.domains.sentinel.assets.schemas import AssetCreate, AssetUpdate

router = APIRouter(
    prefix="/assets",
    tags=["Sentinel - Assets"],
)


@router.get("")
def get_assets(
    limit: int = Query(100, ge=1, le=300),
    db: Connection = Depends(get_db),
):
    return service.list_assets(db, limit)


@router.post("")
def post_asset(payload: AssetCreate, db: Connection = Depends(get_db)):
    return service.create_asset(db, payload.model_dump())


@router.patch("/{asset_id}")
def patch_asset(asset_id: int, payload: AssetUpdate, db: Connection = Depends(get_db)):
    return service.update_asset(db, asset_id, payload.model_dump())
