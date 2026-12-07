import datetime as dt
import html
import io
from xml.sax.saxutils import escape as xml_escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import forest_calc as fc

# ---------------------------------------------------------------------------
# Page Configuration & Design System
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="NFMDSS · Natural Forest Management DSS",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="expanded",
)

FOREST_PALETTE = [
    "#1B4332", "#2D6A4F", "#40916C", "#52B788",
    "#B08968", "#D4A373", "#457B9D", "#7F5539",
]

SMS_COLORS = {
    "Harvestable": "#D97706",
    "Future crop tree": "#10B981",
    "Retention": "#2D6A4F",
    "Protected": "#0284C7",
    "Further assessment": "#DC2626",
}

CONDITION_COLORS = {
    "Good": "#2D6A4F",
    "Damaged": "#D97706",
    "Hollow": "#9C6644",
    "Dead": "#DC2626",
}

SLOPE_COLORS = ["#2D6A4F", "#52B788", "#E9C46A", "#F4A261", "#E76F51"]

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

/* Typography scoped safely so Streamlit Material Symbols icons never break */
html, body, .stApp, .stMarkdown, p, li, label, input, textarea, select, button {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}
h1, .nf-display {
    font-family: 'Fraunces', Georgia, serif !important;
    letter-spacing: -0.02em;
}
h2, h3 {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    color: #14261C;
    font-weight: 700;
    letter-spacing: -0.015em;
}

/* Main canvas subtle botanical ambiance */
.stApp {
    background: radial-gradient(circle at 88% 4%, rgba(82, 183, 136, 0.08), transparent 36%),
                radial-gradient(circle at 10% 95%, rgba(176, 137, 104, 0.07), transparent 40%),
                #F4F7F5;
}
.block-container {
    padding-top: 1.75rem;
    padding-bottom: 3rem;
    max-width: 1380px;
}

/* Deep Evergreen Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0D2419 0%, #163A2A 52%, #112C20 100%);
    border-right: 1px solid rgba(200, 162, 106, 0.18);
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stCaption {
    color: #E6F2EB !important;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(230, 242, 235, 0.14);
}

/* Sidebar Radio Navigation Pills */
[data-testid="stSidebar"] div[role="radiogroup"] {
    gap: 0.25rem;
}
[data-testid="stSidebar"] div[role="radiogroup"] > label {
    padding: 0.48rem 0.72rem;
    border-radius: 10px;
    border: 1px solid transparent;
    transition: all 0.16s ease;
    margin-bottom: 0;
}
[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
    background: rgba(255, 255, 255, 0.08);
    border-color: rgba(230, 242, 235, 0.14);
}
[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
    background: linear-gradient(90deg, rgba(82, 183, 136, 0.26), rgba(82, 183, 136, 0.10));
    border-color: rgba(116, 198, 157, 0.42);
    box-shadow: inset 3px 0 0 #74C69D;
}
[data-testid="stSidebar"] div[role="radiogroup"] > label p {
    font-size: 0.88rem;
    font-weight: 500;
    color: #ECF7F0 !important;
}

/* Sidebar Inputs & File Uploader High-Contrast Polish */
[data-testid="stSidebar"] [data-testid="stNumberInput"] input {
    background-color: rgba(255, 255, 255, 0.10) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(230, 242, 235, 0.22) !important;
    border-radius: 8px;
}
[data-testid="stSidebar"] [data-testid="stNumberInput"] button {
    background-color: rgba(255, 255, 255, 0.10) !important;
    color: #FFFFFF !important;
    border-color: rgba(230, 242, 235, 0.22) !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
    background-color: rgba(255, 255, 255, 0.07) !important;
    border: 1px dashed rgba(200, 162, 106, 0.55) !important;
    border-radius: 10px;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] * {
    color: #E6F2EB !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {
    background-color: #2D6A4F !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 7px;
}

/* Sidebar Brand Card */
.nf-brand {
    background: linear-gradient(135deg, rgba(255,255,255,0.09), rgba(255,255,255,0.03));
    border: 1px solid rgba(200, 162, 106, 0.28);
    border-radius: 14px;
    padding: 0.95rem 1rem;
    margin-bottom: 1rem;
}
.nf-brand-row {
    display: flex;
    align-items: center;
    gap: 0.65rem;
}
.nf-brand-icon {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, #40916C, #1B4332);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.25rem;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
.nf-brand-title {
    font-family: 'Fraunces', Georgia, serif;
    font-size: 1.22rem;
    font-weight: 700;
    color: #FFFFFF;
    line-height: 1.1;
}
.nf-brand-sub {
    font-size: 0.72rem;
    color: #B7D8C5;
    letter-spacing: 0.03em;
    margin-top: 2px;
}

/* Hero Banner (Home) & Editorial Header (Subpages) */
.nf-hero {
    background: linear-gradient(125deg, #0F2B1F 0%, #1B4332 58%, #265943 100%);
    border-radius: 18px;
    padding: 1.9rem 2.1rem;
    margin-bottom: 1.35rem;
    color: #F4FAF6;
    border: 1px solid rgba(200, 162, 106, 0.30);
    box-shadow: 0 12px 32px rgba(15, 43, 31, 0.14);
    position: relative;
    overflow: hidden;
}
.nf-hero::after {
    content: "";
    position: absolute;
    right: -60px;
    top: -60px;
    width: 240px;
    height: 240px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(116, 198, 157, 0.22), transparent 70%);
    pointer-events: none;
}
.nf-page-header {
    background: #FFFFFF;
    border: 1px solid #DFE8E2;
    border-left: 5px solid #2D6A4F;
    border-radius: 14px;
    padding: 1.25rem 1.55rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 4px 16px rgba(15, 43, 31, 0.04);
}
.nf-eyebrow {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.11em;
    color: #C8A26A;
    margin-bottom: 0.35rem;
}
.nf-page-header .nf-eyebrow {
    color: #2D6A4F;
}
.nf-hero-title {
    font-family: 'Fraunces', Georgia, serif;
    font-size: 2rem;
    font-weight: 700;
    color: #FFFFFF;
    margin: 0 0 0.4rem 0;
    line-height: 1.15;
}
.nf-page-title {
    font-family: 'Fraunces', Georgia, serif;
    font-size: 1.65rem;
    font-weight: 700;
    color: #14261C;
    margin: 0 0 0.3rem 0;
    line-height: 1.18;
}
.nf-hero-sub {
    color: #D2E7DA;
    font-size: 0.95rem;
    margin: 0 0 1rem 0;
    max-width: 780px;
    line-height: 1.5;
}
.nf-page-sub {
    color: #4D6257;
    font-size: 0.92rem;
    margin: 0;
    line-height: 1.48;
}

/* Status Pills */
.nf-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-top: 0.75rem;
}
.nf-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.72rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    letter-spacing: 0.01em;
}
.nf-pill-sim {
    background: rgba(245, 158, 11, 0.18);
    color: #FDE68A;
    border: 1px solid rgba(245, 158, 11, 0.45);
}
.nf-pill-field {
    background: rgba(16, 185, 129, 0.22);
    color: #A7F3D0;
    border: 1px solid rgba(16, 185, 129, 0.45);
}
.nf-pill-neutral {
    background: rgba(255, 255, 255, 0.11);
    color: #E9F5EC;
    border: 1px solid rgba(255, 255, 255, 0.18);
}
.nf-pill-light-sim {
    background: #FEF3C7;
    color: #92400E;
    border: 1px solid #FCD34D;
}
.nf-pill-light-field {
    background: #D1FAE5;
    color: #065F46;
    border: 1px solid #6EE7B7;
}
.nf-pill-light-neutral {
    background: #EDF3EE;
    color: #1B4332;
    border: 1px solid #D3E1D7;
}

/* KPI Grid Cards */
.nf-kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
    gap: 0.9rem;
    margin-bottom: 1.25rem;
}
.nf-kpi {
    background: #FFFFFF;
    border: 1px solid #E0E9E3;
    border-top: 3.5px solid #2D6A4F;
    border-radius: 14px;
    padding: 1rem 1.15rem;
    box-shadow: 0 4px 16px rgba(15, 43, 31, 0.04);
    transition: transform 0.16s ease, box-shadow 0.16s ease;
}
.nf-kpi:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(15, 43, 31, 0.08);
}
.nf-kpi-label {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #596E62;
    margin-bottom: 0.42rem;
}
.nf-kpi-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.62rem;
    font-weight: 600;
    color: #14261C;
    line-height: 1.15;
}
.nf-kpi-sub {
    font-size: 0.78rem;
    color: #5C7266;
    margin-top: 0.35rem;
    display: flex;
    align-items: center;
    gap: 0.35rem;
    flex-wrap: wrap;
}
.nf-delta-up {
    background: #D1FAE5;
    color: #065F46;
    padding: 0.1rem 0.42rem;
    border-radius: 6px;
    font-weight: 600;
    font-size: 0.73rem;
}
.nf-delta-down {
    background: #FEF3C7;
    color: #92400E;
    padding: 0.1rem 0.42rem;
    border-radius: 6px;
    font-weight: 600;
    font-size: 0.73rem;
}
.nf-delta-neutral {
    background: #EDF3EE;
    color: #2D6A4F;
    padding: 0.1rem 0.42rem;
    border-radius: 6px;
    font-weight: 600;
    font-size: 0.73rem;
}

/* Native Streamlit Bordered Containers turned into crisp elevated cards */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border-radius: 14px !important;
    border: 1px solid #DFE8E2 !important;
    box-shadow: 0 4px 16px rgba(15, 43, 31, 0.04);
    padding: 0.35rem 0.45rem;
}

/* Tabs Styling */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.45rem;
    background: #E8F0EA;
    padding: 0.32rem;
    border-radius: 12px;
    margin-bottom: 1rem;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 9px;
    padding: 0.45rem 1rem;
    font-weight: 600;
    color: #2E4739;
    border: none !important;
}
.stTabs [aria-selected="true"] {
    background: #FFFFFF !important;
    color: #1B4332 !important;
    box-shadow: 0 2px 8px rgba(15, 43, 31, 0.08);
}

/* Buttons */
.stButton > button, .stDownloadButton > button {
    border-radius: 10px;
    font-weight: 600;
    border: 1px solid #2D6A4F;
    transition: all 0.15s ease;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #1B4332, #2D6A4F);
    color: #FFFFFF;
    border: none;
}
.stDownloadButton > button:hover, .stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(27, 67, 50, 0.16);
}

/* Reference & Formula Cards */
.nf-ref-card {
    background: #FFFFFF;
    border: 1px solid #DFE8E2;
    border-radius: 14px;
    padding: 1.15rem 1.3rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 3px 12px rgba(15, 43, 31, 0.035);
}
.nf-ref-tag {
    display: inline-block;
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #2D6A4F;
    background: #EAF4EE;
    padding: 0.18rem 0.55rem;
    border-radius: 6px;
    margin-bottom: 0.45rem;
}
.nf-ref-title {
    font-weight: 700;
    color: #14261C;
    font-size: 0.96rem;
    margin-bottom: 0.2rem;
}
.nf-ref-meta {
    color: #546A5E;
    font-size: 0.85rem;
    line-height: 1.45;
}

/* Subtle Callout */
.nf-callout {
    border-radius: 12px;
    padding: 0.85rem 1.05rem;
    font-size: 0.88rem;
    line-height: 1.5;
    margin: 0.65rem 0 1rem 0;
}
.nf-callout-info {
    background: #EDF6F0;
    border-left: 4px solid #2D6A4F;
    color: #18392B;
}
.nf-callout-warn {
    background: #FEF8EC;
    border-left: 4px solid #D97706;
    color: #78350F;
}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cached Data & Computation Helpers
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_sample_data():
    return fc.simulate_sample()


@st.cache_data(show_spinner=False)
def load_csv_bytes(file_bytes):
    return pd.read_csv(io.BytesIO(file_bytes))


@st.cache_data(show_spinner=False)
def compute_spatial(df, k, radius, buffer_m):
    return fc.spatial_indices(df, k=k, radius=radius, buffer_m=buffer_m)


# ---------------------------------------------------------------------------
# UI & Visualization Helpers
# ---------------------------------------------------------------------------
def fmt_metric(val, decimals=1):
    return "N/A" if pd.isna(val) else f"{val:.{decimals}f}"


def style_fig(fig, height=400, legend_top=True, square=False):
    """Apply unified botanical editorial styling to every Plotly figure."""
    layout_kwargs = dict(
        height=height,
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#1C3126", size=12.5),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=46, r=24, t=54, b=46),
        title=dict(font=dict(size=15, color="#14261C"), x=0.01, xanchor="left"),
        hoverlabel=dict(
            bgcolor="#14261C",
            bordercolor="#14261C",
            font=dict(family="Plus Jakarta Sans, sans-serif", size=12, color="#F4FAF6"),
        ),
        xaxis=dict(
            gridcolor="#EBF0EC",
            zerolinecolor="#DCE6DF",
            linecolor="#DCE6DF",
            tickfont=dict(color="#4A6054"),
        ),
        yaxis=dict(
            gridcolor="#EBF0EC",
            zerolinecolor="#DCE6DF",
            linecolor="#DCE6DF",
            tickfont=dict(color="#4A6054"),
        ),
    )
    if legend_top:
        layout_kwargs["legend"] = dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            title_text="",
            font=dict(size=11.5, color="#334C3E"),
        )
    fig.update_layout(**layout_kwargs)
    if square:
        fig.update_yaxes(scaleanchor="x", scaleratio=1)
    return fig


def render_hero(eyebrow, title, subtitle, is_simulated, src_label, tree_count, area_ha, dark=False):
    """Render either the Home full-bleed forest hero or a crisp editorial subpage header."""
    pill_kind = ("nf-pill-sim" if is_simulated else "nf-pill-field") if dark else (
        "nf-pill-light-sim" if is_simulated else "nf-pill-light-field"
    )
    pill_neutral = "nf-pill-neutral" if dark else "nf-pill-light-neutral"
    badge_text = "Simulated Demo Dataset" if is_simulated else "Uploaded Field Dataset"
    container_cls = "nf-hero" if dark else "nf-page-header"
    title_cls = "nf-hero-title" if dark else "nf-page-title"
    sub_cls = "nf-hero-sub" if dark else "nf-page-sub"

    st.markdown(
        f"""
        <div class="{container_cls}">
            <div class="nf-eyebrow">{html.escape(eyebrow)}</div>
            <div class="{title_cls}">{html.escape(title)}</div>
            <p class="{sub_cls}">{html.escape(subtitle)}</p>
            <div class="nf-pills">
                <span class="nf-pill {pill_kind}">● {html.escape(badge_text)}</span>
                <span class="nf-pill {pill_neutral}">🌲 {tree_count:,} stems</span>
                <span class="nf-pill {pill_neutral}">📐 {area_ha:.2f} ha</span>
                <span class="nf-pill {pill_neutral}">📁 {html.escape(src_label)}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_grid(cards):
    """Render responsive elevated KPI cards.

    Each item in `cards` is a dict:
      label, value, sub (optional), accent (optional hex), delta (optional), delta_tone ('up'|'down'|'neutral')
    """
    chunks = ['<div class="nf-kpi-grid">']
    for item in cards:
        accent = item.get("accent", "#2D6A4F")
        delta_html = ""
        if item.get("delta"):
            tone = item.get("delta_tone", "neutral")
            tone_cls = f"nf-delta-{tone}"
            delta_html = f'<span class="{tone_cls}">{html.escape(str(item["delta"]))}</span>'
        sub_text = html.escape(str(item.get("sub", "")))
        sub_html = f'<div class="nf-kpi-sub">{delta_html}<span>{sub_text}</span></div>' if (delta_html or sub_text) else ""
        chunks.append(
            f'<div class="nf-kpi" style="border-top-color:{accent};">'
            f'<div class="nf-kpi-label">{html.escape(str(item["label"]))}</div>'
            f'<div class="nf-kpi-value">{html.escape(str(item["value"]))}</div>'
            f'{sub_html}'
            f'</div>'
        )
    chunks.append("</div>")
    st.markdown("".join(chunks), unsafe_allow_html=True)


def render_callout(text, tone="info"):
    cls = "nf-callout-warn" if tone == "warn" else "nf-callout-info"
    st.markdown(f'<div class="nf-callout {cls}">{html.escape(text)}</div>', unsafe_allow_html=True)


def build_pdf_report(title, src, df, area_ha, sms_df=None):
    """Generate a styled botanical-green PDF assessment report with ReportLab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    forest_dark = colors.HexColor("#1B4332")
    forest_mid = colors.HexColor("#2D6A4F")
    tint_bg = colors.HexColor("#F1F7F3")
    border_col = colors.HexColor("#D4E2D9")
    muted_col = colors.HexColor("#52665B")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NFPdfTitle", parent=styles["Title"],
        fontName="Helvetica-Bold", fontSize=18, leading=22,
        textColor=colors.white, alignment=0,
    )
    sub_style = ParagraphStyle(
        "NFPdfSub", parent=styles["Normal"],
        fontName="Helvetica", fontSize=9.5, leading=13,
        textColor=colors.HexColor("#D2E7DA"),
    )
    section_style = ParagraphStyle(
        "NFPdfSec", parent=styles["Heading2"],
        fontName="Helvetica-Bold", fontSize=12, leading=16,
        textColor=forest_dark, spaceBefore=10, spaceAfter=6,
    )
    footer_style = ParagraphStyle(
        "NFPdfFoot", parent=styles["Italic"],
        fontName="Helvetica-Oblique", fontSize=8.5, leading=12,
        textColor=muted_col,
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=1.8 * cm, bottomMargin=1.8 * cm,
    )
    avail_w = A4[0] - 4 * cm

    # Banner Header
    banner = Table(
        [[Paragraph(xml_escape(title), title_style)],
         [Paragraph(xml_escape(f"Generated {dt.date.today().isoformat()}  |  Area: {area_ha:.2f} ha  |  Stems: {len(df):,}  |  Source: {src}"), sub_style)]],
        colWidths=[avail_w],
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), forest_dark),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (0, 0), 14),
        ("BOTTOMPADDING", (0, 0), (0, 0), 4),
        ("TOPPADDING", (0, 1), (0, 1), 2),
        ("BOTTOMPADDING", (0, 1), (0, 1), 12),
    ]))

    h_val, h_cnt = fc.hdom(df, area_ha)
    dip = fc.dipterocarp_share(df)
    summary = {
        **fc.stand_metrics(df, area_ha),
        **fc.diversity(df),
        f"Dominant height Hdom (m, top {h_cnt} trees)": h_val,
        "Site quality class (illustrative)": fc.site_class(h_val),
        "Dipterocarp stem share (%)": dip["stem_pct"],
        "Dipterocarp basal area share (%)": dip["ba_pct"],
    }

    metric_rows = [["Metric", "Value"]]
    for k, v in summary.items():
        val_str = str(v) if isinstance(v, str) else fmt_metric(v, 2)
        metric_rows.append([str(k), val_str])

    metric_table = Table(metric_rows, colWidths=[avail_w * 0.72, avail_w * 0.28])
    metric_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), forest_mid),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, tint_bg]),
        ("GRID", (0, 0), (-1, -1), 0.5, border_col),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    story = [
        banner,
        Spacer(1, 14),
        Paragraph("Stand Structure, Diversity & Site Summary", section_style),
        metric_table,
    ]

    if sms_df is not None and not sms_df.empty:
        counts = sms_df["class_"].value_counts()
        sms_rows = [["SMS Prescription Class", "Trees", "Share (%)"]]
        for cls_name, cnt in counts.items():
            sms_rows.append([str(cls_name), f"{int(cnt):,}", f"{100.0 * cnt / len(sms_df):.1f}%"])
        sms_table = Table(sms_rows, colWidths=[avail_w * 0.56, avail_w * 0.22, avail_w * 0.22])
        sms_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), forest_mid),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, tint_bg]),
            ("GRID", (0, 0), (-1, -1), 0.5, border_col),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.extend([
            Spacer(1, 12),
            Paragraph("Default SMS Prescription Breakdown (60/50 cm, 25° max slope)", section_style),
            sms_table,
        ])

    story.extend([
        Spacer(1, 16),
        Paragraph(
            "Disclaimer: Educational & decision-support output generated by NFMDSS. "
            "Verify cutting limits, protected species lists, and residual stocking standards against current Forestry Department Peninsular Malaysia (FDPM) guidelines.",
            footer_style,
        ),
    ])

    doc.build(story)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Sidebar Navigation & Data Loading
# ---------------------------------------------------------------------------
NAV_ITEMS = [
    ("Home Dashboard", "🌿  Home Dashboard"),
    ("Forest Inventory", "📋  Forest Inventory"),
    ("Physiographic & Map", "🗺️  Physiographic & Map"),
    ("Site Index & Canopy Height", "📏  Site Index & Canopy"),
    ("Stand Structure", "📊  Stand Structure"),
    ("Spatial Heterogeneity", "🧭  Spatial Heterogeneity"),
    ("SMS & RIL Management", "🪓  SMS & RIL Management"),
    ("Learning Centre", "🎓  Learning Centre"),
    ("Reports & Export", "📄  Reports & Export"),
    ("References", "📚  References"),
]
NAV_LABELS = {key: label for key, label in NAV_ITEMS}
NAV_KEYS = [key for key, _ in NAV_ITEMS]

st.sidebar.markdown(
    """
    <div class="nf-brand">
        <div class="nf-brand-row">
            <div class="nf-brand-icon">🌳</div>
            <div>
                <div class="nf-brand-title">NFMDSS</div>
                <div class="nf-brand-sub">Hill Dipterocarp Forest DSS</div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

page = st.sidebar.radio(
    "Navigation",
    NAV_KEYS,
    format_func=lambda k: NAV_LABELS[k],
    label_visibility="collapsed",
)

st.sidebar.markdown("---")
st.sidebar.markdown("**Plot & Dataset Controls**")
area = st.sidebar.number_input("Plot / study area (ha)", 0.01, 10000.0, 1.0, step=0.25)
up = st.sidebar.file_uploader("Upload inventory CSV", type="csv")

if up is not None:
    try:
        raw_df = load_csv_bytes(up.getvalue())
    except Exception as exc:
        st.error(f"Could not read CSV file: {exc}")
        st.stop()
    is_simulated = False
    src_short = up.name
    src = f"Uploaded: {up.name} ({dt.date.today()})"
else:
    raw_df = load_sample_data()
    is_simulated = True
    src_short = "Sample (300 trees)"
    src = "SIMULATED sample dataset (demonstration only, not field data)"

issues = fc.validate(raw_df)
if issues:
    st.error("Data validation failed: " + "; ".join(issues))
    st.stop()

df = fc.prepare_dataframe(raw_df)
st.sidebar.caption(f"Active source: {src}")


# ---------------------------------------------------------------------------
# 1. Home Dashboard
# ---------------------------------------------------------------------------
if page == "Home Dashboard":
    render_hero(
        eyebrow="Malaysian Hill Dipterocarp Forest · Decision Support",
        title="Natural Forest Management System",
        subtitle="Integrated stand inventory, phytosociology, spatial heterogeneity, and Selective Management System (SMS) / Reduced Impact Logging (RIL) analytics.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
        dark=True,
    )

    m = fc.stand_metrics(df, area)
    dip = fc.dipterocarp_share(df)
    h_val, _ = fc.hdom(df, area)

    render_kpi_grid([
        {
            "label": "Stem Density",
            "value": f"{fmt_metric(m['Stem density (N/ha)'], 1)}",
            "sub": "trees / ha",
            "delta": f"{len(df):,} total",
            "delta_tone": "neutral",
            "accent": "#1B4332",
        },
        {
            "label": "Basal Area",
            "value": f"{fmt_metric(m['Basal area (m²/ha)'], 1)} m²/ha",
            "sub": f"{dip['ba_pct']:.0f}% Dipterocarp BA",
            "accent": "#2D6A4F",
        },
        {
            "label": "Mean DBH",
            "value": f"{fmt_metric(m['Mean DBH (cm)'], 1)} cm",
            "sub": f"Max {df['dbh_cm'].max():.1f} cm",
            "accent": "#40916C",
        },
        {
            "label": "Mean / Top Height",
            "value": f"{fmt_metric(m['Mean height (m)'], 1)} m",
            "sub": f"Hdom {fmt_metric(h_val, 1)} m ({fc.site_class(h_val)})",
            "accent": "#B08968",
        },
        {
            "label": "Species Richness",
            "value": f"{int(m['Species richness (S)'])}",
            "sub": f"{dip['stem_pct']:.0f}% Dipterocarp stems",
            "accent": "#457B9D",
        },
    ])

    col_left, col_right = st.columns([1.45, 1.0], gap="medium")
    with col_left:
        with st.container(border=True):
            fig_dbh = px.histogram(
                df, x="dbh_cm", nbins=22,
                color_discrete_sequence=["#2D6A4F"],
                labels={"dbh_cm": "DBH (cm)", "count": "Trees"},
                title="Diameter at Breast Height (DBH) Distribution",
            )
            fig_dbh.update_traces(marker_line_color="#FFFFFF", marker_line_width=1, opacity=0.92)
            fig_dbh.add_vline(
                x=float(df["dbh_cm"].mean()), line_dash="dash", line_color="#B08968", line_width=2,
                annotation_text=f"Mean {df['dbh_cm'].mean():.1f} cm",
                annotation_position="top right",
                annotation_font_color="#7F5539",
            )
            st.plotly_chart(style_fig(fig_dbh, height=380, legend_top=False), use_container_width=True)

    with col_right:
        with st.container(border=True):
            fam_counts = df["family"].value_counts().reset_index()
            fam_counts.columns = ["family", "trees"]
            fig_fam = px.pie(
                fam_counts, names="family", values="trees", hole=0.58,
                color_discrete_sequence=FOREST_PALETTE,
                title="Botanical Family Composition",
            )
            fig_fam.update_traces(textposition="inside", textinfo="percent", insidetextorientation="horizontal")
            st.plotly_chart(style_fig(fig_fam, height=380, legend_top=False), use_container_width=True)

    col_b1, col_b2 = st.columns([1.2, 1.0], gap="medium")
    with col_b1:
        with st.container(border=True):
            sp_top = df["species"].value_counts().head(8).sort_values()
            fig_sp = px.bar(
                x=sp_top.values, y=sp_top.index, orientation="h",
                labels={"x": "Stems", "y": ""},
                color_discrete_sequence=["#40916C"],
                title="Most Abundant Tree Species",
            )
            fig_sp.update_traces(marker_line_width=0)
            st.plotly_chart(style_fig(fig_sp, height=320, legend_top=False), use_container_width=True)

    with col_b2:
        with st.container(border=True):
            cond_counts = df["condition"].value_counts()
            cond_colors = [CONDITION_COLORS.get(c, "#52665B") for c in cond_counts.index]
            fig_cond = px.bar(
                x=cond_counts.index, y=cond_counts.values,
                labels={"x": "Tree Condition", "y": "Stems"},
                title="Stand Health & Stem Condition",
            )
            fig_cond.update_traces(marker_color=cond_colors)
            st.plotly_chart(style_fig(fig_cond, height=320, legend_top=False), use_container_width=True)


# ---------------------------------------------------------------------------
# 2. Forest Inventory
# ---------------------------------------------------------------------------
elif page == "Forest Inventory":
    render_hero(
        eyebrow="Field Registry & Quality Control",
        title="Forest Inventory Explorer",
        subtitle="Inspect, filter, and export validated tree-level inventory records. Required fields: " + ", ".join(fc.REQUIRED) + " (optional: slope_deg).",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns(4)
        comp_sel = f1.multiselect("Compartment", sorted(df["compartment"].unique()))
        fam_sel = f2.multiselect("Family", sorted(df["family"].unique()))
        cond_sel = f3.multiselect("Condition", sorted(df["condition"].unique()))
        dbh_min, dbh_max = float(df["dbh_cm"].min()), float(df["dbh_cm"].max())
        if dbh_min < dbh_max:
            dbh_range = f4.slider("DBH range (cm)", dbh_min, dbh_max, (dbh_min, dbh_max))
        else:
            dbh_range = (dbh_min, dbh_max)
            f4.caption(f"Fixed DBH: {dbh_min:.1f} cm")

    filt = df.copy()
    if comp_sel:
        filt = filt[filt["compartment"].isin(comp_sel)]
    if fam_sel:
        filt = filt[filt["family"].isin(fam_sel)]
    if cond_sel:
        filt = filt[filt["condition"].isin(cond_sel)]
    filt = filt[(filt["dbh_cm"] >= dbh_range[0]) & (filt["dbh_cm"] <= dbh_range[1])]

    render_kpi_grid([
        {"label": "Matching Stems", "value": f"{len(filt):,}", "sub": f"{100.0 * len(filt) / len(df):.1f}% of dataset", "accent": "#1B4332"},
        {"label": "Filtered Basal Area", "value": f"{fc.basal_area(filt['dbh_cm']).sum():.2f} m²", "sub": "Total in selection", "accent": "#2D6A4F"},
        {"label": "Mean DBH", "value": f"{fmt_metric(filt['dbh_cm'].mean() if not filt.empty else float('nan'), 1)} cm", "sub": "Selected stems", "accent": "#40916C"},
        {"label": "Unique Species", "value": f"{filt['species'].nunique()}", "sub": f"Across {filt['compartment'].nunique()} compartments", "accent": "#B08968"},
    ])

    with st.container(border=True):
        col_cfg = {
            "dbh_cm": st.column_config.ProgressColumn(
                "DBH (cm)", format="%.1f cm", min_value=0.0, max_value=float(max(df["dbh_cm"].max(), 1.0))
            ),
            "height_m": st.column_config.ProgressColumn(
                "Height (m)", format="%.1f m", min_value=0.0, max_value=float(max(df["height_m"].max(), 1.0))
            ),
            "x": st.column_config.NumberColumn("X (m)", format="%.1f"),
            "y": st.column_config.NumberColumn("Y (m)", format="%.1f"),
        }
        if "slope_deg" in filt.columns:
            col_cfg["slope_deg"] = st.column_config.NumberColumn("Slope (°)", format="%.0f°")

        st.dataframe(filt, use_container_width=True, height=460, column_config=col_cfg)

        b1, b2, _ = st.columns([1.2, 1.2, 2.6])
        b1.download_button(
            "⬇️ Download filtered CSV",
            filt.to_csv(index=False),
            "inventory_filtered.csv",
            mime="text/csv",
            use_container_width=True,
        )
        b2.download_button(
            "📋 Download CSV template (20 rows)",
            df.head(20).to_csv(index=False),
            "inventory_sample.csv",
            mime="text/csv",
            use_container_width=True,
        )


# ---------------------------------------------------------------------------
# 3. Physiographic & Map
# ---------------------------------------------------------------------------
elif page == "Physiographic & Map":
    render_hero(
        eyebrow="Terrain & Stem Cartography",
        title="Study Area Map & Physiography",
        subtitle="Explore local X–Y stem positions scaled by DBH alongside tree-level terrain slope severity classes.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    with st.container(border=True):
        c1, c2 = st.columns([1.3, 1.3])
        col = c1.selectbox("Colour stems by", ["compartment", "species", "condition", "family", "dbh_cm", "height_m"])
        comp_filter = c2.multiselect("Filter compartments (all shown if blank)", sorted(df["compartment"].unique()))

    plot_df = df[df["compartment"].isin(comp_filter)] if comp_filter else df

    with st.container(border=True):
        scatter_kwargs = dict(
            x="x", y="y", color=col, size="dbh_cm", size_max=18,
            hover_data=fc.REQUIRED,
            labels={"x": "Local Easting X (m)", "y": "Local Northing Y (m)"},
            title="Stem Distribution Map (True 1:1 Spatial Aspect)",
        )
        if col == "condition":
            scatter_kwargs["color_discrete_map"] = CONDITION_COLORS
        elif col in ("compartment", "species", "family"):
            scatter_kwargs["color_discrete_sequence"] = FOREST_PALETTE
        else:
            scatter_kwargs["color_continuous_scale"] = "YlGn"

        fig_map = px.scatter(plot_df, **scatter_kwargs)
        fig_map.update_traces(marker=dict(line=dict(width=0.6, color="rgba(20,38,28,0.45)"), opacity=0.88))
        if not plot_df.empty:
            fig_map.add_shape(
                type="rect",
                x0=float(df["x"].min()), y0=float(df["y"].min()),
                x1=float(df["x"].max()), y1=float(df["y"].max()),
                line=dict(color="#95B8A5", width=1.2, dash="dot"),
                fillcolor="rgba(0,0,0,0)",
            )
        st.plotly_chart(style_fig(fig_map, height=500, square=True), use_container_width=True)

    if "slope_deg" in plot_df.columns and plot_df["slope_deg"].notna().any():
        sc = fc.slope_classes(plot_df["slope_deg"])
        steep_pct = 100.0 * (plot_df["slope_deg"] > 25).mean()
        render_kpi_grid([
            {"label": "Mean Slope", "value": f"{plot_df['slope_deg'].mean():.1f}°", "sub": "Tree-level terrain", "accent": "#2D6A4F"},
            {"label": "Max Slope", "value": f"{plot_df['slope_deg'].max():.0f}°", "sub": "Steepest recorded stem", "accent": "#D97706"},
            {"label": "Above 25° Limit", "value": f"{steep_pct:.1f}%", "sub": "Very steep / extreme terrain", "accent": "#DC2626"},
        ])
        with st.container(border=True):
            fig_slope = px.bar(
                x=sc.index, y=sc.values,
                labels={"x": "Terrain Slope Class (°)", "y": "Trees"},
                text=sc.values,
                title="Terrain Slope Distribution",
            )
            fig_slope.update_traces(marker_color=SLOPE_COLORS, textposition="outside")
            st.plotly_chart(style_fig(fig_slope, height=340, legend_top=False), use_container_width=True)

    render_callout(
        "Roadmap note: GeoTIFF/DEM raster import, shapefile overlays, and Folium satellite base maps are planned for a future GIS release.",
        tone="warn",
    )


# ---------------------------------------------------------------------------
# 4. Site Index & Canopy Height
# ---------------------------------------------------------------------------
elif page == "Site Index & Canopy Height":
    render_hero(
        eyebrow="Productivity & Remote Sensing Calibration",
        title="Site Index (Hdom) & Canopy Height",
        subtitle="Estimate dominant canopy height from the largest-DBH cohort and benchmark field Hdom against real GEDI LiDAR observations.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    tab_allom, tab_gedi = st.tabs(["🌲 Canopy Height & Site Index", "🛰️ GEDI LiDAR Validation"])

    with tab_allom:
        with st.container(border=True):
            n_dom = st.number_input("Dominant cohort size (largest-DBH trees per ha)", 10, 500, 100, step=10)
        h_val, k_used = fc.hdom(df, area, n_dom)
        s_cls = fc.site_class(h_val)

        render_kpi_grid([
            {"label": "Dominant Height (Hdom)", "value": f"{fmt_metric(h_val, 1)} m", "sub": f"Mean of top {k_used} largest-DBH trees", "accent": "#1B4332"},
            {"label": "Illustrative Site Class", "value": s_cls, "sub": "Bounds: 25 / 30 / 35 m", "accent": "#B08968"},
            {"label": "Max Canopy Height", "value": f"{df['height_m'].max():.1f} m", "sub": "Tallest measured tree", "accent": "#2D6A4F"},
            {"label": "Height / DBH Ratio", "value": f"{(df['height_m'] / (df['dbh_cm'] / 100.0)).median():.1f}", "sub": "Median slenderness index", "accent": "#457B9D"},
        ])

        with st.container(border=True):
            fig_hd = px.scatter(
                df, x="dbh_cm", y="height_m", color="species",
                color_discrete_sequence=FOREST_PALETTE,
                labels={"dbh_cm": "DBH (cm)", "height_m": "Total Height (m)"},
                title="Height–DBH Allometric Canopy Profile",
            )
            fig_hd.update_traces(marker=dict(size=8, opacity=0.82, line=dict(width=0.5, color="#FFFFFF")))
            if pd.notna(h_val):
                fig_hd.add_hline(
                    y=h_val, line_dash="dash", line_color="#B08968", line_width=2,
                    annotation_text=f"Hdom = {h_val:.1f} m",
                    annotation_position="bottom right",
                    annotation_font_color="#7F5539",
                )
            st.plotly_chart(style_fig(fig_hd, height=440), use_container_width=True)

        render_callout("Class thresholds (25 / 30 / 35 m) are illustrative; calibrate against local dipterocarp site-index curves before operational use.")

    with tab_gedi:
        with st.container(border=True):
            st.markdown("**Upload real GEDI-derived validation dataset**")
            st.caption("Expected CSV columns: `field_hdom`, `gedi_height`. No synthetic GEDI observations are ever fabricated.")
            g = st.file_uploader("Upload GEDI vs field CSV", type="csv")

        if g is not None:
            try:
                gd = load_csv_bytes(g.getvalue())
            except Exception as exc:
                st.error(f"Could not read GEDI CSV: {exc}")
                gd = None

            if gd is not None:
                needed = {"field_hdom", "gedi_height"}
                if not needed.issubset(gd.columns):
                    st.error(f"GEDI CSV must contain columns: {sorted(needed)}")
                else:
                    gd = gd.copy()
                    gd["field_hdom"] = pd.to_numeric(gd["field_hdom"], errors="coerce")
                    gd["gedi_height"] = pd.to_numeric(gd["gedi_height"], errors="coerce")
                    gd = gd.dropna(subset=["field_hdom", "gedi_height"])
                    if gd.empty:
                        st.warning("No valid numeric pairs found in uploaded GEDI file.")
                    else:
                        vm = fc.validation_metrics(gd["field_hdom"], gd["gedi_height"])
                        render_kpi_grid([
                            {"label": "Matched Plots (n)", "value": f"{vm['n']:,}", "sub": "Valid pairs", "accent": "#1B4332"},
                            {"label": "Mean Bias", "value": f"{fmt_metric(vm['Bias'], 2)} m", "sub": "GEDI − Field", "accent": "#457B9D"},
                            {"label": "MAE", "value": f"{fmt_metric(vm['MAE'], 2)} m", "sub": "Mean absolute error", "accent": "#B08968"},
                            {"label": "RMSE", "value": f"{fmt_metric(vm['RMSE'], 2)} m", "sub": "Root mean square error", "accent": "#D97706"},
                        ])
                        with st.container(border=True):
                            trend = "ols" if len(gd) >= 2 else None
                            fig_g = px.scatter(
                                gd, x="field_hdom", y="gedi_height", trendline=trend,
                                color_discrete_sequence=["#2D6A4F"],
                                labels={"field_hdom": "Field Hdom (m)", "gedi_height": "GEDI Canopy Height (m)"},
                                title="Field Hdom vs GEDI LiDAR Canopy Height",
                            )
                            lo = float(min(gd["field_hdom"].min(), gd["gedi_height"].min()))
                            hi = float(max(gd["field_hdom"].max(), gd["gedi_height"].max()))
                            fig_g.add_trace(
                                go.Scatter(
                                    x=[lo, hi], y=[lo, hi], mode="lines",
                                    name="1:1 Reference",
                                    line=dict(color="#94A3B8", dash="dot", width=1.8),
                                )
                            )
                            st.plotly_chart(style_fig(fig_g, height=430), use_container_width=True)
        else:
            render_callout("Upload a paired field_hdom & gedi_height CSV above to compute Bias, MAE, RMSE, and OLS regression.")


# ---------------------------------------------------------------------------
# 5. Stand Structure
# ---------------------------------------------------------------------------
elif page == "Stand Structure":
    render_hero(
        eyebrow="Phytosociology & Vertical Stratification",
        title="Stand Structure & Biodiversity",
        subtitle="Assess stand density, Shannon–Simpson diversity, species Importance Value Index (IVI), diameter cohorts, and vertical canopy layers.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    tab_div, tab_ivi, tab_prof = st.tabs([
        "🌱 Diversity & Stand Summary",
        "🏆 Species Importance (IVI)",
        "📐 DBH Classes & Canopy Strata",
    ])

    with tab_div:
        m = fc.stand_metrics(df, area)
        div = fc.diversity(df)
        render_kpi_grid([
            {"label": "Shannon–Wiener H'", "value": fmt_metric(div["Shannon-Wiener H' = -Σ pi·ln(pi)"], 3), "sub": "Species diversity entropy", "accent": "#1B4332"},
            {"label": "Simpson 1 − D", "value": fmt_metric(div["Simpson 1-D = 1-Σ n(n-1)/N(N-1)"], 3), "sub": "Probability of interspecific encounter", "accent": "#2D6A4F"},
            {"label": "Pielou Evenness J'", "value": fmt_metric(div["Pielou Evenness J' = H'/ln(S)"], 3), "sub": "0 = uneven · 1 = perfectly even", "accent": "#40916C"},
            {"label": "Species Richness (S)", "value": f"{int(m['Species richness (S)'])}", "sub": f"{m['Stem density (N/ha)']:.1f} stems/ha", "accent": "#B08968"},
        ])
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            with st.container(border=True):
                st.markdown("**Stand Metrics Summary**")
                st.dataframe(
                    pd.DataFrame({"Metric": list(m.keys()), "Value": [round(v, 2) if pd.notna(v) else None for v in m.values()]}),
                    use_container_width=True, hide_index=True,
                )
        with c2:
            with st.container(border=True):
                st.markdown("**Biodiversity Indices**")
                st.dataframe(
                    pd.DataFrame({"Index": list(div.keys()), "Value": [round(v, 3) if pd.notna(v) else None for v in div.values()]}),
                    use_container_width=True, hide_index=True,
                )

    with tab_ivi:
        ivi_df = fc.ivi(df)
        with st.container(border=True):
            top_ivi = ivi_df.head(10).reset_index().iloc[::-1]
            fig_ivi = go.Figure()
            for col_name, color in [
                ("Rel. density %", "#1B4332"),
                ("Rel. frequency %", "#52B788"),
                ("Rel. dominance %", "#C8A26A"),
            ]:
                fig_ivi.add_trace(
                    go.Bar(
                        y=top_ivi["species"], x=top_ivi[col_name],
                        name=col_name, orientation="h",
                        marker_color=color,
                    )
                )
            fig_ivi.update_layout(barmode="stack", xaxis_title="Importance Value Index (out of 300)", title="Species IVI Decomposition (Top 10 Species)")
            st.plotly_chart(style_fig(fig_ivi, height=400), use_container_width=True)

        with st.container(border=True):
            st.caption("IVI = Relative Density + Relative Frequency (across compartments) + Relative Dominance (basal area).")
            st.dataframe(
                ivi_df,
                use_container_width=True,
                column_config={
                    "IVI (of 300)": st.column_config.ProgressColumn("IVI (of 300)", format="%.1f", min_value=0.0, max_value=300.0),
                    "ba": st.column_config.NumberColumn("Basal Area (m²)", format="%.2f"),
                },
            )

    with tab_prof:
        col_d, col_s = st.columns(2, gap="medium")
        with col_d:
            with st.container(border=True):
                dc = fc.dbh_classes(df)
                fig_dc = px.bar(
                    x=dc.index.astype(str), y=dc.values,
                    labels={"x": "DBH Class (cm)", "y": "Trees"},
                    color_discrete_sequence=["#2D6A4F"],
                    text=dc.values,
                    title="10 cm Diameter Class Structure (Reverse-J Check)",
                )
                fig_dc.update_traces(textposition="outside")
                st.plotly_chart(style_fig(fig_dc, height=390, legend_top=False), use_container_width=True)

        with col_s:
            with st.container(border=True):
                st.markdown("**Editable Canopy Strata Thresholds (m)**")
                tcols = st.columns(len(fc.DEFAULT_STRATA))
                th = {
                    k: tcols[idx].number_input(f"{k} ≥", 0, 80, v, key=f"stratum_{k}")
                    for idx, (k, v) in enumerate(fc.DEFAULT_STRATA.items())
                }
                s_series = fc.strata(df, th)
                order = [name for name, _ in sorted(th.items(), key=lambda kv: -kv[1])]
                sc = s_series.value_counts().reindex(order, fill_value=0)
                fig_st = px.bar(
                    y=sc.index[::-1], x=sc.values[::-1], orientation="h",
                    labels={"x": "Trees", "y": ""},
                    color_discrete_sequence=["#40916C"],
                    text=sc.values[::-1],
                    title="Vertical Canopy Stratification",
                )
                fig_st.update_traces(textposition="outside")
                st.plotly_chart(style_fig(fig_st, height=300, legend_top=False), use_container_width=True)


# ---------------------------------------------------------------------------
# 6. Spatial Heterogeneity
# ---------------------------------------------------------------------------
elif page == "Spatial Heterogeneity":
    render_hero(
        eyebrow="Neighbourhood Ecology & Point-Pattern Analytics",
        title="Spatial Heterogeneity",
        subtitle="Quantify species intermingling (M), angular distribution pattern (Uniform Angle W), and size-distance competition (Hegyi CI) with edge-buffer correction.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        k = c1.slider("Nearest neighbours (k)", 3, 6, 4)
        r = c2.slider("Competition radius (m)", 5, 25, 10)
        buf = c3.slider("Edge buffer inset (m)", 0, 20, 5, help="Exclude border trees from plot-level averages to reduce edge bias.")

    if len(df) <= k:
        st.warning(f"Spatial analysis requires more than {k} trees (current dataset has {len(df)}).")
    else:
        sp = compute_spatial(df, k=k, radius=r, buffer_m=float(buf))
        core = sp[sp["in_core"]]
        used_fallback = False
        if core.empty:
            used_fallback = True
            core = sp

        mean_m = float(core["mingling"].mean())
        mean_w = float(core["uniform_angle"].mean())
        mean_ci = float(core["competition"].mean())
        alpha0 = 360.0 / (k + 1)

        w_interp = "Regular pattern" if mean_w < 0.475 else "Clumped pattern" if mean_w > 0.517 else "Random distribution"
        m_interp = "High species mixing" if mean_m >= 0.65 else "Moderate mixing" if mean_m >= 0.35 else "Low mixing / clustered"

        render_kpi_grid([
            {
                "label": "Mean Mingling (M)",
                "value": f"{mean_m:.2f}",
                "sub": m_interp,
                "delta": "0 = pure · 1 = mixed",
                "delta_tone": "neutral",
                "accent": "#1B4332",
            },
            {
                "label": "Mean Uniform Angle (W)",
                "value": f"{mean_w:.2f}",
                "sub": f"{w_interp} (α0 = {alpha0:.1f}°)",
                "delta": f"k = {k}",
                "delta_tone": "up" if 0.475 <= mean_w <= 0.517 else "neutral",
                "accent": "#2D6A4F",
            },
            {
                "label": "Mean Hegyi CI",
                "value": f"{mean_ci:.2f}",
                "sub": f"Within {r} m competition radius",
                "delta": f"{len(core)} core trees",
                "delta_tone": "neutral",
                "accent": "#B08968",
            },
        ])

        if used_fallback:
            render_callout("Edge buffer excludes all trees in this plot extent; showing unbuffered plot-level means instead.", tone="warn")
        elif buf > 0:
            render_callout(f"Plot means computed on {len(core)} interior core trees (of {len(sp)} total) using a {buf} m edge buffer. Border trees remain active as neighbours.")

        with st.container(border=True):
            var_labels = {
                "mingling": "Mingling Index (M)",
                "uniform_angle": "Uniform Angle Index (W)",
                "competition": "Hegyi Competition Index (CI)",
            }
            v = st.selectbox("Map spatial index", list(var_labels.keys()), format_func=lambda key: var_labels[key])
            fig_sp = px.scatter(
                sp, x="x", y="y", color=v, size="dbh_cm", size_max=18,
                symbol="in_core" if buf > 0 else None,
                color_continuous_scale="YlGn",
                hover_data=["tree_id", "species", "dbh_cm", "in_core"],
                labels={"x": "Local Easting X (m)", "y": "Local Northing Y (m)", v: var_labels[v]},
                title=f"Spatial Distribution — {var_labels[v]}",
            )
            fig_sp.update_traces(marker=dict(line=dict(width=0.6, color="rgba(20,38,28,0.4)"), opacity=0.9))
            if buf > 0 and not used_fallback:
                fig_sp.add_shape(
                    type="rect",
                    x0=float(sp["x"].min() + buf), y0=float(sp["y"].min() + buf),
                    x1=float(sp["x"].max() - buf), y1=float(sp["y"].max() - buf),
                    line=dict(color="#1B4332", width=1.8, dash="dash"),
                    fillcolor="rgba(82, 183, 136, 0.04)",
                )
            st.plotly_chart(style_fig(fig_sp, height=500, square=True), use_container_width=True)


# ---------------------------------------------------------------------------
# 7. SMS & RIL Management
# ---------------------------------------------------------------------------
elif page == "SMS & RIL Management":
    render_hero(
        eyebrow="Selective Management System & Reduced Impact Logging",
        title="SMS & RIL Prescription Simulator",
        subtitle="Configure cutting limits, slope caps, and protected taxa to simulate pre- vs post-harvest stand structure and check residual stocking.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        dip_lim = c1.number_input("Dipterocarp min DBH (cm)", 30, 120, 60)
        non_lim = c2.number_input("Non-dipterocarp min DBH (cm)", 30, 120, 50)
        slope_lim = c3.number_input("Max harvest slope (°)", 5, 45, 25)
        prot = c4.multiselect("Protected species", sorted(df["species"].unique()))

    r_df = fc.sms_classify(df, dip_lim, non_lim, slope_max=slope_lim, protected_species=prot)
    after_df = r_df[r_df["class_"] != "Harvestable"]
    b_met = fc.stand_metrics(r_df, area)
    a_met = fc.stand_metrics(after_df, area)
    stock = fc.residual_stocking(after_df, area, min_dbh=30.0)
    harvest_n = int((r_df["class_"] == "Harvestable").sum())

    ba_diff = a_met["Basal area (m²/ha)"] - b_met["Basal area (m²/ha)"]
    ba_pct = (100.0 * ba_diff / b_met["Basal area (m²/ha)"]) if b_met["Basal area (m²/ha)"] > 0 else 0.0

    stock_items = list(stock.items())
    render_kpi_grid([
        {
            "label": "Harvestable Stems",
            "value": f"{harvest_n:,}",
            "sub": f"{harvest_n / area:.1f} trees / ha",
            "delta": f"{100.0 * harvest_n / len(r_df):.1f}%",
            "delta_tone": "down" if harvest_n > 0 else "neutral",
            "accent": "#D97706",
        },
        {
            "label": "Post-Harvest Basal Area",
            "value": f"{fmt_metric(a_met['Basal area (m²/ha)'], 1)} m²/ha",
            "sub": f"Before: {fmt_metric(b_met['Basal area (m²/ha)'], 1)} m²/ha",
            "delta": f"{ba_pct:+.1f}%",
            "delta_tone": "down" if ba_diff < 0 else "neutral",
            "accent": "#1B4332",
        },
        {
            "label": stock_items[0][0],
            "value": f"{fmt_metric(stock_items[0][1], 1)}",
            "sub": "Retained sound residuals",
            "accent": "#2D6A4F",
        },
        {
            "label": stock_items[1][0],
            "value": f"{fmt_metric(stock_items[1][1], 1)}",
            "sub": "Retained sound dipterocarps",
            "accent": "#10B981",
        },
    ])

    tab_vis, tab_tbl, tab_ril = st.tabs(["🗺️ Prescription Maps & Impact", "📋 Tree Prescription Register", "✅ RIL Readiness Checklist"])

    with tab_vis:
        vc1, vc2 = st.columns([1.0, 1.35], gap="medium")
        with vc1:
            with st.container(border=True):
                cnt = r_df["class_"].value_counts()
                fig_cls = px.bar(
                    x=cnt.index, y=cnt.values, color=cnt.index,
                    color_discrete_map=SMS_COLORS,
                    labels={"x": "", "y": "Trees"},
                    text=cnt.values,
                    title="Trees by SMS Prescription Class",
                )
                fig_cls.update_traces(textposition="outside")
                st.plotly_chart(style_fig(fig_cls, height=390, legend_top=False), use_container_width=True)

        with vc2:
            with st.container(border=True):
                fig_rmap = px.scatter(
                    r_df, x="x", y="y", color="class_", size="dbh_cm", size_max=16,
                    color_discrete_map=SMS_COLORS,
                    hover_data=["tree_id", "species", "dbh_cm", "condition", "reason"],
                    labels={"x": "Local Easting X (m)", "y": "Local Northing Y (m)"},
                    title="Spatial Harvest & Retention Map",
                )
                fig_rmap.update_traces(marker=dict(line=dict(width=0.5, color="rgba(20,38,28,0.4)"), opacity=0.9))
                st.plotly_chart(style_fig(fig_rmap, height=390, square=True), use_container_width=True)

        with st.container(border=True):
            st.markdown("**Stand Impact: Before vs After Simulated Harvest**")
            comp_tbl = pd.DataFrame({
                "Metric": list(b_met.keys()),
                "Before Harvest": [round(v, 2) if pd.notna(v) else None for v in b_met.values()],
                "After Harvest": [round(v, 2) if pd.notna(v) else None for v in a_met.values()],
            })
            comp_tbl["Change"] = (comp_tbl["After Harvest"] - comp_tbl["Before Harvest"]).round(2)
            st.dataframe(comp_tbl, use_container_width=True, hide_index=True)

    with tab_tbl:
        with st.container(border=True):
            cls_filter = st.multiselect("Filter prescription classes", sorted(r_df["class_"].unique()))
            view_r = r_df[r_df["class_"].isin(cls_filter)] if cls_filter else r_df
            st.dataframe(
                view_r[["tree_id", "species", "family", "dbh_cm", "condition", "class_", "reason"]],
                use_container_width=True, height=430,
            )
            st.download_button(
                "⬇️ Download SMS prescriptions CSV",
                r_df.to_csv(index=False),
                "sms_prescriptions.csv",
                mime="text/csv",
            )

    with tab_ril:
        with st.container(border=True):
            st.markdown("**Educational RIL Pre- & Post-Harvest Checklist** *(Not official regulatory verification)*")
            checklist_items = [
                "Pre-harvest 100% inventory, tree tagging, and topographic mapping completed",
                "Skid trails, landings, and feeder roads aligned within maximum slope threshold",
                "Riparian stream buffer zones demarcated and excluded from felling",
                "Directional felling planned to minimize damage to Future Crop Trees",
                "Post-harvest residual damage and soil disturbance assessment scheduled",
                "Chain-of-custody & geolocation traceability logs prepared (MTCS / EUDR)",
            ]
            done = sum(st.checkbox(item, key=f"ril_chk_{i}") for i, item in enumerate(checklist_items))
            st.progress(done / len(checklist_items), text=f"Checklist progress: {done} / {len(checklist_items)} items reviewed")

    render_callout(
        "Only stems marked condition = 'Good' are treated as sound. Verify cutting limits and minimum residual stocking standards against current FDPM regulations.",
        tone="warn",
    )


# ---------------------------------------------------------------------------
# 8. Learning Centre
# ---------------------------------------------------------------------------
elif page == "Learning Centre":
    render_hero(
        eyebrow="Forest Biometrics & Silviculture Primer",
        title="Learning Centre",
        subtitle="Core mathematical formulations implemented in NFMDSS paired with a quick self-assessment quiz.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    col_f1, col_f2 = st.columns(2, gap="medium")
    with col_f1:
        with st.container(border=True):
            st.markdown("**1. Individual Tree Basal Area (BA)**")
            st.latex(r"BA = \frac{\pi}{4}\left(\frac{\text{DBH}}{100}\right)^2\quad (\text{m}^2)")
            st.caption("Cross-sectional stem area at breast height (1.3 m); summed per hectare for stand dominance.")

        with st.container(border=True):
            st.markdown("**2. Shannon–Wiener Diversity Index (H')**")
            st.latex(r"H' = -\sum_{i=1}^{S} p_i \ln(p_i)")
            st.caption("Measures both species richness (S) and relative abundance evenness (pᵢ = nᵢ / N).")

        with st.container(border=True):
            st.markdown("**3. Importance Value Index (IVI)**")
            st.latex(r"\text{IVI} = \text{RD}\% + \text{RF}\% + \text{RDom}\% \in [0, 300]")
            st.caption("Combines relative stem density, compartment-level frequency, and basal-area dominance.")

    with col_f2:
        with st.container(border=True):
            st.markdown("**4. Dominant Height (Hdom)**")
            st.latex(r"H_{\text{dom}} = \frac{1}{k}\sum_{j=1}^{k} h_{(j)}")
            st.caption("Mean total height of the k = round(N/ha × area) largest-DBH trees in the stand.")

        with st.container(border=True):
            st.markdown("**5. Spatial Mingling (M) & Uniform Angle (W)**")
            st.latex(r"M_i = \frac{1}{k}\sum_{j=1}^{k} v_{ij}, \qquad W_i = \frac{1}{k}\sum_{j=1}^{k} z_{ij}\;\;(\alpha_0 = \frac{360^\circ}{k+1})")
            st.caption("M tracks heterospecific neighbours; W ≈ 0.5 indicates random spacing (< 0.5 regular, > 0.5 clumped).")

        with st.container(border=True):
            st.markdown("**6. Hegyi Competition Index (CI)**")
            st.latex(r"\text{CI}_i = \sum_{j \in R,\, j \neq i} \frac{D_j / D_i}{\text{dist}_{ij}}")
            st.caption("Distance-weighted size competition exerted by neighbouring stems inside radius R.")

    with st.container(border=True):
        st.subheader("Quick Knowledge Check")
        q1 = st.radio(
            "1. Which spatial index measures the proportion of k nearest neighbours belonging to a different species?",
            ["Uniform Angle Index (W)", "Mingling Index (M)", "Hegyi Competition Index (CI)"],
            index=None,
        )
        q2 = st.radio(
            "2. For k = 4 nearest neighbours, what is the standard reference angle α₀ used in Gadow & Hui's Uniform Angle Index?",
            ["60°", "72°", "90°"],
            index=None,
        )
        q3 = st.radio(
            "3. In NFMDSS's SMS rules, how is a Dipterocarp with DBH ≥ 60 cm and condition = 'Hollow' classified?",
            ["Harvestable", "Future crop tree", "Further assessment"],
            index=None,
        )

        answers = [
            (q1, "Mingling Index (M)", "Mingling Index (M) quantifies interspecific neighbourhood mixing."),
            (q2, "72°", "α₀ = 360° / (k + 1) = 360° / 5 = 72° for k = 4."),
            (q3, "Further assessment", "Trees above cutting limits that are not confirmed 'Good' require field verification."),
        ]
        answered = [a for a in answers if a[0] is not None]
        if answered:
            score = sum(1 for chosen, correct, _ in answered if chosen == correct)
            for idx, (chosen, correct, explain) in enumerate(answers, start=1):
                if chosen is None:
                    continue
                if chosen == correct:
                    st.success(f"Q{idx} Correct — {explain}")
                else:
                    st.error(f"Q{idx} Not quite — {explain}")
            if len(answered) == len(answers):
                st.info(f"Quiz complete: {score} / {len(answers)} correct.")


# ---------------------------------------------------------------------------
# 9. Reports & Export
# ---------------------------------------------------------------------------
elif page == "Reports & Export":
    render_hero(
        eyebrow="Executive Deliverables",
        title="Reports & Export",
        subtitle="Generate a branded PDF forest assessment brief or download structured CSV summaries for offline analysis.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    col_pdf, col_csv = st.columns([1.25, 1.0], gap="medium")
    with col_pdf:
        with st.container(border=True):
            st.markdown("**Branded PDF Assessment Report**")
            title = st.text_input("Report title", "NFMDSS Stand Assessment Report")
            include_sms = st.checkbox("Include default SMS prescription breakdown table", value=True)
            if st.button("Generate Styled PDF Report", type="primary"):
                sms_preview = fc.sms_classify(df) if include_sms else None
                pdf_bytes = build_pdf_report(title, src, df, area, sms_df=sms_preview)
                st.success("PDF report generated and ready to download.")
                st.download_button(
                    "⬇️ Download PDF Report",
                    pdf_bytes,
                    "nfmdss_assessment_report.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

    with col_csv:
        with st.container(border=True):
            st.markdown("**Structured CSV Exports**")
            h_val, _ = fc.hdom(df, area)
            summary_dict = {**fc.stand_metrics(df, area), **fc.diversity(df), "Hdom (m)": h_val}
            summary_df = pd.DataFrame({"Metric": list(summary_dict.keys()), "Value": list(summary_dict.values())})
            st.dataframe(summary_df.round(3), use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Download Stand Summary CSV",
                summary_df.to_csv(index=False),
                "nfmdss_stand_summary.csv",
                mime="text/csv",
                use_container_width=True,
            )
            st.download_button(
                "⬇️ Download Full IVI Table CSV",
                fc.ivi(df).reset_index().to_csv(index=False),
                "nfmdss_ivi_table.csv",
                mime="text/csv",
                use_container_width=True,
            )


# ---------------------------------------------------------------------------
# 10. References
# ---------------------------------------------------------------------------
else:
    render_hero(
        eyebrow="Scientific & Regulatory Literature",
        title="References",
        subtitle="Key ecological, biometric, silvicultural, and remote-sensing sources underpinning NFMDSS methods.",
        is_simulated=is_simulated,
        src_label=src_short,
        tree_count=len(df),
        area_ha=area,
    )

    refs = [
        ("Biodiversity", "Magurran, A. E. (2004)", "Measuring Biological Diversity. Blackwell Publishing. Foundational definitions for Shannon–Wiener H', Pielou's evenness, and Simpson's diversity indices."),
        ("Phytosociology", "Curtis, J. T. & McIntosh, R. P. (1951)", "The interrelations of certain analytic and synthetic phytosociological characters. Ecology, 32(3), 434–455. Original Importance Value Index (IVI) formulation."),
        ("Spatial Structure", "Gadow, K. v. & Hui, G. (2002)", "Characterising forest spatial structure and diversity. Neighbourhood-based Mingling (M) and Uniform Angle Index (W) framework."),
        ("Competition", "Hegyi, F. (1974)", "A simulation model for managing jack-pine stands. Royal College of Forestry, Stockholm. Size-distance competition index (CI)."),
        ("Malaysian Silviculture", "Forestry Department Peninsular Malaysia (FDPM)", "Selective Management System (SMS) & Reduced Impact Logging (RIL) guidelines. Always verify cutting limits and residual stocking rules against current state & federal editions."),
        ("Remote Sensing", "Dubayah, R. et al. (2020)", "The Global Ecosystem Dynamics Investigation (GEDI): High-resolution laser ranging of the Earth's forests and topography. Science of Remote Sensing, 1, 100002."),
    ]
    c_r1, c_r2 = st.columns(2, gap="medium")
    for idx, (tag, author, desc) in enumerate(refs):
        target = c_r1 if idx % 2 == 0 else c_r2
        target.markdown(
            f"""
            <div class="nf-ref-card">
                <div class="nf-ref-tag">{html.escape(tag)}</div>
                <div class="nf-ref-title">{html.escape(author)}</div>
                <div class="nf-ref-meta">{html.escape(desc)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
