from fastapi import APIRouter, Depends
from sqlalchemy.engine import Connection

from app.db.connection import get_db
from app.domains.sentinel.events import service
from app.domains.sentinel.events.schemas import SecurityEventCreate

router = APIRouter(
    prefix="/events",
    tags=["Sentinel - Events"],
)


@router.post("")
def post_security_event(payload: SecurityEventCreate, db: Connection = Depends(get_db)):
    return service.create_security_event(db, payload.model_dump())
