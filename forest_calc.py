"""NFMDSS calculation module (independent of the UI, unit-testable)."""
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

REQUIRED = [
    "tree_id", "species", "family", "dbh_cm", "height_m",
    "x", "y", "condition", "compartment",
]
NUMERIC_REQUIRED = ["dbh_cm", "height_m", "x", "y"]
DEFAULT_STRATA = {
    "Emergent": 40,
    "Upper canopy": 30,
    "Middle canopy": 20,
    "Lower canopy": 10,
    "Understorey": 0,
}
SLOPE_BINS = [0, 8, 15, 25, 35, 90]
SLOPE_LABELS = [
    "0–8 Flat/gentle",
    "8–15 Moderate",
    "15–25 Steep",
    "25–35 Very steep",
    ">35 Extreme",
]


def prepare_dataframe(df):
    """Return a copy with numeric columns coerced cleanly and text columns stripped."""
    out = df.copy()
    for col in NUMERIC_REQUIRED:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    if "slope_deg" in out.columns:
        out["slope_deg"] = pd.to_numeric(out["slope_deg"], errors="coerce")
    for col in ["species", "family", "condition", "compartment"]:
        if col in out.columns:
            out[col] = out[col].fillna("Unknown").astype(str).str.strip()
    return out


def validate(df):
    """Validate inventory DataFrame schema, types, and physical value bounds."""
    if df is None or df.empty:
        return ["Dataset is empty"]

    miss = [c for c in REQUIRED if c not in df.columns]
    if miss:
        return [f"Missing columns: {miss}"]

    issues = []
    coerced = {}
    for c in NUMERIC_REQUIRED:
        raw_na = df[c].isna().sum()
        num = pd.to_numeric(df[c], errors="coerce")
        coerced[c] = num
        bad_text = int(num.isna().sum() - raw_na)
        if raw_na:
            issues.append(f"{int(raw_na)} missing values in {c}")
        if bad_text:
            issues.append(f"{bad_text} non-numeric values in {c}")

    if (coerced["dbh_cm"].dropna() <= 0).any():
        issues.append("DBH values <= 0 found")
    if (coerced["height_m"].dropna() <= 0).any():
        issues.append("Height values <= 0 found")

    if "slope_deg" in df.columns:
        raw_slope_na = df["slope_deg"].isna().sum()
        slope_num = pd.to_numeric(df["slope_deg"], errors="coerce")
        bad_slope_text = int(slope_num.isna().sum() - raw_slope_na)
        if bad_slope_text:
            issues.append(f"{bad_slope_text} non-numeric values in slope_deg")
        valid_slopes = slope_num.dropna()
        if ((valid_slopes < 0) | (valid_slopes > 90)).any():
            issues.append("slope_deg values outside [0, 90] found")

    return issues


def basal_area(dbh_cm):
    """Basal area in m² per tree: BA = pi/4 * (DBH/100)^2."""
    return np.pi / 4.0 * (np.asarray(dbh_cm, dtype=float) / 100.0) ** 2


def stand_metrics(df, area_ha):
    """Summary stand metrics per hectare; safe on empty DataFrames."""
    if df.empty:
        return {
            "Stem density (N/ha)": 0.0,
            "Basal area (m²/ha)": 0.0,
            "Mean DBH (cm)": np.nan,
            "Mean height (m)": np.nan,
            "Species richness (S)": 0.0,
        }
    return {
        "Stem density (N/ha)": float(len(df) / area_ha),
        "Basal area (m²/ha)": float(basal_area(df["dbh_cm"]).sum() / area_ha),
        "Mean DBH (cm)": float(df["dbh_cm"].mean()),
        "Mean height (m)": float(df["height_m"].mean()),
        "Species richness (S)": float(df["species"].nunique()),
    }


def dipterocarp_share(df):
    """Return percentage of stems and basal area belonging to Dipterocarpaceae."""
    if df.empty:
        return {"stem_pct": 0.0, "ba_pct": 0.0}
    dip = df["family"].astype(str).str.strip().str.lower() == "dipterocarpaceae"
    ba = basal_area(df["dbh_cm"])
    total_ba = float(ba.sum())
    return {
        "stem_pct": float(100.0 * dip.mean()),
        "ba_pct": float(100.0 * ba[dip.to_numpy()].sum() / total_ba) if total_ba > 0 else 0.0,
    }


def diversity(df):
    """Shannon-Wiener H', Pielou's Evenness J', and Simpson 1-D diversity indices."""
    if df.empty:
        return {
            "Shannon-Wiener H' = -Σ pi·ln(pi)": np.nan,
            "Simpson 1-D = 1-Σ n(n-1)/N(N-1)": np.nan,
            "Pielou Evenness J' = H'/ln(S)": np.nan,
        }
    n = df["species"].value_counts().to_numpy(dtype=float)
    N = n.sum()
    p = n / N
    h_prime = float(-(p * np.log(p)).sum())
    simpson = float(1.0 - (n * (n - 1.0)).sum() / (N * (N - 1.0))) if N > 1 else np.nan
    s_count = len(n)
    evenness = float(h_prime / np.log(s_count)) if s_count > 1 else np.nan
    return {
        "Shannon-Wiener H' = -Σ pi·ln(pi)": h_prime,
        "Simpson 1-D = 1-Σ n(n-1)/N(N-1)": simpson,
        "Pielou Evenness J' = H'/ln(S)": evenness,
    }


def ivi(df):
    """IVI = RD + RF + RDom. Frequency uses compartments as sampling units."""
    if df.empty:
        return pd.DataFrame(
            columns=["n", "ba", "freq", "Rel. density %", "Rel. frequency %", "Rel. dominance %", "IVI (of 300)"]
        )
    g = df.assign(ba=basal_area(df["dbh_cm"])).groupby("species")
    t = pd.DataFrame({"n": g.size(), "ba": g["ba"].sum(), "freq": g["compartment"].nunique()})
    t["Rel. density %"] = 100.0 * t["n"] / t["n"].sum()
    t["Rel. frequency %"] = 100.0 * t["freq"] / t["freq"].sum()
    t["Rel. dominance %"] = 100.0 * t["ba"] / t["ba"].sum()
    t["IVI (of 300)"] = t[["Rel. density %", "Rel. frequency %", "Rel. dominance %"]].sum(axis=1)
    return t.sort_values("IVI (of 300)", ascending=False).round(2)


def dbh_classes(df, width=10):
    """Count stems in left-closed DBH classes [0, w), [w, 2w), ... without dropping top boundary values."""
    if df.empty:
        return pd.Series(dtype=int)
    max_dbh = float(df["dbh_cm"].max())
    upper = (np.floor(max_dbh / width) + 1.0) * width
    bins = np.arange(0.0, upper + width * 0.5, width)
    return pd.cut(df["dbh_cm"], bins, right=False).value_counts().sort_index()


def slope_classes(slope_series):
    """Classify slope degrees in physical order, including 0°."""
    vals = pd.to_numeric(slope_series, errors="coerce").dropna()
    cats = pd.cut(vals, SLOPE_BINS, labels=SLOPE_LABELS, include_lowest=True)
    return cats.value_counts().reindex(SLOPE_LABELS, fill_value=0)


def strata(df, thresholds=DEFAULT_STRATA):
    """Assign layer by total height (m) using lower-bound thresholds (editable)."""
    items = sorted(thresholds.items(), key=lambda kv: -kv[1])

    def _classify(h):
        for name, lo in items:
            if h >= lo:
                return name
        return items[-1][0]

    return df["height_m"].apply(_classify)


def hdom(df, area_ha, n_per_ha=100):
    """Mean height of the n_per_ha largest-DBH trees per hectare (configurable)."""
    if df.empty:
        return np.nan, 0
    k = max(1, int(round(n_per_ha * area_ha)))
    top = df.nlargest(k, "dbh_cm")
    return float(top["height_m"].mean()), len(top)


def site_class(h, bounds=(25, 30, 35)):
    if pd.isna(h):
        return "Unavailable"
    if h < bounds[0]:
        return "Low (III)"
    if h < bounds[1]:
        return "Moderate (II)"
    if h < bounds[2]:
        return "Good (I)"
    return "Very good (I+)"


def validation_metrics(obs, pred):
    d = np.asarray(pred, dtype=float) - np.asarray(obs, dtype=float)
    if len(d) == 0:
        return {"n": 0, "Bias": np.nan, "MAE": np.nan, "RMSE": np.nan}
    return {
        "n": int(len(d)),
        "Bias": float(d.mean()),
        "MAE": float(np.abs(d).mean()),
        "RMSE": float(np.sqrt((d ** 2).mean())),
    }


def spatial_indices(df, k=4, radius=10.0, alpha0=None, buffer_m=0.0):
    """Compute Mingling (M), Uniform Angle Index (W), and Hegyi competition (CI).

    - alpha0 defaults to 360 / (k + 1) per Gadow & Hui (e.g., 72° for k=4).
    - buffer_m > 0 flags interior trees (`in_core`) inset from the plot bounding box
      to reduce edge bias in stand-level summary means while keeping all trees as neighbours.
    """
    n = len(df)
    if n <= k:
        raise ValueError(f"At least {k + 1} trees are required for k={k} nearest neighbours (found {n}).")

    if alpha0 is None:
        alpha0 = 360.0 / (k + 1)

    xy = df[["x", "y"]].to_numpy(dtype=float)
    sp = df["species"].to_numpy()
    d = df["dbh_cm"].to_numpy(dtype=float)

    tree = cKDTree(xy)
    _, idx = tree.query(xy, k=k + 1)

    M = np.empty(n, dtype=float)
    W = np.empty(n, dtype=float)
    for i in range(n):
        nb = idx[i, 1:]
        M[i] = np.mean(sp[nb] != sp[i])
        v = xy[nb] - xy[i]
        az = np.sort(np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360.0)
        gaps = np.diff(np.append(az, az[0] + 360.0))
        W[i] = np.mean(gaps < alpha0)

    CI = np.empty(n, dtype=float)
    for i, nbs in enumerate(tree.query_ball_point(xy, radius)):
        total = 0.0
        for j in nbs:
            if j != i:
                dist = max(float(np.hypot(*(xy[j] - xy[i]))), 0.1)
                total += (d[j] / d[i]) / dist
        CI[i] = total

    if buffer_m > 0:
        x_min, x_max = xy[:, 0].min(), xy[:, 0].max()
        y_min, y_max = xy[:, 1].min(), xy[:, 1].max()
        in_core = (
            (xy[:, 0] >= x_min + buffer_m)
            & (xy[:, 0] <= x_max - buffer_m)
            & (xy[:, 1] >= y_min + buffer_m)
            & (xy[:, 1] <= y_max - buffer_m)
        )
    else:
        in_core = np.ones(n, dtype=bool)

    return df.assign(mingling=M, uniform_angle=W, competition=CI, in_core=in_core)


def sms_classify(df, dipt_min=60, non_min=50, pole=(20, 45), slope_max=25, protected_species=()):
    """Rule-based SMS prescription. Only trees with condition == 'Good' are treated as sound."""
    protected_set = set(protected_species)
    out = []
    for r in df.itertuples():
        dip = str(r.family).strip().lower() == "dipterocarpaceae"
        lim = dipt_min if dip else non_min
        cond_raw = str(r.condition).strip()
        is_sound = cond_raw.lower() == "good"
        slope = getattr(r, "slope_deg", np.nan)

        if r.species in protected_set:
            c, why = "Protected", "Listed protected species"
        elif r.dbh_cm >= lim and not is_sound:
            c, why = "Further assessment", f"DBH ≥ {lim} cm but condition = {cond_raw} (not confirmed sound)"
        elif r.dbh_cm >= lim and pd.notna(slope) and slope > slope_max:
            c, why = "Further assessment", f"Above cutting limit but slope {slope:.0f}° > {slope_max}°"
        elif r.dbh_cm >= lim:
            c, why = "Harvestable", f"DBH ≥ {lim} cm ({'dipterocarp' if dip else 'non-dipterocarp'}), sound condition"
        elif pole[0] <= r.dbh_cm <= pole[1] and is_sound and dip:
            c, why = "Future crop tree", f"Sound dipterocarp pole in {pole[0]}–{pole[1]} cm class"
        elif r.dbh_cm >= pole[0]:
            c, why = "Retention", "Residual pole/tree below cutting limit"
        else:
            c, why = "Retention", "Below pole class (regeneration/sapling stock)"
        out.append((c, why))
    return df.assign(class_=[o[0] for o in out], reason=[o[1] for o in out])


def residual_stocking(after_df, area_ha, min_dbh=30.0):
    """Compute retained sound stems/ha >= min_dbh (all species and dipterocarps)."""
    if after_df.empty:
        return {
            f"Sound stems ≥ {min_dbh:.0f} cm (N/ha)": 0.0,
            f"Sound dipterocarps ≥ {min_dbh:.0f} cm (N/ha)": 0.0,
        }
    sound = after_df["condition"].astype(str).str.strip().str.lower() == "good"
    ge_min = after_df["dbh_cm"] >= min_dbh
    dip = after_df["family"].astype(str).str.strip().str.lower() == "dipterocarpaceae"
    return {
        f"Sound stems ≥ {min_dbh:.0f} cm (N/ha)": float((sound & ge_min).sum() / area_ha),
        f"Sound dipterocarps ≥ {min_dbh:.0f} cm (N/ha)": float((sound & ge_min & dip).sum() / area_ha),
    }


def simulate_sample(seed=42, n=300, side=100.0):
    """SIMULATED demo data (not field measurements)."""
    rng = np.random.default_rng(seed)
    sp = [
        ("Shorea leprosula", "Dipterocarpaceae"),
        ("Shorea curtisii", "Dipterocarpaceae"),
        ("Dipterocarpus cornutus", "Dipterocarpaceae"),
        ("Hopea nutans", "Dipterocarpaceae"),
        ("Koompassia malaccensis", "Fabaceae"),
        ("Syzygium sp.", "Myrtaceae"),
        ("Litsea sp.", "Lauraceae"),
        ("Macaranga gigantea", "Euphorbiaceae"),
    ]
    pick = rng.choice(len(sp), n, p=[0.18, 0.15, 0.10, 0.12, 0.08, 0.17, 0.12, 0.08])
    dbh = np.clip(rng.lognormal(3.3, 0.6, n), 10, 130)
    h = np.clip(1.3 + 38 * (1 - np.exp(-0.035 * dbh)) ** 1.2 + rng.normal(0, 1.5, n), 5, 55)
    x, y = rng.uniform(0, side, n), rng.uniform(0, side, n)
    comp = np.where(x < side / 2, "C1", "C2")
    return pd.DataFrame({
        "tree_id": range(1, n + 1),
        "species": [sp[i][0] for i in pick],
        "family": [sp[i][1] for i in pick],
        "dbh_cm": dbh.round(1),
        "height_m": h.round(1),
        "x": x.round(1),
        "y": y.round(1),
        "condition": rng.choice(["Good", "Damaged", "Hollow", "Dead"], n, p=[0.82, 0.10, 0.05, 0.03]),
        "compartment": comp,
        "slope_deg": rng.uniform(5, 35, n).round(0),
        "data_type": "SIMULATED",
    })
