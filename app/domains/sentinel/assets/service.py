from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection

ASSET_STATUSES = {"healthy", "monitoring", "at_risk", "compromised"}


def asset_payload(row) -> dict:
    return {
        "id": row["id"],
        "organization_id": row["organization_id"],
        "name": row["name"],
        "hostname": row["hostname"],
        "security_status": row["security_status"],
    }


def list_assets(db: Connection, limit: int = 100) -> list[dict]:
    limit = max(1, min(limit, 300))
    rows = db.execute(
        text("""
            SELECT id, organization_id, name, hostname, security_status
            FROM assets
            ORDER BY id DESC
            LIMIT :limit
        """),
        {"limit": limit},
    ).mappings().all()
    return [asset_payload(row) for row in rows]


def create_asset(db: Connection, payload: dict) -> dict:
    organization = db.execute(
        text("SELECT id FROM organizations WHERE id = :organization_id"),
        {"organization_id": payload["organization_id"]},
    ).mappings().first()
    if not organization:
        raise HTTPException(status_code=404, detail="Organization not found")

    status = str(payload.get("security_status") or "healthy").strip().lower()
    if status not in ASSET_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid asset security status")

    row = db.execute(
        text("""
            INSERT INTO assets (organization_id, name, hostname, security_status)
            VALUES (:organization_id, :name, :hostname, :security_status)
            RETURNING id, organization_id, name, hostname, security_status
        """),
        {
            "organization_id": payload["organization_id"],
            "name": payload["name"],
            "hostname": payload["hostname"],
            "security_status": status,
        },
    ).mappings().first()
    db.commit()
    return asset_payload(row)


def update_asset(db: Connection, asset_id: int, payload: dict) -> dict:
    current = db.execute(
        text("""
            SELECT id, organization_id, name, hostname, security_status
            FROM assets
            WHERE id = :asset_id
        """),
        {"asset_id": asset_id},
    ).mappings().first()
    if not current:
        raise HTTPException(status_code=404, detail="Asset not found")

    status = str(payload.get("security_status") or current["security_status"]).strip().lower()
    if status not in ASSET_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid asset security status")

    row = db.execute(
        text("""
            UPDATE assets
            SET security_status = :security_status,
                updated_at = NOW()
            WHERE id = :asset_id
            RETURNING id, organization_id, name, hostname, security_status
        """),
        {"asset_id": asset_id, "security_status": status},
    ).mappings().first()
    db.commit()
    return asset_payload(row)
