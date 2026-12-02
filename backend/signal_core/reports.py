"""Weekly PDF report (ReportLab) and CSV export built from the shared analytics."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .analysis import build_analytics, trend_summary
from .security import neutralize_csv_cell
from .summarizer import DISCLAIMER, rule_based_summary

BRAND = colors.HexColor("#1a56c8")
SENTIMENT_COLORS = {"Positive": "#17734c", "Neutral": "#565d6e", "Negative": "#b4261f"}
EXPORT_COLUMNS = ["date", "source", "origin", "rating", "sentiment", "score", "strength", "topics", "text"]


def export_csv(df: pd.DataFrame) -> bytes:
    """UTF-8 (with BOM for Excel) CSV with spreadsheet-formula neutralisation."""
    out = df.reindex(columns=EXPORT_COLUMNS).copy()
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d %H:%M:%S")
    for col in ("source", "origin", "sentiment", "topics", "text"):
        out[col] = out[col].map(neutralize_csv_cell)
    return out.to_csv(index=False).encode("utf-8-sig")


def _footer(label: str):  # type: ignore[no-untyped-def]
    def draw(canvas: Any, doc: Any) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#565d6e"))
        canvas.drawString(18 * mm, 10 * mm, label)
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    return draw


def _sentiment_chart(distribution: list[dict[str, Any]]) -> Drawing:
    drawing = Drawing(440, 170)
    chart = VerticalBarChart()
    chart.x, chart.y, chart.width, chart.height = 45, 30, 350, 115
    chart.data = [[d["count"] for d in distribution]]
    chart.categoryAxis.categoryNames = [d["sentiment"] for d in distribution]
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = max(1, max(d["count"] for d in distribution))
    chart.valueAxis.valueStep = max(1, chart.valueAxis.valueMax // 5 or 1)
    chart.barLabelFormat = "%d"
    chart.barLabels.nudge = 8
    for i, d in enumerate(distribution):
        chart.bars[(0, i)].fillColor = colors.HexColor(SENTIMENT_COLORS[d["sentiment"]])
    drawing.add(chart)
    return drawing


def _trend_chart(trend: list[dict[str, Any]]) -> Drawing | None:
    if len(trend) < 2:
        return None
    drawing = Drawing(440, 170)
    chart = HorizontalLineChart()
    chart.x, chart.y, chart.width, chart.height = 45, 30, 350, 115
    chart.data = [[t["mean"] for t in trend]]
    chart.categoryAxis.categoryNames = [t["date"][5:] for t in trend]
    chart.categoryAxis.labels.fontSize = 7
    chart.valueAxis.valueMin, chart.valueAxis.valueMax, chart.valueAxis.valueStep = -1, 1, 0.5
    chart.lines[0].strokeColor = BRAND
    chart.lines[0].strokeWidth = 2
    drawing.add(chart)
    return drawing


def weekly_pdf(
    df: pd.DataFrame,
    *,
    app_name: str = "Selected application",
    summary: dict[str, Any] | None = None,
    generated_at: datetime | None = None,
) -> bytes:
    """Seven-day report ending at the latest review in ``df`` (filters already applied)."""
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("small", parent=body, fontSize=8, textColor=colors.HexColor("#565d6e"))
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=BRAND, spaceBefore=12)
    title = ParagraphStyle("title", parent=styles["Title"], textColor=colors.HexColor("#12151b"), alignment=0)
    generated = (generated_at or datetime.now()).strftime("%Y-%m-%d %H:%M")
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm, title="Signal weekly feedback report", author="Signal")
    footer = _footer(f"Signal 2.0 | generated {generated} | {app_name[:60]}")

    story: list[Any] = [Paragraph("Signal weekly feedback report", title), Paragraph(escape(app_name), styles["Heading3"])]
    if df.empty:
        story.append(Paragraph("No reviews match the selected filters.", body))
        doc.build(story, onFirstPage=footer, onLaterPages=footer)
        return buf.getvalue()

    end = pd.to_datetime(df["date"]).max().normalize()
    start = end - pd.Timedelta(days=6)
    week = df[pd.to_datetime(df["date"]) >= start]
    data = build_analytics(week)
    data["trend_summary"] = trend_summary(df)  # needs the previous window, so use all filtered data
    avg = data["average_rating"]
    prov = data["provenance"]
    origins = ", ".join(f"{k}: {v}" for k, v in sorted(prov["by_origin"].items()))
    story.append(Paragraph(f"{start.date()} to {end.date()} | {data['total']} reviews | Average rating: {f'{avg:.2f}/5' if avg is not None else 'not provided'}", body))
    story.append(Paragraph(f"Data origin: {escape(origins)}", small))
    if prov["includes_synthetic"]:
        story.append(Paragraph("<b>This report includes SYNTHETIC demo data. It does not describe a real application.</b>", ParagraphStyle("warn", parent=body, textColor=colors.HexColor("#b4261f"))))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Sentiment distribution", h2))
    story.append(_sentiment_chart(data["distribution"]))
    rows = [["Sentiment", "Reviews", "Share"]] + [[d["sentiment"], d["count"], f"{d['share']:.0%}"] for d in data["distribution"]]
    story.append(_table(rows))

    chart = _trend_chart(data["trend"])
    story.append(Paragraph("Daily sentiment trend (VADER score, -1 to +1)", h2))
    if chart:
        story.append(chart)
    ts = data["trend_summary"]
    story.append(Paragraph(f"Week-over-week direction: <b>{escape(ts['direction'].replace('_', ' '))}</b>" + (f" ({ts['delta']:+.2f})" if ts["delta"] is not None else ""), body))

    story.append(Paragraph("Top recurring complaints", h2))
    issue_rows = [["Issue", "Mentions", "Severity", "Priority"]] + [[i["issue"], i["frequency"], i["severity_label"], f"{i['priority']:.2f}"] for i in data["issues"][:6]]
    if len(issue_rows) == 1:
        issue_rows.append(["No recognised complaint themes", 0, "-", "0.00"])
    story.append(_table(issue_rows))
    story.append(Paragraph("Priority = severity weight x summed negative sentiment intensity. Keyword-based triage aid, not a diagnosis.", small))
    story.append(Paragraph(f"Feature-request mentions this week: <b>{data['feature_requests']['count']}</b>", body))

    summary = summary or rule_based_summary(data)
    ai = bool(summary.get("ai_generated"))
    story.append(Paragraph("AI-generated recommendations (interpretation, not verified fact)" if ai else "Suggested actions (rule-based, not verified fact)", h2))
    story.append(Paragraph(escape(str(summary.get("headline", ""))), body))
    for rec in summary.get("recommendations", []):
        story.append(Paragraph(f"&bull; {escape(str(rec))}", body))
    story.append(Paragraph(escape(DISCLAIMER), small))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def _table(rows: list[list[Any]]) -> Table:
    table = Table(rows, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbe6fb")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aa1b2")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6fb")]),
            ]
        )
    )
    return table


