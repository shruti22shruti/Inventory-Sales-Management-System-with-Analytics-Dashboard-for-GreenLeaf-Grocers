import csv
import io
from datetime import date, datetime


def validate_iso_date(value: str) -> tuple[bool, str]:
    """Validate that a string is a valid YYYY-MM-DD date."""
    if not value or not isinstance(value, str):
        return False, "Expiry date is required."
    try:
        datetime.strptime(value.strip(), "%Y-%m-%d")
        return True, ""
    except ValueError:
        return False, f"Invalid date '{value}'. Expected YYYY-MM-DD format."


def validate_product_payload(data: dict) -> tuple[dict, list[str]]:
    """Validate and normalize product creation/edit form or CSV payload."""
    errors = []
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "").strip()
    barcode = (data.get("barcode") or "").strip() or None
    expiry_date = (data.get("expiry_date") or "").strip()
    supplier_raw = data.get("supplier_id")

    if not name:
        errors.append("Product name is required.")
    elif len(name) > 150:
        errors.append("Product name cannot exceed 150 characters.")

    if not category:
        errors.append("Category is required.")

    unit_price = 0.0
    try:
        unit_price = float(data.get("unit_price", ""))
        if unit_price < 0:
            errors.append("Unit price cannot be negative.")
    except (TypeError, ValueError):
        errors.append("Unit price must be a valid number.")

    stock_qty = 0
    try:
        raw_stock = str(data.get("stock_qty", "")).strip()
        if "." in raw_stock:
            raise ValueError("Must be whole number")
        stock_qty = int(raw_stock)
        if stock_qty < 0:
            errors.append("Stock quantity cannot be negative.")
    except (TypeError, ValueError):
        errors.append("Stock quantity must be a non-negative integer.")

    reorder_level = 10
    try:
        raw_reorder = str(data.get("reorder_level", "10")).strip()
        if "." in raw_reorder:
            raise ValueError("Must be whole number")
        reorder_level = int(raw_reorder)
        if reorder_level < 0:
            errors.append("Reorder level cannot be negative.")
    except (TypeError, ValueError):
        errors.append("Reorder level must be a non-negative integer.")

    ok_date, date_err = validate_iso_date(expiry_date)
    if not ok_date:
        errors.append(date_err)

    supplier_id = None
    if supplier_raw not in (None, "", "None"):
        try:
            supplier_id = int(supplier_raw)
        except (TypeError, ValueError):
            errors.append("Invalid supplier selection.")

    cleaned = {
        "name": name,
        "barcode": barcode,
        "category": category,
        "unit_price": round(unit_price, 2),
        "stock_qty": stock_qty,
        "reorder_level": reorder_level,
        "expiry_date": expiry_date,
        "supplier_id": supplier_id,
    }
    return cleaned, errors


def validate_date_range(start_str: str | None, end_str: str | None) -> tuple[str | None, str | None, str | None]:
    """Validate optional report start/end date filters."""
    start_clean = start_str.strip() if start_str and start_str.strip() else None
    end_clean = end_str.strip() if end_str and end_str.strip() else None

    if start_clean:
        ok, err = validate_iso_date(start_clean)
        if not ok:
            return None, None, err
    if end_clean:
        ok, err = validate_iso_date(end_clean)
        if not ok:
            return None, None, err

    if start_clean and end_clean:
        d1 = date.fromisoformat(start_clean)
        d2 = date.fromisoformat(end_clean)
        if d1 > d2:
            return None, None, "Start date cannot be after end date."

    return start_clean, end_clean, None


def validate_billing_payload(payload: dict) -> tuple[list[dict], float, list[str]]:
    """Validate POS checkout JSON payload."""
    errors = []
    if not isinstance(payload, dict):
        return [], 0.0, ["Invalid request payload."]

    raw_items = payload.get("items")
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        errors.append("Please add at least one item to the bill.")
        return [], 0.0, errors

    cleaned_items = []
    for idx, item in enumerate(raw_items, start=1):
        if not isinstance(item, dict):
            errors.append(f"Cart item #{idx} is malformed.")
            continue
        try:
            pid = int(item.get("product_id"))
        except (TypeError, ValueError):
            errors.append(f"Cart item #{idx} has an invalid product ID.")
            continue
        try:
            qty_raw = item.get("quantity")
            if isinstance(qty_raw, bool) or isinstance(qty_raw, float) and not qty_raw.is_integer():
                raise ValueError("Non-integer quantity")
            qty = int(qty_raw)
            if qty <= 0:
                errors.append(f"Quantity for item #{idx} must be greater than 0.")
                continue
        except (TypeError, ValueError):
            errors.append(f"Quantity for item #{idx} must be a positive whole number.")
            continue
        cleaned_items.append({"product_id": pid, "quantity": qty})

    discount_percent = 0.0
    try:
        discount_percent = float(payload.get("discount_percent", 0) or 0)
        if discount_percent < 0 or discount_percent > 100:
            errors.append("Discount percentage must be between 0 and 100.")
    except (TypeError, ValueError):
        errors.append("Discount percentage must be a valid number.")

    return cleaned_items, round(discount_percent, 2), errors


def parse_products_csv(csv_text: str) -> tuple[list[dict], list[str]]:
    """Parse and validate CSV rows for bulk product import."""
    if not csv_text or not csv_text.strip():
        return [], ["Uploaded CSV file is empty."]

    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    if not reader.fieldnames:
        return [], ["CSV file is missing a header row."]

    normalized_headers = {h.strip().lower() for h in reader.fieldnames if h}
    required = {"name", "category", "unit_price", "stock_qty", "expiry_date"}
    missing = required - normalized_headers
    if missing:
        return [], [f"Missing required CSV columns: {', '.join(sorted(missing))}"]

    valid_rows = []
    errors = []

    for row_num, raw_row in enumerate(reader, start=2):
        normalized = {
            (k.strip().lower() if k else ""): (v.strip() if v else "")
            for k, v in raw_row.items()
        }
        cleaned, row_errs = validate_product_payload(normalized)
        if row_errs:
            errors.append(f"Row {row_num}: {'; '.join(row_errs)}")
        else:
            valid_rows.append(cleaned)

    return valid_rows, errors
