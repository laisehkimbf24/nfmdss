"""NFMDSS calculation module (independent of the UI, unit-testable)."""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree

REQUIRED = ["tree_id","species","family","dbh_cm","height_m","x","y","condition","compartment"]

def validate(df):
    miss = [c for c in REQUIRED if c not in df.columns]
    if miss: return [f"Missing columns: {miss}"]
    issues = []
    for c in ["dbh_cm","height_m","x","y"]:
        n = df[c].isna().sum()
        if n: issues.append(f"{n} missing values in {c}")
    if (df.dbh_cm <= 0).any(): issues.append("DBH values <= 0 found")
    return issues

def basal_area(dbh_cm):  # m2 per tree: BA = pi/4 * (DBH/100)^2
    return np.pi / 4 * (np.asarray(dbh_cm) / 100) ** 2

def stand_metrics(df, area_ha):
    return {"Stem density (N/ha)": len(df)/area_ha,
            "Basal area (m²/ha)": basal_area(df.dbh_cm).sum()/area_ha,
            "Mean DBH (cm)": df.dbh_cm.mean(), "Mean height (m)": df.height_m.mean(),
            "Species richness (S)": df.species.nunique()}

def diversity(df):
    n = df.species.value_counts().values.astype(float); N = n.sum(); p = n/N
    return {"Shannon-Wiener H' = -Σ pi·ln(pi)": float(-(p*np.log(p)).sum()),
            "Simpson 1-D = 1-Σ n(n-1)/N(N-1)": float(1-(n*(n-1)).sum()/(N*(N-1))) if N > 1 else np.nan}

def ivi(df):
    """IVI = RD + RF + RDom. Frequency uses compartments as sampling units."""
    g = df.assign(ba=basal_area(df.dbh_cm)).groupby("species")
    t = pd.DataFrame({"n": g.size(), "ba": g.ba.sum(), "freq": g.compartment.nunique()})
    t["Rel. density %"] = 100*t.n/t.n.sum()
    t["Rel. frequency %"] = 100*t.freq/t.freq.sum()
    t["Rel. dominance %"] = 100*t.ba/t.ba.sum()
    t["IVI (of 300)"] = t[["Rel. density %","Rel. frequency %","Rel. dominance %"]].sum(axis=1)
    return t.sort_values("IVI (of 300)", ascending=False).round(2)

def dbh_classes(df, width=10):
    bins = np.arange(0, df.dbh_cm.max()+width, width)
    return pd.cut(df.dbh_cm, bins, right=False).value_counts().sort_index()

DEFAULT_STRATA = {"Emergent": 40, "Upper canopy": 30, "Middle canopy": 20, "Lower canopy": 10, "Understorey": 0}
def strata(df, thresholds=DEFAULT_STRATA):
    """Assign layer by total height (m) using lower-bound thresholds (editable)."""
    items = sorted(thresholds.items(), key=lambda kv: -kv[1])
    def f(h):
        for name, lo in items:
            if h >= lo: return name
        return items[-1][0]
    return df.height_m.apply(f)

def hdom(df, area_ha, n_per_ha=100):
    """Mean height of the n_per_ha largest-DBH trees per hectare (configurable)."""
    k = max(1, int(round(n_per_ha*area_ha)))
    top = df.nlargest(k, "dbh_cm")
    return top.height_m.mean(), len(top)

def site_class(h, bounds=(25, 30, 35)):
    return "Low (III)" if h < bounds[0] else "Moderate (II)" if h < bounds[1] else "Good (I)" if h < bounds[2] else "Very good (I+)"

def validation_metrics(obs, pred):
    d = np.asarray(pred, float) - np.asarray(obs, float)
    return {"n": len(d), "Bias": d.mean(), "MAE": np.abs(d).mean(), "RMSE": np.sqrt((d**2).mean())}

def spatial_indices(df, k=4, radius=10.0, alpha0=72.0):
    """Mingling M=share of k nearest neighbours of another species; Uniform Angle Index W
    (angles between neighbours smaller than alpha0); Hegyi competition CI = Σ (Dj/Di)/dist_ij."""
    xy = df[["x","y"]].to_numpy(); sp = df.species.to_numpy(); d = df.dbh_cm.to_numpy()
    tree = cKDTree(xy); dist, idx = tree.query(xy, k=k+1)
    M, W = [], []
    for i in range(len(df)):
        nb = idx[i, 1:]
        M.append(np.mean(sp[nb] != sp[i]))
        v = xy[nb]-xy[i]; az = np.sort(np.degrees(np.arctan2(v[:,1], v[:,0])) % 360)
        gaps = np.diff(np.append(az, az[0]+360))
        W.append(np.mean(gaps < alpha0))
    CI = []
    for i, nbs in enumerate(tree.query_ball_point(xy, radius)):
        nbs = [j for j in nbs if j != i]
        CI.append(sum((d[j]/d[i])/max(np.hypot(*(xy[j]-xy[i])), 0.1) for j in nbs))
    return df.assign(mingling=M, uniform_angle=W, competition=CI)

def sms_classify(df, dipt_min=60, non_min=50, pole=(20,45), slope_max=25, protected_species=()):
    """Rule-based SMS prescription. Thresholds editable; verify with current guidelines."""
    out = []
    for r in df.itertuples():
        dip = str(r.family).lower() == "dipterocarpaceae"
        lim = dipt_min if dip else non_min
        slope = getattr(r, "slope_deg", np.nan)
        if r.species in protected_species:
            c, why = "Protected", "Listed protected species"
        elif r.dbh_cm >= lim and str(r.condition).lower() in ("dead","hollow","damaged"):
            c, why = "Further assessment", f"DBH ≥ {lim} cm but condition = {r.condition}"
        elif r.dbh_cm >= lim and pd.notna(slope) and slope > slope_max:
            c, why = "Further assessment", f"Above cutting limit but slope {slope:.0f}° > {slope_max}°"
        elif r.dbh_cm >= lim:
            c, why = "Harvestable", f"DBH ≥ {lim} cm ({'dipterocarp' if dip else 'non-dipterocarp'}), sound condition"
        elif pole[0] <= r.dbh_cm <= pole[1] and str(r.condition).lower() == "good" and dip:
            c, why = "Future crop tree", "Sound dipterocarp pole in 20–45 cm class"
        elif r.dbh_cm >= pole[0]:
            c, why = "Retention", "Residual pole/tree below cutting limit"
        else:
            c, why = "Retention", "Below pole class (regeneration/sapling stock)"
        out.append((c, why))
    return df.assign(class_=[o[0] for o in out], reason=[o[1] for o in out])

def simulate_sample(seed=42, n=300, side=100.0):
    """SIMULATED demo data (not field measurements)."""
    rng = np.random.default_rng(seed)
    sp = [("Shorea leprosula","Dipterocarpaceae"),("Shorea curtisii","Dipterocarpaceae"),
          ("Dipterocarpus cornutus","Dipterocarpaceae"),("Hopea nutans","Dipterocarpaceae"),
          ("Koompassia malaccensis","Fabaceae"),("Syzygium sp.","Myrtaceae"),
          ("Litsea sp.","Lauraceae"),("Macaranga gigantea","Euphorbiaceae")]
    pick = rng.choice(len(sp), n, p=[.18,.15,.1,.12,.08,.17,.12,.08])
    dbh = np.clip(rng.lognormal(3.3, .6, n), 10, 130)
    h = np.clip(1.3 + 38*(1-np.exp(-0.035*dbh))**1.2 + rng.normal(0, 1.5, n), 5, 55)
    x, y = rng.uniform(0, side, n), rng.uniform(0, side, n)
    comp = np.where(x < side/2, "C1", "C2")
    return pd.DataFrame({"tree_id": range(1, n+1), "species": [sp[i][0] for i in pick],
        "family": [sp[i][1] for i in pick], "dbh_cm": dbh.round(1), "height_m": h.round(1),
        "x": x.round(1), "y": y.round(1),
        "condition": rng.choice(["Good","Damaged","Hollow","Dead"], n, p=[.82,.1,.05,.03]),
        "compartment": comp, "slope_deg": rng.uniform(5, 35, n).round(0), "data_type": "SIMULATED"})
