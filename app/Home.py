import sys
from pathlib import Path

import streamlit as st

# Make the package importable on Streamlit Community Cloud without installing it.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import optimizer  # noqa: E402

st.set_page_config(page_title="Portfolio Optimizer", layout="wide")

st.title("Portfolio Optimizer")
st.write("This app is under construction. Check back soon.")
st.caption(f"Package version {optimizer.__version__}")
