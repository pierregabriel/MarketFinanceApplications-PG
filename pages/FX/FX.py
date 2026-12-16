import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finance import fit_curve, fx_forward

# Données figées au 1er août 2025 (taux en %)
SPOT = 1.1539
MARKET = pd.DataFrame({
    "Curve": ["EUR"] * 6 + ["USD"] * 6,
    "Instrument": ["Euribor 1M", "Euribor 3M", "Euribor 6M", "Euribor 12M", "Bund 2Y", "Bund 5Y",
                   "Term SOFR 1M", "Term SOFR 3M", "Term SOFR 6M", "Term SOFR 12M", "UST 2Y", "UST 5Y"],
    "Years": [1 / 12, 0.25, 0.5, 1, 2, 5] * 2,
    "Rate (%)": [1.893, 1.994, 2.070, 2.147, 1.887, 2.210, 4.351, 4.321, 4.240, 4.061, 3.710, 3.760],
})
METHODS = ["Linear", "Cubic spline", "Nelson-Siegel"]
TENORS = {"1W": 1 / 52, "1M": 1 / 12, "3M": 0.25, "6M": 0.5, "9M": 0.75, "1Y": 1, "2Y": 2, "3Y": 3, "5Y": 5}

st.title("FX Forward Pricing")
st.caption("Static EUR/USD data as of 1 Aug 2025, editable below. "
           "Simplifications: bond yields are used as zero-coupon rates, and Euribor/SOFR stand in for "
           "the OIS curves (€STR/SOFR) and the cross-currency basis a desk would use.")

with st.expander("What is an FX forward?"):
    st.write("An agreement today to exchange two currencies at a fixed rate on a future date. "
             "Its price is not a forecast: it comes from arbitrage between the two interest rates.")
    st.latex(r"F = S \times \frac{1 + r_{USD}\,T}{1 + r_{EUR}\,T}")
    st.write("Example: a French importer who must pay USD 1m in 3 months fears a weaker euro. "
             "It **sells EUR/USD forward** (buys USD forward) to lock in the rate.")

tab_data, tab_curves, tab_forward = st.tabs(["Market data", "Curves", "Forward"])

with tab_data:
    market = st.data_editor(MARKET, disabled=["Curve", "Instrument", "Years"], hide_index=True,
                            column_config={"Years": st.column_config.NumberColumn(format="%.3f")},
                            key="market", use_container_width=True)

curves = {(ccy, m): fit_curve(df["Years"], df["Rate (%)"], m)
          for ccy, df in market.groupby("Curve") for m in METHODS}
grid = np.linspace(0.05, 5, 200)

with tab_curves:
    ccy = st.radio("Currency", ["EUR", "USD"], horizontal=True)
    points = market[market["Curve"] == ccy]
    fig = go.Figure()
    for m in METHODS:
        fig.add_scatter(x=grid, y=curves[ccy, m](grid), name=m)
    fig.add_scatter(x=points["Years"], y=points["Rate (%)"], mode="markers", name="Market",
                    marker=dict(size=10, color="black"))
    fig.update_layout(xaxis_title="Maturity (years)", yaxis_title="Rate (%)", height=450)
    st.plotly_chart(fig, use_container_width=True)
    st.write("**Linear** joins the points. **Cubic spline** is smooth and still goes through every point. "
             "**Nelson-Siegel** fits 4 parameters (level, slope, curvature, decay): smoother, "
             "but it does not go exactly through the points. Rates are kept flat outside 1M–5Y.")

with tab_forward:
    left, right = st.columns(2)
    spot = left.number_input("Spot EUR/USD", value=SPOT, step=0.0001, format="%.4f")
    tenor = left.select_slider("Maturity", list(TENORS), value="3M")
    method = left.selectbox("Curve method", METHODS)

    T = TENORS[tenor]
    r_eur, r_usd = (float(curves[c, method](T)) / 100 for c in ("EUR", "USD"))
    forward = fx_forward(spot, r_usd, r_eur, T)
    points = (forward - spot) * 10_000

    right.write(f"EUR rate {r_eur:.3%} · USD rate {r_usd:.3%}")
    right.latex(r"F = S \times \frac{1 + r_{USD}\,\frac{d}{360}}{1 + r_{EUR}\,\frac{d}{360}}" if T <= 1
                else r"F = S \times \left(\frac{1 + r_{USD}}{1 + r_{EUR}}\right)^{T}")
    a, b = right.columns(2)
    a.metric("Forward", f"{forward:.4f}")
    b.metric("Forward points", f"{points:+.1f}")
    right.caption("Money-market convention (ACT/360) up to 1 year, annual compounding beyond. "
                  + ("EUR at a forward premium: USD rates are higher." if forward > spot
                     else "EUR at a forward discount: EUR rates are higher."))

    rows = []
    for label, t in TENORS.items():
        re_, ru_ = (float(curves[c, method](t)) / 100 for c in ("EUR", "USD"))
        f = fx_forward(spot, ru_, re_, t)
        rows.append({"Maturity": label, "EUR (%)": re_ * 100, "USD (%)": ru_ * 100,
                     "Forward": f, "Points": (f - spot) * 10_000})
    st.dataframe(pd.DataFrame(rows).round(4), hide_index=True, use_container_width=True)
