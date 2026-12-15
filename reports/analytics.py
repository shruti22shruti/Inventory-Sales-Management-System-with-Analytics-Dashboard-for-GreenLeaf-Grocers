from datetime import date, timedelta
import numpy as np
import pandas as pd
from database.db import get_db
from utils.alerts import get_alert_summary


def _load_sales_frames(conn, start_date: str | None = None, end_date: str | None = None):
    """Load sales, sale_items+products, and full products table into pandas DataFrames."""
    date_clauses = ""
    params = []
    if start_date:
        date_clauses += " AND s.sale_date >= ?"
        params.append(start_date)
    if end_date:
        date_clauses += " AND s.sale_date <= ?"
        params.append(end_date)

    sales_query = f"""
        SELECT s.sale_id, s.sale_date, s.sale_time, s.user_id,
               u.username AS cashier_username,
               s.subtotal, s.discount_percent, s.discount_amount, s.total_amount
        FROM sales s
        JOIN users u ON s.user_id = u.user_id
        WHERE 1=1
        {date_clauses}
    """
    sales_rows = conn.execute(sales_query, params).fetchall()
    sales_df = pd.DataFrame([dict(r) for r in sales_rows])

    items_query = f"""
        SELECT si.sale_item_id, si.sale_id, si.product_id, si.quantity, si.price,
               (si.quantity * si.price) AS line_revenue,
               s.sale_date,
               p.name AS product_name, p.category, p.stock_qty
        FROM sale_items si
        JOIN sales s ON si.sale_id = s.sale_id
        JOIN products p ON si.product_id = p.product_id
        WHERE 1=1
        {date_clauses}
    """
    items_rows = conn.execute(items_query, params).fetchall()
    items_df = pd.DataFrame([dict(r) for r in items_rows])

    products_rows = conn.execute(
        "SELECT product_id, name, category, unit_price, stock_qty, reorder_level, expiry_date FROM products"
    ).fetchall()
    products_df = pd.DataFrame([dict(r) for r in products_rows])

    return sales_df, items_df, products_df


def _compute_7day_forecast(conn) -> list[dict]:
    """
    Compute a 7-day daily revenue & units forecast using the last 30 days
    of historical daily sales via linear trend + day-of-week smoothing.
    Returns recent 14 historical days + 7 forecasted days.
    """
    today = date.today()
    window_start = (today - timedelta(days=30)).isoformat()

    rows = conn.execute(
        """
        SELECT s.sale_date,
               ROUND(SUM(s.total_amount), 2) AS revenue,
               COALESCE((
                   SELECT SUM(si.quantity)
                   FROM sale_items si
                   JOIN sales s2 ON si.sale_id = s2.sale_id
                   WHERE s2.sale_date = s.sale_date
               ), 0) AS units
        FROM sales s
        WHERE s.sale_date >= ?
        GROUP BY s.sale_date
        ORDER BY s.sale_date ASC
        """,
        (window_start,),
    ).fetchall()

    if not rows:
        return []

    hist_df = pd.DataFrame([dict(r) for r in rows])
    hist_df["sale_date"] = pd.to_datetime(hist_df["sale_date"])
    full_range = pd.date_range(start=hist_df["sale_date"].min(), end=pd.Timestamp(today), freq="D")
    hist_df = (
        hist_df.set_index("sale_date")
        .reindex(full_range, fill_value=0.0)
        .rename_axis("sale_date")
        .reset_index()
    )

    x = np.arange(len(hist_df), dtype=float)
    y_rev = hist_df["revenue"].to_numpy(dtype=float)
    y_qty = hist_df["units"].to_numpy(dtype=float)

    if len(hist_df) >= 3:
        rev_slope, rev_intercept = np.polyfit(x, y_rev, 1)
        qty_slope, qty_intercept = np.polyfit(x, y_qty, 1)
    else:
        rev_slope, rev_intercept = 0.0, float(np.mean(y_rev))
        qty_slope, qty_intercept = 0.0, float(np.mean(y_qty))

    avg_rev = float(np.mean(y_rev))
    avg_qty = float(np.mean(y_qty))

    output = []
    recent_tail = hist_df.tail(14)
    for _, row in recent_tail.iterrows():
        output.append(
            {
                "date": row["sale_date"].strftime("%Y-%m-%d"),
                "revenue": round(float(row["revenue"]), 2),
                "units": int(round(float(row["units"]))),
                "type": "actual",
            }
        )

    base_idx = len(hist_df)
    for offset in range(1, 8):
        future_date = today + timedelta(days=offset)
        idx = base_idx + offset - 1
        # Blend linear trend (60%) with trailing average (40%) and gentle weekend lift
        trend_rev = rev_slope * idx + rev_intercept
        trend_qty = qty_slope * idx + qty_intercept
        weekend_factor = 1.12 if future_date.weekday() >= 5 else 0.97

        pred_rev = max((0.6 * trend_rev + 0.4 * avg_rev) * weekend_factor, 0.0)
        pred_qty = max((0.6 * trend_qty + 0.4 * avg_qty) * weekend_factor, 0.0)

        output.append(
            {
                "date": future_date.isoformat(),
                "revenue": round(float(pred_rev), 2),
                "units": int(round(float(pred_qty))),
                "type": "forecast",
            }
        )

    return output


def compute_sales_analytics(
    db_conn=None,
    start_date: str | None = None,
    end_date: str | None = None,
    expiry_days: int = 15,
    slow_moving_days: int = 30,
) -> dict:
    """Compute all KPIs, pandas aggregations, slow-movers, alerts, and 7-day forecast."""
    conn = db_conn or get_db()
    sales_df, items_df, products_df = _load_sales_frames(conn, start_date, end_date)
    alerts = get_alert_summary(days=expiry_days, db_conn=conn)

    total_revenue = round(float(sales_df["total_amount"].sum()), 2) if not sales_df.empty else 0.0
    total_bills = int(len(sales_df)) if not sales_df.empty else 0
    avg_bill_value = round(total_revenue / total_bills, 2) if total_bills > 0 else 0.0
    total_units_sold = int(items_df["quantity"].sum()) if not items_df.empty else 0

    current_total_stock = int(products_df["stock_qty"].sum()) if not products_df.empty else 0
    stock_turnover = (
        round(total_units_sold / current_total_stock, 2)
        if current_total_stock > 0
        else 0.0
    )

    # Daily Sales Report
    daily_sales = []
    if not sales_df.empty:
        daily_rev = (
            sales_df.groupby("sale_date", as_index=False)
            .agg(revenue=("total_amount", "sum"), bills=("sale_id", "count"))
        )
        if not items_df.empty:
            daily_units = (
                items_df.groupby("sale_date", as_index=False)
                .agg(units_sold=("quantity", "sum"))
            )
            daily_merged = daily_rev.merge(daily_units, on="sale_date", how="left").fillna(0)
        else:
            daily_merged = daily_rev.copy()
            daily_merged["units_sold"] = 0

        daily_merged = daily_merged.sort_values("sale_date")
        for _, row in daily_merged.iterrows():
            bills = int(row["bills"])
            rev = round(float(row["revenue"]), 2)
            daily_sales.append(
                {
                    "sale_date": row["sale_date"],
                    "bills": bills,
                    "revenue": rev,
                    "units_sold": int(row["units_sold"]),
                    "avg_bill": round(rev / bills, 2) if bills > 0 else 0.0,
                }
            )

    # Monthly Sales Report
    monthly_sales = []
    if not sales_df.empty:
        sales_df_copy = sales_df.copy()
        sales_df_copy["month"] = sales_df_copy["sale_date"].str.slice(0, 7)
        monthly_rev = (
            sales_df_copy.groupby("month", as_index=False)
            .agg(revenue=("total_amount", "sum"), bills=("sale_id", "count"))
        )
        if not items_df.empty:
            items_copy = items_df.copy()
            items_copy["month"] = items_copy["sale_date"].str.slice(0, 7)
            monthly_units = (
                items_copy.groupby("month", as_index=False)
                .agg(units_sold=("quantity", "sum"))
            )
            monthly_merged = monthly_rev.merge(monthly_units, on="month", how="left").fillna(0)
        else:
            monthly_merged = monthly_rev.copy()
            monthly_merged["units_sold"] = 0

        monthly_merged = monthly_merged.sort_values("month")
        for _, row in monthly_merged.iterrows():
            monthly_sales.append(
                {
                    "month": row["month"],
                    "bills": int(row["bills"]),
                    "revenue": round(float(row["revenue"]), 2),
                    "units_sold": int(row["units_sold"]),
                }
            )

    # Top 10 Products & Category Share
    top_products = []
    category_share = []
    top_category_name = "N/A"
    top_category_share = 0.0

    if not items_df.empty:
        prod_agg = (
            items_df.groupby(["product_id", "product_name", "category"], as_index=False)
            .agg(
                quantity_sold=("quantity", "sum"),
                revenue=("line_revenue", "sum"),
                stock_qty=("stock_qty", "first"),
            )
            .sort_values(["revenue", "quantity_sold"], ascending=False)
        )
        for _, row in prod_agg.head(10).iterrows():
            top_products.append(
                {
                    "product_id": int(row["product_id"]),
                    "name": row["product_name"],
                    "category": row["category"],
                    "quantity_sold": int(row["quantity_sold"]),
                    "revenue": round(float(row["revenue"]), 2),
                    "stock_qty": int(row["stock_qty"]),
                }
            )

        cat_agg = (
            items_df.groupby("category", as_index=False)
            .agg(
                revenue=("line_revenue", "sum"),
                quantity_sold=("quantity", "sum"),
            )
            .sort_values("revenue", ascending=False)
        )
        total_item_rev = float(cat_agg["revenue"].sum())
        for _, row in cat_agg.iterrows():
            rev = round(float(row["revenue"]), 2)
            share = round((rev / total_item_rev) * 100, 1) if total_item_rev > 0 else 0.0
            category_share.append(
                {
                    "category": row["category"],
                    "revenue": rev,
                    "quantity_sold": int(row["quantity_sold"]),
                    "share_pct": share,
                }
            )
        if category_share:
            top_category_name = category_share[0]["category"]
            top_category_share = category_share[0]["share_pct"]

    # Slow-moving products (last 30 days regardless of custom filter, based on today)
    cutoff_30d = (date.today() - timedelta(days=slow_moving_days)).isoformat()
    recent_rows = conn.execute(
        """
        SELECT si.product_id, SUM(si.quantity) AS units_30d
        FROM sale_items si
        JOIN sales s ON si.sale_id = s.sale_id
        WHERE s.sale_date >= ?
        GROUP BY si.product_id
        """,
        (cutoff_30d,),
    ).fetchall()
    recent_df = pd.DataFrame([dict(r) for r in recent_rows])

    slow_moving = []
    if not products_df.empty:
        if not recent_df.empty:
            merged_slow = products_df.merge(recent_df, on="product_id", how="left")
            merged_slow["units_30d"] = merged_slow["units_30d"].fillna(0).astype(int)
        else:
            merged_slow = products_df.copy()
            merged_slow["units_30d"] = 0

        slow_df = merged_slow[merged_slow["units_30d"] <= 2].sort_values(
            ["units_30d", "stock_qty"], ascending=[True, False]
        )
        for _, row in slow_df.iterrows():
            slow_moving.append(
                {
                    "product_id": int(row["product_id"]),
                    "name": row["name"],
                    "category": row["category"],
                    "stock_qty": int(row["stock_qty"]),
                    "unit_price": round(float(row["unit_price"]), 2),
                    "stock_value": round(float(row["stock_qty"]) * float(row["unit_price"]), 2),
                    "units_30d": int(row["units_30d"]),
                    "expiry_date": row["expiry_date"],
                }
            )

    forecast_7d = _compute_7day_forecast(conn)

    return {
        "kpis": {
            "total_revenue": total_revenue,
            "total_bills": total_bills,
            "total_units_sold": total_units_sold,
            "avg_bill_value": avg_bill_value,
            "stock_turnover": stock_turnover,
            "low_stock_count": alerts["low_stock_count"],
            "expiry_count": alerts["expiry_count"],
            "top_category_name": top_category_name,
            "top_category_share": top_category_share,
            "total_products": int(len(products_df)) if not products_df.empty else 0,
            "total_stock_units": current_total_stock,
        },
        "daily_sales": daily_sales,
        "monthly_sales": monthly_sales,
        "top_products": top_products,
        "category_share": category_share,
        "slow_moving": slow_moving,
        "alerts": alerts,
        "forecast_7d": forecast_7d,
    }
