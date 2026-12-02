"""Signal advanced analytics dashboard (Streamlit).

A presentation layer over the shared FastAPI backend: every number shown here comes
from the same endpoints the Next.js app uses, so both interfaces always agree.
"""

from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from api_client import ApiError, SignalApi, base_url, filter_params
from PIL import Image

ASSETS = Path(__file__).parent / "assets"
DATASET_RE = re.compile(r"^[0-9a-f]{32}$")
COLORS = {"Positive": "#2e9e6b", "Neutral": "#8a90a0", "Negative": "#d6453d"}
SENTIMENTS = ["Positive", "Neutral", "Negative"]
COUNTRIES = {"us": "United States", "in": "India", "gb": "United Kingdom", "ca": "Canada", "au": "Australia", "de": "Germany"}
ORIGIN_LABEL = {"live": "Live", "cached": "Cached", "synthetic": "Synthetic demo", "upload": "CSV upload"}

icon = Image.open(ASSETS / "icon.png") if (ASSETS / "icon.png").exists() else "◉"
st.set_page_config(page_title="Signal · Advanced analytics", page_icon=icon, layout="wide")
st.markdown(
    "<style>:focus-visible{outline:3px solid #8ab8ff!important;outline-offset:2px}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}</style>",
    unsafe_allow_html=True,
)


def api() -> SignalApi:
    return st.session_state.get("_api_override") or SignalApi(base_url())  # type: ignore[no-any-return]


def guarded(fn, *args, **kwargs):  # type: ignore[no-untyped-def]
    """Call the API; show a readable, actionable error instead of a stack trace."""
    try:
        return fn(*args, **kwargs)
    except ApiError as exc:
        st.error(str(exc))
        return None


# ---------------------------------------------------------------- header
head_l, head_r = st.columns([5, 2], vertical_alignment="center")
with head_l:
    st.title("Signal 2.0 · Multi-Source Feedback Intelligence")
    st.caption("Same backend and numbers as the Signal web app. Sentiment is VADER-based; strength is not calibrated confidence.")
with head_r:
    web = os.environ.get("SIGNAL_WEB_URL")
    if web:
        st.link_button("Open the Signal web app", web)

if "dataset_id" not in st.session_state:
    from_url = str(st.query_params.get("dataset", ""))
    st.session_state.dataset_id = from_url if DATASET_RE.match(from_url) else ""

# ---------------------------------------------------------------- data source
with st.expander("1 · Load feedback", expanded=not st.session_state.dataset_id):
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Existing or demo data**")
        typed = st.text_input("Dataset ID", value=st.session_state.dataset_id, help="Paste the ID shown in the Signal web app.", max_chars=32)
        if typed != st.session_state.dataset_id and (DATASET_RE.match(typed) or typed == ""):
            st.session_state.dataset_id = typed
        elif typed and not DATASET_RE.match(typed):
            st.warning("A dataset ID is 32 lowercase hexadecimal characters.")
        if st.button("Load synthetic demo data", help="Generated sample data, always labelled synthetic."):
            meta = guarded(api().demo)
            if meta:
                st.session_state.dataset_id = meta["id"]
    with c2:
        st.markdown("**Survey CSV**")
        upload = st.file_uploader("CSV with text, date and optional rating columns", type="csv")
        if upload is not None and st.button("Import CSV"):
            res = guarded(api().upload, upload.name, upload.getvalue(), st.session_state.dataset_id or None)
            if res:
                st.session_state.dataset_id = res["dataset_id"]
                st.session_state.validation = res
                st.success(f"Imported {res['added']} reviews ({res['dropped_empty_text'] + res['dropped_bad_date']} invalid rows skipped).")

    st.markdown("**Live store reviews**")
    q_col, c_col, b_col = st.columns([4, 2, 1], vertical_alignment="bottom")
    query = q_col.text_input("App name, store URL or ID", key="app_query")
    country = c_col.selectbox("Country", list(COUNTRIES), format_func=COUNTRIES.get)
    if b_col.button("Search", type="primary") and len(query.strip()) >= 2:
        found = guarded(api().search, query.strip(), country)
        if found is not None:
            st.session_state.results = found["results"]
            for warning in found.get("warnings", []):
                st.warning(warning)
            if not found["results"]:
                st.info("No applications found. Check the spelling, paste a store URL, or enter an ID.")
    for i, r in enumerate(st.session_state.get("results", [])):
        row = st.columns([1, 6, 2], vertical_alignment="center")
        if r.get("icon"):
            row[0].image(r["icon"], width=44)
        rating = f" · {r['rating']:.1f}/5" if isinstance(r.get("rating"), (int, float)) else ""
        row[1].markdown(f"**{r['name']}** — {r['developer'] or 'developer unavailable'} · {r['store']}{rating}")
        if row[2].button("Select", key=f"sel_{i}", help=f"Select {r['name']} on {r['store']}"):
            st.session_state.selected = {**st.session_state.get("selected", {}), r["store"]: r}
    selected = st.session_state.get("selected", {})
    if selected:
        st.success("Selected: " + ", ".join(f"{v['name']} ({k})" for k, v in selected.items()))
        limit = st.slider("Reviews per store", 20, 500, 100)
        if st.button("Collect reviews", type="primary"):
            g, a = selected.get("Google Play"), selected.get("Apple App Store")
            primary = g or a
            payload = {
                "google_app_id": g["app_id"] if g else None,
                "apple_app_id": a["app_id"] if a else None,
                "country": country,
                "limit": limit,
                "dataset_id": st.session_state.dataset_id or None,
                "app": {k: primary.get(k) for k in ("name", "developer", "store", "app_id", "icon", "rating", "store_url")},
            }
            with st.spinner("Collecting reviews…"):
                res = guarded(api().collect, payload)
            if res:
                st.session_state.dataset_id = res["dataset_id"]
                st.session_state.source_statuses = res["sources"]
                for s in res["sources"]:
                    (st.success if s["status"] == "ok" else st.warning)(
                        f"{s['source']}: {s['status']} · {s['count']} reviews" + (f" · {ORIGIN_LABEL.get(s['origin'], '')}" if s.get("origin") else "") + (f" · {s['message']}" if s.get("message") else "")
                    )

dataset_id = st.session_state.dataset_id
if not dataset_id:
    st.info("Load demo data, import a CSV, or collect live reviews to see analytics.")
    st.stop()

meta = guarded(api().dataset, dataset_id)
if not meta:
    st.stop()
overall = guarded(api().analytics, dataset_id, {})
if not overall:
    st.stop()
if overall["total"] == 0:
    st.info("This dataset has no reviews yet. Collect or import feedback to continue.")
    st.stop()

st.subheader(meta["app"].get("name") or "Selected application")
badges = " · ".join(f"{ORIGIN_LABEL.get(k, k)}: {v}" for k, v in overall["provenance"]["by_origin"].items())
st.caption(f"Data origin — {badges}")
if overall["provenance"]["includes_synthetic"]:
    st.warning("This dataset contains SYNTHETIC demo data. It does not describe a real application.")

# ---------------------------------------------------------------- filters
with st.sidebar:
    st.header("Filters")
    sources = st.multiselect("Source", sorted(overall["provenance"]["by_source"]), default=sorted(overall["provenance"]["by_source"]))
    sentiments = st.multiselect("Sentiment", SENTIMENTS, default=SENTIMENTS)
    dr = overall["date_range"]
    lo, hi = date.fromisoformat(dr["start"]), date.fromisoformat(dr["end"])
    dates = st.date_input("Date range", (lo, hi), min_value=lo, max_value=hi)
    rating = st.slider("Rating", 1, 5, (1, 5), help="Reviews without a rating are kept.")
    text = st.text_input("Search review text", max_chars=100)
    st.caption(f"Dataset `{dataset_id}`")

params = filter_params(sources, sentiments, dates[0] if len(dates) == 2 else None, dates[1] if len(dates) == 2 else None, rating, text)
data = guarded(api().analytics, dataset_id, params)
if not data:
    st.stop()
if data["total"] == 0:
    st.info("No reviews match these filters. Widen the date or rating range or clear the search text.")
    st.stop()

overview, reviews_tab, insights, reports = st.tabs(["Overview", "Reviews", "Insights", "Reports"])

with overview:
    st.markdown("### Source → Engine → Insights")
    source_col, engine_col, insight_col = st.columns([1, 1.2, 2], gap="medium")
    with source_col:
        st.markdown("#### Sources")
        previous = {s["source"]: s for s in st.session_state.get("source_statuses", [])}
        source_counts = data["provenance"]["by_source"]
        for name in ["Google Play", "Apple App Store", "CSV", "Synthetic demo"]:
            with st.container(border=True):
                source = previous.get(name)
                count = source_counts.get(name, source.get("count", 0) if source else 0)
                status = source["status"] if source else ("ok" if count else "empty")
                st.markdown(f"**{name}**  \n{status.title()} · {count} reviews")
                if source and source.get("message"):
                    st.warning(source["message"])
                origin = source.get("origin") if source else None
                if origin:
                    st.caption(ORIGIN_LABEL.get(origin, origin))
        st.markdown("**Synthetic demo** is generated sample data, never store results.")
    with engine_col:
        st.markdown("#### Feedback Aggregation & Analysis Engine")
        st.caption("Shared Signal API · common analytics across both clients")
        st.metric("Reviews collected", f"{data['total']:,}")
        report = st.session_state.get("validation")
        st.metric("Duplicates removed", f"{report['dropped_duplicates']:,}" if report else "Unavailable")
        st.metric("Invalid upload rows dropped", f"{report['dropped_empty_text'] + report['dropped_bad_date']:,}" if report else "Unavailable")
        if report:
            st.caption(f"Invalid rating values normalized: {report['invalid_ratings']:,}.")
        if not report:
            st.caption("Store collection does not return validation counts.")
    with insight_col:
        st.markdown("#### Insights")
        trend_card, issue_card = st.columns(2)
        dist = pd.DataFrame(data["distribution"])
        trend = pd.DataFrame(data["trend"])
        with trend_card:
            st.markdown("**Sentiment trend**")
            st.caption("On-demand collection · + Positive · ○ Neutral · − Negative")
            if not trend.empty:
                fig = go.Figure(go.Scatter(x=trend["date"], y=trend["mean"], mode="lines+markers", line=dict(color="#4a8bf0", width=3), customdata=trend["count"], hovertemplate="%{x}<br>Score %{y:.2f}<br>%{customdata} reviews<extra></extra>"))
                fig.update_layout(height=250, margin=dict(l=5, r=5, t=10, b=5), yaxis=dict(range=[-1, 1], title="Mean score"))
                st.plotly_chart(fig, use_container_width=True, key="pipeline_trend")
            ts = data["trend_summary"]
            st.caption("Week over week: " + ("Insufficient data" if ts["direction"] == "insufficient_data" else ts["direction"].replace("_", " ") + (f" ({ts['delta']:+.2f})" if ts["delta"] is not None else "")))
            with st.expander("View trend data table"):
                st.dataframe(trend.rename(columns={"date": "Date", "mean": "Mean score", "count": "Reviews"}), hide_index=True, use_container_width=True)
        with issue_card:
            st.markdown("**Recurring issues**")
            labels = sorted({item["issue"] for item in data["issues"]})
            selected_category = st.selectbox("Issue category", ["All detected"] + labels, label_visibility="collapsed")
            issues_frame = pd.DataFrame(data["issues"])
            if selected_category != "All detected" and not issues_frame.empty:
                issues_frame = issues_frame[issues_frame["issue"] == selected_category]
            if not issues_frame.empty:
                fig = go.Figure(go.Bar(x=issues_frame["frequency"], y=issues_frame["issue"], orientation="h", marker_color="#5584cf"))
                fig.update_layout(height=250, margin=dict(l=5, r=5, t=10, b=5), xaxis_title="Mentions")
                st.plotly_chart(fig, use_container_width=True, key="pipeline_issues")
            else:
                st.info("No recognized complaint categories in this dataset.")
            with st.expander("View issue data table"):
                st.dataframe(issues_frame.rename(columns={"issue": "Category", "frequency": "Mentions"})[[c for c in ["Category", "Mentions"] if c in issues_frame.rename(columns={"issue": "Category", "frequency": "Mentions"}).columns]], hide_index=True, use_container_width=True)
        st.markdown("**Priority ranking** · severity × summed negative intensity")
        for level in ["High", "Medium", "Low"]:
            rows = [item for item in data["issues"] if item["severity_label"] == level]
            with st.expander(f"{'▲' if level == 'High' else '◆' if level == 'Medium' else '●'} {level} · {len(rows)} issues"):
                for item in rows:
                    st.write(f"**{item['issue']}** · {item['frequency']} mentions · priority {item['priority']:.2f}")
        with st.expander("View sentiment distribution"):
            st.dataframe(dist.rename(columns={"sentiment": "Sentiment", "count": "Reviews", "share": "Share"}), hide_index=True, use_container_width=True)

    st.markdown("### Weekly Insight Report")
    st.caption("The PDF and CSV use the filters selected in the sidebar.")
    report_pdf = guarded(api().pdf, dataset_id, params)
    report_csv = guarded(api().csv, dataset_id, params)
    exp_pdf, exp_csv = st.columns(2)
    if report_pdf:
        exp_pdf.download_button("▧ Generate PDF", report_pdf, "signal-weekly-report.pdf", "application/pdf", use_container_width=True)
    if report_csv:
        exp_csv.download_button("Download CSV", report_csv, "signal-feedback.csv", "text/csv", use_container_width=True)
    if st.button("Generate insight summary"):
        summary = guarded(api().summary, dataset_id, params)
        if summary:
            st.session_state.summary = summary
    summary = st.session_state.get("summary")
    if summary:
        st.markdown("**AI-generated summary**" if summary["ai_generated"] else "**Rule-based summary** (no AI configured)")
        st.write(summary["headline"])
        for recommendation in summary["recommendations"]:
            st.markdown(f"- {recommendation}")
        with st.expander("Verified facts"):
            st.json(summary["verified_facts"])

    # Legacy detailed charts remain available under Insights.

with insights:
    st.markdown("**Prioritised complaints** — priority = severity × summed negative intensity (keyword-based triage aid).")
    if data["issues"]:
        st.dataframe(pd.DataFrame(data["issues"]).rename(columns={"issue": "Issue", "frequency": "Mentions", "severity_label": "Severity", "avg_intensity": "Avg intensity", "share_of_negative": "Share of negative", "priority": "Priority"}).drop(columns=["severity"]), hide_index=True, use_container_width=True)
    else:
        st.info("No recognised complaint themes in the negative reviews.")
    fr = data["feature_requests"]
    st.markdown(f"**Feature requests** — {fr['count']} mentions")
    for ex in fr["examples"][:5]:
        st.markdown(f"> {ex['text']}  \n<small>{ex['source']} · {ex['date']}</small>", unsafe_allow_html=False)

with reports:
    st.markdown("Exports use the filters selected in the sidebar.")
    pdf = guarded(api().pdf, dataset_id, params)
    csv = guarded(api().csv, dataset_id, params)
    d1, d2 = st.columns(2)
    if pdf:
        d1.download_button("Download weekly PDF report", pdf, "signal-weekly-report.pdf", "application/pdf", use_container_width=True)
    if csv:
        d2.download_button("Download analysed CSV", csv, "signal-feedback.csv", "text/csv", use_container_width=True)

with reviews_tab:
    sort = st.selectbox("Sort", ["newest", "oldest", "most_negative", "most_positive"], format_func=lambda s: s.replace("_", " ").title())
    page = st.number_input("Page", min_value=1, value=1, step=1)
    res = guarded(api().reviews, dataset_id, params, int(page), sort)
    if res:
        st.caption(f"{res['total']} reviews · page {res['page']} of {res['pages']}")
        frame = pd.DataFrame(res["items"]).drop(columns=["review_id"])
        frame["topics"] = frame["topics"].apply(", ".join)
        st.dataframe(frame, hide_index=True, use_container_width=True, column_config={"score": st.column_config.NumberColumn("VADER score", format="%+.2f"), "strength": st.column_config.ProgressColumn("Sentiment strength (not confidence)", min_value=0, max_value=1)})
