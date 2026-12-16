import streamlit as st

st.set_page_config(page_title="Market Finance Applications - PG", layout="wide")

pg = st.navigation({
    "Home": [st.Page("pages/Page_Accueil.py", title="Homepage")],
    "Options": [
        st.Page("pages/options/Grecs_Visualizer.py", title="Greeks Visualizer"),
        st.Page("pages/options/Pricer.py", title="Pricer"),
        st.Page("pages/options/Strategies.py", title="Strategies"),
    ],
    "FX": [st.Page("pages/FX/FX.py", title="Forward Pricer")],
})
pg.run()

st.divider()
st.caption("Pierre-Gabriel Billault · billaultpierregabriel@gmail.com · [LinkedIn](https://www.linkedin.com/in/pierre-gabriel-billault/)")
