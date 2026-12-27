from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.domains.sentinel.findings.service import normalize_severity


def create_security_event(db: Connection, payload: dict) -> dict:
    asset = db.execute(
        text("SELECT id FROM assets WHERE id = :asset_id"),
        {"asset_id": payload["asset_id"]},
    ).mappings().first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    row = db.execute(
        text("""
            INSERT INTO security_events (
                asset_id, event_type, event_severity, event_description
            )
            VALUES (
                :asset_id, :event_type, :event_severity, :event_description
            )
            RETURNING id, asset_id, event_type, event_severity, event_description, created_at
        """),
        {
            "asset_id": payload["asset_id"],
            "event_type": payload.get("event_type") or "scan",
            "event_severity": normalize_severity(payload.get("event_severity") or "Low"),
            "event_description": payload.get("event_description"),
        },
    ).mappings().first()
    db.commit()
    return {
        "id": row["id"],
        "asset_id": row["asset_id"],
        "event_type": row["event_type"],
        "event_severity": row["event_severity"],
        "event_description": row["event_description"],
        "created_at": row["created_at"].isoformat(),
    }
