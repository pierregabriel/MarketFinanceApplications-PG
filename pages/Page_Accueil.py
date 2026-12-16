import streamlit as st

st.title("Market Finance Applications")
st.write("Small interactive tools to see how market finance works, from the formula to the chart.")

st.subheader("Options")
st.write("- **Greeks Visualizer**: how price, delta, gamma, theta, vega and rho move with the underlying\n"
         "- **Pricer**: Black-Scholes price, Greeks and payoff for a listed stock\n"
         "- **Strategies**: payoff, max gain/loss and breakevens of classic option strategies")

st.subheader("FX")
st.write("- **Forward Pricer**: from EUR and USD rate curves to the EUR/USD forward and forward points")
