"""Pesticidi — Deep dive: concentrazioni nelle acque sotterranee e superficiali."""

import plotly.graph_objects as go
import streamlit as st
from sources import fmt_num, load_mart_pest

st.title("🧪 Pesticidi nelle Acque")

# ── Load data ────────────────────────────────────────────────────────────
df_all = load_mart_pest("mart_sintesi")

if df_all.empty:
    st.warning("Nessun dato disponibile.")
    st.stop()

matrici = sorted(df_all["matrice"].unique())
matrice = st.selectbox("Matrice", matrici)
df = df_all[df_all["matrice"] == matrice].sort_values("anno")

if df.empty:
    st.warning("Nessun dato per questa matrice.")
    st.stop()

# ── KPI Row ──────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)

latest = df.iloc[-1]
k1.metric("Stazioni monitorate", fmt_num(int(latest["stazioni"])))
k2.metric("Sostanze analizzate", fmt_num(int(latest["sostanze"])))
k3.metric(
    "Rilevazioni positive",
    f"{latest['pct_positive'] or 0:.1f}%",
    help=f"{fmt_num(int(latest['rilevazioni_positive']))} su {fmt_num(int(latest['totale_misurazioni']))}",
)
media_pos = latest["media_cmax_positivi_ug_l"]
k4.metric(
    "Media max positivi",
    f"{media_pos:.3f} µg/L" if media_pos is not None else "—",
)

st.divider()

# ── Trend stazioni e sostanze ───────────────────────────────────────────
st.subheader(f"Evoluzione monitoraggio — {matrice}")

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=df["anno"], y=df["stazioni"],
    name="Stazioni", line=dict(color="#2563eb", width=2), mode="lines+markers",
))
fig.add_trace(go.Scatter(
    x=df["anno"], y=df["sostanze"],
    name="Sostanze", line=dict(color="#059669", width=2), mode="lines+markers",
    yaxis="y2",
))
fig.update_layout(
    height=300, margin={"t": 20, "b": 40},
    yaxis_title="Stazioni", xaxis_title="Anno",
    yaxis2=dict(title="Sostanze", overlaying="y", side="right"),
)
st.plotly_chart(fig, width="stretch")

st.divider()

# ── Trend % positivi ────────────────────────────────────────────────────
st.subheader("Trend rilevazioni positive")

fig2 = go.Figure()
fig2.add_trace(go.Scatter(
    x=df["anno"], y=df["pct_positive"],
    name="% Positive", line=dict(color="#dc2626", width=3),
    mode="lines+markers",
))
fig2.update_layout(
    height=300, margin={"t": 20, "b": 40},
    yaxis_title="%", xaxis_title="Anno", yaxis_range=[0, 100],
)
st.plotly_chart(fig2, width="stretch")

st.divider()

# ── Tabella ──────────────────────────────────────────────────────────────
st.subheader("Riepilogo annuale")

st.dataframe(
    df[["anno", "stazioni", "sostanze", "totale_misurazioni", "rilevazioni_positive", "pct_positive"]]
    .rename(columns={
        "anno": "Anno", "stazioni": "Stazioni", "sostanze": "Sostanze",
        "totale_misurazioni": "Misurazioni", "rilevazioni_positive": "Positive",
        "pct_positive": "% Positive",
    }),
    width="stretch", hide_index=True,
)

st.caption("Dati: ISPRA — Pesticidi nelle acque (concentrazioni e conteggi misure) · Fonte: open-ispra")
