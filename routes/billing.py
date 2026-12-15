import csv
import io
from flask import Blueprint, Response, flash, g, jsonify, redirect, render_template, request, url_for
from models.product import ProductModel
from models.sale import SaleModel
from reports.exporters import generate_receipt_pdf
from routes.auth import login_required
from utils.validators import validate_billing_payload

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")


@billing_bp.route("/")
@login_required
def pos():
    products = ProductModel.search_for_pos("")
    categories = ProductModel.list_categories()
    return render_template("billing/pos.html", products=products, categories=categories)


@billing_bp.route("/api/search")
@login_required
def search_products():
    q = request.args.get("q", "").strip()
    barcode = request.args.get("barcode", "").strip()

    if barcode:
        prod = ProductModel.get_by_barcode(barcode)
        if not prod:
            return jsonify({"found": False, "products": [], "message": f"No product found for barcode '{barcode}'."}), 404
        return jsonify({"found": True, "products": [dict(prod)]})

    rows = ProductModel.search_for_pos(q)
    return jsonify({"found": len(rows) > 0, "products": [dict(r) for r in rows]})


@billing_bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"ok": False, "error": "Invalid JSON payload."}), 400

    items, discount_percent, errors = validate_billing_payload(payload)
    if errors:
        return jsonify({"ok": False, "error": " ".join(errors)}), 400

    try:
        sale_summary = SaleModel.create_sale(
            user_id=g.user["user_id"],
            items=items,
            discount_percent=discount_percent,
        )
        return jsonify(
            {
                "ok": True,
                "sale": sale_summary,
                "receipt_url": url_for("billing.receipt", sale_id=sale_summary["sale_id"]),
            }
        ), 201
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception:
        return jsonify({"ok": False, "error": "Unable to complete sale. Please try again."}), 500


@billing_bp.route("/receipt/<int:sale_id>")
@login_required
def receipt(sale_id: int):
    data = SaleModel.get_receipt(sale_id)
    if not data:
        flash("Receipt not found.", "danger")
        return redirect(url_for("billing.pos")), 404
    return render_template("billing/receipt.html", sale=data["sale"], items=data["items"])


@billing_bp.route("/receipt/<int:sale_id>/pdf")
@login_required
def receipt_pdf(sale_id: int):
    data = SaleModel.get_receipt(sale_id)
    if not data:
        flash("Receipt not found.", "danger")
        return redirect(url_for("billing.pos")), 404
    pdf_bytes = generate_receipt_pdf(data)
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=receipt_GL-{sale_id:05d}.pdf"},
    )


@billing_bp.route("/receipt/<int:sale_id>/csv")
@login_required
def receipt_csv(sale_id: int):
    data = SaleModel.get_receipt(sale_id)
    if not data:
        flash("Receipt not found.", "danger")
        return redirect(url_for("billing.pos")), 404

    output = io.StringIO()
    writer = csv.writer(output)
    sale = data["sale"]
    writer.writerow(["Invoice #", f"GL-{sale['sale_id']:05d}", "Date", sale["sale_date"], "Time", sale["sale_time"], "Cashier", sale["cashier_username"]])
    writer.writerow([])
    writer.writerow(["Product", "Category", "Quantity", "Unit Price (₹)", "Line Total (₹)"])
    for item in data["items"]:
        writer.writerow([item["product_name"], item["category"], item["quantity"], f"{item['price']:.2f}", f"{item['line_total']:.2f}"])
    writer.writerow([])
    writer.writerow(["Subtotal", f"{sale['subtotal']:.2f}"])
    writer.writerow([f"Discount ({sale['discount_percent']:.1f}%)", f"-{sale['discount_amount']:.2f}"])
    writer.writerow(["Grand Total", f"{sale['total_amount']:.2f}"])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=receipt_GL-{sale_id:05d}.csv"},
    )


@billing_bp.route("/history")
@login_required
def history():
    user_filter = None if g.user["role"] == "admin" else g.user["user_id"]
    sales = SaleModel.list_recent(limit=100, user_id=user_filter)
    return render_template("billing/history.html", sales=sales)
