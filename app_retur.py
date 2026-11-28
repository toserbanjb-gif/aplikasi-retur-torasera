# app.py
import datetime
import json
import re
import difflib
from io import BytesIO
import html
import pandas as pd
import streamlit as st
import plotly.express as px
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from supabase import Client, create_client
import reportlab.lib.pagesizes

# --- CONFIG PAGE ---
st.set_page_config(
    page_title="Sistem Manajemen Retur - Toserba Nurja Berkah",
    page_icon="",
    layout="wide",
)

# --- CUSTOM STYLES (font, cards, buttons) ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    html, body, [class*="css"]  { font-family: 'Inter', sans-serif; }
    .app-header { display:flex; align-items:center; gap:12px; }
    .app-title { font-size:20px; font-weight:700; margin:0; }
    .app-sub { margin:0; color: #64748B; font-size:13px; }
    .metric-card { background: linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0.01)); padding:12px; border-radius:8px; box-shadow: 0 1px 4px rgba(2,6,23,0.04); }
    .small-muted { color:#94A3B8; font-size:12px; }
    .card-title { font-size:13px; font-weight:600; margin-bottom:6px; }
    [data-testid="stSidebar"] .css-1d391kg { padding-top: 8px; }

    /* ===== TOMBOL 36415A ===== */
    .stButton > button,
    .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] > button {
        background: #36415A !important;
        border: 1px solid #36415A !important;
        border-radius: 10px !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        letter-spacing: 0.2px;
        box-shadow: 0 4px 14px rgba(54, 65, 90, 0.25) !important;
        transition: all 0.25s ease !important;
    }
    .stButton > button p,
    .stDownloadButton > button p,
    [data-testid="stFormSubmitButton"] > button p {
        color: #FFFFFF !important;
    }

    /* SECONDARY: putih dengan garis & teks 36415A */
    .stButton > button[kind="secondary"],
    button[data-testid="stBaseButton-secondary"],
    button[data-testid="stBaseButton-secondaryFormSubmit"],
    [data-testid="stFormSubmitButton"] > button[kind="secondaryFormSubmit"] {
        background: #FFFFFF !important;
        color: #36415A !important;
        box-shadow: none !important;
    }
    .stButton > button[kind="secondary"] p,
    button[data-testid="stBaseButton-secondary"] p,
    button[data-testid="stBaseButton-secondaryFormSubmit"] p {
        color: #36415A !important;
    }

    /* HOVER */
    .stButton > button:hover,
    .stDownloadButton > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {
        background: #4A5778 !important;
        border-color: #4A5778 !important;
        color: #FFFFFF !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 22px rgba(54, 65, 90, 0.35) !important;
    }
    .stButton > button:hover p,
    .stDownloadButton > button:hover p,
    [data-testid="stFormSubmitButton"] > button:hover p {
        color: #FFFFFF !important;
    }

    /* ACTIVE */
    .stButton > button:active,
    .stDownloadButton > button:active,
    [data-testid="stFormSubmitButton"] > button:active {
        transform: translateY(0) scale(0.98);
        background: #2B344A !important;
    }

    /* DISABLED */
    .stButton > button:disabled,
    .stDownloadButton > button:disabled,
    [data-testid="stFormSubmitButton"] > button:disabled {
        opacity: 0.5 !important;
        box-shadow: none !important;
        transform: none;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INISIALISASI STATE THEME ---
if "theme" not in st.session_state:
    st.session_state.theme = "Terang"

# --- HELPERS ---
def format_rp(val):
    try:
        return f"Rp {float(val):,.0f}"
    except Exception:
        return "Rp 0"

def _num(val, default=0.0):
    """Ubah ke float dengan aman. None / NaN / teks kosong / teks aneh -> default."""
    try:
        if val is None or pd.isna(val):
            return float(default)
        return float(val)
    except Exception:
        return float(default)
