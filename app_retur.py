# app.py
import datetime
import re
import time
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

# ==========================================
# POPUP LOADING: ORANG NAIK SEPEDA MOTOR
# ==========================================
# Ganti ikon sesuai selera: "🏍️" (motor) atau "🚴" (sepeda)
IKON_LOADING = "🏍️"
# Kalau motor menghadap ke arah yang salah, ganti ke "scaleX(-1)" (dibalik) atau "none"
BALIK_IKON = "none"

st.markdown(
    f"""
    <style>
    .loading-overlay {{
        position: fixed; top: 0; left: 0; right: 0; bottom: 0;
        background: rgba(15, 23, 42, 0.55);
        z-index: 2147483000;
        display: flex; align-items: center; justify-content: center;
    }}
    .loading-card {{
        background: #FFFFFF; color: #0F172A;
        border-radius: 16px; padding: 22px 26px;
        width: min(380px, 90vw); text-align: center;
        box-shadow: 0 20px 50px rgba(0,0,0,.35);
        font-family: 'Inter', sans-serif;
    }}
    .loading-jalan {{
        position: relative; height: 70px; overflow: hidden;
        border-bottom: 3px dashed #36415A; margin-bottom: 10px;
    }}
    .loading-kendaraan {{
        position: absolute; bottom: 2px; left: -70px;
        font-size: 48px; line-height: 1;
        animation: lk-jalan 2.2s linear infinite;
    }}
    .loading-kendaraan span {{
        display: inline-block; transform: {BALIK_IKON};
        animation: lk-getar .25s ease-in-out infinite;
    }}
    .loading-teks {{ font-size: 14px; font-weight: 600; }}
    .loading-teks i {{ font-style: normal; animation: lk-kedip 1.2s infinite; }}
    .loading-teks i:nth-child(2) {{ animation-delay: .2s; }}
    .loading-teks i:nth-child(3) {{ animation-delay: .4s; }}
    @keyframes lk-jalan {{ from {{ left: -70px; }} to {{ left: 100%; }} }}
    @keyframes lk-getar {{ 0%,100% {{ transform: translateY(0) {BALIK_IKON if BALIK_IKON != "none" else ""}; }} 50% {{ transform: translateY(-3px) {BALIK_IKON if BALIK_IKON != "none" else ""}; }} }}
    @keyframes lk-kedip {{ 0%,80%,100% {{ opacity: .2; }} 40% {{ opacity: 1; }} }}
    </style>
    """,
    unsafe_allow_html=True,
)


class _PopupLoading:
    """Pembungkus placeholder. .empty() menunggu sampai popup tampil minimal 'min_detik' agar terlihat."""
    def __init__(self, ph, min_detik):
        self.ph = ph
        self.min_detik = min_detik
        self.t0 = time.time()

    def empty(self):
        sisa = self.min_detik - (time.time() - self.t0)
        if sisa > 0:
            time.sleep(sisa)
        self.ph.empty()


def tampil_loading_sepeda(teks="Memuat data", min_detik=1.2):
    """Tampilkan popup loading orang naik motor/sepeda di tengah layar.
    Hapus dengan ph.empty(). Popup tampil minimal 'min_detik' detik supaya selalu terlihat."""
    ph = st.empty()
    ph.markdown(
        "<div class='loading-overlay'><div class='loading-card'>"
        f"<div class='loading-jalan'><div class='loading-kendaraan'><span>{IKON_LOADING}</span></div></div>"
        f"<div class='loading-teks'>{html.escape(str(teks))}<i>.</i><i>.</i><i>.</i></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )
    return _PopupLoading(ph, min_detik)

# ==========================================
# LOGIN (wajib login sebelum menu apa pun tampil)
# ==========================================
from auth import wajib_login, logout, menu_diizinkan

user_login = wajib_login()  # belum login -> tampil halaman login, sisa kode tidak dijalankan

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

# safe extraction of public url from Supabase storage responses
def extract_public_url(res):
    try:
        if not res:
            return ""
        if isinstance(res, str):
            return res
        if isinstance(res, dict):
            # common keys used by various supabase libs
            for k in ("publicUrl", "publicURL", "public_url", "public_url"):
                if k in res and res[k]:
                    return res[k]
            # sometimes it's nested under "data"
            data = res.get("data")
            if isinstance(data, dict):
                for k in ("publicUrl", "publicURL", "public_url"):
                    if k in data and data[k]:
                        return data[k]
        return ""
    except Exception:
        return ""

# --- INISIALISASI SUPABASE ---
@st.cache_resource
def init_supabase() -> Client:
    url: str = st.secrets["SUPABASE_URL"].strip()
    key: str = st.secrets["SUPABASE_KEY"].strip()
    return create_client(url, key)

supabase = init_supabase()

# --- CACHE DATA TABEL (supaya pindah menu tidak menarik ulang data dari Supabase) ---
@st.cache_data(ttl=60, show_spinner=False)
def _ambil_tabel_cache(nama_tabel: str):
    return supabase.table(nama_tabel).select("*").execute().data

def _ambil_tabel(nama_tabel: str):
    """Ambil data tabel (pakai cache). Animasi sepeda tampil selama data diambil."""
    ph = tampil_loading_sepeda(f"Mengambil data {nama_tabel}", min_detik=0)
    try:
        return _ambil_tabel_cache(nama_tabel)
    finally:
        ph.empty()

def rerun_app():
    """Buang cache data lalu rerun. Dipakai setelah simpan / edit / hapus data."""
    _ambil_tabel_cache.clear()
    st.rerun()

# --- HELPER: coba insert/update dengan fallback jika terjadi error kolom tidak ada ---
def insert_with_optional_columns(table_name: str, payload: dict):
    """
    Coba insert payload. Jika PostgREST error menyebut kolom tertentu tidak ada,
    buang kolom itu dan coba lagi. Kembalikan tuple (success_bool, message_or_response).
    """
    try:
        res = supabase.table(table_name).insert(payload).execute()
        return True, res
    except Exception as e:
        msg = str(e)
        if "Could not find the '" in msg and "' column" in msg:
            try:
                start = msg.index("Could not find the '") + len("Could not find the '")
                col = msg[start: msg.index("'", start)]
                if col in payload:
                    payload2 = {k: v for k, v in payload.items() if k != col}
                    try:
                        res2 = supabase.table(table_name).insert(payload2).execute()
                        return False, f"Kolom '{col}' tidak ditemukan di tabel '{table_name}'. Data disimpan tanpa kolom tersebut."
                    except Exception as e2:
                        return False, f"Gagal menyimpan data (setelah menghapus '{col}'): {e2}"
            except Exception:
                pass
        return False, f"{msg}"

def update_with_optional_columns(table_name: str, payload: dict, where_field: str, where_value):
    try:
        res = supabase.table(table_name).update(payload).eq(where_field, where_value).execute()
        return True, res
    except Exception as e:
        msg = str(e)
        if "Could not find the '" in msg and "' column" in msg:
            try:
                start = msg.index("Could not find the '") + len("Could not find the '")
                col = msg[start: msg.index("'", start)]
                if col in payload:
                    payload2 = {k: v for k, v in payload.items() if k != col}
                    try:
                        res2 = supabase.table(table_name).update(payload2).eq(where_field, where_value).execute()
                        return False, f"Kolom '{col}' tidak ditemukan di tabel '{table_name}'. Data diperbarui tanpa kolom tersebut."
                    except Exception as e2:
                        return False, f"Gagal mengupdate data (setelah menghapus '{col}'): {e2}"
            except Exception:
                pass
        return False, f"Gagal mengupdate data pembelian: {msg}"

# --- FUNGSI AMBIL DATA SUPPLIER ---
def ambil_data_supplier(cari=""):
    try:
        data = _ambil_tabel("data_supplier")
        if not data:
            cols = ["id", "no_urut", "nama_supplier", "tagihan", "jenis_pajak", "sistem_bayar", "jatuh_tempo"]
            return pd.DataFrame(columns=cols)
        df = pd.DataFrame(data)
        df.columns = [str(c).lower() for c in df.columns]

        if "id" not in df.columns:
            df["id"] = range(1, len(df) + 1)

        df["id"] = pd.to_numeric(df["id"], errors="coerce").fillna(0).astype(int)
        if "no_urut" in df.columns:
            df["no_urut"] = pd.to_numeric(df["no_urut"], errors="coerce").fillna(1).astype(int)
        else:
            df["no_urut"] = range(1, len(df) + 1)
        if "tagihan" in df.columns:
            df["tagihan"] = pd.to_numeric(df["tagihan"], errors="coerce").fillna(0.0).astype(float)
        else:
            df["tagihan"] = 0.0
        df["nama_supplier"] = df["nama_supplier"].astype(str) if "nama_supplier" in df.columns else ""
        if "jenis_pajak" in df.columns:
            df["jenis_pajak"] = df["jenis_pajak"].astype(str).fillna("Non PKP")
        else:
            df["jenis_pajak"] = "Non PKP"
        df["sistem_bayar"] = df["sistem_bayar"].astype(str) if "sistem_bayar" in df.columns else ""

        if "jatuh_tempo" in df.columns:
            df["jatuh_tempo"] = pd.to_datetime(df["jatuh_tempo"], errors="coerce").dt.date
        else:
            df["jatuh_tempo"] = pd.Series([datetime.date.today() for _ in range(len(df))])

        if cari:
            kw = cari.lower()
            df = df[
                df["nama_supplier"].str.lower().str.contains(kw) |
                df["jenis_pajak"].str.lower().str.contains(kw) |
                df["sistem_bayar"].str.lower().str.contains(kw)
            ]
        return df
    except Exception:
        cols = ["id", "no_urut", "nama_supplier", "tagihan", "jenis_pajak", "sistem_bayar", "jatuh_tempo"]
        return pd.DataFrame(columns=cols)

# --- FUNGSI AMBIL DATA PEMBELIAN / INVOICE ---
def ambil_data_pembelian(cari=""):
    try:
        data = _ambil_tabel("data_pembelian")
        if not data:
            cols = ["id", "no_invoice", "nama_supplier", "total_tagihan", "tgl_datang", "jatuh_tempo", "status_lunas", "link_foto", "link_bayar", "link_faktur_pajak", "jenis_pajak"]
            return pd.DataFrame(columns=cols)
        df = pd.DataFrame(data)
        df.columns = [str(c).lower() for c in df.columns]
        if "id" not in df.columns:
            df["id"] = range(1, len(df) + 1)

        df["id"] = pd.to_numeric(df["id"], errors="coerce").fillna(0).astype(int)
        if "total_tagihan" in df.columns:
            df["total_tagihan"] = pd.to_numeric(df["total_tagihan"], errors="coerce").fillna(0.0).astype(float)
        else:
            df["total_tagihan"] = 0.0

        if "tgl_datang" in df.columns:
            df["tgl_datang"] = pd.to_datetime(df["tgl_datang"], errors="coerce").dt.date
        if "jatuh_tempo" in df.columns:
            df["jatuh_tempo"] = pd.to_datetime(df["jatuh_tempo"], errors="coerce").dt.date

        if "link_foto" not in df.columns:
            df["link_foto"] = ""
        else:
            df["link_foto"] = df["link_foto"].fillna("")
        if "link_bayar" not in df.columns:
            df["link_bayar"] = ""
        else:
            df["link_bayar"] = df["link_bayar"].fillna("")
        if "link_faktur_pajak" not in df.columns:
            df["link_faktur_pajak"] = ""
        else:
            df["link_faktur_pajak"] = df["link_faktur_pajak"].fillna("")
        if "jenis_pajak" not in df.columns:
            df["jenis_pajak"] = "Non PKP"
        else:
            df["jenis_pajak"] = df["jenis_pajak"].fillna("Non PKP")
        if "status_lunas" not in df.columns:
            df["status_lunas"] = ""
        if cari:
            kw = str(cari).strip().lower()
            mask = pd.Series([False] * len(df), index=df.index)
            if "nama_supplier" in df.columns:
                mask = mask | df["nama_supplier"].astype(str).str.lower().str.contains(kw, na=False)
            if "no_invoice" in df.columns:
                mask = mask | df["no_invoice"].astype(str).str.lower().str.contains(kw, na=False)
            if "status_lunas" in df.columns:
                mask = mask | df["status_lunas"].astype(str).str.lower().str.contains(kw, na=False)
            # kolom rekening / referensi (jika ada di tabel) ikut dicari, mis. nama pemilik rekening
            for kol_extra in df.columns:
                if "rekening" in kol_extra or "referensi" in kol_extra:
                    mask = mask | df[kol_extra].astype(str).str.lower().str.contains(kw, na=False, regex=False)

            # --- PENCARIAN NOMINAL TOTAL TAGIHAN ---
            # Boleh diketik "1763843", "1.763.843", "1,763,843", atau "Rp 1.763.843".
            # Hanya aktif jika kata kunci (setelah dibersihkan dari Rp, spasi, titik, koma) berupa angka saja.
            kw_angka = re.sub(r"rp|[\s.,]", "", kw)
            if kw_angka.isdigit() and "total_tagihan" in df.columns:
                nominal_str = df["total_tagihan"].round(0).astype("int64").astype(str)
                mask = mask | nominal_str.str.contains(kw_angka, na=False, regex=False)

            df = df[mask]
        return df
    except Exception:
        cols = ["id", "no_invoice", "nama_supplier", "total_tagihan", "tgl_datang", "jatuh_tempo", "status_lunas", "link_foto", "link_bayar", "link_faktur_pajak", "jenis_pajak"]
        return pd.DataFrame(columns=cols)

# Ambil data supplier untuk cek notifikasi
df_sup_notif = ambil_data_supplier()
notif_jatuh_tempo = []
hari_ini = datetime.date.today()

if not df_sup_notif.empty and "jatuh_tempo" in df_sup_notif.columns:
    for _, row in df_sup_notif.iterrows():
        tgl_jt = row.get("jatuh_tempo")
        if isinstance(tgl_jt, datetime.date):
            try:
                selisih = (tgl_jt - hari_ini).days
                if selisih < 0:
                    notif_jatuh_tempo.append(f"{row['nama_supplier']} sudah jatuh tempo sejak {abs(selisih)} hari lalu.")
                elif selisih <= 3:
                    notif_jatuh_tempo.append(f"{row['nama_supplier']} jatuh tempo dalam {selisih} hari ({tgl_jt}).")
            except Exception:
                pass

# --- FUNGSI GENERATE PDF LAPORAN SUPPLIER ---
def generate_pdf_supplier(df_export, jenis_filter):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=reportlab.lib.pagesizes.A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
    elements = []

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor('#0F172A'), alignment=1, spaceAfter=6)
    style_subtitle = ParagraphStyle('SubTitleStyle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#475569'), alignment=1, spaceAfter=15)
    style_cell = ParagraphStyle('Cell', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#1E293B'))
    style_cell_bold = ParagraphStyle('CellBold', parent=styles['Normal'], fontSize=9, fontName='Helvetica-Bold', textColor=colors.HexColor('#1E293B'))

    elements.append(Paragraph("TORASERA", style_title))
    elements.append(Paragraph(f"Laporan Data Supplier ({html.escape(str(jenis_filter))}) — Dicetak pada: {datetime.date.today().strftime('%d-%m-%Y')}", style_subtitle))
    elements.append(Spacer(1, 5*mm))

    table_data = [[
        Paragraph("<b>No</b>", style_cell_bold),
        Paragraph("<b>Nama Supplier</b>", style_cell_bold),
        Paragraph("<b>Tagihan (Rp)</b>", style_cell_bold),
        Paragraph("<b>Jenis</b>", style_cell_bold),
        Paragraph("<b>Sistem Bayar</b>", style_cell_bold),
        Paragraph("<b>Jatuh Tempo</b>", style_cell_bold)
    ]]

    total_tagihan_pdf = 0
    for idx, row in df_export.iterrows():
        tagihan_val = _num(row.get('tagihan'))
        total_tagihan_pdf += tagihan_val
        table_data.append([
            Paragraph(str(row.get('no_urut', idx+1)), style_cell),
            Paragraph(html.escape(str(row.get('nama_supplier', ''))), style_cell),
            Paragraph(f"Rp {tagihan_val:,.0f}", style_cell),
            Paragraph(html.escape(str(row.get('jenis_pajak', ''))), style_cell),
            Paragraph(html.escape(str(row.get('sistem_bayar', ''))), style_cell),
            Paragraph(str(row.get('jatuh_tempo', '')), style_cell)
        ])

    table_data.append([
        Paragraph("<b>TOTAL</b>", style_cell_bold),
        Paragraph("", style_cell),
        Paragraph(f"<b>Rp {total_tagihan_pdf:,.0f}</b>", style_cell_bold),
        Paragraph("", style_cell),
        Paragraph("", style_cell),
        Paragraph("", style_cell)
    ])

    col_widths = [15*mm, 60*mm, 35*mm, 20*mm, 25*mm, 25*mm]
    t = Table(table_data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2563EB')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-2), 0.5, colors.HexColor('#CBD5E1')),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#F1F5F9')),
        ('LINEABOVE', (0,-1), (-1,-1), 1, colors.HexColor('#0F172A')),
    ]))

    elements.append(t)
    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()

# --- FUNGSI GENERATE PDF LAPORAN RETUR ---
def generate_pdf_retur_custom(df_export, judul_laporan):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=reportlab.lib.pagesizes.A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
    elements = []

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor('#0F172A'), alignment=1, spaceAfter=4)
    style_subtitle = ParagraphStyle('SubTitleStyle', parent=styles['Normal'], fontSize=10, textColor=colors.HexColor('#475569'), alignment=1, spaceAfter=15)
    style_cell = ParagraphStyle('Cell', parent=styles['Normal'], fontSize=8, textColor=colors.HexColor('#1E293B'))
    style_cell_bold = ParagraphStyle('CellBold', parent=styles['Normal'], fontSize=8, fontName='Helvetica-Bold', textColor=colors.HexColor('#1E293B'))

    elements.append(Paragraph("TORASERA", style_title))
    elements.append(Paragraph(f"Laporan Barang Retur — {html.escape(str(judul_laporan))}<br/>Dicetak pada: {datetime.date.today().strftime('%d-%m-%Y')}", style_subtitle))
    elements.append(Spacer(1, 5*mm))

    table_data = [[
        Paragraph("<b>Kode</b>", style_cell_bold),
        Paragraph("<b>Nama Barang</b>", style_cell_bold),
        Paragraph("<b>Supplier</b>", style_cell_bold),
        Paragraph("<b>Qty</b>", style_cell_bold),
        Paragraph("<b>HPP (Rp)</b>", style_cell_bold),
        Paragraph("<b>Total (Rp)</b>", style_cell_bold),
        Paragraph("<b>Status</b>", style_cell_bold)
    ]]

    total_nilai_retur = 0
    for idx, row in df_export.iterrows():
        qty_v = _num(row.get('qty'))
        hpp_v = _num(row.get('hpp'))
        tot_v = _num(row.get('total')) or (qty_v * hpp_v)
        total_nilai_retur += tot_v

        table_data.append([
            Paragraph(html.escape(str(row.get('kode', ''))), style_cell),
            Paragraph(html.escape(str(row.get('nama', ''))), style_cell),
            Paragraph(html.escape(str(row.get('supplier', ''))), style_cell),
            Paragraph(str(int(qty_v)), style_cell),
            Paragraph(f"{hpp_v:,.0f}", style_cell),
            Paragraph(f"{tot_v:,.0f}", style_cell),
            Paragraph(html.escape(str(row.get('status', ''))), style_cell)
        ])

    table_data.append([
        Paragraph("<b>TOTAL</b>", style_cell_bold),
        Paragraph("", style_cell),
        Paragraph("", style_cell),
        Paragraph("", style_cell),
        Paragraph("", style_cell),
        Paragraph(f"<b>Rp {total_nilai_retur:,.0f}</b>", style_cell_bold),
        Paragraph("", style_cell)
    ])

    col_widths = [20*mm, 50*mm, 40*mm, 12*mm, 22*mm, 24*mm, 22*mm]
    t = Table(table_data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2563EB')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('GRID', (0,0), (-1,-2), 0.5, colors.HexColor('#CBD5E1')),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#F1F5F9')),
        ('LINEABOVE', (0,-1), (-1,-1), 1, colors.HexColor('#0F172A')),
    ]))

    elements.append(t)

    # --- KOLOM TANDA TANGAN ---
    style_ttd = ParagraphStyle('TTD', parent=styles['Normal'], fontSize=10, alignment=1, textColor=colors.HexColor('#0F172A'))
    style_ttd_bold = ParagraphStyle('TTDBold', parent=style_ttd, fontName='Helvetica-Bold')
    ttd_table = Table(
        [
            [Paragraph("TTD Gudang", style_ttd_bold), Paragraph("Dibawa oleh", style_ttd_bold)],
            ["", ""],
            [Paragraph("(................................)", style_ttd), Paragraph("(................................)", style_ttd)],
        ],
        colWidths=[90*mm, 90*mm],
        rowHeights=[7*mm, 25*mm, 7*mm],
    )
    ttd_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    elements.append(Spacer(1, 12*mm))
    elements.append(KeepTogether([ttd_table]))
    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()

# --- SIDEBAR (TOGGLE MODE DI SIDEBAR) ---
with st.sidebar:
    st.markdown("<div style='display:flex;align-items:center;gap:12px'><div style='width:44px;height:44px;background:#36415A;border-radius:8px;display:flex;align-items:center;justify-content:center;color:#FFFFFF;font-weight:700'>TN</div><div><div style='font-weight:700'>Toserba Nurja Berkah</div><div style='font-size:12px;color:#B7D894'>Manajemen Retur & Supplier</div></div></div>", unsafe_allow_html=True)
    st.divider()
    theme_choice = st.radio("Pilih Mode", ["Terang", "Gelap"], index=0 if st.session_state.theme == "Terang" else 1, label_visibility="collapsed")
    st.session_state.theme = "Terang" if "Terang" in theme_choice else "Gelap"
    st.divider()
    st.markdown("Menu")
    menu_pilihan = st.radio(
        "Menu",
        menu_diizinkan(user_login),
        index=0,
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown(f"**{user_login['nama']}**")
    st.caption(f"Role: {user_login['role']}")
    if st.button("Keluar Sistem", use_container_width=True):
        logout()
    st.markdown("<div class='small-muted' style='margin-top:8px'>Tips: Gunakan fitur 'Download' untuk simpan laporan PDF.</div>", unsafe_allow_html=True)
    st.markdown("<div class='small-muted' style='margin-top:14px'>Lisensi © 2026 By Ridwan Sumardi Developer</div>", unsafe_allow_html=True)

# --- POPUP LOADING SAAT PINDAH MENU ---
if st.session_state.get("menu_terakhir") != menu_pilihan:
    if "menu_terakhir" in st.session_state:
        _ph_menu = tampil_loading_sepeda(f"Membuka menu {menu_pilihan}", min_detik=0.9)
        _ph_menu.empty()
    st.session_state["menu_terakhir"] = menu_pilihan

# --- CSS DINAMIS BERDASARKAN TEMA ---
if st.session_state.theme == "Gelap":
    st.markdown('''
        <style>
        .stApp { background-color: #0B1220; color: #F8FAFC; }
        [data-testid="stSidebar"] { background-color: #111A2E; }
        [data-testid="stHeader"] { background: transparent; }
        .stButton>button, .stDownloadButton>button, [data-testid="stFormSubmitButton"]>button { border-color: #5B6A8C !important; }
        .loading-card { background: #111A2E !important; color: #F8FAFC !important; }
        .loading-jalan { border-bottom-color: #F8FAFC !important; }
        </style>
    ''', unsafe_allow_html=True)
    plotly_template = "plotly_dark"
else:
    st.markdown('''
        <style>
        .stApp { background-color: #FFFFFF; color: #0F172A; }
        [data-testid="stSidebar"] { background-color: #15370D; }
        [data-testid="stSidebar"] .stMarkdown,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span { color: #F1FAE6; }
        [data-testid="stSidebar"] .small-muted { color: #B7D894 !important; }
        [data-testid="stSidebar"] hr { border-color: rgba(183,216,148,0.35) !important; }
        [data-testid="stSidebarCollapseButton"] svg { color: #F1FAE6; }
        [data-testid="stHeader"] { background: transparent; }
        .metric-card { background: #F8FAFC; border: 1px solid #E2E8F0; }
        </style>
    ''', unsafe_allow_html=True)
    plotly_template = "plotly"

# --- CONSTANTS ---
DAFTAR_SUPPLIER = [
    "Belum Tau",
    "PT ARTABOGA (Hanif)",
    "PT. PANGAN LESTARI (Ratna)",
    "SINAR SURYA SUKSES (Adhit)",
    "PT SURYA MADISTRINDO",
    "PT Borwita Citra Prima (Listin)",
    "PT. SINAR NIAGA SEJAHTERA (Angga)",
    "PT SINARMAS DISTRIBUSI NUSANTARA (Mathias)",
    "PT Eka Artha Buana Darmawan (Unilever)",
    "PT Eka Artha Buana Darmawan (Nestle)",
    "TRI USAHA JAYA",
    "PT BAHAGIA INTRA NIAGA (Onky)",
    "PT Pinus Merah Abadi (Bayuhan)",
    "PT JAPFA FOOD INDONESIA (Uwais)",
    "PT BUKIT MAKMUR INTI ABADI (Badrus)",
    "PT Dinamika Daya Segara",
    "PT SUBUR MITRA SUKSES (Taufiq)",
    "PT MITRA SUKSES DAYA NUTRIDO",
    "PT. AJINOMOTO SALES INDONESIA (Rosi)",
    "PT TIGARAKSA SENTOSA",
    "PT masamedi intifarm indo (Romeo)",
    "PT DISTRINDO AMAN SEJAHTERA (Agus)",
    "PT BINA SAN PRIMA (Alfia)",
    "PT LIVIA MANURI SEJATI (Aldi)",
    "PT SUMBER BARU NIAGA (Tomi)",
    "PT ANDATU MULIA LESTARI (Muhammad Haris)",
    "PT JAVAS TRIPTA MANDALA (Roby)",
    "PT KHINGGUAN (Ima)",
    "PT TIRTA PRIMA RASA (Dwi)",
    "PT VICTORIA CARE INDONESIA TBK (Saryono)",
    "PT FARMA NIAGA DISTRIBUSINDO",
    "PT TARUNAKUSUMA (Wasik)",
    "PT SEKAWAN KOSMETIK WASANTARA (Ainun)",
    "PT. SAKTISETIA SANTOSA",
    "SINAR SURYA UTAMA",
    "SINAR TERANG",
    "PT GITA",
    "PT. SEMESTANUSTRA DISTRINDO (Imron)",
    "PT SEMESTANUSRTA DISTRINDO",
    "PT PELITA NUSA RAYA (Yulio)",
    "PT Fastra Buana Kanfans (ABDUL)",
    "UD PILAR MAKMUR",
    "PT WIRA SADANA LESTARI (Yono)",
    "PT SAI (Yuli)",
    "Atribut Rezeki",
    "Nova (Ari)",
    "PT SNACK RIzky (Tris)",
    "UD ARJO JAYA (Aldi)",
    "COCA COLA",
    "PT. PERUSAHAAN DAGANG TEMPO",
    "UD KENCONO WUNGU (Opium)",
    "PT CIPTA NIAGA SEMESTA (Dika)",
    "PT CIPTA NIAGA SEMESTA (Yoga)",
    "PT CIPTA NIAGA SEMESTA (Fir)",
    "PUNGGING ELECTRIC",
    "PT Unirama Duta Niaga (Amru)",
    "PT.TUMBAKMAS NIAGA (Hasan)",
    "PT SUPRALITA MANDIRI (Farida)",
    "PT Surya Gemilang Lestari Sentosa (Davina)",
    "PT ASIA PARAMITA INDAH (Andhie)",
    "PT PUJI SURYA INDAH (Qomari)",
    "PT MANOHARA ADIKA DISTRINDO (Deni)",
    "UD SRI REJEKI (Sumar)",
    "CV SINAR ASIA PERKASA (Valentinus)",
    "Toserba Sundra (Kaesang)",
    "PT PANCA PILAR (Aru)",
    "PT INDOMARCO ADI PRIMA",
    "PT KEVINDO PRATAMA PERKASA",
    "PT ARTA DWITUNGGAL ABADI (Febri)",
    "DC NURUL JADID",
    "CV Belva",
    "PT HARSI PANGAN UTAMA",
    "BORNEO",
    "EGIZ UMKM (Ibu Riz)",
    "UD Mentari Jaya Putra",
    "AIRA",
    "PT KIAN RAGAM DISTRIBUTOR",
    "OPIK PUTRA SNACK",
    "PT. PRAKARSA JAYA SENTOSA",
    "HELLO (memenuhi selera anda)",
    "HASAN MEJA",
    "PT CAMPINA ICE CREAM INDUSTRY",
    "Yakult",
    "PT LUKINDARI PERMATA",
    "PT PARIMAS BOGA RAYA",
    "CV.NUGRAHENI KARTIKA SARI DRINGU",
    "PPPPPP",
    "AZKA BAROKAH",
    "REJEKI JAYA",
    "DWIKARYA INDONESIA MANDIRI",
    "PT GOLDEN AICE",
    "BERKAH HS",
    "PT Mitra Pharmasi Jaya",
    "INDOWANGI PARFUM",
    "CV ARGO BENTAR GEMILANG",
    "Atribut Rezeki",
    "Istana Kurma",
    "UD ANUGERAH JAYA PROBOLINGGO",
    "PT SUKANDA DJAYA",
    "PT ULTRAJAYA MILK INDUSTRI & TRADING CO.TBK",
    "Bulog Indonesia",
    "AVERO COLLECTION",
    "TOKO JELITA",
    "CV DAFFA JAYA PRATAMA",
    "PT FKS PANGAN NUSANTRA",
    "HASINUDDIN",
    "TOKO EDDY SURABAYA",
    "PT ANTARMITRA SEMBADA",
    "UD HARIS JAYA PROBOLINGGO",
    "NIKITA JAYA",
    "UD. PUTRA GUNUNG",
    "PT ALAMUIMAS DISTRIBUSI INDONESIA",
    "PT LAMCOS MITRA JAYA",
    "CV. LAJU JAYA MAKMUR",
    "Depaiton",
    "SUMBER PLASTIK JAYA",
    "Esbas Toys",
    "Azka Kaos dan Kain",
    "C.B HANGER",
    "ROSO UTOMO",
    "Lampu Sniper Ecolis",
    "Almandury",
    "PT PENTA VALENT TBK",
    "PT PADMATIRTA WINESA",
    "Umar Faruq",
    "TOKO TAUFIQ",
    "Family Star",
    "PT ENSEVAL PUTERA MEGTRADING TBK",
    "UD NAURA SNACK",
    "CV. SURYA KENCANA ASEMBAKOR",
    "ANUGERAH JAYA",
    "PT. KARYA ANANDA SUKSES",
    "Orlen Roti",
    "MARGA NUSANTARA",
    "Toko Farida",
    "Cv. Primarasa food industri",
    "PT PARIT PADANG GLOBAL",
    "MUSTIKA DIGDAYA",
    "ANGGA PT. ASATU MAKMUR SENTOSA",
    "PT Parama global inspira",
    "MITRA CAMILAN",
    "BSM ELEKTRONIK",
    "GEHEL SNACK PAITON",
    "CV PUMA UTAMA MAKMUR ARTARIA",
    "PT HM SAMPOERNA TBK",
    "REJEKI JAYA",
    "PT PILAR UTAMA DISTRIBUSI",
    "DANHIL",
    "INDOMARCO MAKANAN BAYI",
    "PT MILINIUM",
    "MANDIRI LOGISTI",
    "PT SOLUSI",
    "SUKUN MC. WARTONO",
    "PT KARYA ANADA",
    "TRI USAHA SAKTI ROKOK ESSE",
    "PT USAHA SEKAWAN FARMASI",
    "JAYA SUBUR",
    "PODO JOYO",
    "MAGLI LAJU",
    "UD BERAS",
    "BSU",
    "KOPRASI BUEKA",
    "BOLAMAS",
    "PT SUMBER CIPTA MULTINIAGA",
]

def ambil_data_retur(filter_supplier="SEMUA SUPPLIER", filter_status="SEMUA STATUS", cari=""):
    kolom_default = ["id", "kode", "nama", "qty", "hpp", "total", "ket", "ed", "supplier", "status", "tgl_input", "link_bukti_nota"]

    data = _ambil_tabel("barang_retur")
    if not data:
        return pd.DataFrame(columns=kolom_default)

    df = pd.DataFrame(data)
    df.columns = [str(c).lower() for c in df.columns]

    # filter supplier & status dilakukan di pandas (data sudah di-cache)
    if filter_supplier and filter_supplier != "SEMUA SUPPLIER" and "supplier" in df.columns:
        df = df[df["supplier"] == filter_supplier]
    if filter_status and filter_status != "SEMUA STATUS" and "status" in df.columns:
        df = df[df["status"] == filter_status]

    if "id" not in df.columns:
        df["id"] = range(1, len(df) + 1)

    # kolom link foto bukti nota (jika belum ada di tabel, dibuat kosong di sisi aplikasi)
    if "link_bukti_nota" not in df.columns:
        df["link_bukti_nota"] = ""
    else:
        df["link_bukti_nota"] = df["link_bukti_nota"].fillna("").astype(str)

    # bersihkan kolom angka: kosong/NaN -> 0 (total kosong dihitung ulang dari qty x hpp)
    for kol in ("qty", "hpp", "total"):
        if kol in df.columns:
            df[kol] = pd.to_numeric(df[kol], errors="coerce")
    if "qty" in df.columns:
        df["qty"] = df["qty"].fillna(0).astype(int)
    if "hpp" in df.columns:
        df["hpp"] = df["hpp"].fillna(0.0)
    if "total" in df.columns:
        df["total"] = df["total"].fillna(df["qty"] * df["hpp"] if "qty" in df.columns and "hpp" in df.columns else 0.0)

    if cari:
        kw = cari.lower()
        df = df[
            df["kode"].astype(str).str.lower().str.contains(kw, na=False) |
            df["nama"].astype(str).str.lower().str.contains(kw, na=False) |
            df["ket"].astype(str).str.lower().str.contains(kw, na=False) |
            df["supplier"].astype(str).str.lower().str.contains(kw, na=False) |
            df["status"].astype(str).str.lower().str.contains(kw, na=False)
        ]
    return df

# ==========================================
# CEK DUPLIKAT DATA RETUR
# ==========================================
def cek_retur_sudah_ada(kode, nama, tgl=None, exclude_id=None):
    """
    Duplikat = kode + nama + tanggal input yang sama.
    Kode + nama sama tapi tanggal beda -> BUKAN duplikat (boleh disimpan).
    Jika tgl=None, tanggal tidak ikut dicek.
    exclude_id dipakai saat EDIT agar baris yang sedang diedit tidak dianggap duplikat.
    """
    try:
        kode_cari = str(kode or "").strip()
        nama_cari = " ".join(str(nama or "").strip().lower().split())

        if not kode_cari or not nama_cari:
            return None

        response = (
            supabase
            .table("barang_retur")
            .select("*")
            .eq("kode", kode_cari)
            .execute()
        )

        if not response.data:
            return None

        tgl_cari = str(tgl)[:10] if tgl is not None else None

        for data in response.data:
            if exclude_id is not None:
                try:
                    if int(data.get("id")) == int(exclude_id):
                        continue
                except Exception:
                    pass

            nama_db = " ".join(
                str(data.get("nama", "") or "").strip().lower().split()
            )

            if nama_db != nama_cari:
                continue

            if tgl_cari is not None and str(data.get("tgl_input", ""))[:10] != tgl_cari:
                continue  # tanggal beda -> bukan duplikat

            return data

        return None

    except Exception as e:
        st.error(f"Gagal mengecek data retur: {e}")
        return None


def cari_barang_by_kode(kode):
    """Ambil data retur TERAKHIR untuk kode barang ini (untuk isi otomatis)."""
    try:
        res = (
            supabase.table("barang_retur").select("*")
            .eq("kode", str(kode).strip())
            .order("id", desc=True).limit(1).execute()
        )
        return res.data[0] if res.data else None
    except Exception:
        return None


def isi_otomatis_dari_kode():
    """Dipanggil saat kode diisi lalu Enter / pindah kolom (cocok untuk scanner barcode).
    Mengisi Nama, HPP, dan Supplier dari data terakhir. Semuanya tetap bisa diubah manual."""
    ver = st.session_state.get("retur_form_ver", 0)
    kode = str(st.session_state.get(f"f_kode_{ver}", "") or "").strip()
    st.session_state["info_kode_retur"] = None
    if not kode:
        return
    data = cari_barang_by_kode(kode)
    if data:
        st.session_state[f"f_nama_{ver}"] = str(data.get("nama", "") or "")
        try:
            st.session_state[f"f_hpp_{ver}"] = float(data.get("hpp") or 0)
        except Exception:
            pass
        if data.get("supplier") in DAFTAR_SUPPLIER:
            st.session_state[f"f_sup_{ver}"] = data.get("supplier")
        st.session_state["info_kode_retur"] = data


# ==========================================
# POPUP DATA RETUR SUDAH ADA
# ==========================================
@st.dialog("Data Retur Sudah Ada")
def dialog_retur_sudah_ada(data_lama, qty_input=None):
    st.error("Maaf, data barang ini sudah ada di database.")

    kode_lama = data_lama.get("kode", "-")
    nama_lama = data_lama.get("nama", "-")
    qty_lama = data_lama.get("qty", 0)
    hpp_lama = data_lama.get("hpp", 0)

    c1, c2 = st.columns(2)

    with c1:
        st.write("**Kode Barang**")
        st.info(str(kode_lama))

        st.write("**Nama Barang**")
        st.info(str(nama_lama))

    with c2:
        st.write("**Qty Tersimpan**")
        st.warning(f"{qty_lama} PCS")

        if qty_input is not None:
            st.write("**Qty yang Anda Input**")
            st.warning(f"{qty_input} PCS")

        st.write("**HPP Tersimpan**")
        try:
            st.info(format_rp(float(hpp_lama or 0)))
        except Exception:
            st.info(str(hpp_lama))

    st.divider()
    st.warning(
        "Data dengan Kode, Nama, dan Tanggal Input yang sama sudah ada, sehingga tidak disimpan agar Qty tidak dobel. "
        "Jika ini retur di hari lain, ubah Tanggal Input. "
        "Jika Qty perlu dikoreksi, edit data tersebut di menu List Retur."
    )

    st.markdown("**Pastikan Qty sesuai barang fisik/nota retur sebelum menyimpan perubahan.**")

    if st.button("Tutup", type="primary", use_container_width=True):
        st.rerun()


@st.dialog("Peringatan Jatuh Tempo Supplier")
def dialog_notifikasi_jatuh_tempo():
    st.markdown("Daftar Peringatan Jatuh Tempo")
    if not notif_jatuh_tempo:
        st.success("Tidak ada tagihan supplier yang mendekati atau melewati jatuh tempo.")
    else:
        for n in notif_jatuh_tempo:
            st.markdown(f"- {n}")
    if st.button("Tutup", use_container_width=True, type="primary"):
        st.rerun()

# ==========================================
# JAM & POPUP WAKTU SHOLAT (Probolinggo, WIB)
# ==========================================
WIB = datetime.timezone(datetime.timedelta(hours=7))

# Suara adzan: letakkan file adzan.mp3 (dan opsional adzan_subuh.mp3) di folder "static" di samping app.py,
# lalu aktifkan enableStaticServing di .streamlit/config.toml.
# Jika file ada di tempat lain (link langsung ke file mp3), isi alamatnya di sini; kosongkan jika pakai folder static.
ADZAN_URL_LUAR = ""

# Jadwal cadangan (perkiraan) dipakai jika internet / API jadwal sholat tidak bisa diakses
JADWAL_SHOLAT_CADANGAN = {
    "Subuh": "04:05",
    "Dzuhur": "11:40",
    "Ashar": "15:00",
    "Maghrib": "17:45",
    "Isya": "18:55",
}

@st.cache_data(ttl=3 * 3600, show_spinner=False)
def ambil_jadwal_sholat(tanggal_str: str):
    """
    Ambil jadwal sholat 5 waktu untuk Probolinggo (metode Kemenag RI) dari API Aladhan.
    Kembalikan (dict_jadwal, dari_api_bool). Jika gagal, pakai jadwal cadangan.
    """
    try:
        import requests
        tgl = datetime.datetime.strptime(tanggal_str, "%Y-%m-%d").strftime("%d-%m-%Y")
        r = requests.get(
            f"https://api.aladhan.com/v1/timings/{tgl}",
            params={
                "latitude": -7.7543,
                "longitude": 113.2159,
                "method": 20,
                "timezonestring": "Asia/Jakarta",
            },
            timeout=6,
        )
        r.raise_for_status()
        t = r.json()["data"]["timings"]
        jadwal = {
            "Subuh": str(t["Fajr"])[:5],
            "Dzuhur": str(t["Dhuhr"])[:5],
            "Ashar": str(t["Asr"])[:5],
            "Maghrib": str(t["Maghrib"])[:5],
            "Isya": str(t["Isha"])[:5],
        }
        return jadwal, True
    except Exception:
        return dict(JADWAL_SHOLAT_CADANGAN), False

KODE_JAM_SHOLAT = """
<div style="font-family:'Inter',system-ui,sans-serif;border-radius:10px;padding:8px 12px;border:1px solid __BORDER__;background:__BG__;color:__FG__;line-height:1.3">
  <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px">
    <div id="jam" style="font-size:22px;font-weight:700;letter-spacing:0.5px">--:--:--</div>
    <div style="font-size:11px;opacity:.7">WIB</div>
  </div>
  <div id="tgl" style="font-size:11px;opacity:.7"></div>
  <div id="next" style="font-size:12px;font-weight:600;margin-top:4px"></div>
  <div id="daftar" style="font-size:10.5px;opacity:.75;margin-top:2px"></div>
  <div style="margin-top:6px;display:flex;gap:6px">
    <button id="btnSuara" style="font-size:11px;padding:3px 10px;border-radius:8px;border:1px solid #36415A;background:#36415A;color:#FFFFFF;cursor:pointer">Adzan: ON</button>
    <button id="btnTes" style="font-size:11px;padding:3px 10px;border-radius:8px;border:1px solid #36415A;background:transparent;color:inherit;cursor:pointer">Tes suara</button>
  </div>
</div>
<script>
(function () {
  var JADWAL = __JADWAL__;
  var CATATAN = __CATATAN__;
  var GELAP = __GELAP__;
  var NAMA = ['Subuh', 'Dzuhur', 'Ashar', 'Maghrib', 'Isya'];
  var JENDELA_MENIT = 30;   // popup masih muncul sampai 30 menit setelah waktu sholat (jika belum ditekan OK)
  var P = null;
  try { P = window.parent; var tes = P.document.body; } catch (e) { P = null; }
  var lokal = {};

  // ---------- SUARA ADZAN ----------
  var URL_LUAR = __ADZAN_URL_LUAR__;
  var AUDIO_DATA = __ADZAN_DATA__;
  var BASE = (P ? P.location.origin : '') + '/app/static/';
  var ADZAN_JENDELA_DETIK = 120;   // adzan hanya diputar otomatis sampai 2 menit setelah waktu sholat
  var adzanCoba = {};
  var sedangTes = false;

  function suaraAktif() {
    try { return P.localStorage.getItem('adzan_aktif') !== '0'; } catch (e) { return true; }
  }
  function setSuara(v) {
    try { P.localStorage.setItem('adzan_aktif', v ? '1' : '0'); } catch (e) {}
  }
  function hentikanAdzan() {
    try {
      var W = P || window;
      if (W.__adzanAudio) { W.__adzanAudio.pause(); W.__adzanAudio.currentTime = 0; }
    } catch (e) {}
  }
  // cb(true) jika suara berhasil mulai diputar, cb(false) jika file tidak ada / diblokir browser
  function putarAdzan(nama, cb) {
    var W = P || window;
    hentikanAdzan();
    var daftar = URL_LUAR ? [URL_LUAR]
      : (nama === 'Subuh' ? [AUDIO_DATA.subuh, AUDIO_DATA.adzan, BASE + 'adzan.mp3'] : [AUDIO_DATA.adzan, BASE + 'adzan.mp3']);
    daftar = daftar.filter(Boolean);
    var i = 0;
    function coba() {
      if (i >= daftar.length) { cb(false); return; }
      var a = new W.Audio(daftar[i++]);
      W.__adzanAudio = a;
      var pr = a.play();
      if (pr && pr.then) {
        pr.then(function () { cb(true); }).catch(function (e) {
          if (e && e.name === 'NotAllowedError') { cb(false); } else { coba(); }
        });
      } else { cb(true); }
    }
    coba();
  }
  function tambahTombolAdzan(nama, keyA) {
    try {
      var D = (P || window).document;
      var ov = D.getElementById('sholat-overlay');
      var card = ov && ov.firstChild;
      if (!card || D.getElementById('adzan-tombol')) return;
      var b = D.createElement('button');
      b.id = 'adzan-tombol';
      b.textContent = 'Putar Adzan';
      b.style.cssText = 'background:#FFFFFF;color:#36415A;border:1px solid #36415A;border-radius:10px;' +
        'padding:10px 22px;font-size:15px;font-weight:600;cursor:pointer;margin-right:8px;';
      b.addEventListener('click', function () {
        putarAdzan(nama, function (ok) {
          if (ok) { setAck(keyA); b.textContent = 'Adzan diputar'; b.disabled = true; }
          else { b.textContent = 'File adzan tidak ditemukan'; }
        });
      });
      card.insertBefore(b, card.lastChild);
    } catch (e) {}
  }

  var fmtJam = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Jakarta', hour12: false,
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit'
  });
  var fmtTgl = new Intl.DateTimeFormat('id-ID', {
    timeZone: 'Asia/Jakarta', weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'
  });

  function wib() {
    var o = {};
    fmtJam.formatToParts(new Date()).forEach(function (p) { o[p.type] = p.value; });
    var h = parseInt(o.hour, 10) % 24, m = parseInt(o.minute, 10), s = parseInt(o.second, 10);
    return { tgl: o.year + '-' + o.month + '-' + o.day, h: h, m: m, s: s, det: h * 3600 + m * 60 + s };
  }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function detik(str) { var p = String(str).split(':'); return parseInt(p[0], 10) * 3600 + parseInt(p[1], 10) * 60; }

  function sudahAck(key) {
    if (lokal[key]) return true;
    try { return !!P && P.localStorage.getItem(key) === '1'; } catch (e) { return false; }
  }
  function setAck(key) {
    lokal[key] = true;
    try { if (P) P.localStorage.setItem(key, '1'); } catch (e) {}
  }

  function tampilPopup(nama, jam, key) {
    if (!P) {
      alert('Waktu sholat ' + nama + ' sudah sampai. Jangan lupa sholat sebentar ya.');
      setAck(key);
      return;
    }
    var D = P.document;
    if (D.getElementById('sholat-overlay')) return;

    var bg = GELAP ? '#111A2E' : '#FFFFFF';
    var fg = GELAP ? '#F8FAFC' : '#0F172A';

    var ov = D.createElement('div');
    ov.id = 'sholat-overlay';
    ov.style.cssText = 'position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(15,23,42,.55);' +
      'z-index:2147483000;display:flex;align-items:center;justify-content:center;' +
      'font-family:Inter,system-ui,sans-serif;';

    var card = D.createElement('div');
    card.style.cssText = 'background:' + bg + ';color:' + fg + ';border-radius:14px;padding:26px 28px;' +
      'max-width:380px;width:90%;text-align:center;box-shadow:0 20px 50px rgba(0,0,0,.35);';

    var judul = D.createElement('div');
    judul.style.cssText = 'font-size:20px;font-weight:700;margin-bottom:10px;';
    judul.textContent = 'Waktu Sholat ' + nama;

    var isi = D.createElement('div');
    isi.style.cssText = 'font-size:14px;line-height:1.5;margin-bottom:18px;opacity:.9;';
    isi.textContent = 'Waktu sholat ' + nama + ' (' + jam + ' WIB) sudah sampai. ' +
      'Jangan lupa sholat sebentar ya.';

    var btn = D.createElement('button');
    btn.textContent = 'OK';
    btn.style.cssText = 'background:#36415A;color:#FFFFFF;border:1px solid #36415A;border-radius:10px;' +
      'padding:10px 36px;font-size:15px;font-weight:600;cursor:pointer;';
    function tutup() {
      setAck(key);
      hentikanAdzan();
      if (ov.parentNode) ov.parentNode.removeChild(ov);
    }
    btn.addEventListener('click', tutup);
    // cadangan: tetap bisa ditutup walau iframe jam ini sudah dimuat ulang oleh Streamlit
    btn.setAttribute('onclick',
      "try{if(window.__adzanAudio){window.__adzanAudio.pause();}}catch(e){}" +
      "try{localStorage.setItem('" + key + "','1');}catch(e){}" +
      "var o=document.getElementById('sholat-overlay');if(o&&o.parentNode){o.parentNode.removeChild(o);}");

    card.appendChild(judul);
    card.appendChild(isi);
    card.appendChild(btn);
    ov.appendChild(card);
    D.body.appendChild(ov);
  }

  function tick() {
    var n = wib();
    document.getElementById('jam').textContent = p2(n.h) + ':' + p2(n.m) + ':' + p2(n.s);
    document.getElementById('tgl').textContent = fmtTgl.format(new Date()) + (CATATAN ? ' \u00b7 ' + CATATAN : '');

    // sholat berikutnya
    var next = null, sel = 0, i;
    for (i = 0; i < NAMA.length; i++) {
      var t = detik(JADWAL[NAMA[i]]);
      if (t > n.det) { next = NAMA[i]; sel = t - n.det; break; }
    }
    if (!next) { next = NAMA[0]; sel = detik(JADWAL[NAMA[0]]) + 86400 - n.det; }
    var jj = Math.floor(sel / 3600), mm = Math.floor((sel % 3600) / 60);
    document.getElementById('next').textContent =
      'Berikutnya: ' + next + ' ' + JADWAL[next] + ' (' + (jj > 0 ? jj + ' j ' : '') + mm + ' m lagi)';
    document.getElementById('daftar').textContent =
      NAMA.map(function (x) { return x + ' ' + JADWAL[x]; }).join(' \u00b7 ');

    // popup jika waktu sholat sudah tiba
    for (i = 0; i < NAMA.length; i++) {
      var ts = detik(JADWAL[NAMA[i]]);
      if (n.det >= ts && n.det < ts + JENDELA_MENIT * 60) {
        var key = 'sholat_ack_' + n.tgl + '_' + NAMA[i];
        var keyA = 'adzan_putar_' + n.tgl + '_' + NAMA[i];
        if (suaraAktif() && n.det < ts + ADZAN_JENDELA_DETIK && !sudahAck(keyA) && !adzanCoba[keyA]) {
          adzanCoba[keyA] = true;
          (function (nm, kA) {
            putarAdzan(nm, function (ok) {
              if (ok) { setAck(kA); } else { tambahTombolAdzan(nm, kA); }
            });
          })(NAMA[i], keyA);
        }
        if (!sudahAck(key)) { tampilPopup(NAMA[i], JADWAL[NAMA[i]], key); break; }
      }
    }
  }

  var btnSuara = document.getElementById('btnSuara');
  var btnTes = document.getElementById('btnTes');
  function renderTombol() { btnSuara.textContent = 'Adzan: ' + (suaraAktif() ? 'ON' : 'OFF'); }
  btnSuara.addEventListener('click', function () {
    setSuara(!suaraAktif());
    if (!suaraAktif()) { hentikanAdzan(); sedangTes = false; btnTes.textContent = 'Tes suara'; }
    renderTombol();
  });
  btnTes.addEventListener('click', function () {
    if (sedangTes) { hentikanAdzan(); sedangTes = false; btnTes.textContent = 'Tes suara'; return; }
    putarAdzan('Dzuhur', function (ok) {
      if (ok) { sedangTes = true; btnTes.textContent = 'Stop'; }
      else { alert('Suara adzan tidak bisa diputar. Pastikan file adzan.mp3 ada di folder static (maksimal 8 MB) pada repo GitHub.'); }
    });
  });
  renderTombol();

  tick();
  setInterval(tick, 1000);
})();
</script>
"""

@st.cache_resource(show_spinner=False)
def muat_audio_adzan():
    """Baca adzan.mp3 / adzan_subuh.mp3 (folder static atau folder yang sama dengan app) -> data URL base64.
    Tidak butuh enableStaticServing. File lebih dari 8 MB dilewati agar halaman tidak berat."""
    import base64
    import os
    folder_app = os.path.dirname(os.path.abspath(__file__))
    hasil = {}
    for kunci, nama in (("adzan", "adzan.mp3"), ("subuh", "adzan_subuh.mp3")):
        for folder in (os.path.join(folder_app, "static"), folder_app):
            path = os.path.join(folder, nama)
            try:
                if os.path.isfile(path) and os.path.getsize(path) <= 8 * 1024 * 1024:
                    with open(path, "rb") as f:
                        hasil[kunci] = "data:audio/mpeg;base64," + base64.b64encode(f.read()).decode("ascii")
                    break
            except Exception:
                pass
    return hasil

def tampilkan_jam_sholat(gelap: bool = False):
    """Tampilkan jam WIB real-time + jadwal sholat. Popup muncul otomatis saat waktu sholat tiba."""
    import json
    import streamlit.components.v1 as components

    tgl_wib = datetime.datetime.now(WIB).strftime("%Y-%m-%d")
    jadwal, dari_api = ambil_jadwal_sholat(tgl_wib)

    kode = (
        KODE_JAM_SHOLAT
        .replace("__JADWAL__", json.dumps(jadwal))
        .replace("__CATATAN__", json.dumps("" if dari_api else "jadwal perkiraan"))
        .replace("__ADZAN_URL_LUAR__", json.dumps(ADZAN_URL_LUAR))
        .replace("__ADZAN_DATA__", json.dumps(muat_audio_adzan()))
        .replace("__GELAP__", "true" if gelap else "false")
        .replace("__BG__", "#111A2E" if gelap else "#F8FAFC")
        .replace("__BORDER__", "#2B344A" if gelap else "#E2E8F0")
        .replace("__FG__", "#F8FAFC" if gelap else "#0F172A")
    )
    components.html(kode, height=172)

# --- HEADER ---
head_c1, head_c_jam, head_c2 = st.columns([6, 4, 1.3])
with head_c1:
    st.markdown("<div class='app-header'><div><h1 class='app-title'>Sistem Manajemen Retur & Supplier</h1><div class='app-sub'>Toserba Nurja Berkah — Kelola retur, tagihan, dan laporan</div></div></div>", unsafe_allow_html=True)
with head_c_jam:
    tampilkan_jam_sholat(gelap=(st.session_state.theme == "Gelap"))
with head_c2:
    jml_notif = len(notif_jatuh_tempo)
    label_notif = f"Notifikasi ({jml_notif})" if jml_notif > 0 else "Notifikasi"
    if st.button(label_notif, help="Cek Peringatan Jatuh Tempo"):
        dialog_notifikasi_jatuh_tempo()

st.divider()

# ==========================================
# MENU 0: HOME / DASHBOARD
# ==========================================
if menu_pilihan == "Home":
    st.markdown("Dashboard Ringkasan Sistem")
    st.markdown("<p class='small-muted' style='margin-top:-10px'>Selamat datang — ringkasan cepat sistem dan indikator utama.</p>", unsafe_allow_html=True)

    df_ret_home = ambil_data_retur()
    df_sup_home = ambil_data_supplier()
    df_inv_home = ambil_data_pembelian()

    # Metrics as cards
    col1, col2, col3 = st.columns(3)
    with col1:
        total_retur_val = df_ret_home["total"].sum() if not df_ret_home.empty and "total" in df_ret_home.columns else 0
        st.markdown(f"<div class='metric-card'><div class='card-title'>Total Nilai Barang Retur</div><div style='font-size:18px;font-weight:700'>{format_rp(total_retur_val)}</div><div class='small-muted'>Periode: Semua</div></div>", unsafe_allow_html=True)
    with col2:
        total_tagihan_val = df_sup_home["tagihan"].sum() if not df_sup_home.empty and "tagihan" in df_sup_home.columns else 0
        st.markdown(f"<div class='metric-card'><div class='card-title'>Total Tagihan Supplier</div><div style='font-size:18px;font-weight:700'>{format_rp(total_tagihan_val)}</div><div class='small-muted'>Segera cek jatuh tempo</div></div>", unsafe_allow_html=True)
    with col3:
        total_inv_val = df_inv_home["total_tagihan"].sum() if not df_inv_home.empty and "total_tagihan" in df_inv_home.columns else 0
        st.markdown(f"<div class='metric-card'><div class='card-title'>Total Invoice Pembelian</div><div style='font-size:18px;font-weight:700'>{format_rp(total_inv_val)}</div><div class='small-muted'>Data transaksi masuk</div></div>", unsafe_allow_html=True)

    st.divider()

    col_ch1, col_ch2 = st.columns(2)
    with col_ch1:
        st.markdown("Status Retur Barang")
        if not df_ret_home.empty:
            fig_ret = px.pie(df_ret_home, names='status', values='qty', title="Distribusi Status Retur", template=plotly_template)
            fig_ret.update_layout(margin=dict(t=40,b=10,l=10,r=10))
            st.plotly_chart(fig_ret, use_container_width=True)
        else:
            st.info("Belum ada data retur untuk divisualisasikan.")

    with col_ch2:
        st.markdown("Status Pelunasan Invoice")
        if not df_inv_home.empty:
            fig_inv = px.pie(df_inv_home, names='status_lunas', values='total_tagihan', title="Distribusi Pembelian Supplier", template=plotly_template)
            fig_inv.update_layout(margin=dict(t=40,b=10,l=10,r=10))
            st.plotly_chart(fig_inv, use_container_width=True)
        else:
            st.info("Belum ada data invoice pembelian untuk divisualisasikan.")

# ==========================================
# MENU 1: INPUT RETUR
# ==========================================
elif menu_pilihan == "Input Retur":
    st.markdown("Input Barang Retur")
    st.markdown(
        "<p class='small-muted' style='margin-top:-10px'>"
        "Masukkan barang retur baru. Jika kode sudah pernah diinput, Nama, HPP, dan Supplier terisi otomatis "
        "(HPP tetap bisa diubah). Data yang sama di tanggal berbeda tetap bisa disimpan sebagai retur baru.</p>",
        unsafe_allow_html=True
    )

    # versi form: dinaikkan setelah sukses agar isian dikosongkan HANYA kalau berhasil
    ver = st.session_state.get("retur_form_ver", 0)

    # pesan hasil simpan sebelumnya (tetap tampil setelah rerun)
    flash = st.session_state.pop("flash_retur", None)
    if flash:
        if flash[0] == "success":
            st.success(flash[1])
        else:
            st.warning(flash[1])

    # --- KODE di luar form supaya Nama/HPP/Supplier bisa terisi otomatis ---
    f_kode = st.text_input(
        "Kode Barcode / SKU",
        placeholder="Scan / ketik kode lalu tekan Enter",
        key=f"f_kode_{ver}",
        on_change=isi_otomatis_dari_kode,
    )

    info_lama = st.session_state.get("info_kode_retur")
    if info_lama and str(f_kode).strip() == str(info_lama.get("kode", "")).strip():
        try:
            hpp_info = format_rp(float(info_lama.get("hpp") or 0))
        except Exception:
            hpp_info = "-"
        st.info(
            f"Data sudah ada: **{info_lama.get('nama', '-')}** "
            f"(retur terakhir {str(info_lama.get('tgl_input', '-'))[:10]}, "
            f"Qty {info_lama.get('qty', 0)}, HPP {hpp_info}). "
            "Nama, HPP, dan Supplier diisi otomatis dan masih bisa diubah. "
            "Menyimpan akan menambah data retur baru."
        )

    with st.form("form_input_retur", clear_on_submit=False):
        fc1, fc2, fc3 = st.columns(3)

        with fc1:
            f_nama = st.text_input(
                "Nama Barang",
                placeholder="Masukkan nama barang",
                key=f"f_nama_{ver}"
            )
            f_qty = st.number_input(
                "Quantity (Qty)",
                min_value=1,
                value=1,
                step=1,
                format="%d",
                key=f"f_qty_{ver}"
            )

        with fc2:
            # HPP bisa diubah manual walau sudah terisi otomatis dari kode
            f_hpp = st.number_input(
                "Harga HPP (Rp)",
                min_value=0.0,
                step=100.0,
                key=f"f_hpp_{ver}"
            )
            f_ket = st.selectbox(
                "Keterangan Retur",
                ["ED", "Rusak", "Salah PO", "Lebih Bayar", "Lainnya"],
                key=f"f_ket_{ver}"
            )
            f_ed = st.text_input(
                "Tanggal ED (jika ada, misal: 31-12-2026 atau -)",
                key=f"f_ed_{ver}"
            )

        with fc3:
            f_supplier = st.selectbox("Supplier", DAFTAR_SUPPLIER, key=f"f_sup_{ver}")
            f_status = st.selectbox(
                "Status Retur",
                ["Pengajuan", "Barang sudah dibawa pegiriman", "Sukses"],
                key=f"f_status_{ver}"
            )
            f_tgl = st.date_input(
                "Tanggal Input",
                value=datetime.date.today(),
                key=f"f_tgl_{ver}"
            )

        submit_retur = st.form_submit_button(
            "Simpan Data Retur",
            type="primary",
            use_container_width=True
        )

    if submit_retur:
        kode_input = str(f_kode or "").strip()
        nama_input = str(f_nama or "").strip()
        qty_input = int(f_qty)

        if not kode_input:
            st.warning("Kode barang tidak boleh kosong!")
        elif not nama_input:
            st.warning("Nama barang tidak boleh kosong!")
        elif qty_input <= 0:
            st.warning("Qty harus lebih dari 0!")
        elif float(f_hpp) < 0:
            st.warning("HPP tidak boleh minus!")
        else:
            ph_load = tampil_loading_sepeda("Menyimpan data retur")
            try:
                # CEK DUPLIKAT (kode + nama + tanggal) SEBELUM INSERT
                data_lama = cek_retur_sudah_ada(
                    kode_input,
                    nama_input,
                    tgl=f_tgl
                )

                if data_lama is not None:
                    ph_load.empty()
                    dialog_retur_sudah_ada(
                        data_lama,
                        qty_input=qty_input
                    )
                else:
                    total_val = qty_input * float(f_hpp)

                    payload_retur = {
                        "kode": kode_input,
                        "nama": nama_input,
                        "qty": qty_input,
                        "hpp": float(f_hpp),
                        "total": float(total_val),
                        "ket": str(f_ket),
                        "ed": str(f_ed or "").strip(),
                        "supplier": str(f_supplier),
                        "status": str(f_status),
                        "tgl_input": str(f_tgl)
                    }

                    success, resp = insert_with_optional_columns(
                        "barang_retur",
                        payload_retur
                    )
                    ph_load.empty()

                    if success:
                        rows = getattr(resp, "data", None)
                        if rows:
                            # benar-benar tersimpan: kosongkan form & tampilkan pesan
                            st.session_state["flash_retur"] = (
                                "success",
                                f"Data barang retur berhasil disimpan ke database! "
                                f"Kode: {kode_input} | Qty: {qty_input} PCS"
                            )
                            st.session_state["retur_form_ver"] = ver + 1
                            st.session_state["info_kode_retur"] = None
                            rerun_app()
                        else:
                            st.error(
                                "Supabase tidak mengembalikan data baris yang disimpan. "
                                "Kemungkinan insert ditolak oleh Row Level Security (RLS) "
                                "pada tabel barang_retur, atau SUPABASE_KEY tidak punya izin insert."
                            )
                    elif str(resp).startswith("Kolom '"):
                        # tersimpan, tapi ada kolom opsional yang tidak ada di tabel
                        st.session_state["flash_retur"] = ("warning", str(resp))
                        st.session_state["retur_form_ver"] = ver + 1
                        st.session_state["info_kode_retur"] = None
                        rerun_app()
                    else:
                        # GAGAL: tampilkan error asli, isian TIDAK dikosongkan
                        st.error(f"Data TIDAK tersimpan ke database. Penyebab: {resp}")

            except Exception as e:
                ph_load.empty()
                st.error(f"Gagal menyimpan data retur: {e}")

    st.divider()
    st.markdown("Riwayat Retur Terbaru")
    df_history = ambil_data_retur()
    if not df_history.empty:
        st.dataframe(
            df_history.tail(10).reset_index(drop=True),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Belum ada data retur.")

# ==========================================
# MENU 2: LIST RETUR
# ==========================================
elif menu_pilihan == "List Retur":
    st.markdown("List Data Retur & Manajemen Edit")
    st.markdown("<p class='small-muted' style='margin-top:-10px'>Filter data retur berdasarkan supplier/status, edit langsung tabel, simpan perubahan, upload foto bukti nota, atau cetak laporan PDF per supplier.</p>", unsafe_allow_html=True)

    fl_c1, fl_c2, fl_c3 = st.columns(3)
    with fl_c1:
        opsi_supp_filter = ["SEMUA SUPPLIER"] + DAFTAR_SUPPLIER
        pilih_sup_filter = st.selectbox("Filter Supplier", opsi_supp_filter)
    with fl_c2:
        pilih_status_filter = st.selectbox("Filter Status", ["SEMUA STATUS", "Pengajuan", "Barang Sudah di Bawa Pengiriman", "Sukses"])
    with fl_c3:
        cari_retur_input = st.text_input("Cari Data Retur (Kode / Nama / Keterangan)")

    # --- FILTER TANGGAL (DARI - SAMPAI) berdasarkan Tanggal Input ---
    ft_c1, ft_c2, ft_c3 = st.columns(3)
    with ft_c1:
        pakai_filter_tgl = st.checkbox("Aktifkan filter tanggal (Tanggal Input)", value=False, key="retur_pakai_tgl")
    with ft_c2:
        tgl_dari = st.date_input("Dari Tanggal", value=datetime.date.today().replace(day=1), key="retur_tgl_dari", disabled=not pakai_filter_tgl)
    with ft_c3:
        tgl_sampai = st.date_input("Sampai Tanggal", value=datetime.date.today(), key="retur_tgl_sampai", disabled=not pakai_filter_tgl)

    df_retur_view = ambil_data_retur(filter_supplier=pilih_sup_filter, filter_status=pilih_status_filter, cari=cari_retur_input)

    judul_pdf = pilih_sup_filter
    suffix_file = ""
    if pakai_filter_tgl:
        if tgl_dari > tgl_sampai:
            st.warning("Tanggal 'Dari' lebih besar dari 'Sampai'. Kedua tanggal ditukar otomatis.")
            tgl_dari, tgl_sampai = tgl_sampai, tgl_dari
        if not df_retur_view.empty and "tgl_input" in df_retur_view.columns:
            tgl_series = pd.to_datetime(df_retur_view["tgl_input"], errors="coerce")
            if getattr(tgl_series.dt, "tz", None) is not None:
                tgl_series = tgl_series.dt.tz_localize(None)
            batas_awal = pd.Timestamp(tgl_dari)
            batas_akhir = pd.Timestamp(tgl_sampai) + pd.Timedelta(days=1)
            # baris tanpa tanggal (NaT) otomatis False sehingga tidak ikut tampil
            mask_tgl = (tgl_series >= batas_awal) & (tgl_series < batas_akhir)
            df_retur_view = df_retur_view[mask_tgl]
        judul_pdf = f"{pilih_sup_filter} | {tgl_dari.strftime('%d-%m-%Y')} s/d {tgl_sampai.strftime('%d-%m-%Y')}"
        suffix_file = f"_{tgl_dari}_sd_{tgl_sampai}"
        st.caption(f"Menampilkan data dengan Tanggal Input {tgl_dari.strftime('%d-%m-%Y')} s/d {tgl_sampai.strftime('%d-%m-%Y')} — {len(df_retur_view)} data.")

    if not df_retur_view.empty:
        safe_name = pilih_sup_filter.replace(" ", "_").replace("/", "_")
        ph_pdf = tampil_loading_sepeda("Menyiapkan laporan PDF")
        try:
            pdf_bytes = generate_pdf_retur_custom(df_retur_view, judul_pdf)
        finally:
            ph_pdf.empty()
        st.download_button(
            label=f"Download Laporan PDF ({pilih_sup_filter})",
            data=pdf_bytes,
            file_name=f"Laporan_Retur_{safe_name}{suffix_file}_{datetime.date.today()}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

        st.markdown("Edit Data Retur")
        edited_df_retur = st.data_editor(
            df_retur_view,
            column_config={
                "id": st.column_config.NumberColumn("ID", width="small", disabled=True),
                "kode": st.column_config.TextColumn("Kode Barcode/SKU", width="medium"),
                "nama": st.column_config.TextColumn("Nama Barang", width="large"),
                "qty": st.column_config.NumberColumn("Qty", min_value=0, width="small"),
                "hpp": st.column_config.NumberColumn("HPP (Rp)", format="Rp %d", width="medium"),
                "total": st.column_config.NumberColumn("Total (Rp)", format="Rp %d", width="medium", disabled=True),
                "ket": st.column_config.SelectboxColumn("Keterangan", options=["ED", "Rusak", "Salah PO", "Lebih Bayar", "Lainnya"], required=True, width="small"),
                "ed": st.column_config.TextColumn("Tanggal ED", width="small"),
                "supplier": st.column_config.SelectboxColumn("Supplier", options=DAFTAR_SUPPLIER, required=True, width="large"),
                "status": st.column_config.SelectboxColumn("Status", options=["Pengajuan", "Barang Sudah dibawa Pengiriman", "Sukses"], required=True, width="medium"),
                "tgl_input": st.column_config.TextColumn("Tanggal Input", width="small", disabled=True),
                "link_bukti_nota": st.column_config.LinkColumn("Bukti Nota", display_text="Lihat Nota", width="small", disabled=True),
            },
            disabled=["id", "total", "tgl_input", "link_bukti_nota"],
            hide_index=True,
            use_container_width=True,
            key="editor_tabel_retur_v2"
        )

        st.markdown("Aksi Data Retur")
        list_retur_ids = df_retur_view["id"].tolist()
        selected_retur_ids = st.multiselect("Pilih ID Retur (untuk Hapus):", options=list_retur_ids, key="multiselect_retur_id")

        col_r1, col_r2 = st.columns(2)
        with col_r1:
            if st.button("Simpan Perubahan Data Retur", type="primary", use_container_width=True):
                count_upd_retur = 0
                ph_load = tampil_loading_sepeda("Menyimpan perubahan data retur")
                try:
                    for _, row in edited_df_retur.iterrows():
                        orig_row = df_retur_view.loc[df_retur_view["id"] == row["id"]]
                        if not orig_row.empty:
                            orig = orig_row.iloc[0]
                            new_qty = float(row["qty"])
                            new_hpp = float(row["hpp"])
                            new_total = new_qty * new_hpp

                            kode_edit = str(row["kode"] or "").strip()
                            nama_edit = str(row["nama"] or "").strip()

                            if not kode_edit or not nama_edit:
                                st.warning(f"ID {row['id']}: Kode dan nama barang wajib diisi.")
                                continue

                            if new_qty <= 0:
                                st.warning(f"ID {row['id']}: Qty harus lebih dari 0.")
                                continue

                            duplikat_edit = cek_retur_sudah_ada(
                                kode_edit,
                                nama_edit,
                                tgl=str(orig.get("tgl_input", ""))[:10],
                                exclude_id=int(row["id"])
                            )

                            if duplikat_edit is not None:
                                st.error(
                                    f"ID {row['id']}: Kode + Nama + Tanggal sudah ada pada ID {duplikat_edit.get('id')}. "
                                    "Perubahan tidak disimpan agar data tidak dobel."
                                )
                                continue

                            if (
                                kode_edit != str(orig.get("kode", "")).strip() or
                                nama_edit != str(orig.get("nama", "")).strip() or
                                new_qty != float(orig.get("qty", 0) or 0) or
                                new_hpp != float(orig.get("hpp", 0) or 0) or
                                str(row["ket"]) != str(orig.get("ket", "")) or
                                str(row["ed"]) != str(orig.get("ed", "")) or
                                str(row["supplier"]) != str(orig.get("supplier", "")) or
                                str(row["status"]) != str(orig.get("status", ""))
                            ):
                                try:
                                    supabase.table("barang_retur").update({
                                        "kode": kode_edit,
                                        "nama": nama_edit,
                                        "qty": int(new_qty),
                                        "hpp": float(new_hpp),
                                        "total": float(new_total),
                                        "ket": str(row["ket"]),
                                        "ed": str(row["ed"]),
                                        "supplier": str(row["supplier"]),
                                        "status": str(row["status"])
                                    }).eq("id", int(row["id"])).execute()
                                    count_upd_retur += 1
                                except Exception as e:
                                    st.error(f"Gagal memperbarui ID {row['id']}: {e}")
                finally:
                    ph_load.empty()
                if count_upd_retur > 0:
                    st.success(f"Berhasil memperbarui {count_upd_retur} data retur!")
                    rerun_app()
                else:
                    st.info("Tidak ada perubahan data retur yang terdeteksi.")
        with col_r2:
            if st.button("Hapus Retur Terpilih", type="secondary", use_container_width=True):
                if not selected_retur_ids:
                    st.warning("Pilih minimal satu ID retur yang ingin dihapus!")
                else:
                    ph_load = tampil_loading_sepeda("Menghapus data retur")
                    try:
                        for rid in selected_retur_ids:
                            try:
                                supabase.table("barang_retur").delete().eq("id", int(float(str(rid)))).execute()
                            except (ValueError, TypeError, Exception):
                                continue
                    finally:
                        ph_load.empty()
                    st.success("Data retur terpilih berhasil dihapus!")
                    rerun_app()

        # ==========================================
        # UPLOAD / EDIT FOTO BUKTI NOTA BARANG RETUR
        # (ditampilkan di bawah tombol aksi)
        # ==========================================
        st.divider()
        st.markdown("### Upload / Edit Foto Bukti Nota Barang Retur")
        st.markdown("<p class='small-muted' style='margin-top:-6px'>Pilih barang retur, lalu upload atau ganti foto bukti nota (png / jpg / pdf).</p>", unsafe_allow_html=True)

        flash_nota = st.session_state.pop("flash_nota_retur", None)
        if flash_nota:
            st.success(flash_nota)

        jml_ada_nota = int((df_retur_view["link_bukti_nota"].astype(str).str.strip() != "").sum())
        st.caption(f"Barang dengan bukti nota: {jml_ada_nota} dari {len(df_retur_view)} data.")

        opsi_nota = df_retur_view.apply(
            lambda r: f"ID {r['id']} | {r['kode']} | {r['nama']}", axis=1
        ).tolist()
        pilih_nota = st.selectbox("Pilih Barang Retur", opsi_nota, key="pilih_retur_nota")
        id_nota = int(pilih_nota.split("|")[0].replace("ID", "").strip())
        row_nota = df_retur_view[df_retur_view["id"] == id_nota].iloc[0]
        link_nota_lama = str(row_nota.get("link_bukti_nota", "") or "").strip()

        nota_c1, nota_c2 = st.columns(2)
        with nota_c1:
            st.markdown("**Bukti Nota Saat Ini**")
            if link_nota_lama:
                if link_nota_lama.lower().split("?")[0].endswith(".pdf"):
                    st.markdown(f"[Lihat / Unduh Bukti Nota (PDF)]({link_nota_lama})")
                else:
                    try:
                        st.image(link_nota_lama, width=300, caption=f"Bukti nota ID {id_nota}")
                    except Exception:
                        st.markdown(f"[Lihat / Unduh Bukti Nota]({link_nota_lama})")
            else:
                st.info("Belum ada foto bukti nota untuk barang ini.")
        with nota_c2:
            st.markdown("**Upload Foto Baru / Ganti**")
            file_nota_retur = st.file_uploader(
                "Pilih file bukti nota",
                type=["png", "jpg", "jpeg", "pdf"],
                key=f"up_nota_retur_{id_nota}"
            )
            if file_nota_retur is not None and not file_nota_retur.name.lower().endswith(".pdf"):
                st.image(file_nota_retur, width=200, caption="Pratinjau file yang akan disimpan")

        btn_n1, btn_n2 = st.columns(2)
        pesan_kolom_nota = (
            "Kolom `link_bukti_nota` belum ada di tabel `barang_retur`. "
            "Jalankan perintah ini di Supabase (SQL Editor) lalu coba lagi:\n\n"
            "`alter table barang_retur add column link_bukti_nota text;`"
        )
        with btn_n1:
            if st.button("Simpan Foto Bukti Nota", type="primary", use_container_width=True, key="btn_simpan_nota_retur"):
                if file_nota_retur is None:
                    st.warning("Pilih file bukti nota terlebih dahulu.")
                else:
                    ph_load = tampil_loading_sepeda("Mengupload foto bukti nota")
                    try:
                        ext_nr = file_nota_retur.name.split(".")[-1].lower()
                        ts_nr = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        path_nr = f"retur/nota_retur_{id_nota}_{ts_nr}.{ext_nr}"
                        supabase.storage.from_("bukti_pembelian").upload(
                            path=path_nr,
                            file=file_nota_retur.getvalue(),
                            file_options={"content-type": file_nota_retur.type}
                        )
                        res_nr = supabase.storage.from_("bukti_pembelian").get_public_url(path_nr)
                        url_nr = extract_public_url(res_nr)
                        if not url_nr:
                            ph_load.empty()
                            st.error("File terupload, tetapi link publik tidak berhasil dibuat. Pastikan bucket 'bukti_pembelian' bersifat Public.")
                        else:
                            supabase.table("barang_retur").update(
                                {"link_bukti_nota": url_nr}
                            ).eq("id", id_nota).execute()
                            ph_load.empty()
                            st.session_state["flash_nota_retur"] = f"Foto bukti nota untuk ID {id_nota} berhasil disimpan!"
                            rerun_app()
                    except Exception as e:
                        ph_load.empty()
                        if "link_bukti_nota" in str(e):
                            st.error(pesan_kolom_nota)
                        else:
                            st.error(f"Gagal menyimpan foto bukti nota: {e}")
        with btn_n2:
            if st.button("Hapus Foto Bukti Nota", type="secondary", use_container_width=True, key="btn_hapus_nota_retur", disabled=not link_nota_lama):
                ph_load = tampil_loading_sepeda("Menghapus foto bukti nota")
                try:
                    supabase.table("barang_retur").update(
                        {"link_bukti_nota": ""}
                    ).eq("id", id_nota).execute()
                    ph_load.empty()
                    st.session_state["flash_nota_retur"] = f"Foto bukti nota untuk ID {id_nota} dihapus."
                    rerun_app()
                except Exception as e:
                    ph_load.empty()
                    if "link_bukti_nota" in str(e):
                        st.error(pesan_kolom_nota)
                    else:
                        st.error(f"Gagal menghapus foto bukti nota: {e}")
    else:
        st.info("Tidak ada data retur yang ditemukan sesuai filter.")

# ==========================================
# MENU: PERMINTAAN BARANG
# ==========================================
elif menu_pilihan == "Permintaan Barang":

    st.markdown("Permintaan Barang")
    st.markdown(
        "<p class='small-muted' style='margin-top:-10px'>"
        "Pencatatan permintaan barang dari pramuniaga."
        "</p>",
        unsafe_allow_html=True
    )

    # ------------------------------------------
    # FORM INPUT PERMINTAAN
    # ------------------------------------------
    with st.form("form_permintaan_barang", clear_on_submit=True):

        pc1, pc2 = st.columns(2)

        with pc1:
            p_kode = st.text_input(
                "Kode Barang",
                placeholder="Contoh: 8999999999999"
            )

            p_nama = st.text_input(
                "Nama Barang",
                placeholder="Contoh: Indomie Goreng"
            )

            p_jumlah = st.number_input(
                "Jumlah",
                min_value=1,
                value=1,
                step=1
            )

        with pc2:

            p_satuan = st.selectbox(
                "Satuan",
                ["PCS", "BOX", "PACK", "DUS"]
            )

            p_pramuniaga = st.text_input(
                "Nama Pramuniaga / Peminta",
                placeholder="Masukkan nama pramuniaga"
            )

            p_tanggal = st.date_input(
                "Tanggal Permintaan",
                value=datetime.date.today()
            )

        p_keterangan = st.text_area(
            "Keterangan",
            placeholder="Contoh: Stok rak habis / permintaan tambahan..."
        )

        submit_permintaan = st.form_submit_button(
            "Simpan Permintaan Barang",
            type="primary",
            use_container_width=True
        )

        if submit_permintaan:

            if not p_kode:
                st.warning("Kode barang tidak boleh kosong!")

            elif not p_nama:
                st.warning("Nama barang tidak boleh kosong!")

            elif not p_pramuniaga:
                st.warning("Nama pramuniaga tidak boleh kosong!")

            else:

                payload_permintaan = {
                    "kode_barang": str(p_kode).strip(),
                    "nama_barang": str(p_nama).strip(),
                    "jumlah": int(p_jumlah),
                    "satuan": str(p_satuan),
                    "nama_pramuniaga": str(p_pramuniaga).strip(),
                    "tanggal_permintaan": str(p_tanggal),
                    "status": "Diajukan",
                    "keterangan": str(p_keterangan).strip()
                }

                ph_load = tampil_loading_sepeda("Menyimpan permintaan barang")
                try:

                    response = supabase.table(
                        "permintaan_barang"
                    ).insert(
                        payload_permintaan
                    ).execute()

                    ph_load.empty()
                    st.success(
                        "Permintaan barang berhasil disimpan!"
                    )

                    st.rerun()

                except Exception as e:

                    ph_load.empty()
                    st.error(
                        f"Gagal menyimpan permintaan barang: {e}"
                    )

    st.divider()

    # ------------------------------------------
    # DAFTAR PERMINTAAN
    # ------------------------------------------
    st.markdown("### Daftar Permintaan Barang")

    pc_filter1, pc_filter2 = st.columns(2)

    with pc_filter1:
        cari_permintaan = st.text_input(
            "Cari Barang / Kode / Pramuniaga",
            key="cari_permintaan"
        )

    with pc_filter2:
        filter_status_permintaan = st.selectbox(
            "Filter Status",
            [
                "SEMUA STATUS",
                "Diajukan",
                "Diproses",
                "Terpenuhi",
                "Ditolak"
            ],
            key="filter_status_permintaan"
        )

    ph_load_perm = tampil_loading_sepeda("Mengambil daftar permintaan barang", min_detik=0)
    try:

        query_permintaan = supabase.table(
            "permintaan_barang"
        ).select("*").order(
            "id",
            desc=True
        )

        if filter_status_permintaan != "SEMUA STATUS":
            query_permintaan = query_permintaan.eq(
                "status",
                filter_status_permintaan
            )

        response_permintaan = query_permintaan.execute()
        ph_load_perm.empty()

        if response_permintaan.data:

            df_permintaan = pd.DataFrame(
                response_permintaan.data
            )

            # --------------------------------------
            # SEARCH
            # --------------------------------------
            if cari_permintaan:

                keyword = cari_permintaan.lower()

                mask = (
                    df_permintaan["kode_barang"]
                    .astype(str)
                    .str.lower()
                    .str.contains(keyword, na=False)
                    |
                    df_permintaan["nama_barang"]
                    .astype(str)
                    .str.lower()
                    .str.contains(keyword, na=False)
                    |
                    df_permintaan["nama_pramuniaga"]
                    .astype(str)
                    .str.lower()
                    .str.contains(keyword, na=False)
                )

                df_permintaan = df_permintaan[mask]

            # --------------------------------------
            # FORMAT TABEL
            # --------------------------------------
            if not df_permintaan.empty:

                kolom_tampil = [
                    "id",
                    "kode_barang",
                    "nama_barang",
                    "jumlah",
                    "satuan",
                    "nama_pramuniaga",
                    "tanggal_permintaan",
                    "status",
                    "keterangan"
                ]

                df_tampil = df_permintaan[
                    [
                        kolom
                        for kolom in kolom_tampil
                        if kolom in df_permintaan.columns
                    ]
                ].copy()

                st.dataframe(
                    df_tampil,
                    column_config={
                        "id": st.column_config.NumberColumn(
                            "ID",
                            width="small"
                        ),

                        "kode_barang": st.column_config.TextColumn(
                            "Kode Barang",
                            width="medium"
                        ),

                        "nama_barang": st.column_config.TextColumn(
                            "Nama Barang",
                            width="large"
                        ),

                        "jumlah": st.column_config.NumberColumn(
                            "Jumlah",
                            width="small"
                        ),

                        "satuan": st.column_config.TextColumn(
                            "Satuan",
                            width="small"
                        ),

                        "nama_pramuniaga": st.column_config.TextColumn(
                            "Pramuniaga",
                            width="medium"
                        ),

                        "tanggal_permintaan": st.column_config.DateColumn(
                            "Tanggal",
                            width="medium"
                        ),

                        "status": st.column_config.TextColumn(
                            "Status",
                            width="medium"
                        ),

                        "keterangan": st.column_config.TextColumn(
                            "Keterangan",
                            width="large"
                        )
                    },
                    hide_index=True,
                    use_container_width=True
                )

                st.markdown("### Kelola Permintaan")

                # --------------------------------------
                # PILIH DATA
                # --------------------------------------
                pilihan_permintaan = df_permintaan.apply(
                    lambda row:
                    f"ID: {row['id']} | "
                    f"{row['nama_barang']} | "
                    f"{row['jumlah']} {row['satuan']} | "
                    f"{row['nama_pramuniaga']}",
                    axis=1
                ).tolist()

                selected_permintaan = st.selectbox(
                    "Pilih Permintaan",
                    pilihan_permintaan,
                    key="selected_permintaan"
                )

                if selected_permintaan:

                    selected_id = int(
                        selected_permintaan
                        .split("|")[0]
                        .replace("ID:", "")
                        .strip()
                    )

                    data_perm = df_permintaan[
                        df_permintaan["id"] == selected_id
                    ].iloc[0]

                    c_status, c_hapus = st.columns(2)

                    # ----------------------------------
                    # UPDATE STATUS
                    # ----------------------------------
                    with c_status:

                        status_baru = st.selectbox(
                            "Ubah Status",
                            [
                                "Diajukan",
                                "Diproses",
                                "Terpenuhi",
                                "Ditolak"
                            ],
                            index=[
                                "Diajukan",
                                "Diproses",
                                "Terpenuhi",
                                "Ditolak"
                            ].index(
                                data_perm.get(
                                    "status",
                                    "Diajukan"
                                )
                            ),
                            key="status_baru_permintaan"
                        )

                        if st.button(
                            "Update Status",
                            type="primary",
                            use_container_width=True
                        ):

                            ph_load = tampil_loading_sepeda("Memperbarui status")
                            try:

                                supabase.table(
                                    "permintaan_barang"
                                ).update({
                                    "status": status_baru
                                }).eq(
                                    "id",
                                    selected_id
                                ).execute()

                                ph_load.empty()
                                st.success(
                                    "Status berhasil diperbarui!"
                                )

                                st.rerun()

                            except Exception as e:

                                ph_load.empty()
                                st.error(
                                    f"Gagal memperbarui status: {e}"
                                )

                    # ----------------------------------
                    # HAPUS
                    # ----------------------------------
                    with c_hapus:

                        st.markdown(
                            "<br>",
                            unsafe_allow_html=True
                        )

                        if st.button(
                            "Hapus Permintaan",
                            type="secondary",
                            use_container_width=True
                        ):

                            ph_load = tampil_loading_sepeda("Menghapus permintaan")
                            try:

                                supabase.table(
                                    "permintaan_barang"
                                ).delete().eq(
                                    "id",
                                    selected_id
                                ).execute()

                                ph_load.empty()
                                st.success(
                                    "Permintaan berhasil dihapus!"
                                )

                                st.rerun()

                            except Exception as e:

                                ph_load.empty()
                                st.error(
                                    f"Gagal menghapus data: {e}"
                                )

            else:

                st.info(
                    "Tidak ada permintaan yang sesuai."
                )

        else:

            st.info(
                "Belum ada permintaan barang."
            )

    except Exception as e:

        ph_load_perm.empty()
        st.error(
            f"Gagal mengambil data permintaan barang: {e}"
        )

# ==========================================
# MENU 3: INPUT PEMBELIAN / INVOICE
# ==========================================
elif menu_pilihan == "Input Pembelian":
    st.markdown("Pencatatan & Manajemen Invoice Supplier")
    st.markdown("<p class='small-muted' style='margin-top:-10px'>Formulir pencatatan faktur/invoice barang masuk lengkap dengan upload bukti nota, bukti pembayaran, dan faktur pajak.</p>", unsafe_allow_html=True)

    # Ambil data terbaru (digunakan juga untuk mengetahui kolom yang tersedia secara implisit)
    df_inv_view = ambil_data_pembelian("")

    # Buat Tabs untuk memisahkan Menu Tambah dan Edit/Hapus
    tab_tambah, tab_edit = st.tabs(["Tambah Pembelian Baru", "Edit / Hapus Pembelian"])

    # ================= TAB 1: TAMBAH PEMBELIAN =================
    with tab_tambah:
        with st.form("form_input_pembelian", clear_on_submit=True):
            ic1, ic2 = st.columns(2)
            with ic1:
                i_invoice = st.text_input("Nomor Faktur / Atas Nama Rekening")
                i_supplier = st.selectbox("Nama Supplier", DAFTAR_SUPPLIER, key="inv_sup_baru")
                i_tagihan = st.number_input("Total Tagihan / Nilai Faktur (Rp)", min_value=0.0, value=0.0, step=1000.0)
                i_jenis_pajak = st.selectbox("Jenis Pajak", ["Non PKP", "PKP"], index=0)
            with ic2:
                i_tgl_datang = st.date_input("Tanggal Datang Barang", value=datetime.date.today())
                i_jatuh_tempo = st.date_input("Tanggal Jatuh Tempo", value=datetime.date.today() + datetime.timedelta(days=30))
                i_status_lunas = st.selectbox("Status Pelunasan", ["Belum Lunas", "Lunas", "Sebagian"], key="inv_stat_baru")

            st.markdown("---")
            uc1, uc2, uc3 = st.columns([1,1,1])
            with uc1:
                i_file_nota = st.file_uploader("Upload Foto/File Bukti Nota (Opsional)", type=["png", "jpg", "jpeg", "pdf"], key="up_nota")
            with uc2:
                i_file_bayar = st.file_uploader("Upload Foto/File Bukti Pembayaran (Opsional)", type=["png", "jpg", "jpeg", "pdf"], key="up_bayar")
            with uc3:
                i_file_faktur_pajak = st.file_uploader("Upload Foto/File Faktur Pajak (Opsional)", type=["png", "jpg", "jpeg", "pdf"], key="up_faktur_pajak")

            submit_inv = st.form_submit_button("Simpan Data Pembelian", type="primary")
            if submit_inv:
                if not i_invoice:
                    st.warning("Nomor faktur / atas nama rekening tidak boleh kosong!")
                else:
                    ph_load = tampil_loading_sepeda("Menyimpan data pembelian")
                    try:
                        public_url_nota = ""
                        public_url_bayar = ""
                        public_url_faktur_pajak = ""
                        timestamp_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                        safe_invoice = str(i_invoice).replace("/", "_")

                        if i_file_nota is not None:
                            ext_nota = i_file_nota.name.split(".")[-1]
                            name_nota = f"nota_{timestamp_str}_{safe_invoice}.{ext_nota}"
                            supabase.storage.from_("bukti_pembelian").upload(
                                path=name_nota,
                                file=i_file_nota.getvalue(),
                                file_options={"content-type": i_file_nota.type}
                            )
                            res_nota = supabase.storage.from_("bukti_pembelian").get_public_url(name_nota)
                            public_url_nota = extract_public_url(res_nota)

                        if i_file_bayar is not None:
                            ext_bayar = i_file_bayar.name.split(".")[-1]
                            name_bayar = f"bayar_{timestamp_str}_{safe_invoice}.{ext_bayar}"
                            supabase.storage.from_("bukti_pembelian").upload(
                                path=name_bayar,
                                file=i_file_bayar.getvalue(),
                                file_options={"content-type": i_file_bayar.type}
                            )
                            res_bayar = supabase.storage.from_("bukti_pembelian").get_public_url(name_bayar)
                            public_url_bayar = extract_public_url(res_bayar)

                        if i_file_faktur_pajak is not None:
                            ext_fp = i_file_faktur_pajak.name.split(".")[-1]
                            name_fp = f"faktur_pajak_{timestamp_str}_{safe_invoice}.{ext_fp}"
                            supabase.storage.from_("bukti_pembelian").upload(
                                path=name_fp,
                                file=i_file_faktur_pajak.getvalue(),
                                file_options={"content-type": i_file_faktur_pajak.type}
                            )
                            res_fp = supabase.storage.from_("bukti_pembelian").get_public_url(name_fp)
                            public_url_faktur_pajak = extract_public_url(res_fp)

                        payload_inv = {
                            "no_invoice": str(i_invoice),
                            "nama_supplier": str(i_supplier),
                            "total_tagihan": float(i_tagihan),
                            "tgl_datang": str(i_tgl_datang),
                            "jatuh_tempo": str(i_jatuh_tempo),
                            "status_lunas": str(i_status_lunas),
                            "link_foto": str(public_url_nota),
                            "link_bayar": str(public_url_bayar),
                            "link_faktur_pajak": str(public_url_faktur_pajak),
                            "jenis_pajak": str(i_jenis_pajak)
                        }

                        # coba insert; jika kolom tidak ada, fungsi helper akan menangani fallback
                        success, resp = insert_with_optional_columns("data_pembelian", payload_inv)
                        ph_load.empty()
                        if success:
                            st.success("Data pembelian berhasil disimpan!")
                            rerun_app()
                        else:
                            st.warning(str(resp))
                            rerun_app()
                    except Exception as e:
                        ph_load.empty()
                        st.error(f"Gagal menyimpan data pembelian: {e}")

    # ================= TAB 2: EDIT / HAPUS PEMBELIAN =================
    with tab_edit:
        st.markdown("Form Edit & Hapus Data Pembelian")
        if df_inv_view.empty:
            st.info("Belum ada data pembelian untuk diedit.")
        else:
            pilihan_data = df_inv_view.apply(lambda row: f"ID: {row.get('id', '')} | Faktur/A.N: {row.get('no_invoice', '')} | {row.get('nama_supplier','')}", axis=1).tolist()
            selected_str = st.selectbox("Pilih Data Pembelian yang ingin di-Edit/Hapus", pilihan_data)

            if selected_str:
                selected_id = int(selected_str.split("|")[0].replace("ID:", "").strip())
                data_terpilih = df_inv_view[df_inv_view["id"] == selected_id].iloc[0]

                # ambil link yang sudah tersimpan (jika ada)
                current_link_nota = data_terpilih.get("link_foto", "") if "link_foto" in data_terpilih else ""
                current_link_bayar = data_terpilih.get("link_bayar", "") if "link_bayar" in data_terpilih else ""
                current_link_faktur_pajak = data_terpilih.get("link_faktur_pajak", "") if "link_faktur_pajak" in data_terpilih else ""
                current_jenis_pajak = data_terpilih.get("jenis_pajak", "Non PKP") if "jenis_pajak" in data_terpilih else "Non PKP"

                with st.form("form_edit_pembelian"):
                    ec1, ec2 = st.columns(2)
                    with ec1:
                        e_invoice = st.text_input("Nomor Faktur / Atas Nama Rekening", value=str(data_terpilih.get("no_invoice", "")))
                        sup_idx = DAFTAR_SUPPLIER.index(data_terpilih.get("nama_supplier")) if data_terpilih.get("nama_supplier") in DAFTAR_SUPPLIER else 0
                        e_supplier = st.selectbox("Nama Supplier", DAFTAR_SUPPLIER, index=sup_idx, key="edit_sup")
                        e_tagihan = st.number_input("Total Tagihan / Nilai Faktur (Rp)", min_value=0.0, value=float(data_terpilih.get("total_tagihan", 0) or 0), step=1000.0)
                        e_jenis_pajak = st.selectbox("Jenis Pajak", ["Non PKP", "PKP"], index=0 if current_jenis_pajak == "Non PKP" else 1)
                    with ec2:
                        try:
                            parsed_tgl_datang = datetime.datetime.strptime(str(data_terpilih.get("tgl_datang", "")), "%Y-%m-%d").date() if pd.notna(data_terpilih.get("tgl_datang", "")) else datetime.date.today()
                        except Exception:
                            parsed_tgl_datang = datetime.date.today()
                        e_tgl_datang = st.date_input("Tanggal Datang Barang", value=parsed_tgl_datang)

                        try:
                            parsed_jatuh_tempo = datetime.datetime.strptime(str(data_terpilih.get("jatuh_tempo", "")), "%Y-%m-%d").date() if pd.notna(data_terpilih.get("jatuh_tempo", "")) else datetime.date.today()
                        except Exception:
                            parsed_jatuh_tempo = datetime.date.today()
                        e_jatuh_tempo = st.date_input("Tanggal Jatuh Tempo", value=parsed_jatuh_tempo)

                        stat_list = ["Belum Lunas", "Lunas", "Sebagian"]
                        stat_idx = stat_list.index(data_terpilih.get("status_lunas")) if data_terpilih.get("status_lunas") in stat_list else 0
                        e_status_lunas = st.selectbox("Status Pelunasan", stat_list, index=stat_idx, key="edit_stat")

                    # show current files (preview for images, link for PDFs)
                    st.markdown("Bukti Saat Ini")
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        if current_link_nota:
                            if str(current_link_nota).lower().endswith(".pdf"):
                                st.markdown(f"[Lihat / Unduh Bukti Nota]({current_link_nota})")
                            else:
                                try:
                                    st.image(current_link_nota, width=200, caption="Bukti Nota (saat ini)")
                                except Exception:
                                    st.markdown(f"[Lihat / Unduh Bukti Nota]({current_link_nota})")
                        else:
                            st.markdown("Tidak ada bukti nota tersimpan.")
                    with c2:
                        if current_link_bayar:
                            if str(current_link_bayar).lower().endswith(".pdf"):
                                st.markdown(f"[Lihat / Unduh Bukti Pembayaran]({current_link_bayar})")
                            else:
                                try:
                                    st.image(current_link_bayar, width=200, caption="Bukti Pembayaran (saat ini)")
                                except Exception:
                                    st.markdown(f"[Lihat / Unduh Bukti Pembayaran]({current_link_bayar})")
                        else:
                            st.markdown("Tidak ada bukti pembayaran tersimpan.")
                    with c3:
                        if current_link_faktur_pajak:
                            if str(current_link_faktur_pajak).lower().endswith(".pdf"):
                                st.markdown(f"[Lihat / Unduh Faktur Pajak]({current_link_faktur_pajak})")
                            else:
                                try:
                                    st.image(current_link_faktur_pajak, width=200, caption="Faktur Pajak (saat ini)")
                                except Exception:
                                    st.markdown(f"[Lihat / Unduh Faktur Pajak]({current_link_faktur_pajak})")
                        else:
                            st.markdown("Tidak ada faktur pajak tersimpan.")

                    st.markdown("---")
                    st.markdown("Upload Bukti Baru (opsional)")
                    uu1, uu2, uu3 = st.columns([1,1,1])
                    with uu1:
                        e_file_nota = st.file_uploader("Upload Bukti Nota (png/jpg/pdf) - opsional", type=["png", "jpg", "jpeg", "pdf"], key="edit_up_nota")
                    with uu2:
                        e_file_bayar = st.file_uploader("Upload Bukti Pembayaran (png/jpg/pdf) - opsional", type=["png", "jpg", "jpeg", "pdf"], key="edit_up_bayar")
                    with uu3:
                        e_file_faktur_pajak = st.file_uploader("Upload Faktur Pajak (png/jpg/pdf) - opsional", type=["png", "jpg", "jpeg", "pdf"], key="edit_up_faktur_pajak")

                    btn_col1, btn_col2 = st.columns(2)
                    with btn_col1:
                        submit_update = st.form_submit_button("Update / Simpan Perubahan", type="primary", use_container_width=True)
                    with btn_col2:
                        submit_delete = st.form_submit_button("Hapus Data Ini", type="secondary", use_container_width=True)

                    if submit_update:
                        ph_load = tampil_loading_sepeda("Memperbarui data pembelian")
                        try:
                            public_url_nota = current_link_nota or ""
                            public_url_bayar = current_link_bayar or ""
                            public_url_faktur_pajak = current_link_faktur_pajak or ""
                            timestamp_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                            safe_invoice = str(e_invoice).replace("/", "_")

                            if e_file_nota is not None:
                                ext_nota = e_file_nota.name.split(".")[-1]
                                name_nota = f"nota_{timestamp_str}_{safe_invoice}.{ext_nota}"
                                supabase.storage.from_("bukti_pembelian").upload(
                                    path=name_nota,
                                    file=e_file_nota.getvalue(),
                                    file_options={"content-type": e_file_nota.type}
                                )
                                res_nota = supabase.storage.from_("bukti_pembelian").get_public_url(name_nota)
                                public_url_nota = extract_public_url(res_nota)

                            if e_file_bayar is not None:
                                ext_bayar = e_file_bayar.name.split(".")[-1]
                                name_bayar = f"bayar_{timestamp_str}_{safe_invoice}.{ext_bayar}"
                                supabase.storage.from_("bukti_pembelian").upload(
                                    path=name_bayar,
                                    file=e_file_bayar.getvalue(),
                                    file_options={"content-type": e_file_bayar.type}
                                )
                                res_bayar = supabase.storage.from_("bukti_pembelian").get_public_url(name_bayar)
                                public_url_bayar = extract_public_url(res_bayar)

                            if e_file_faktur_pajak is not None:
                                ext_fp = e_file_faktur_pajak.name.split(".")[-1]
                                name_fp = f"faktur_pajak_{timestamp_str}_{safe_invoice}.{ext_fp}"
                                supabase.storage.from_("bukti_pembelian").upload(
                                    path=name_fp,
                                    file=e_file_faktur_pajak.getvalue(),
                                    file_options={"content-type": e_file_faktur_pajak.type}
                                )
                                res_fp = supabase.storage.from_("bukti_pembelian").get_public_url(name_fp)
                                public_url_faktur_pajak = extract_public_url(res_fp)

                            payload_update = {
                                "no_invoice": str(e_invoice),
                                "nama_supplier": str(e_supplier),
                                "total_tagihan": float(e_tagihan),
                                "tgl_datang": str(e_tgl_datang),
                                "jatuh_tempo": str(e_jatuh_tempo),
                                "status_lunas": str(e_status_lunas),
                                "link_foto": str(public_url_nota),
                                "link_bayar": str(public_url_bayar),
                                "link_faktur_pajak": str(public_url_faktur_pajak),
                                "jenis_pajak": str(e_jenis_pajak)
                            }

                            success_upd, resp_upd = update_with_optional_columns("data_pembelian", payload_update, "id", selected_id)
                            ph_load.empty()
                            if success_upd:
                                st.success("Data pembelian berhasil diperbarui!")
                                rerun_app()
                            else:
                                st.warning(str(resp_upd))
                                rerun_app()
                        except Exception as e:
                            ph_load.empty()
                            st.error(f"Gagal mengupdate data: {e}")

                    if submit_delete:
                        ph_load = tampil_loading_sepeda("Menghapus data pembelian")
                        try:
                            supabase.table("data_pembelian").delete().eq("id", selected_id).execute()
                            ph_load.empty()
                            st.success("Data pembelian berhasil dihapus!")
                            rerun_app()
                        except Exception as e:
                            ph_load.empty()
                            st.error(f"Gagal menghapus data: {e}")

    st.divider()
    st.markdown("Daftar Invoice & Pembelian Masuk")

    # --- FILTER PENCARIAN & TABEL VIEW ---
    fc_inv1, fc_inv2, fc_inv3 = st.columns(3)
    with fc_inv1:
        cari_inv = st.text_input(
            "Cari (No Faktur / Atas Nama Rekening / Nama Supplier / Nominal Total Tagihan)",
            placeholder="Contoh: 028302026, nama pemilik rekening, Arta, atau 1763843 / 1.763.843",
        )
    with fc_inv2:
        filter_tgl_tipe = st.selectbox("Filter Berdasarkan Tanggal", ["Tanpa Filter Tanggal", "Tanggal Datang", "Jatuh Tempo"])
    with fc_inv3:
        if filter_tgl_tipe != "Tanpa Filter Tanggal":
            rentang_tgl = st.date_input("Pilih Rentang Tanggal", value=(datetime.date.today() - datetime.timedelta(days=30), datetime.date.today() + datetime.timedelta(days=30)))
        else:
            rentang_tgl = None

    df_inv_filtered = ambil_data_pembelian(cari_inv)

    if not df_inv_filtered.empty and filter_tgl_tipe != "Tanpa Filter Tanggal" and isinstance(rentang_tgl, tuple) and len(rentang_tgl) == 2:
        tgl_mulai, tgl_selesai = rentang_tgl
        kolom_target_tgl = "tgl_datang" if filter_tgl_tipe == "Tanggal Datang" else "jatuh_tempo"

        if kolom_target_tgl in df_inv_filtered.columns:
            df_inv_filtered[kolom_target_tgl] = pd.to_datetime(df_inv_filtered[kolom_target_tgl], errors="coerce").dt.date
            df_inv_filtered = df_inv_filtered[
                (df_inv_filtered[kolom_target_tgl] >= tgl_mulai) &
                (df_inv_filtered[kolom_target_tgl] <= tgl_selesai)
            ]

    if not df_inv_filtered.empty:
        st.dataframe(
            df_inv_filtered,
            column_config={
                "id": st.column_config.NumberColumn("ID", width="small"),
                "no_invoice": st.column_config.TextColumn("No Faktur / Atas Nama Rekening", width="large"),
                "nama_supplier": st.column_config.TextColumn("Supplier", width="large"),
                "jenis_pajak": st.column_config.TextColumn("Jenis Pajak", width="small"),
                "total_tagihan": st.column_config.NumberColumn("Total Tagihan (Rp)", format="Rp %d", width="medium"),
                "tgl_datang": st.column_config.DateColumn("Tgl Datang", width="small"),
                "jatuh_tempo": st.column_config.DateColumn("Tgl Jatuh Tempo", width="small"),
                "status_lunas": st.column_config.TextColumn("Status", width="small"),
                "link_foto": st.column_config.LinkColumn("Bukti Nota", display_text="Download Nota", width="medium"),
                "link_bayar": st.column_config.LinkColumn("Bukti Bayar", display_text="Download Bukti Bayar", width="medium"),
                "link_faktur_pajak": st.column_config.LinkColumn("Faktur Pajak", display_text="Download Faktur Pajak", width="medium"),
            },
            hide_index=True,
            use_container_width=True
        )

        grand_total_nilai = df_inv_filtered["total_tagihan"].sum() if "total_tagihan" in df_inv_filtered.columns else 0
        col_gt1, col_gt2 = st.columns([2, 1])
        with col_gt2:
            st.markdown(f"<div class='metric-card'><div class='card-title'>Grand Total Tagihan</div><div style='font-size:18px;font-weight:700'>{format_rp(grand_total_nilai)}</div></div>", unsafe_allow_html=True)
    else:
        st.info("Tidak ada data pembelian tercatat yang sesuai dengan filter.")

# ==========================================
# MENU 4: DATA SUPPLIER
# ==========================================
elif menu_pilihan == "Data Supplier":
    st.markdown("Manajemen Data Supplier & Tagihan")
    st.markdown("<p class='small-muted' style='margin-top:-10px'>Pengelolaan informasi profil supplier, status pajak, sistem pembayaran, dan monitoring tagihan.</p>", unsafe_allow_html=True)

    cari_sup = st.text_input("Cari Supplier (Nama / Jenis Pajak / Sistem Bayar)")
    df_sup_view = ambil_data_supplier(cari_sup)

    if not df_sup_view.empty:
        ph_pdf = tampil_loading_sepeda("Menyiapkan laporan PDF supplier")
        try:
            pdf_sup_bytes = generate_pdf_supplier(df_sup_view, "Semua Supplier Aktif")
        finally:
            ph_pdf.empty()
        st.download_button(
            label="Download Laporan PDF Data Supplier",
            data=pdf_sup_bytes,
            file_name=f"Laporan_Supplier_{datetime.date.today()}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

        edited_df_sup = st.data_editor(
            df_sup_view,
            column_config={
                "id": st.column_config.NumberColumn("ID", width="small", disabled=True),
                "no_urut": st.column_config.NumberColumn("No Urut", width="small"),
                "nama_supplier": st.column_config.TextColumn("Nama Supplier", width="large"),
                "tagihan": st.column_config.NumberColumn("Tagihan (Rp)", format="Rp %d", width="medium"),
                "jenis_pajak": st.column_config.TextColumn("Jenis Pajak", width="small"),
                "sistem_bayar": st.column_config.TextColumn("Sistem Bayar", width="medium"),
                "jatuh_tempo": st.column_config.DateColumn("Jatuh Tempo", width="medium"),
            },
            disabled=["id"],
            hide_index=True,
            use_container_width=True,
            key="editor_tabel_supplier"
        )

        if st.button("Simpan Perubahan Supplier", type="primary"):
            count_upd_sup = 0
            ph_load = tampil_loading_sepeda("Menyimpan perubahan supplier")
            try:
                for _, row in edited_df_sup.iterrows():
                    orig_row = df_sup_view.loc[df_sup_view["id"] == row["id"]]
                    if not orig_row.empty:
                        orig = orig_row.iloc[0]
                        try:
                            if (
                                str(row["nama_supplier"]) != str(orig.get("nama_supplier", "")) or
                                float(row["tagihan"]) != float(orig.get("tagihan", 0) or 0) or
                                str(row["sistem_bayar"]) != str(orig.get("sistem_bayar", ""))
                            ):
                                # update only allowed fields
                                supabase.table("data_supplier").update({
                                    "nama_supplier": str(row["nama_supplier"]),
                                    "tagihan": float(row["tagihan"]),
                                    "sistem_bayar": str(row["sistem_bayar"])
                                }).eq("id", int(row["id"])).execute()
                                count_upd_sup += 1
                        except Exception as e:
                            st.error(f"Gagal memperbarui supplier ID {row['id']}: {e}")
            finally:
                ph_load.empty()
            if count_upd_sup > 0:
                st.success(f"Berhasil memperbarui {count_upd_sup} data supplier!")
                rerun_app()
            else:
                st.info("Tidak ada perubahan data supplier.")
    else:
        st.info("Belum ada data supplier.")

# ==========================================
# MENU 5: LAPORAN
# ==========================================
elif menu_pilihan == "Laporan":
    st.markdown("Pusat Laporan & Analisis Data")
    st.markdown("<p class='small-muted' style='margin-top:-10px'>Analisis visual mendalam terkait performa retur, akumulasi tagihan supplier, dan tren pembelian.</p>", unsafe_allow_html=True)

    df_lap_retur = ambil_data_retur()
    df_lap_sup = ambil_data_supplier()

    tab_l1, tab_l2 = st.tabs(["Analisis Retur", "Analisis Tagihan Supplier"])

    with tab_l1:
        st.markdown("Top Supplier Berdasarkan Nilai Retur")
        if not df_lap_retur.empty and "total" in df_lap_retur.columns:
            df_grouped_retur = df_lap_retur.groupby("supplier")["total"].sum().reset_index().sort_values(by="total", ascending=False).head(10)
            fig_bar_ret = px.bar(df_grouped_retur, x="supplier", y="total", title="10 Supplier dengan Nilai Retur Terbesar", text_auto=",", template=plotly_template)
            fig_bar_ret.update_layout(xaxis_title=None, yaxis_title="Total (Rp)", margin=dict(t=40,b=30,l=10,r=10))
            st.plotly_chart(fig_bar_ret, use_container_width=True)
        else:
            st.info("Data retur belum mencukupi.")

    with tab_l2:
        st.markdown("Top Supplier Berdasarkan Tagihan Terbesar")
        if not df_lap_sup.empty and "tagihan" in df_lap_sup.columns:
            df_grouped_sup = df_lap_sup.sort_values(by="tagihan", ascending=False).head(10)
            fig_bar_sup = px.bar(df_grouped_sup, x="nama_supplier", y="tagihan", title="10 Supplier dengan Tagihan Tertinggi", text_auto=",", template=plotly_template)
            fig_bar_sup.update_layout(xaxis_title=None, yaxis_title="Tagihan (Rp)", margin=dict(t=40,b=30,l=10,r=10))
            st.plotly_chart(fig_bar_sup, use_container_width=True)
        else:
            st.info("Data supplier belum mencukupi.")

# ==========================================
# MENU 6: PENGATURAN
# ==========================================
elif menu_pilihan == "Pengaturan":
    st.markdown("Pengaturan Sistem")
    st.markdown("<p class='small-muted' style='margin-top:-10px'>Konfigurasi akun, informasi toko, dan preferensi aplikasi.</p>", unsafe_allow_html=True)

    st.markdown("Profil Toko")
    st.text_input("Nama Toko", value="Toserba Nurja Berkah", disabled=True)
    st.text_input("Lokasi / Alamat", value="Probolinggo, Jawa Timur", disabled=True)
    st.text_input("Sistem Versi", value="v2.5.0 Production", disabled=True)

    st.divider()
    st.markdown("Preferensi Tampilan")
    mode_setting = st.selectbox("Pilih Tema Utama", ["Terang", "Gelap"], index=0 if st.session_state.theme == "Terang" else 1)
    if st.button("Terapkan Tema", type="primary"):
        st.session_state.theme = "Terang" if "Terang" in mode_setting else "Gelap"
        st.success("Tema berhasil diperbarui! Silakan refresh halaman jika diperlukan.")

# ==========================================
# FOOTER LISENSI (tampil di semua menu)
# ==========================================
st.divider()
st.markdown(
    "<div style='text-align:center;font-size:12px;opacity:0.7;padding:6px 0 14px 0'>"
    "Lisensi © 2026 By <b>Ridwan Sumardi Developer</b>"
    "</div>",
    unsafe_allow_html=True,
)
