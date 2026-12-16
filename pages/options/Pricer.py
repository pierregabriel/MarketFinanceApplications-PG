import numpy as np
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

from finance import black_scholes, payoff


@st.cache_data(ttl=3600, show_spinner=False)
def load_closes(ticker):
    """Cours de clôture sur 6 mois (vide si le ticker est inconnu)."""
    return yf.Ticker(ticker).history(period="6mo")["Close"]


st.title("Option Pricer")
st.caption("Black-Scholes price, Greeks and payoff at expiry for a listed stock (prices from Yahoo Finance).")

left, right = st.columns([1, 2])

with left:
    ticker = st.text_input("Ticker", "AAPL").strip().upper()
    try:
        closes = load_closes(ticker)
    except Exception as error:  # réseau ou Yahoo indisponible
        st.error(f"Could not load {ticker}: {error}")
        st.stop()
    if len(closes) < 21:
        st.error(f"Not enough price data for {ticker}.")
        st.stop()

    spot = float(closes.iloc[-1])
    hist_vol = float(np.log(closes).diff().tail(60).std() * np.sqrt(252))

    kind = st.radio("Option type", ["call", "put"], format_func=str.title, horizontal=True)
    # clé par ticker : le strike et la vol repartent du spot et de la vol historique quand on change de titre
    K = st.number_input("Strike", min_value=0.01, value=round(spot, 2), key=f"strike_{ticker}")
    days = st.select_slider("Days to expiry", [7, 15, 30, 60, 90, 180, 365, 730], value=30)
    sigma = st.slider("Volatility (%)", 1.0, 150.0, float(np.clip(round(hist_vol * 100, 1), 1, 150)), 0.1,
                      key=f"vol_{ticker}", help=f"Default: 60-day historical volatility ({hist_vol:.1%}).") / 100
    r = st.slider("Risk-free rate (%)", 0.0, 10.0, 4.0, 0.1) / 100
    q = st.slider("Dividend yield (%)", 0.0, 10.0, 0.0, 0.1) / 100

with right:
    res = black_scholes(spot, K, days / 365, r, sigma, kind, q)
    premium = float(res["price"])
    values = {"Spot": spot, "Premium": premium, "Delta": res["delta"], "Gamma": res["gamma"],
              "Theta / day": res["theta"], "Vega / vol pt": res["vega"], "Rho / 1%": res["rho"]}
    items = list(values.items())
    for row in (items[:2], items[2:]):
        for col, (label, value) in zip(st.columns(len(row)), row):
            col.metric(label, f"{float(value):.2f}" if label in ("Spot", "Premium") else f"{float(value):.4f}")

    S = np.linspace(0.7 * min(spot, K), 1.3 * max(spot, K), 300)
    buyer = payoff([(kind, K, 1, premium)], S)
    breakeven = K + premium if kind == "call" else K - premium

    fig = go.Figure()
    fig.add_scatter(x=S, y=buyer, name="Buyer", line_width=3)
    fig.add_scatter(x=S, y=-buyer, name="Seller", line_width=3)
    fig.add_hline(y=0, line_color="gray")
    fig.add_vline(x=spot, line_dash="dot", annotation_text="Spot")
    fig.add_vline(x=breakeven, line_dash="dash", annotation_text=f"Breakeven {breakeven:.2f}")
    fig.update_layout(title="P&L at expiry", xaxis_title="Price at expiry", yaxis_title="P&L", height=450)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("The buyer risks the premium; the seller keeps it at best. "
               + ("A short call has unlimited risk." if kind == "call" else "A short put loses at most strike - premium."))
