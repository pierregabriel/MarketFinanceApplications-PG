import numpy as np
import plotly.graph_objects as go
import streamlit as st

from finance import black_scholes

GREEKS = {
    "price": ("Price", "Intrinsic value + time value. Time value is largest at the money."),
    "delta": ("Delta", "Price change for +1 on the underlying: from 0 (deep OTM) to ±1 (deep ITM), about ±0.5 at the money."),
    "gamma": ("Gamma", "Delta change for +1 on the underlying. Peaks at the money, and gets sharper close to expiry."),
    "theta": ("Theta / day", "Value lost per calendar day. Time decay is fastest at the money and close to expiry."),
    "vega": ("Vega / vol pt", "Price change for +1 point of volatility. Largest at the money and for long maturities."),
    "rho": ("Rho / 1%", "Price change for +1% on rates. Positive for calls, negative for puts, grows with maturity."),
}

st.title("Option Greeks Visualizer")
st.caption("How the Black-Scholes price and Greeks move with the underlying. The shaded zone is in the money.")

with st.sidebar:
    kind = st.radio("Option type", ["call", "put"], format_func=str.title, horizontal=True)
    S0 = st.number_input("Underlying price", 1.0, 1000.0, 100.0)
    K = st.number_input("Strike", 1.0, 1000.0, 100.0)
    days = st.slider("Days to expiry", 1, 1095, 30)
    r = st.slider("Risk-free rate (%)", 0.0, 10.0, 2.0, 0.1) / 100
    sigma = st.slider("Volatility (%)", 1.0, 100.0, 20.0, 1.0) / 100

S = np.linspace(0.5 * S0, 1.5 * S0, 300)
curves = black_scholes(S, K, days / 365, r, sigma, kind)
now = black_scholes(S0, K, days / 365, r, sigma, kind)

for col, (key, (label, _)) in zip(st.columns(len(GREEKS)), GREEKS.items()):
    col.metric(label, f"{float(now[key]):.4f}")

for tab, (key, (label, text)) in zip(st.tabs([label for label, _ in GREEKS.values()]), GREEKS.items()):
    with tab:
        st.write(text)
        fig = go.Figure(go.Scatter(x=S, y=curves[key], line_width=3))
        fig.add_scatter(x=[S0], y=[float(now[key])], mode="markers", marker=dict(size=11, color="black"))
        fig.add_vrect(x0=K if kind == "call" else S[0], x1=S[-1] if kind == "call" else K,
                      fillcolor="green", opacity=0.08, line_width=0)
        fig.add_vline(x=K, line_dash="dash", annotation_text="Strike")
        fig.update_layout(xaxis_title="Underlying price", yaxis_title=label, showlegend=False, height=420)
        st.plotly_chart(fig, use_container_width=True)
