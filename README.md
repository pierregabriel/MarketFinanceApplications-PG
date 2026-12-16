# Market Finance Applications - PG

Small interactive Streamlit tools to see how market finance works, from the formula to the chart.

Live app: [applications-financial-market-pgb.streamlit.app](https://applications-financial-market-pgb.streamlit.app)

## Tools

**Options**
- **Greeks Visualizer**: Black-Scholes price, delta, gamma, theta, vega and rho against the underlying, with the in-the-money zone shaded.
- **Pricer**: price, Greeks and payoff at expiry for a listed stock. Spot and 60-day historical volatility come from Yahoo Finance; dividend yield supported.
- **Strategies**: 11 classic strategies (spreads, straddle, butterfly, iron condor…). Premiums are priced with Black-Scholes; max gain, max loss and breakevens are read directly from the P&L curve.

**FX**
- **Forward Pricer**: EUR and USD curves (linear, cubic spline or calibrated Nelson-Siegel), then the EUR/USD forward by interest rate parity (ACT/360 up to 1 year, compounded beyond).
  Data is static (1 Aug 2025). Simplifications: bond yields used as zero-coupon rates, Euribor/SOFR instead of OIS curves, no cross-currency basis.

## Run locally

```bash
pip install -r requirements.txt
streamlit run main.py
```

## Structure

```
main.py        navigation and footer
finance.py     pricing functions (Black-Scholes, payoffs, curves, FX forward), no Streamlit
pages/         one file per tool
tests/         checks on the finance rules: python -m pip install pytest && python -m pytest
```

## Contact

billaultpierregabriel@gmail.com · [LinkedIn](https://www.linkedin.com/in/pierre-gabriel-billault/)
