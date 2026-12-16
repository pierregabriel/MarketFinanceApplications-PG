import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finance import black_scholes, payoff, strategy_stats

# nom : (vue de marché, jambes (type, strike, quantité : + achat / - vente))
STRATEGIES = {
    "Long call": ("Bullish, loss limited to the premium.", [("call", 100, 1)]),
    "Long put": ("Bearish, or a hedge for a long stock position.", [("put", 100, 1)]),
    "Short call": ("Bearish or neutral: collect the premium, unlimited risk.", [("call", 100, -1)]),
    "Short put": ("Bullish or neutral: collect the premium, happy to buy the stock lower.", [("put", 100, -1)]),
    "Covered call": ("Own the stock and sell a call: extra income, upside capped at the strike.",
                     [("stock", 100, 1), ("call", 105, -1)]),
    "Bull call spread": ("Moderately bullish, cheaper than a call, gain capped.", [("call", 95, 1), ("call", 105, -1)]),
    "Bear put spread": ("Moderately bearish, cheaper than a put, gain capped.", [("put", 105, 1), ("put", 95, -1)]),
    "Long straddle": ("Big move either way (long volatility).", [("call", 100, 1), ("put", 100, 1)]),
    "Long strangle": ("Big move either way, cheaper than a straddle.", [("call", 105, 1), ("put", 95, 1)]),
    "Call butterfly": ("Price pinned near 100 at expiry (short volatility, limited risk).",
                       [("call", 90, 1), ("call", 100, -2), ("call", 110, 1)]),
    "Iron condor": ("Price stays between 90 and 110 (short volatility, limited risk).",
                    [("put", 85, 1), ("put", 90, -1), ("call", 110, -1), ("call", 115, 1)]),
}
SPOT, T, RATE = 100.0, 0.25, 0.02  # primes calculées en Black-Scholes, 3 mois

st.title("Options Strategy Visualizer")
st.caption(f"P&L at expiry. Spot {SPOT:.0f}, 3-month options priced with Black-Scholes.")

left, right = st.columns([1, 2])
with left:
    name = st.selectbox("Strategy", list(STRATEGIES))
    sigma = st.slider("Volatility (%)", 5, 80, 20) / 100
    width = st.slider("Display range (±%)", 10, 80, 30, 5)
    show_legs = st.checkbox("Show each leg", value=True)
    view, spec = STRATEGIES[name]
    st.info(view)

legs = [(kind, K, qty, SPOT if kind == "stock" else float(black_scholes(SPOT, K, T, RATE, sigma, kind)["price"]))
        for kind, K, qty in spec]
max_profit, max_loss, breakevens = strategy_stats(legs)

with right:
    S = np.linspace(SPOT * (1 - width / 100), SPOT * (1 + width / 100), 400)
    total = payoff(legs, S)
    fig = go.Figure()
    fig.add_scatter(x=S, y=np.maximum(total, 0), fill="tozeroy", mode="none", fillcolor="rgba(0,150,255,0.2)", name="Profit")
    fig.add_scatter(x=S, y=np.minimum(total, 0), fill="tozeroy", mode="none", fillcolor="rgba(255,0,0,0.2)", name="Loss")
    if show_legs:
        for leg in legs:
            kind, K, qty, _ = leg
            fig.add_scatter(x=S, y=payoff([leg], S), line=dict(width=1, dash="dot"),
                            name=f"{'Buy' if qty > 0 else 'Sell'} {abs(qty)} {kind}" + ("" if kind == "stock" else f" K={K}"))
    fig.add_scatter(x=S, y=total, line=dict(width=3, color="#1f4e79"), name="Total")
    fig.add_vline(x=SPOT, line_dash="dash", line_color="gray")
    fig.update_layout(xaxis_title="Underlying price at expiry", yaxis_title="P&L", height=480, hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

fmt = lambda x: "Unlimited" if x is None else f"{x:.2f}"
cols = st.columns(4)
cols[0].metric("Net cost", f"{sum(qty * premium for _, _, qty, premium in legs):.2f}", help="Positive = you pay, negative = you receive.")
cols[1].metric("Max profit", fmt(max_profit))
cols[2].metric("Max loss", fmt(max_loss))
cols[3].metric("Breakeven(s)", ", ".join(f"{b:.2f}" for b in breakevens) or "None")

st.dataframe(pd.DataFrame(legs, columns=["Type", "Strike", "Quantity", "Premium"]).round(2), hide_index=True)
