from datetime import date, datetime, timedelta
from statistics import median

from sqlalchemy import text
from sqlalchemy.engine import Connection

SEVERITIES = ("critical", "high", "medium", "low")
UNRESOLVED_STATUSES = ("Open", "In Progress")
SLA_DAYS = {
    "critical": 7,
    "high": 30,
    "medium": 90,
    "low": 180,
}
AGING_BUCKETS = (
    ("0-7", "0–7 days", 0, 7),
    ("8-30", "8–30 days", 8, 30),
    ("31-90", "31–90 days", 31, 90),
    ("91+", "91+ days", 91, None),
)


def _as_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.fromisoformat(str(value)).date()


def _severity_key(value: str) -> str:
    return str(value).strip().lower()


def _empty_severity_counts() -> dict[str, int]:
    return {severity: 0 for severity in SEVERITIES}


def _clamp_days(days: int) -> int:
    return max(7, min(days, 365))


def _week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _fetch_findings(db: Connection):
    query = text("""
        SELECT
            f.id,
            f.finding_severity,
            f.finding_status,
            f.finding_created_at,
            f.finding_updated_at,
            f.finding_resolved_at,
            a.organization_id,
            o.name AS organization_name
        FROM findings f
        JOIN assets a ON a.id = f.asset_id
        JOIN organizations o ON o.id = a.organization_id
        ORDER BY f.id ASC
    """)
    return db.execute(query).mappings().all()


def get_security_posture(db: Connection, days: int = 90) -> dict:
    days = _clamp_days(days)
    findings = _fetch_findings(db)
    end = date.today()
    start = end - timedelta(days=days - 1)
    series = []

    cursor = start
    while cursor <= end:
        counts = _empty_severity_counts()
        for finding in findings:
            created = _as_date(finding["finding_created_at"])
            if created > cursor:
                continue

            resolved_at = finding["finding_resolved_at"]
            if resolved_at is not None and _as_date(resolved_at) <= cursor:
                continue

            severity = _severity_key(finding["finding_severity"])
            if severity in counts:
                counts[severity] += 1

        series.append({"date": cursor.isoformat(), **counts})
        cursor += timedelta(days=1)

    latest = series[-1] if series else {"date": end.isoformat(), **_empty_severity_counts()}
    return {
        "days": days,
        "series": series,
        "current": {
            "critical": latest["critical"],
            "high": latest["high"],
            "medium": latest["medium"],
            "low": latest["low"],
            "total": sum(latest[severity] for severity in SEVERITIES),
        },
    }


def get_findings_by_severity(db: Connection) -> dict:
    query = text("""
        SELECT finding_severity, COUNT(*) AS count
        FROM findings
        WHERE finding_status IN ('Open', 'In Progress')
        GROUP BY finding_severity
    """)
    rows = db.execute(query).mappings().all()
    counts = _empty_severity_counts()

    for row in rows:
        severity = _severity_key(row["finding_severity"])
        if severity in counts:
            counts[severity] = int(row["count"])

    total = sum(counts.values())
    items = []
    for severity in SEVERITIES:
        count = counts[severity]
        percentage = round((count / total) * 100, 1) if total else 0.0
        items.append({
            "severity": severity,
            "name": severity.capitalize(),
            "count": count,
            "percentage": percentage,
        })

    return {"total": total, "items": items}


def get_discovery_vs_remediation(db: Connection, days: int = 90) -> dict:
    days = _clamp_days(days)
    findings = _fetch_findings(db)
    end = date.today()
    start = end - timedelta(days=days - 1)

    periods: dict[date, dict[str, int]] = {}
    cursor = _week_start(start)
    last_week = _week_start(end)
    while cursor <= last_week:
        periods[cursor] = {"discovered": 0, "remediated": 0}
        cursor += timedelta(days=7)

    discovered_total = 0
    remediated_total = 0

    for finding in findings:
        created = _as_date(finding["finding_created_at"])
        if start <= created <= end:
            week = _week_start(created)
            if week in periods:
                periods[week]["discovered"] += 1
                discovered_total += 1

        if finding["finding_resolved_at"] is not None:
            resolved_on = _as_date(finding["finding_resolved_at"])
            if start <= resolved_on <= end:
                week = _week_start(resolved_on)
                if week in periods:
                    periods[week]["remediated"] += 1
                    remediated_total += 1

    series = [
        {
            "period": week.isoformat(),
            "discovered": values["discovered"],
            "remediated": values["remediated"],
        }
        for week, values in periods.items()
    ]

    return {
        "days": days,
        "series": series,
        "totals": {
            "discovered": discovered_total,
            "remediated": remediated_total,
            "net": discovered_total - remediated_total,
        },
    }


def get_organizations_by_exposure(db: Connection) -> dict:
    query = text("""
        SELECT
            o.id,
            o.name,
            f.finding_severity,
            COUNT(*) AS count
        FROM organizations o
        LEFT JOIN assets a ON a.organization_id = o.id
        LEFT JOIN findings f
            ON f.asset_id = a.id
            AND f.finding_status IN ('Open', 'In Progress')
        GROUP BY o.id, o.name, f.finding_severity
        ORDER BY o.id ASC
    """)
    rows = db.execute(query).mappings().all()
    organizations: dict[int, dict] = {}

    for row in rows:
        org_id = int(row["id"])
        organization = organizations.setdefault(org_id, {
            "id": org_id,
            "name": row["name"],
            **_empty_severity_counts(),
            "total": 0,
        })
        if row["finding_severity"] is None:
            continue
        severity = _severity_key(row["finding_severity"])
        if severity in SEVERITIES:
            count = int(row["count"])
            organization[severity] += count
            organization["total"] += count

    ranked = sorted(organizations.values(), key=lambda item: item["total"], reverse=True)
    return {"organizations": ranked}


def get_exposure(db: Connection, days: int | None = None) -> dict:
    findings = _fetch_findings(db)
    end = date.today()
    if days is None:
        created_dates = [_as_date(finding["finding_created_at"]) for finding in findings]
        start = min(created_dates) if created_dates else end
        range_days = (end - start).days + 1
    else:
        range_days = _clamp_days(days)
        start = end - timedelta(days=range_days - 1)

    counts: dict[date, dict[str, int]] = {}
    cursor = start
    while cursor <= end:
        counts[cursor] = _empty_severity_counts()
        cursor += timedelta(days=1)

    for finding in findings:
        created = _as_date(finding["finding_created_at"])
        if created < start or created > end:
            continue
        severity = _severity_key(finding["finding_severity"])
        if severity in counts[created]:
            counts[created][severity] += 1

    series = [
        {"date": day.isoformat(), **values}
        for day, values in counts.items()
    ]
    return {"days": range_days, "series": series}


def get_active_vulnerabilities(db: Connection) -> dict:
    query = text("""
        SELECT
            f.id,
            f.finding_type,
            f.finding_description,
            f.finding_severity,
            f.finding_status,
            f.finding_created_at
        FROM findings f
        WHERE f.finding_status IN ('Open', 'In Progress')
        ORDER BY f.finding_created_at DESC, f.id DESC
    """)
    rows = db.execute(query).mappings().all()
    items = []
    for row in rows:
        description = (row["finding_description"] or "").strip()
        items.append({
            "id": row["id"],
            "name": description or row["finding_type"],
            "severity": _severity_key(row["finding_severity"]),
            "status": row["finding_status"],
            "createdAt": row["finding_created_at"].isoformat()
            if hasattr(row["finding_created_at"], "isoformat")
            else str(row["finding_created_at"]),
        })
    return {"total": len(items), "items": items}


def get_vulnerability_aging(db: Connection) -> dict:
    findings = _fetch_findings(db)
    today = date.today()
    buckets = []
    ages: list[int] = []
    sla_breaches = 0
    unresolved = 0

    bucket_counts = {
        key: {**_empty_severity_counts(), "count": 0, "slaBreaches": 0}
        for key, _, _, _ in AGING_BUCKETS
    }

    for finding in findings:
        if finding["finding_status"] not in UNRESOLVED_STATUSES:
            continue

        unresolved += 1
        created = _as_date(finding["finding_created_at"])
        age_days = max((today - created).days, 0)
        ages.append(age_days)
        severity = _severity_key(finding["finding_severity"])
        breached = age_days > SLA_DAYS.get(severity, 180)
        if breached:
            sla_breaches += 1

        for key, _, minimum, maximum in AGING_BUCKETS:
            if age_days >= minimum and (maximum is None or age_days <= maximum):
                bucket_counts[key]["count"] += 1
                if severity in SEVERITIES:
                    bucket_counts[key][severity] += 1
                if breached:
                    bucket_counts[key]["slaBreaches"] += 1
                break

    for key, label, _, _ in AGING_BUCKETS:
        buckets.append({
            "bucket": key,
            "label": label,
            **bucket_counts[key],
        })

    average_age = round(sum(ages) / len(ages), 1) if ages else 0.0
    median_age = float(median(ages)) if ages else 0.0

    return {
        "unresolved": unresolved,
        "slaBreaches": sla_breaches,
        "averageAgeDays": average_age,
        "medianAgeDays": median_age,
        "slaDays": SLA_DAYS,
        "buckets": buckets,
    }
