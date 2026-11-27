import pandas as pd


def analyze_kpi(df: pd.DataFrame) -> dict:
    """売上・アクセスデータの集計とKPI算出"""
    total_sales = float(df["sales"].sum())
    total_orders = int(df["orders"].sum())
    total_sessions = int(df["sessions"].sum())
    total_conversions = int(df["conversions"].sum())

    cvr = round((total_conversions / total_sessions * 100), 2) if total_sessions > 0 else 0.0
    aov = round((total_sales / total_orders), 1) if total_orders > 0 else 0.0

    daily = (
        df.groupby("date", as_index=False)[["sales", "orders", "sessions", "conversions"]]
        .sum()
        .sort_values("date")
    )
    daily["date_str"] = daily["date"].dt.strftime("%Y-%m-%d")
    daily["cvr"] = daily.apply(
        lambda r: round(r["conversions"] / r["sessions"] * 100, 2) if r["sessions"] > 0 else 0.0,
        axis=1,
    )

    by_product = (
        df.groupby("product", as_index=False)[["sales", "orders", "sessions", "conversions"]]
        .sum()
        .sort_values("sales", ascending=False)
    )
    by_product["cvr"] = by_product.apply(
        lambda r: round(r["conversions"] / r["sessions"] * 100, 2) if r["sessions"] > 0 else 0.0,
        axis=1,
    )

    by_channel = (
        df.groupby("channel", as_index=False)[["sales", "orders", "sessions", "conversions"]]
        .sum()
        .sort_values("sales", ascending=False)
    )

    return {
        "summary": {
            "total_sales": int(total_sales),
            "total_orders": total_orders,
            "total_sessions": total_sessions,
            "total_conversions": total_conversions,
            "cvr": cvr,
            "aov": aov,
            "period_start": daily["date_str"].iloc[0] if not daily.empty else "-",
            "period_end": daily["date_str"].iloc[-1] if not daily.empty else "-",
        },
        "daily_records": daily[["date_str", "sales", "orders", "sessions", "conversions", "cvr"]].to_dict(orient="records"),
        "by_product": by_product.to_dict(orient="records"),
        "by_channel": by_channel.to_dict(orient="records"),
    }
