import io, datetime as dt
import pandas as pd, plotly.express as px, streamlit as st
import forest_calc as fc

st.set_page_config(page_title="NFMDSS", page_icon="🌳", layout="wide")
st.markdown("""<style>
[data-testid=stSidebar]{background:#1b4332} [data-testid=stSidebar] *{color:#e9f5ec!important}
h1,h2,h3{color:#1b4332} .stMetric{background:#f1f8f3;border-left:5px solid #6b4f2a;padding:8px;border-radius:6px}
</style>""", unsafe_allow_html=True)

PAGES = ["Home Dashboard","Forest Inventory","Physiographic & Map","Site Index & Canopy Height",
         "Stand Structure","Spatial Heterogeneity","SMS & RIL Management","Learning Centre","Reports & Export","References"]
page = st.sidebar.radio("🌳 NFMDSS", PAGES)
area = st.sidebar.number_input("Plot/study area (ha)", 0.01, 10000.0, 1.0)

up = st.sidebar.file_uploader("Upload inventory CSV", type="csv")
if up:
    df = pd.read_csv(up); src = f"Uploaded: {up.name} ({dt.date.today()})"
else:
    df = fc.simulate_sample(); src = "SIMULATED sample dataset (demonstration only, not field data)"
st.sidebar.caption(src)
issues = fc.validate(df)
if issues:
    st.error("Data validation failed: " + "; ".join(issues)); st.stop()
df = df.dropna(subset=["dbh_cm","height_m","x","y"])

if page == "Home Dashboard":
    st.title("Natural Forest Management Decision Support System")
    st.write("Forest assessment, stand structure, spatial analysis and SMS/RIL prescriptions for Malaysian hill dipterocarp forest.")
    m = fc.stand_metrics(df, area); cols = st.columns(5)
    for c, (k, v) in zip(cols, m.items()): c.metric(k, f"{v:.1f}")
    st.info(f"Data source: {src}")
    st.plotly_chart(px.histogram(df, x="dbh_cm", nbins=20, color_discrete_sequence=["#2d6a4f"], title="DBH distribution"), use_container_width=True)

elif page == "Forest Inventory":
    st.header("Forest Inventory")
    st.caption("Required columns: " + ", ".join(fc.REQUIRED) + " (optional: slope_deg)")
    st.dataframe(df, use_container_width=True)
    st.download_button("Download CSV template/sample", df.head(20).to_csv(index=False), "inventory_sample.csv")

elif page == "Physiographic & Map":
    st.header("Study Area Map & Physiography")
    col = st.selectbox("Colour by", ["compartment","species","condition","dbh_cm","height_m"])
    f = px.scatter(df, x="x", y="y", color=col, size="dbh_cm", hover_data=fc.REQUIRED, title="Tree distribution map (local X, Y in m)")
    f.update_yaxes(scaleanchor="x"); st.plotly_chart(f, use_container_width=True)
    if "slope_deg" in df:
        bins = pd.cut(df.slope_deg, [0,8,15,25,35,90], labels=["0–8 Flat/gentle","8–15 Moderate","15–25 Steep","25–35 Very steep",">35 Extreme"])
        st.plotly_chart(px.histogram(bins.astype(str).sort_values(), title="Slope classes (tree-level slope_deg)"), use_container_width=True)
    st.warning("GeoTIFF/DEM/shapefile import and Folium base maps are not in this lean build (see README roadmap).")

elif page == "Site Index & Canopy Height":
    st.header("Site Index (Hdom) & Canopy Height")
    n = st.number_input("Dominant trees per ha (largest DBH)", 10, 500, 100)
    h, k = fc.hdom(df, area, n)
    st.metric("Hdom (m)", f"{h:.1f}", help=f"Mean height of the {k} largest-DBH trees"); st.write("Site quality:", fc.site_class(h))
    st.caption("Class bounds (25/30/35 m) are illustrative; calibrate with local site-index curves.")
    st.plotly_chart(px.scatter(df, x="dbh_cm", y="height_m", color="species", title="Height–DBH / canopy profile"), use_container_width=True)
    st.subheader("GEDI vs field validation")
    g = st.file_uploader("Upload CSV with columns: field_hdom, gedi_height (real GEDI-derived data only)", type="csv")
    if g:
        gd = pd.read_csv(g).dropna(subset=["field_hdom","gedi_height"])
        st.json({k: round(float(v), 3) for k, v in fc.validation_metrics(gd.field_hdom, gd.gedi_height).items()})
        st.plotly_chart(px.scatter(gd, x="field_hdom", y="gedi_height", trendline="ols"), use_container_width=True)
    else: st.info("No GEDI data uploaded. None is fabricated here.")

elif page == "Stand Structure":
    st.header("Stand Structure")
    m = fc.stand_metrics(df, area); st.table(pd.DataFrame(m, index=["Value"]).T.round(2))
    st.table(pd.DataFrame(fc.diversity(df), index=["Value"]).T.round(3))
    st.subheader("IVI = Relative density + Relative frequency + Relative dominance")
    st.caption("Frequency uses compartments as sampling units; dominance = basal area.")
    st.dataframe(fc.ivi(df))
    st.subheader("DBH classes (10 cm)")
    dc = fc.dbh_classes(df); st.plotly_chart(px.bar(x=dc.index.astype(str), y=dc.values, labels={"x":"DBH class (cm)","y":"Trees"}), use_container_width=True)
    st.subheader("Canopy strata (editable height thresholds, m)")
    th = {k: st.number_input(f"{k} ≥ (m)", 0, 80, v) for k, v in fc.DEFAULT_STRATA.items()}
    s = fc.strata(df, th); st.plotly_chart(px.histogram(s, title="Trees per stratum"), use_container_width=True)

elif page == "Spatial Heterogeneity":
    st.header("Spatial Heterogeneity")
    k = st.slider("Neighbours (k)", 3, 6, 4); r = st.slider("Competition radius (m)", 5, 25, 10)
    sp = fc.spatial_indices(df, k=k, radius=r)
    c = st.columns(3); c[0].metric("Mean Mingling M", f"{sp.mingling.mean():.2f}"); c[1].metric("Mean Uniform Angle W", f"{sp.uniform_angle.mean():.2f}"); c[2].metric("Mean Hegyi CI", f"{sp.competition.mean():.2f}")
    st.caption("W≈0.5 random; <0.5 regular; >0.5 clumped (α0=72°). M: 0 = same species, 1 = fully mixed.")
    v = st.selectbox("Map variable", ["mingling","uniform_angle","competition"])
    st.plotly_chart(px.scatter(sp, x="x", y="y", color=v, size="dbh_cm", color_continuous_scale="Greens"), use_container_width=True)

elif page == "SMS & RIL Management":
    st.header("SMS & RIL Prescription")
    st.caption("Defaults are editable and must be verified against current regulations/guidelines.")
    c = st.columns(4); dip = c[0].number_input("Dipterocarp min DBH", 30, 120, 60); non = c[1].number_input("Non-dipt min DBH", 30, 120, 50)
    slope = c[2].number_input("Max slope for harvest (°)", 5, 45, 25); prot = c[3].multiselect("Protected species", sorted(df.species.unique()))
    r = fc.sms_classify(df, dip, non, slope_max=slope, protected_species=prot)
    cnt = r.class_.value_counts(); st.plotly_chart(px.bar(x=cnt.index, y=cnt.values, color=cnt.index, labels={"x":"Class","y":"Trees"}), use_container_width=True)
    after = r[r.class_ != "Harvestable"]
    b, a = fc.stand_metrics(r, area), fc.stand_metrics(after, area)
    st.table(pd.DataFrame({"Before": b, "After simulated harvest": a}).round(2))
    st.plotly_chart(px.scatter(r, x="x", y="y", color="class_", hover_data=["species","dbh_cm","reason"]), use_container_width=True)
    st.dataframe(r[["tree_id","species","dbh_cm","condition","class_","reason"]])
    st.download_button("Download prescriptions", r.to_csv(index=False), "sms_prescriptions.csv")
    with st.expander("Educational checklist (NOT official compliance verification)"):
        for i in ["Pre-harvest 100% inventory & mapping","Skid trails/roads planned on slopes within limit","Stream buffers marked and protected","Directional felling to protect residuals","Post-harvest damage & soil assessment","Chain-of-custody records (MTCS/EUDR traceability, geolocation)"]: st.checkbox(i)

elif page == "Learning Centre":
    st.header("Learning Centre")
    st.markdown("**Basal area:** BA = π/4 × (DBH/100)² m² per tree. **Shannon H'** = −Σ pᵢ ln pᵢ. **IVI** = RD + RF + RDom. **Hdom** = mean height of the N largest trees/ha. **SMS** limits: dipterocarps ≥ 60 cm, non-dipterocarps ≥ 50 cm DBH (verify current rules).")
    q = st.radio("Quiz: Which index measures share of neighbours of a different species?", ["Uniform Angle Index","Mingling Index","Hegyi index"], index=None)
    if q: st.success("Correct: Mingling Index.") if q == "Mingling Index" else st.error("Not quite: Mingling Index (M) is the share of nearest neighbours of a different species.")

elif page == "Reports & Export":
    st.header("Report")
    title = st.text_input("Project title", "NFMDSS Assessment")
    if st.button("Generate PDF"):
        from reportlab.lib.pagesizes import A4; from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table; from reportlab.lib.styles import getSampleStyleSheet
        S = getSampleStyleSheet(); buf = io.BytesIO(); h, _ = fc.hdom(df, area)
        rows = [[k, f"{v:.2f}"] for k, v in {**fc.stand_metrics(df, area), **fc.diversity(df)}.items()] + [["Hdom (m)", f"{h:.1f}"]]
        SimpleDocTemplate(buf, pagesize=A4).build([Paragraph(title, S["Title"]), Paragraph(f"Data source: {src}", S["Normal"]), Spacer(1, 12), Table(rows), Spacer(1, 12), Paragraph("Educational output; verify against official guidelines.", S["Italic"])])
        st.download_button("Download PDF", buf.getvalue(), "report.pdf", "application/pdf")

else:
    st.header("References")
    st.markdown("- Magurran (2004) *Measuring Biological Diversity*. Blackwell.\n- Curtis & McIntosh (1951) The interrelations of certain analytic and synthetic phytosociological characters. *Ecology* 32.\n- Gadow & Hui (2002) *Characterising forest spatial structure and diversity*.\n- Hegyi (1974) A simulation model for managing jack-pine stands.\n- Forestry Department Peninsular Malaysia: SMS and RIL guidelines (consult current editions).\n- Dubayah et al. (2020) The GEDI mission. *Science of Remote Sensing* 1.")
