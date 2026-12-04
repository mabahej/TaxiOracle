"""Taxi Oracle · polished, high-contrast dashboard for REAL chronological hold-out predictions.

Run from the TaxiOracle_Spark project folder:
    python -m streamlit run dashboard.py
This application NEVER fabricates forecasts or reads train/validation predictions.
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from src.config import OUT_DIR, REF_DIR

st.set_page_config(
    page_title="Taxi Oracle | NYC Demand Intelligence",
    page_icon="🚕",
    layout="wide",
    initial_sidebar_state="expanded",
)

# The matching .streamlit/config.toml sets Streamlit's NATIVE dark theme. Do not
# change the background alone: native form text can otherwise become invisible.
NAVY = "#081321"
PANEL = "#14243A"
BORDER = "#263A52"
YELLOW = "#FFC857"
TEAL = "#45C5C9"
WHITE = "#F5F8FF"
MUTED = "#A9B8CD"
RED = "#FF7584"

st.markdown(
    """<style>
    :root { color-scheme: dark; }
    .stApp, [data-testid="stAppViewContainer"] { background: #081321; }
    [data-testid="stHeader"] { background: rgba(8,19,33,.97); }
    [data-testid="stSidebar"] { background: #101F33; border-right: 1px solid #293C55; }
    [data-testid="stSidebar"] * { color: #EAF2FF; }
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
        color: #EAF2FF !important;
    }
    .block-container { max-width: 1650px; padding: 1.5rem 2.1rem 3.5rem; }
    h1, h2, h3 { color: #F5F8FF !important; letter-spacing: -.035em; }
    p, label { color: #E5EEFC; }
    [data-testid="stCaptionContainer"] p { color: #A9B8CD !important; }
    [data-testid="stDataFrame"] { border: 1px solid #263A52; border-radius: 12px; }
    div[data-testid="stSelectbox"] label, div[data-testid="stSlider"] label { color: #ECF4FF !important; }
    .hero { background: linear-gradient(105deg,#172B43 0%,#101E31 58%,#1F2B34 100%);
        border:1px solid #334762; border-radius:20px; padding:24px 29px 21px;
        margin: 0 0 20px; position:relative; }
    .eyebrow { font-size:.75rem; color:#FFC857; letter-spacing:.15em; font-weight:800;
        text-transform:uppercase; margin:0 0 9px; }
    .hero-title { font-size:2.55rem; line-height:1.08; font-weight:850; letter-spacing:-.055em;
        color:#FFFFFF; margin:0 0 9px; }
    .hero-sub { color:#C4D3E6; font-size:1rem; margin:0 0 15px; max-width:920px; }
    .pill { display:inline-block; font-size:.78rem; font-weight:750; color:#F9D780;
        padding:6px 12px; border-radius:999px; background:#42391C; border:1px solid #8A7134;
        margin-right:8px; margin-bottom:4px; }
    .pill-blue { color:#9BE4EE; border-color:#37666D; background:#173C49; }
    .metric-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; margin:0 0 21px; }
    .metric { background:#15263D; border:1px solid #2D435C; border-radius:15px;
        padding:17px 18px 15px; min-width:0; }
    .metric-label { color:#BBCBE1; font-size:.83rem; font-weight:700; margin:0 0 9px; }
    .metric-value { color:#FFFFFF; font-size:2rem; font-weight:840; line-height:1.1;
        letter-spacing:-.04em; white-space:nowrap; }
    .metric-value.yellow { color:#FFC857; }
    .metric-desc { color:#9DAFC8; font-size:.75rem; margin-top:8px; }
    .section-kicker { color:#FFC857; font-size:.71rem; letter-spacing:.12em;
       text-transform:uppercase; font-weight:850; margin:14px 0 2px; }
    .mini-note { background:#13243B; border:1px solid #2D435C; border-left:3px solid #FFC857;
        padding:12px 16px; border-radius:10px; color:#D6E2F2; margin-bottom:13px; font-size:.9rem; }
    .map-missing { border:1px dashed #5C7190; background:#14263B; padding:25px;
        border-radius:13px; color:#EAF3FF; }
    .map-missing strong { color:#FFC857; }
    .foot { color:#94A6BD; font-size:.78rem; padding:14px 0; }
    @media (max-width:1000px) {
       .metric-grid {grid-template-columns:repeat(2,minmax(0,1fr));}
       .hero-title {font-size:2rem;}
       .block-container {padding-left:1rem;padding-right:1rem;}
    }
    @media (max-width:540px) { .metric-grid {grid-template-columns:1fr;} }
    </style>""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_predictions() -> pd.DataFrame | None:
    files = sorted((OUT_DIR / "predictions_test").glob("part-*.csv"))
    if not files:
        return None
    df = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
    required = {"pickup_hour", "location_id", "label", "prediction"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in predictions_test: {sorted(missing)}")
    df["pickup_hour"] = pd.to_datetime(df["pickup_hour"], errors="coerce")
    df["location_id"] = pd.to_numeric(df["location_id"], errors="coerce")
    for c in ("label", "prediction", "lag_1", "lag_24", "lag_168"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["pickup_hour", "location_id", "label", "prediction"])
    df["location_id"] = df["location_id"].astype(int)
    lookup = REF_DIR / "taxi_zone_lookup.csv"
    if lookup.exists():
        zones = pd.read_csv(lookup)
        zones.columns = zones.columns.str.strip()
        if {"LocationID", "Zone", "Borough"}.issubset(zones.columns):
            zones = zones[["LocationID", "Zone", "Borough"]].drop_duplicates("LocationID")
            df = df.merge(zones, left_on="location_id", right_on="LocationID", how="left")
    if "Zone" not in df:
        df["Zone"] = pd.NA
    if "Borough" not in df:
        df["Borough"] = pd.NA
    df["Zone"] = df["Zone"].fillna(df["location_id"].astype(str))
    df["Borough"] = df["Borough"].fillna("Other")
    return df


@st.cache_data(show_spinner=False)
def load_geo() -> dict | None:
    path = REF_DIR / "taxi_zones.geojson"
    if not path.exists():
        return None
    geo = json.loads(path.read_text(encoding="utf-8"))
    for feat in geo.get("features", []):
        feat["id"] = str(feat.get("properties", {}).get("LocationID", ""))
    return geo


@st.cache_data(show_spinner=False)
def load_summary() -> dict:
    path = OUT_DIR / "summary.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def metric_card(label: str, value: str, detail: str, highlight: bool = False) -> str:
    cls = " yellow" if highlight else ""
    return (
        '<div class="metric">'
        f'<div class="metric-label">{escape(label)}</div>'
        f'<div class="metric-value{cls}">{escape(value)}</div>'
        f'<div class="metric-desc">{escape(detail)}</div>'
        '</div>'
    )


def plotly_layout(fig: go.Figure, height: int = 430, *, margin_l: int = 10) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor=PANEL,
        plot_bgcolor=PANEL,
        font=dict(color=WHITE, family="Arial, sans-serif", size=13),
        margin=dict(l=margin_l, r=15, t=22, b=25),
        hoverlabel=dict(bgcolor="#253B57", font_color=WHITE, font_size=13),
        xaxis=dict(gridcolor="#2B405C", zerolinecolor="#38516E", linecolor="#38516E"),
        yaxis=dict(gridcolor="#2B405C", zerolinecolor="#38516E", linecolor="#38516E"),
        legend=dict(orientation="h", y=1.12, x=0, font=dict(color=WHITE)),
    )
    return fig


summary = load_summary()
df = load_predictions()

if df is None or df.empty:
    st.title("🚕 TAXI ORACLE")
    st.error("Aucune prédiction réelle trouvée. Exécutez `python train.py --profile quick --driver-memory 4g` depuis le dossier du projet.")
    st.stop()

hours = sorted(pd.Timestamp(h) for h in df["pickup_hour"].dropna().unique())
if not hours:
    st.error("Aucun horaire valide dans les prédictions.")
    st.stop()

with st.sidebar:
    st.markdown("### 🚕 Taxi Oracle")
    st.caption("CENTRE DE CONTRÔLE  ·  NYC")
    st.divider()
    selected = st.select_slider(
        "Heure de prévision (jeu de test)",
        options=hours,
        value=hours[min(len(hours) - 1, 180)],
        format_func=lambda x: pd.Timestamp(x).strftime("%d/%m/%Y  •  %H:00"),
    )
    mode = st.radio("Indicateur cartographié", ["Pickups prédits", "Pickups réels", "Erreur absolue"], index=0)
    max_k = min(20, int(df["location_id"].nunique()))
    k = st.slider("Nombre de zones prioritaires", 5, max_k, min(10, max_k))
    span = st.radio("Fenêtre du graphique temporel", ["3 jours", "7 jours", "Tout le test"], index=0)
    st.divider()
    if st.button("↻ Recharger les résultats", use_container_width=True):
        load_predictions.clear()
        load_geo.clear()
        load_summary.clear()
        st.rerun()
    st.caption("Prévision H+1 glissante, calculée sur le jeu de TEST. Les lags utilisent uniquement des observations passées.")
    st.caption("Source : NYC Taxi & Limousine Commission")

selected = pd.Timestamp(selected)
sample = df.loc[df["pickup_hour"].eq(selected)].copy()
sample["Erreur absolue"] = (sample["prediction"] - sample["label"]).abs()
sample["zone_id_str"] = sample["location_id"].astype(str)
ranked = sample.sort_values(["prediction", "location_id"], ascending=[False, True])
actual_top = set(sample.nlargest(k, "label")["location_id"])
pred_top = set(ranked.head(k)["location_id"])
correct_top = len(pred_top & actual_top)

best_model = escape(str(summary.get("selected_model", "Modèle non renseigné")))
profile_name = escape(str(summary.get("profile", "quick")))
months = summary.get("months", [])
date_range = f"{months[0]} → {months[-1]}" if months else "Période non renseignée"
quality = summary.get("quality", {})
trips = quality.get("raw_rows")
trips_text = f"{trips / 1e6:.2f} M trajets" if isinstance(trips, (int, float)) else "Données TLC"

st.markdown(
    f'<div class="hero"><div class="eyebrow">NYC • MOBILITY INTELLIGENCE • SPARK MLLIB</div>'
    f'<div class="hero-title">🚕 TAXI ORACLE</div>'
    f'<div class="hero-sub">Anticiper les prises en charge de taxis jaunes, zone par zone, une heure à l’avance. '
    f'Prévisions réelles du jeu de test — aucune donnée simulée.</div>'
    f'<span class="pill">CHAMPION · {best_model}</span>'
    f'<span class="pill pill-blue">{escape(date_range)} · {profile_name}</span>'
    f'<span class="pill pill-blue">{escape(trips_text)}</span></div>',
    unsafe_allow_html=True,
)

model_metrics = summary.get("test_metrics", {})
rmse = model_metrics.get("RMSE")
recall = model_metrics.get("Top10_Recall")
if isinstance(rmse, (int, float)) and isinstance(recall, (int, float)):
    st.markdown(
        f'<div class="mini-note">Performance finale · <b>RMSE = {rmse:.2f} pickups</b> · '
        f'<b>Top-10 Recall = {recall:.1%}</b> · '
        'Le modèle est sélectionné sur validation ; les métriques finales proviennent du test.</div>',
        unsafe_allow_html=True,
    )

metrics_html = (
    '<div class="metric-grid">'
    + metric_card("PICKUPS PRÉDITS", f'{sample["prediction"].sum():,.0f}', "Total des 45 zones pour l'heure", True)
    + metric_card("PICKUPS OBSERVÉS", f'{sample["label"].sum():,.0f}', "Valeurs réelles du jeu test")
    + metric_card(f"TOP-{k} IDENTIFIÉES", f"{correct_top}/{k}", "Zones communes au top prédit et réel")
    + metric_card("ERREUR MOYENNE", f'{sample["Erreur absolue"].mean():.1f}', "MAE à cette heure (pickups)")
    + '</div>'
)
st.markdown(metrics_html, unsafe_allow_html=True)

left, right = st.columns([1.6, 1], gap="large")
with left:
    st.markdown('<div class="section-kicker">01 / CARTOGRAPHIE</div>', unsafe_allow_html=True)
    st.subheader("Carte des prévisions par zone")
    st.caption(f"{selected:%A %d %B %Y · %H:00} · Affichage : {mode}")
    geo = load_geo()
    if geo is not None:
        field = {"Pickups prédits": "prediction", "Pickups réels": "label", "Erreur absolue": "Erreur absolue"}[mode]
        fig = px.choropleth_map(
            sample,
            geojson=geo,
            locations="zone_id_str",
            featureidkey="id",
            color=field,
            hover_name="Zone",
            hover_data={"Borough": True, "label": ":.0f", "prediction": ":.0f", "zone_id_str": False},
            color_continuous_scale=["#244A73", "#228DAD", "#FFC857", "#F47A56"],
            center={"lat": 40.73, "lon": -73.97},
            zoom=10.05,
            map_style="carto-darkmatter",
            labels={"prediction": "Prédit", "label": "Réel", "Erreur absolue": "Erreur"},
        )
        fig.update_layout(
            height=515,
            margin=dict(l=0, r=0, t=0, b=0),
            paper_bgcolor=PANEL,
            font_color=WHITE,
            coloraxis_colorbar=dict(title="Pickups", tickfont=dict(color=WHITE), title_font=dict(color=WHITE)),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.markdown(
            '<div class="map-missing"><strong>Carte à activer</strong><p>Les polygones NYC officiels '
            'ne sont pas encore convertis en GeoJSON. Pas besoin de relancer Spark ni de télécharger '
            'à nouveau les Parquet.</p><code>python -m pip install geopandas pyogrio</code><br>'
            '<code>python download_data.py --profile quick</code></div>',
            unsafe_allow_html=True,
        )
        st.dataframe(
            ranked[["Zone", "Borough", "prediction", "label"]].head(12).rename(
                columns={"prediction": "Prédit", "label": "Réel"}
            ),
            hide_index=True,
            use_container_width=True,
            height=330,
        )
with right:
    st.markdown('<div class="section-kicker">02 / PRIORISATION</div>', unsafe_allow_html=True)
    st.subheader(f"Top {k} des zones à surveiller")
    st.caption("Classement sur la prévision, pas sur la réalité")
    top = ranked.head(k).sort_values("prediction")
    bar = go.Figure(go.Bar(
        x=top["prediction"],
        y=top["Zone"],
        orientation="h",
        marker=dict(color=YELLOW, line=dict(color="#E2A532", width=1)),
        customdata=top[["label", "Borough"]].to_numpy(),
        hovertemplate="<b>%{y}</b><br>Prévu : %{x:.0f}<br>Réel : %{customdata[0]:.0f}<br>Arrondissement : %{customdata[1]}<extra></extra>",
    ))
    plotly_layout(bar, height=515, margin_l=12)
    bar.update_layout(xaxis_title="Pickups prévus", yaxis_title="", bargap=.34)
    st.plotly_chart(bar, use_container_width=True, config={"displayModeBar": False})

st.markdown('<div class="section-kicker">03 / EXPLICATION DES PRÉVISIONS</div>', unsafe_allow_html=True)
chart_left, chart_right = st.columns([1.5, 1], gap="large")
with chart_left:
    st.subheader("Réel vs prédit dans le temps")
    names = df[["location_id", "Zone"]].drop_duplicates().sort_values("Zone")
    best_zone_id = int(ranked.iloc[0]["location_id"])
    opts = names["location_id"].tolist()
    chosen_id = st.selectbox(
        "Zone à examiner",
        options=opts,
        index=opts.index(best_zone_id) if best_zone_id in opts else 0,
        format_func=lambda loc: str(names.loc[names["location_id"] == loc, "Zone"].iloc[0]),
    )
    history = df.loc[df["location_id"] == chosen_id].sort_values("pickup_hour")
    if span == "3 jours":
        history = history.loc[history["pickup_hour"].between(selected - pd.Timedelta(hours=36), selected + pd.Timedelta(hours=36))]
    elif span == "7 jours":
        history = history.loc[history["pickup_hour"].between(selected - pd.Timedelta(hours=84), selected + pd.Timedelta(hours=84))]
    curve = go.Figure()
    curve.add_trace(go.Scatter(x=history["pickup_hour"], y=history["label"], name="Réel", mode="lines", line=dict(color=YELLOW, width=2.7)))
    curve.add_trace(go.Scatter(x=history["pickup_hour"], y=history["prediction"], name="Prévu", mode="lines", line=dict(color=TEAL, width=2.5, dash="dash")))
    curve.add_vline(x=selected.timestamp() * 1000, line_width=1, line_dash="dot", line_color="#B5A3FF")
    plotly_layout(curve, height=370)
    curve.update_layout(yaxis_title="Pickups / heure", xaxis_title="")
    st.plotly_chart(curve, use_container_width=True, config={"displayModeBar": False})
with chart_right:
    st.subheader("Erreur moyenne selon l'heure")
    by_hour = df.assign(hour=df["pickup_hour"].dt.hour, abs_error=(df["prediction"] - df["label"]).abs())
    by_hour = by_hour.groupby("hour", as_index=False)["abs_error"].mean()
    error_fig = go.Figure(go.Bar(
        x=by_hour["hour"], y=by_hour["abs_error"],
        marker_color=[YELLOW if h in (7, 8, 9, 16, 17, 18) else "#5E8BA7" for h in by_hour["hour"]],
        hovertemplate="%{x}:00<br>MAE : %{y:.1f}<extra></extra>",
    ))
    plotly_layout(error_fig, height=370)
    error_fig.update_layout(xaxis_title="Heure de la journée", yaxis_title="MAE (pickups)", xaxis=dict(dtick=3, gridcolor=BORDER))
    st.plotly_chart(error_fig, use_container_width=True, config={"displayModeBar": False})

st.markdown('<div class="section-kicker">04 / ÉVALUATION SCIENTIFIQUE</div>', unsafe_allow_html=True)
st.subheader("Le modèle bat-il les méthodes historiques ?")
ml_col, base_col = st.columns([1.35, 1], gap="large")
with ml_col:
    score = summary.get("test_metrics", {})
    baselines = summary.get("test_baselines", {})
    names_metrics = []
    values_metrics = []
    if "RMSE" in score:
        names_metrics.append(str(summary.get("selected_model", "Champion MLlib")))
        values_metrics.append(float(score["RMSE"]))
    for name, data in baselines.items():
        if "RMSE" in data:
            names_metrics.append(name)
            values_metrics.append(float(data["RMSE"]))
    if values_metrics:
        metric_chart = go.Figure(go.Bar(
            y=names_metrics[::-1], x=values_metrics[::-1], orientation="h",
            marker_color=[YELLOW if n == summary.get("selected_model") else "#60809D" for n in names_metrics[::-1]],
            text=[f"{v:.2f}" for v in values_metrics[::-1]], textposition="outside",
            textfont=dict(color=WHITE, size=13),
        ))
        plotly_layout(metric_chart, height=300, margin_l=16)
        metric_chart.update_layout(xaxis_title="RMSE · plus petit = meilleur", yaxis_title="")
        metric_chart.update_xaxes(range=[0, max(values_metrics) * 1.23])
        st.plotly_chart(metric_chart, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("Aucune métrique RMSE disponible dans summary.json")
with base_col:
    if score:
        st.markdown("**Performances sur le jeu de test**")
        rows = [
            ("RMSE", f'{score.get("RMSE", float("nan")):.2f} pickups'),
            ("MAE", f'{score.get("MAE", float("nan")):.2f} pickups'),
            ("WAPE", f'{score.get("WAPE", 0):.1%}'),
            ("Top-10 Recall", f'{score.get("Top10_Recall", 0):.1%}'),
            ("Top-10 Demand Capture", f'{score.get("Top10_DemandCapture", 0):.1%}'),
        ]
        st.dataframe(pd.DataFrame(rows, columns=["Indicateur", "Résultat"]), hide_index=True, use_container_width=True)
    st.caption("Le test sert à l'évaluation finale, jamais à sélectionner le champion.")

st.markdown(
    '<div class="foot">Source : NYC TLC Yellow Taxi Trip Records. Limites : on prévoit les prises '
    'en charge observées et non la demande insatisfaite ; les 45 zones ont été sélectionnées sur le '
    'train uniquement ; les changements d’heure (DST) restent une limitation du protocole.</div>',
    unsafe_allow_html=True,
)
