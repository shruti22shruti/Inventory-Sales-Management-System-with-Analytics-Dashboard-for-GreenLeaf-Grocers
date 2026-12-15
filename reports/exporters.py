import csv
import io
from fpdf import FPDF, XPos, YPos


def export_products_csv(products) -> str:
    """Serialize product rows into CSV format."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "product_id",
            "name",
            "barcode",
            "category",
            "unit_price",
            "stock_qty",
            "reorder_level",
            "expiry_date",
            "supplier_name",
        ]
    )
    for p in products:
        writer.writerow(
            [
                p["product_id"],
                p["name"],
                p["barcode"] or "",
                p["category"],
                f"{p['unit_price']:.2f}",
                p["stock_qty"],
                p["reorder_level"],
                p["expiry_date"],
                p["supplier_name"] if "supplier_name" in p.keys() else "",
            ]
        )
    return output.getvalue()


def export_report_csv(report_type: str, analytics: dict) -> tuple[str, str]:
    """Generate CSV content and download filename for a specific report type."""
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == "daily_sales":
        writer.writerow(["Date", "Bills", "Units Sold", "Revenue (₹)", "Average Bill (₹)"])
        for row in analytics["daily_sales"]:
            writer.writerow(
                [row["sale_date"], row["bills"], row["units_sold"], f"{row['revenue']:.2f}", f"{row['avg_bill']:.2f}"]
            )
        return output.getvalue(), "daily_sales_report.csv"

    if report_type == "monthly_sales":
        writer.writerow(["Month", "Bills", "Units Sold", "Revenue (₹)"])
        for row in analytics["monthly_sales"]:
            writer.writerow(
                [row["month"], row["bills"], row["units_sold"], f"{row['revenue']:.2f}"]
            )
        return output.getvalue(), "monthly_sales_report.csv"

    if report_type == "top_products":
        writer.writerow(["Product ID", "Product Name", "Category", "Quantity Sold", "Revenue (₹)", "Current Stock"])
        for row in analytics["top_products"]:
            writer.writerow(
                [
                    row["product_id"],
                    row["name"],
                    row["category"],
                    row["quantity_sold"],
                    f"{row['revenue']:.2f}",
                    row["stock_qty"],
                ]
            )
        return output.getvalue(), "top_products_report.csv"

    if report_type == "low_stock":
        writer.writerow(["Product ID", "Product Name", "Category", "Stock Qty", "Reorder Level", "Suggested Order", "Supplier"])
        for row in analytics["alerts"]["low_stock"]:
            writer.writerow(
                [
                    row["product_id"],
                    row["name"],
                    row["category"],
                    row["stock_qty"],
                    row["reorder_level"],
                    row["suggested_reorder_qty"],
                    row["supplier_name"],
                ]
            )
        return output.getvalue(), "low_stock_report.csv"

    if report_type == "expiry":
        writer.writerow(["Product ID", "Product Name", "Category", "Stock Qty", "Expiry Date", "Days Remaining", "Status", "At-Risk Value (₹)"])
        for row in analytics["alerts"]["expiry"]:
            writer.writerow(
                [
                    row["product_id"],
                    row["name"],
                    row["category"],
                    row["stock_qty"],
                    row["expiry_date"],
                    row["days_remaining"],
                    row["status"],
                    f"{row['at_risk_value']:.2f}",
                ]
            )
        return output.getvalue(), "expiry_report.csv"

    if report_type == "slow_moving":
        writer.writerow(["Product ID", "Product Name", "Category", "Stock Qty", "Units Sold (30d)", "Stock Value (₹)", "Expiry Date"])
        for row in analytics["slow_moving"]:
            writer.writerow(
                [
                    row["product_id"],
                    row["name"],
                    row["category"],
                    row["stock_qty"],
                    row["units_30d"],
                    f"{row['stock_value']:.2f}",
                    row["expiry_date"],
                ]
            )
        return output.getvalue(), "slow_moving_report.csv"

    raise ValueError(f"Unsupported report type: {report_type}")


def generate_receipt_pdf(receipt: dict) -> bytes:
    """Create a clean printable PDF receipt for a completed sale."""
    sale = receipt["sale"]
    items = receipt["items"]

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Header
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(22, 101, 52)
    pdf.cell(0, 10, "GreenLeaf Grocers", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(75, 85, 99)
    pdf.cell(0, 5, "Fresh Organic Market & Everyday Essentials", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.cell(0, 5, "Official Tax Invoice / Sales Receipt", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.ln(6)

    # Metadata
    pdf.set_text_color(17, 24, 39)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(95, 6, f"Invoice #: GL-{sale['sale_id']:05d}")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(95, 6, f"Date: {sale['sale_date']}  {sale['sale_time']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")
    cashier_label = sale["cashier_name"] or sale["cashier_username"]
    pdf.cell(95, 6, f"Cashier: {cashier_label} ({sale['cashier_username']})", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)

    # Table Header
    pdf.set_fill_color(236, 253, 245)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(90, 8, "Item", border=1, fill=True)
    pdf.cell(25, 8, "Qty", border=1, align="C", fill=True)
    pdf.cell(35, 8, "Unit Price", border=1, align="R", fill=True)
    pdf.cell(40, 8, "Total", border=1, align="R", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Line items
    pdf.set_font("Helvetica", "", 10)
    for item in items:
        name = str(item["product_name"])[:42]
        pdf.cell(90, 7, name, border=1)
        pdf.cell(25, 7, str(item["quantity"]), border=1, align="C")
        pdf.cell(35, 7, f"Rs. {item['price']:.2f}", border=1, align="R")
        pdf.cell(40, 7, f"Rs. {item['line_total']:.2f}", border=1, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(4)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(150, 6, "Subtotal:", align="R")
    pdf.cell(40, 6, f"Rs. {sale['subtotal']:.2f}", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    if sale["discount_percent"] > 0:
        pdf.cell(150, 6, f"Discount ({sale['discount_percent']:.1f}%):", align="R")
        pdf.cell(40, 6, f"-Rs. {sale['discount_amount']:.2f}", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(22, 101, 52)
    pdf.cell(150, 8, "Grand Total:", align="R")
    pdf.cell(40, 8, f"Rs. {sale['total_amount']:.2f}", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(107, 114, 128)
    pdf.cell(0, 6, "Thank you for shopping with GreenLeaf Grocers!", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

    raw = pdf.output()
    return bytes(raw)
