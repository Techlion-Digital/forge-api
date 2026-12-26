from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.engine import Connection
from app.db.connection import get_db

router = APIRouter(
    prefix="/organizations",
    tags=["Sentinel - Organizations"]
)

@router.get("")
def get_organizations(db: Connection = Depends(get_db)):
    query = text("""
        SELECT id, name
        FROM organizations
        ORDER BY id ASC
    """)

    result = db.execute(query)

    organizations = []

    for row in result:
        organizations.append({
            "id": row.id,
            "name": row.name
        })

    return organizations



@router.get("/{organization_id}")
def get_organization(organization_id: int):
    return {"message": "Organization"}

