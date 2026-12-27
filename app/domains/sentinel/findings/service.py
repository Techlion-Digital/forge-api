from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection

SEVERITY_LABELS = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
}
STATUS_LABELS = {
    "open": "Open",
    "in progress": "In Progress",
    "in_progress": "In Progress",
    "resolved": "Resolved",
}

FINDING_COLUMNS = """
    id, asset_id, finding_type, finding_severity, finding_description,
    finding_status, finding_created_at, finding_updated_at, finding_resolved_at
"""


def normalize_severity(value: str) -> str:
    key = str(value).strip().lower()
    if key not in SEVERITY_LABELS:
        raise HTTPException(status_code=400, detail="Invalid severity")
    return SEVERITY_LABELS[key]


def normalize_status(value: str) -> str:
    key = str(value).strip().lower()
    if key not in STATUS_LABELS:
        raise HTTPException(status_code=400, detail="Invalid finding status")
    return STATUS_LABELS[key]


def _isoformat(value):
    return value.isoformat() if value is not None else None


def finding_payload(row) -> dict:
    return {
        "id": row["id"],
        "asset_id": row["asset_id"],
        "finding_type": row["finding_type"],
        "finding_severity": row["finding_severity"],
        "finding_description": row["finding_description"],
        "finding_status": row["finding_status"],
        "finding_created_at": _isoformat(row["finding_created_at"]),
        "finding_updated_at": _isoformat(row["finding_updated_at"]),
        "finding_resolved_at": _isoformat(row["finding_resolved_at"]),
    }


def list_findings(db: Connection, status: str | None = None, limit: int = 50) -> list[dict]:
    limit = max(1, min(limit, 200))
    if status:
        query = text(f"""
            SELECT {FINDING_COLUMNS}
            FROM findings
            WHERE finding_status = :status
            ORDER BY id DESC
            LIMIT :limit
        """)
        rows = db.execute(query, {"status": normalize_status(status), "limit": limit}).mappings().all()
    else:
        query = text(f"""
            SELECT {FINDING_COLUMNS}
            FROM findings
            ORDER BY id DESC
            LIMIT :limit
        """)
        rows = db.execute(query, {"limit": limit}).mappings().all()
    return [finding_payload(row) for row in rows]


def create_finding(db: Connection, payload: dict) -> dict:
    asset = db.execute(
        text("SELECT id FROM assets WHERE id = :asset_id"),
        {"asset_id": payload["asset_id"]},
    ).mappings().first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    status = normalize_status(payload.get("finding_status") or "Open")
    resolved_at_sql = "NOW()" if status == "Resolved" else "NULL"
    row = db.execute(
        text(f"""
            INSERT INTO findings (
                asset_id, finding_type, finding_severity, finding_description,
                finding_status, finding_resolved_at
            )
            VALUES (
                :asset_id, :finding_type, :finding_severity, :finding_description,
                :finding_status, {resolved_at_sql}
            )
            RETURNING {FINDING_COLUMNS}
        """),
        {
            "asset_id": payload["asset_id"],
            "finding_type": payload.get("finding_type") or "Vulnerability",
            "finding_severity": normalize_severity(payload["finding_severity"]),
            "finding_description": payload.get("finding_description"),
            "finding_status": status,
        },
    ).mappings().first()
    db.commit()
    return finding_payload(row)


def delete_finding(db: Connection, finding_id: int) -> dict:
    row = db.execute(
        text(f"""
            DELETE FROM findings
            WHERE id = :finding_id
            RETURNING {FINDING_COLUMNS}
        """),
        {"finding_id": finding_id},
    ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Finding not found")
    db.commit()
    return finding_payload(row)


def update_finding(db: Connection, finding_id: int, payload: dict) -> dict:
    current = db.execute(
        text(f"""
            SELECT {FINDING_COLUMNS}
            FROM findings
            WHERE id = :finding_id
        """),
        {"finding_id": finding_id},
    ).mappings().first()
    if not current:
        raise HTTPException(status_code=404, detail="Finding not found")

    severity = (
        normalize_severity(payload["finding_severity"])
        if payload.get("finding_severity")
        else current["finding_severity"]
    )
    status = (
        normalize_status(payload["finding_status"])
        if payload.get("finding_status")
        else current["finding_status"]
    )

    resolved_at_sql = (
        "COALESCE(finding_resolved_at, NOW())" if status == "Resolved" else "NULL"
    )
    row = db.execute(
        text(f"""
            UPDATE findings
            SET finding_severity = :finding_severity,
                finding_status = :finding_status,
                finding_updated_at = NOW(),
                finding_resolved_at = {resolved_at_sql}
            WHERE id = :finding_id
            RETURNING {FINDING_COLUMNS}
        """),
        {
            "finding_id": finding_id,
            "finding_severity": severity,
            "finding_status": status,
        },
    ).mappings().first()
    db.commit()
    return finding_payload(row)
