import sqlite3
from flask import Blueprint, Response, flash, redirect, render_template, request, url_for
from models.product import ProductModel
from models.supplier import SupplierModel
from reports.exporters import export_products_csv
from routes.auth import admin_required
from utils.validators import parse_products_csv, validate_product_payload

products_bp = Blueprint("products", __name__, url_prefix="/products")


@products_bp.route("/")
@admin_required
def index():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()

    products = ProductModel.list_all(search=search, category=category, status=status)
    categories = ProductModel.list_categories()
    suppliers = SupplierModel.list_all()

    return render_template(
        "products/index.html",
        products=products,
        categories=categories,
        suppliers=suppliers,
        filters={"search": search, "category": category, "status": status},
    )


@products_bp.route("/add", methods=["POST"])
@admin_required
def add_product():
    cleaned, errors = validate_product_payload(request.form)
    if errors:
        for err in errors:
            flash(err, "danger")
        return redirect(url_for("products.index")), 400

    try:
        ProductModel.create(**cleaned)
        flash(f"Product '{cleaned['name']}' added successfully.", "success")
    except sqlite3.IntegrityError:
        flash("A product with that barcode already exists.", "danger")
        return redirect(url_for("products.index")), 400

    return redirect(url_for("products.index"))


@products_bp.route("/<int:product_id>/edit", methods=["POST"])
@admin_required
def edit_product(product_id: int):
    existing = ProductModel.get_by_id(product_id)
    if not existing:
        flash("Product not found.", "danger")
        return redirect(url_for("products.index")), 404

    cleaned, errors = validate_product_payload(request.form)
    if errors:
        for err in errors:
            flash(err, "danger")
        return redirect(url_for("products.index")), 400

    try:
        ProductModel.update(product_id=product_id, **cleaned)
        flash(f"Product '{cleaned['name']}' updated successfully.", "success")
    except sqlite3.IntegrityError:
        flash("Another product already uses that barcode.", "danger")
        return redirect(url_for("products.index")), 400

    return redirect(url_for("products.index"))


@products_bp.route("/<int:product_id>/delete", methods=["POST"])
@admin_required
def delete_product(product_id: int):
    existing = ProductModel.get_by_id(product_id)
    if not existing:
        flash("Product not found.", "danger")
        return redirect(url_for("products.index")), 404

    ok, msg = ProductModel.delete(product_id)
    flash(msg, "success" if ok else "warning")
    return redirect(url_for("products.index"))


@products_bp.route("/import", methods=["POST"])
@admin_required
def import_csv():
    file = request.files.get("csv_file")
    if not file or not file.filename:
        flash("Please choose a CSV file to upload.", "danger")
        return redirect(url_for("products.index")), 400

    try:
        raw_text = file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        flash("CSV file must be UTF-8 encoded.", "danger")
        return redirect(url_for("products.index")), 400

    valid_rows, errors = parse_products_csv(raw_text)
    if not valid_rows and errors:
        flash(errors[0], "danger")
        return redirect(url_for("products.index")), 400

    inserted = 0
    skipped = 0
    for row in valid_rows:
        try:
            ProductModel.create(**row)
            inserted += 1
        except sqlite3.IntegrityError:
            skipped += 1

    if inserted:
        flash(f"Imported {inserted} product(s) from CSV.", "success")
    if skipped:
        flash(f"Skipped {skipped} row(s) due to duplicate barcodes.", "warning")
    if errors:
        flash(f"{len(errors)} invalid row(s) skipped. First issue: {errors[0]}", "warning")

    return redirect(url_for("products.index"))


@products_bp.route("/export")
@admin_required
def export_csv():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()
    products = ProductModel.list_all(search=search, category=category, status=status)
    csv_data = export_products_csv(products)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=greenleaf_products.csv"},
    )


@products_bp.route("/sample-csv")
@admin_required
def sample_csv():
    sample = (
        "name,barcode,category,unit_price,stock_qty,reorder_level,expiry_date\n"
        "Organic Blueberries (250g),890100099001,Fresh Produce,4.50,30,10,2026-12-20\n"
        "Oat Milk Unsweetened (1L),890100099002,Dairy & Eggs,3.80,25,8,2027-02-15\n"
    )
    return Response(
        sample,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=sample_products_import.csv"},
    )


@products_bp.route("/suppliers", methods=["GET", "POST"])
@admin_required
def suppliers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not phone or not email:
            flash("Supplier name, phone, and email are required.", "danger")
        else:
            try:
                SupplierModel.create(name, phone, email, address)
                flash(f"Supplier '{name}' added.", "success")
            except sqlite3.IntegrityError:
                flash("A supplier with this email already exists.", "danger")
        return redirect(url_for("products.suppliers"))

    all_suppliers = SupplierModel.list_all()
    return render_template("products/suppliers.html", suppliers=all_suppliers)
