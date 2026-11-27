from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill


def build_insights(kpi: dict, sentiment: dict, forecast: dict) -> list[str]:
    """集計結果・SNS反応・需要予測を統合したインサイト生成"""
    insights = []
    s = kpi["summary"]
    insights.append(
        f"対象期間（{s['period_start']} 〜 {s['period_end']}）の総売上は ¥{s['total_sales']:,}、"
        f"総セッション数は {s['total_sessions']:,}、平均CVRは {s['cvr']}% でした。"
    )
    if kpi["by_product"]:
        top_prod = kpi["by_product"][0]
        insights.append(
            f"売上トップ商品は「{top_prod['product']}」（¥{int(top_prod['sales']):,} / CVR {top_prod['cvr']}%）です。"
        )
    if sentiment["total_count"] > 0:
        kw_str = "、".join([k["word"] for k in sentiment["top_keywords"][:3]]) or "特になし"
        insights.append(
            f"口コミ・SNS分析（全{sentiment['total_count']}件）ではポジティブ比率が {sentiment['positive_ratio']}%、"
            f"ネガティブ比率が {sentiment['negative_ratio']}%。注目キーワードは「{kw_str}」です。"
        )
    if forecast["predictions"]:
        insights.append(
            f"今後{forecast['forecast_days']}日間の予測売上合計は ¥{forecast['total_predicted_sales']:,} "
            f"（モデル誤差 MAPE: {forecast['mape']}%）と見込まれます。"
        )
    return insights


def export_markdown(report_data: dict, output_path: Path) -> str:
    """Markdown形式レポートを出力"""
    s = report_data["kpi"]["summary"]
    sent = report_data["sentiment"]
    fc = report_data["forecast"]

    lines = [
        "# マーケティング分析・需要予測レポート",
        f"- 生成日時: {report_data['generated_at']}",
        f"- 対象期間: {s['period_start']} 〜 {s['period_end']}",
        "",
        "## 1. エグゼクティブサマリー（インサイト統合）",
    ]
    for item in report_data["insights"]:
        lines.append(f"- {item}")

    lines.extend([
        "",
        "## 2. 売上・アクセス集計（KPIサマリー）",
        "| 指標 | 実績値 |",
        "| :--- | ---: |",
        f"| 総売上 | ¥{s['total_sales']:,} |",
        f"| 総注文数 | {s['total_orders']:,} 件 |",
        f"| 総セッション数 | {s['total_sessions']:,} |",
        f"| コンバージョン率 (CVR) | {s['cvr']}% |",
        f"| 平均顧客単価 (AOV) | ¥{s['aov']:,} |",
        "",
        "### 商品別パフォーマンス",
        "| 商品名 | 売上 | 注文数 | セッション | CVR |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ])
    for p in report_data["kpi"]["by_product"]:
        lines.append(f"| {p['product']} | ¥{int(p['sales']):,} | {int(p['orders'])} | {int(p['sessions'])} | {p['cvr']}% |")

    lines.extend([
        "",
        "## 3. 口コミ・SNS分析",
        f"- 分析件数: {sent['total_count']} 件（ポジティブ: {sent['positive_count']}件 / ネガティブ: {sent['negative_count']}件 / ニュートラル: {sent['neutral_count']}件）",
        "- 頻出キーワード: " + (", ".join([f"{k['word']}({k['count']})" for k in sent["top_keywords"]]) or "なし"),
        "",
        "## 4. 需要予測（向こう" + str(fc["forecast_days"]) + "日間）",
        f"- 予測精度指標: MAE = ¥{fc['mae']:,} / MAPE = {fc['mape']}%",
        "",
        "| 日付 | 予測売上 | 予測下限 | 予測上限 |",
        "| :--- | ---: | ---: | ---: |",
    ])
    for pred in fc["predictions"]:
        lines.append(
            f"| {pred['date_str']} | ¥{pred['predicted_sales']:,} | ¥{pred['lower_bound']:,} | ¥{pred['upper_bound']:,} |"
        )

    md_text = "\n".join(lines)
    output_path.write_text(md_text, encoding="utf-8")
    return md_text


def export_excel(report_data: dict, output_path: Path) -> None:
    """Excel (.xlsx) 形式のマルチシートレポートを出力"""
    wb = Workbook()
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    # 1. Summary シート
    ws_sum = wb.active
    ws_sum.title = "Summary"
    ws_sum.append(["マーケティング分析・需要予測レポート"])
    ws_sum["A1"].font = Font(size=14, bold=True)
    ws_sum.append(["生成日時", report_data["generated_at"]])
    ws_sum.append([])
    ws_sum.append(["項目", "値"])
    for cell in ws_sum[4]:
        cell.fill = header_fill
        cell.font = header_font

    s = report_data["kpi"]["summary"]
    kpi_rows = [
        ("対象期間", f"{s['period_start']} 〜 {s['period_end']}"),
        ("総売上", s["total_sales"]),
        ("総注文数", s["total_orders"]),
        ("総セッション数", s["total_sessions"]),
        ("CVR (%)", s["cvr"]),
        ("平均顧客単価 (AOV)", s["aov"]),
        ("予測売上合計", report_data["forecast"]["total_predicted_sales"]),
        ("予測誤差 MAPE (%)", report_data["forecast"]["mape"]),
    ]
    for r in kpi_rows:
        ws_sum.append(list(r))

    # 2. Sales_Traffic シート
    ws_sales = wb.create_sheet("Sales_Traffic")
    ws_sales.append(["日付", "売上", "注文数", "セッション数", "CV数", "CVR(%)"])
    for cell in ws_sales[1]:
        cell.fill = header_fill
        cell.font = header_font
    for d in report_data["kpi"]["daily_records"]:
        ws_sales.append([d["date_str"], d["sales"], d["orders"], d["sessions"], d["conversions"], d["cvr"]])

    # 3. Reviews_SNS シート
    ws_rev = wb.create_sheet("Reviews_SNS")
    ws_rev.append(["日付", "媒体", "商品", "感情判定", "投稿内容"])
    for cell in ws_rev[1]:
        cell.fill = header_fill
        cell.font = header_font
    for r in report_data["sentiment"]["records"]:
        ws_rev.append([r["date"], r["source"], r["product"], r["sentiment"], r["text"]])

    # 4. Demand_Forecast シート
    ws_fc = wb.create_sheet("Demand_Forecast")
    ws_fc.append(["予測日付", "予測売上", "予測下限", "予測上限"])
    for cell in ws_fc[1]:
        cell.fill = header_fill
        cell.font = header_font
    for p in report_data["forecast"]["predictions"]:
        ws_fc.append([p["date_str"], p["predicted_sales"], p["lower_bound"], p["upper_bound"]])

    # 列幅調整
    for ws in wb.worksheets:
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 12), 50)

    wb.save(output_path)
