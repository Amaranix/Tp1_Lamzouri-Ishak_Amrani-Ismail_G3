"""Interface Streamlit du projet sentiment-app (TP5)."""
import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.title("Analyse de sentiment")
st.caption(f"API : {API_URL}")

texte = st.text_area("Saisissez un avis", "Excellent produit je recommande vivement")
if st.button("Analyser"):
    try:
        r = requests.post(f"{API_URL}/predict", json={"text": texte}, timeout=5)
        r.raise_for_status()
        res = r.json()
        st.success(f"{res['label']} (confiance {res['confidence']:.0%})")
    except requests.RequestException as e:
        st.error(f"API injoignable : {e}")
