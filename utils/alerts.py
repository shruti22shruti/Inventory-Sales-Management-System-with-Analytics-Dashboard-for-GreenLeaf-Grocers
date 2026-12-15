import smtplib
from datetime import date, timedelta
from email.message import EmailMessage
from database.db import get_db


def get_low_stock_alerts(db_conn=None) -> list[dict]:
    """Return products whose stock_qty is at or below reorder_level."""
    conn = db_conn or get_db()
    rows = conn.execute(
        """
        SELECT p.product_id, p.name, p.barcode, p.category, p.unit_price,
               p.stock_qty, p.reorder_level, p.expiry_date,
               COALESCE(s.name, 'Unassigned') AS supplier_name,
               COALESCE(s.email, '') AS supplier_email
        FROM products p
        LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
        WHERE p.stock_qty <= p.reorder_level
        ORDER BY (p.stock_qty - p.reorder_level) ASC, p.stock_qty ASC, p.name ASC
        """
    ).fetchall()

    alerts = []
    for r in rows:
        item = dict(r)
        item["severity"] = "out_of_stock" if item["stock_qty"] == 0 else "low_stock"
        item["suggested_reorder_qty"] = max(item["reorder_level"] * 2 - item["stock_qty"], 10)
        alerts.append(item)
    return alerts


def get_expiry_alerts(days: int = 15, db_conn=None) -> list[dict]:
    """Return products already expired or expiring within `days` days."""
    conn = db_conn or get_db()
    today = date.today()
    cutoff = (today + timedelta(days=days)).isoformat()

    rows = conn.execute(
        """
        SELECT p.product_id, p.name, p.category, p.unit_price,
               p.stock_qty, p.expiry_date,
               COALESCE(s.name, 'Unassigned') AS supplier_name
        FROM products p
        LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
        WHERE date(p.expiry_date) <= date(?)
          AND p.stock_qty > 0
        ORDER BY date(p.expiry_date) ASC, p.name ASC
        """,
        (cutoff,),
    ).fetchall()

    alerts = []
    for r in rows:
        item = dict(r)
        exp_date = date.fromisoformat(item["expiry_date"])
        days_left = (exp_date - today).days
        item["days_remaining"] = days_left
        item["status"] = "expired" if days_left < 0 else "expiring_soon"
        item["at_risk_value"] = round(item["stock_qty"] * item["unit_price"], 2)
        alerts.append(item)
    return alerts


def get_alert_summary(days: int = 15, db_conn=None) -> dict:
    """Return counts and lists for low-stock and expiry alerts."""
    low_stock = get_low_stock_alerts(db_conn=db_conn)
    expiry = get_expiry_alerts(days=days, db_conn=db_conn)
    return {
        "low_stock": low_stock,
        "low_stock_count": len(low_stock),
        "expiry": expiry,
        "expiry_count": len(expiry),
        "expired_count": sum(1 for e in expiry if e["status"] == "expired"),
        "expiring_soon_count": sum(1 for e in expiry if e["status"] == "expiring_soon"),
    }


def send_low_stock_email_alert(app_config: dict, low_stock_items: list[dict]) -> dict:
    """
    Send a low-stock digest email when SMTP is configured.
    If SMTP_HOST is not configured, returns a dry-run preview so the app
    remains functional without external mail credentials.
    """
    if not low_stock_items:
        return {"sent": False, "mode": "skipped", "message": "No low-stock items to report."}

    recipient = app_config.get("ALERT_RECIPIENT_EMAIL", "owner@greenleafgrocers.local")
    lines = [
        f"GreenLeaf Grocers Low-Stock Alert ({date.today().isoformat()})",
        "-" * 55,
    ]
    for item in low_stock_items:
        lines.append(
            f"- {item['name']} ({item['category']}): "
            f"Stock={item['stock_qty']} / Reorder Level={item['reorder_level']} "
            f"[Supplier: {item['supplier_name']}]"
        )
    body = "\n".join(lines)

    smtp_host = app_config.get("SMTP_HOST", "")
    if not smtp_host:
        return {
            "sent": False,
            "mode": "preview",
            "recipient": recipient,
            "item_count": len(low_stock_items),
            "preview": body,
            "message": f"SMTP not configured — generated alert digest preview for {recipient} ({len(low_stock_items)} items).",
        }

    msg = EmailMessage()
    msg["Subject"] = f"[GreenLeaf Grocers] Low Stock Alert ({len(low_stock_items)} items)"
    msg["From"] = app_config.get("SMTP_USER") or "alerts@greenleafgrocers.local"
    msg["To"] = recipient
    msg.set_content(body)

    try:
        with smtplib.SMTP(smtp_host, int(app_config.get("SMTP_PORT", 587)), timeout=10) as server:
            server.starttls()
            if app_config.get("SMTP_USER") and app_config.get("SMTP_PASSWORD"):
                server.login(app_config["SMTP_USER"], app_config["SMTP_PASSWORD"])
            server.send_message(msg)
        return {
            "sent": True,
            "mode": "smtp",
            "recipient": recipient,
            "item_count": len(low_stock_items),
            "message": f"Low-stock alert email sent to {recipient}.",
        }
    except Exception as exc:
        return {
            "sent": False,
            "mode": "error",
            "recipient": recipient,
            "message": f"Failed to send SMTP alert: {exc}",
        }
