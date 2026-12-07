import datetime as dt
import io
from xml.sax.saxutils import escape

import pandas as pd
import plotly.express as px
import streamlit as st

import forest_calc as fc

st.set_page_config(page_title="NFMDSS", page_icon="🌳", layout="wide")
st.markdown(
    """<style>
[data-testid=stSidebar]{background:#1b4332} [data-testid=stSidebar] *{color:#e9f5ec!important}
h1,h2,h3{color:#1b4332} .stMetric{background:#f1f8f3;border-left:5px solid #6b4f2a;padding:8px;border-radius:6px}
</style>""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_sample_data():
    return fc.simulate_sample()


@st.cache_data(show_spinner=False)
def load_csv_bytes(file_bytes):
    return pd.read_csv(io.BytesIO(file_bytes))


@st.cache_data(show_spinner=False)
def compute_spatial(df, k, radius, buffer_m):
    return fc.spatial_indices(df, k=k, radius=radius, buffer_m=buffer_m)


def fmt_metric(val, decimals=1):
    return "N/A" if pd.isna(val) else f"{val:.{decimals}f}"


PAGES = [
    "Home Dashboard",
    "Forest Inventory",
    "Physiographic & Map",
    "Site Index & Canopy Height",
    "Stand Structure",
    "Spatial Heterogeneity",
    "SMS & RIL Management",
    "Learning Centre",
    "Reports & Export",
    "References",
]
page = st.sidebar.radio("🌳 NFMDSS", PAGES)
area = st.sidebar.number_input("Plot/study area (ha)", 0.01, 10000.0, 1.0)

up = st.sidebar.file_uploader("Upload inventory CSV", type="csv")
if up is not None:
    try:
        raw_df = load_csv_bytes(up.getvalue())
    except Exception as exc:
        st.error(f"Could not read CSV file: {exc}")
        st.stop()
    src = f"Uploaded: {up.name} ({dt.date.today()})"
else:
    raw_df = load_sample_data()
    src = "SIMULATED sample dataset (demonstration only, not field data)"

st.sidebar.caption(src)
issues = fc.validate(raw_df)
if issues:
    st.error("Data validation failed: " + "; ".join(issues))
    st.stop()

df = fc.prepare_dataframe(raw_df)

if page == "Home Dashboard":
    st.title("Natural Forest Management Decision Support System")
    st.write("Forest assessment, stand structure, spatial analysis and SMS/RIL prescriptions for Malaysian hill dipterocarp forest.")
    m = fc.stand_metrics(df, area)
    cols = st.columns(5)
    for c, (k, v) in zip(cols, m.items()):
        c.metric(k, fmt_metric(v, 1))
    st.info(f"Data source: {src}")
    st.plotly_chart(
        px.histogram(df, x="dbh_cm", nbins=20, color_discrete_sequence=["#2d6a4f"], title="DBH distribution"),
        use_container_width=True,
    )

elif page == "Forest Inventory":
    st.header("Forest Inventory")
    st.caption("Required columns: " + ", ".join(fc.REQUIRED) + " (optional: slope_deg)")
    st.dataframe(df, use_container_width=True)
    st.download_button("Download CSV template/sample", df.head(20).to_csv(index=False), "inventory_sample.csv")

elif page == "Physiographic & Map":
    st.header("Study Area Map & Physiography")
    col = st.selectbox("Colour by", ["compartment", "species", "condition", "dbh_cm", "height_m"])
    fig = px.scatter(
        df, x="x", y="y", color=col, size="dbh_cm",
        hover_data=fc.REQUIRED, title="Tree distribution map (local X, Y in m)",
    )
    fig.update_yaxes(scaleanchor="x")
    st.plotly_chart(fig, use_container_width=True)

    if "slope_deg" in df.columns and df["slope_deg"].notna().any():
        sc = fc.slope_classes(df["slope_deg"])
        st.plotly_chart(
            px.bar(
                x=sc.index, y=sc.values,
                labels={"x": "Slope class (°)", "y": "Trees"},
                color_discrete_sequence=["#2d6a4f"],
                title="Slope classes (tree-level slope_deg)",
            ),
            use_container_width=True,
        )
    st.warning("GeoTIFF/DEM/shapefile import and Folium base maps are not in this lean build (see README roadmap).")

elif page == "Site Index & Canopy Height":
    st.header("Site Index (Hdom) & Canopy Height")
    n = st.number_input("Dominant trees per ha (largest DBH)", 10, 500, 100)
    h, k = fc.hdom(df, area, n)
    st.metric("Hdom (m)", fmt_metric(h, 1), help=f"Mean height of the {k} largest-DBH trees")
    st.write("Site quality:", fc.site_class(h))
    st.caption("Class bounds (25/30/35 m) are illustrative; calibrate with local site-index curves.")
    st.plotly_chart(
        px.scatter(df, x="dbh_cm", y="height_m", color="species", title="Height–DBH / canopy profile"),
        use_container_width=True,
    )

    st.subheader("GEDI vs field validation")
    g = st.file_uploader("Upload CSV with columns: field_hdom, gedi_height (real GEDI-derived data only)", type="csv")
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
                    metrics = fc.validation_metrics(gd["field_hdom"], gd["gedi_height"])
                    st.json({key: round(float(val), 3) for key, val in metrics.items()})
                    trend = "ols" if len(gd) >= 2 else None
                    st.plotly_chart(
                        px.scatter(gd, x="field_hdom", y="gedi_height", trendline=trend, title="Field Hdom vs GEDI height"),
                        use_container_width=True,
                    )
    else:
        st.info("No GEDI data uploaded. None is fabricated here.")

elif page == "Stand Structure":
    st.header("Stand Structure")
    m = fc.stand_metrics(df, area)
    st.table(pd.DataFrame(m, index=["Value"]).T.round(2))
    st.table(pd.DataFrame(fc.diversity(df), index=["Value"]).T.round(3))

    st.subheader("IVI = Relative density + Relative frequency + Relative dominance")
    st.caption("Frequency uses compartments as sampling units; dominance = basal area.")
    st.dataframe(fc.ivi(df), use_container_width=True)

    st.subheader("DBH classes (10 cm)")
    dc = fc.dbh_classes(df)
    st.plotly_chart(
        px.bar(x=dc.index.astype(str), y=dc.values, labels={"x": "DBH class (cm)", "y": "Trees"}),
        use_container_width=True,
    )

    st.subheader("Canopy strata (editable height thresholds, m)")
    th = {k: st.number_input(f"{k} ≥ (m)", 0, 80, v) for k, v in fc.DEFAULT_STRATA.items()}
    s = fc.strata(df, th)
    order = [name for name, _ in sorted(th.items(), key=lambda kv: -kv[1])]
    sc = s.value_counts().reindex(order, fill_value=0)
    st.plotly_chart(
        px.bar(x=sc.index, y=sc.values, labels={"x": "Canopy stratum", "y": "Trees"}, title="Trees per stratum"),
        use_container_width=True,
    )

elif page == "Spatial Heterogeneity":
    st.header("Spatial Heterogeneity")
    c_ctrl = st.columns(3)
    k = c_ctrl[0].slider("Neighbours (k)", 3, 6, 4)
    r = c_ctrl[1].slider("Competition radius (m)", 5, 25, 10)
    buf = c_ctrl[2].slider("Edge buffer (m)", 0, 20, 5, help="Exclude border trees from plot-level means to reduce edge bias.")

    if len(df) <= k:
        st.warning(f"Spatial analysis requires more than {k} trees (current dataset has {len(df)}).")
    else:
        sp = compute_spatial(df, k=k, radius=r, buffer_m=float(buf))
        core = sp[sp["in_core"]]
        if core.empty:
            st.warning("Edge buffer excludes all trees; showing unbuffered plot-level means instead.")
            core = sp
        elif buf > 0:
            st.caption(f"Plot means calculated on {len(core)} interior core trees (of {len(sp)} total) using a {buf} m edge buffer.")

        alpha0 = 360.0 / (k + 1)
        c = st.columns(3)
        c[0].metric("Mean Mingling M", fmt_metric(core["mingling"].mean(), 2))
        c[1].metric("Mean Uniform Angle W", fmt_metric(core["uniform_angle"].mean(), 2))
        c[2].metric("Mean Hegyi CI", fmt_metric(core["competition"].mean(), 2))
        st.caption(f"W ≈ 0.5 random; < 0.5 regular; > 0.5 clumped (α0 = {alpha0:.1f}° for k = {k}). M: 0 = same species, 1 = fully mixed.")

        v = st.selectbox("Map variable", ["mingling", "uniform_angle", "competition"])
        fig = px.scatter(
            sp, x="x", y="y", color=v, size="dbh_cm",
            symbol="in_core" if buf > 0 else None,
            color_continuous_scale="Greens",
            hover_data=["tree_id", "species", "dbh_cm", "in_core"],
        )
        fig.update_yaxes(scaleanchor="x")
        st.plotly_chart(fig, use_container_width=True)

elif page == "SMS & RIL Management":
    st.header("SMS & RIL Prescription")
    st.caption("Defaults are editable and must be verified against current regulations/guidelines. Only trees marked 'Good' are treated as sound.")
    c = st.columns(4)
    dip = c[0].number_input("Dipterocarp min DBH", 30, 120, 60)
    non = c[1].number_input("Non-dipt min DBH", 30, 120, 50)
    slope = c[2].number_input("Max slope for harvest (°)", 5, 45, 25)
    prot = c[3].multiselect("Protected species", sorted(df["species"].unique()))

    r = fc.sms_classify(df, dip, non, slope_max=slope, protected_species=prot)
    cnt = r["class_"].value_counts()
    st.plotly_chart(
        px.bar(x=cnt.index, y=cnt.values, color=cnt.index, labels={"x": "Class", "y": "Trees"}),
        use_container_width=True,
    )

    after = r[r["class_"] != "Harvestable"]
    b, a = fc.stand_metrics(r, area), fc.stand_metrics(after, area)
    st.table(pd.DataFrame({"Before": b, "After simulated harvest": a}).round(2))

    stock = fc.residual_stocking(after, area, min_dbh=30.0)
    scols = st.columns(2)
    for col_ui, (label, val) in zip(scols, stock.items()):
        col_ui.metric(label, fmt_metric(val, 1))
    st.caption("Check retained residual stocking against current FDPM SMS minimum stocking standards before prescribing harvest.")

    fig = px.scatter(r, x="x", y="y", color="class_", hover_data=["species", "dbh_cm", "condition", "reason"])
    fig.update_yaxes(scaleanchor="x")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(r[["tree_id", "species", "dbh_cm", "condition", "class_", "reason"]], use_container_width=True)
    st.download_button("Download prescriptions", r.to_csv(index=False), "sms_prescriptions.csv")

    with st.expander("Educational checklist (NOT official compliance verification)"):
        for item in [
            "Pre-harvest 100% inventory & mapping",
            "Skid trails/roads planned on slopes within limit",
            "Stream buffers marked and protected",
            "Directional felling to protect residuals",
            "Post-harvest damage & soil assessment",
            "Chain-of-custody records (MTCS/EUDR traceability, geolocation)",
        ]:
            st.checkbox(item)

elif page == "Learning Centre":
    st.header("Learning Centre")
    st.markdown(
        "**Basal area:** BA = π/4 × (DBH/100)² m² per tree. "
        "**Shannon H'** = −Σ pᵢ ln pᵢ. "
        "**IVI** = RD + RF + RDom. "
        "**Hdom** = mean height of the N largest trees/ha. "
        "**SMS** limits: dipterocarps ≥ 60 cm, non-dipterocarps ≥ 50 cm DBH (verify current rules)."
    )
    q = st.radio(
        "Quiz: Which index measures share of neighbours of a different species?",
        ["Uniform Angle Index", "Mingling Index", "Hegyi index"],
        index=None,
    )
    if q:
        if q == "Mingling Index":
            st.success("Correct: Mingling Index.")
        else:
            st.error("Not quite: Mingling Index (M) is the share of nearest neighbours of a different species.")

elif page == "Reports & Export":
    st.header("Report")
    title = st.text_input("Project title", "NFMDSS Assessment")
    if st.button("Generate PDF"):
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

        styles = getSampleStyleSheet()
        buf = io.BytesIO()
        h, _ = fc.hdom(df, area)
        summary = {**fc.stand_metrics(df, area), **fc.diversity(df)}
        rows = [[k, fmt_metric(v, 2)] for k, v in summary.items()] + [["Hdom (m)", fmt_metric(h, 1)]]
        SimpleDocTemplate(buf, pagesize=A4).build([
            Paragraph(escape(title), styles["Title"]),
            Paragraph(escape(f"Data source: {src}"), styles["Normal"]),
            Spacer(1, 12),
            Table(rows),
            Spacer(1, 12),
            Paragraph("Educational output; verify against official guidelines.", styles["Italic"]),
        ])
        st.download_button("Download PDF", buf.getvalue(), "report.pdf", "application/pdf")

else:
    st.header("References")
    st.markdown(
        "- Magurran (2004) *Measuring Biological Diversity*. Blackwell.\n"
        "- Curtis & McIntosh (1951) The interrelations of certain analytic and synthetic phytosociological characters. *Ecology* 32.\n"
        "- Gadow & Hui (2002) *Characterising forest spatial structure and diversity*.\n"
        "- Hegyi (1974) A simulation model for managing jack-pine stands.\n"
        "- Forestry Department Peninsular Malaysia: SMS and RIL guidelines (consult current editions).\n"
        "- Dubayah et al. (2020) The GEDI mission. *Science of Remote Sensing* 1."
    )
