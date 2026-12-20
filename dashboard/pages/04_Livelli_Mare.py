"""Livelli Mare — Deep dive: Rete Mareografica Nazionale (livello idrometrico)."""

import plotly.graph_objects as go
import streamlit as st
from sources import fmt_num, load_mart_rmn

st.title("🌊 Livelli del Mare")

st.info(
    "Livello idrometrico (cm) dalla Rete Mareografica Nazionale. "
    "Copertura reale: **2014-2022 (2022 fino ad aprile)**, con buchi nel "
    "2015-2018; 9 stazioni hanno 12 mesi su 12 dal 2014 al 2021. "
    "I valori sono relativi allo zero locale della stazione."
)

# ── Load data ────────────────────────────────────────────────────────────
df_stazioni = load_mart_rmn("mart_stazioni")
df_sintesi = load_mart_rmn("mart_sintesi")

if df_stazioni.empty or df_sintesi.empty:
    st.warning("Nessun dato disponibile.")
    st.stop()

# ── KPI Row ──────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)

k1.metric("Stazioni attive", fmt_num(len(df_stazioni)))
k2.metric(
    "Osservazioni totali",
    fmt_num(int(df_stazioni["totale_osservazioni"].sum())),
)
k3.metric(
    "Anni coperti",
    f"{int(df_stazioni['primo_anno'].min())}–{int(df_stazioni['ultimo_anno'].max())}",
)
k4.metric(
    "Media livello",
    f"{df_stazioni['media_livello'].mean():.1f}",
)

st.divider()

# ── Filtri ───────────────────────────────────────────────────────────────
stazioni = sorted(df_stazioni["station_id"].unique())
stazione = st.selectbox("Stazione", stazioni)

df_sta = df_sintesi[df_sintesi["station_id"] == stazione].sort_values("anno")

# ── Trend livello medio ─────────────────────────────────────────────────
st.subheader(f"Trend livello medio — {stazione}")

if not df_sta.empty:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_sta["anno"], y=df_sta["media_livello"],
        name="Media", line=dict(color="#2563eb", width=2), mode="lines+markers",
    ))
    fig.add_trace(go.Scatter(
        x=df_sta["anno"], y=df_sta["max_livello"],
        name="Max", line=dict(color="#dc2626", width=1, dash="dot"),
        mode="lines",
    ))
    fig.add_trace(go.Scatter(
        x=df_sta["anno"], y=df_sta["min_livello"],
        name="Min", line=dict(color="#059669", width=1, dash="dot"),
        mode="lines", fill="tonexty", fillcolor="rgba(37,99,235,0.1)",
    ))
    fig.update_layout(
        height=350, margin={"t": 20, "b": 40},
        yaxis_title="Livello (cm)", xaxis_title="Anno",
    )
    st.plotly_chart(fig, width="stretch")
else:
    st.info("Nessun dato per questa stazione.")

st.divider()

# ── Statistiche stazione ────────────────────────────────────────────────
st.subheader("Statistiche stazione")

df_sel = df_stazioni[df_stazioni["station_id"] == stazione]
if not df_sel.empty:
    s = df_sel.iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Osservazioni", fmt_num(int(s["totale_osservazioni"])))
    c2.metric("Anni attivi", fmt_num(int(s["anni_attivi"])))
    c3.metric("Media", f"{s['media_livello']:.1f}")
    c4.metric("Dev. std", f"{s['std_livello']:.1f}")

st.divider()

# ── Tutte le stazioni: confronto ────────────────────────────────────────
st.subheader("Confronto stazioni — media livello per anno")

fig2 = go.Figure()
for sta in stazioni[:10]:  # max 10 stazioni per leggibilità
    df_s = df_sintesi[df_sintesi["station_id"] == sta].sort_values("anno")
    fig2.add_trace(go.Scatter(
        x=df_s["anno"], y=df_s["media_livello"],
        name=sta, mode="lines",
    ))
fig2.update_layout(
    height=400, margin={"t": 20, "b": 40},
    yaxis_title="Livello medio (cm)", xaxis_title="Anno",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)
st.plotly_chart(fig2, width="stretch")

st.caption("Dati: ISPRA — Rete Mareografica Nazionale, livello idrometrico (2014-2022) · Fonte: open-ispra")
