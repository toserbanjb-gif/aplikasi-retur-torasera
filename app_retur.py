# auth.py
# Modul login untuk Sistem Manajemen Retur & Supplier - Toserba Nurja Berkah
#
# Cara pakai di app.py:
#     from auth import wajib_login, logout, menu_diizinkan
#     user = wajib_login()      # berhenti (st.stop) bila belum login
#
# Buat hash password (jalankan di terminal):
#     python auth.py
#
# Daftar user disimpan di .streamlit/secrets.toml (BUKAN di kode):
#     [users.admin]
#     nama = "Admin Gudang"
#     role = "admin"
#     password_hash = "pbkdf2_sha256$..."

import getpass
import hashlib
import hmac
import os
import time

import streamlit as st

# ---------------- PENGATURAN ----------------
IDLE_TIMEOUT_MENIT = 60       # otomatis logout jika tidak ada aktivitas
MAKS_GAGAL = 5                # batas salah password berturut-turut
DURASI_KUNCI_DETIK = 300      # lama akun dikunci setelah terlalu banyak salah (5 menit)
ITERASI = 200_000             # kekuatan hash PBKDF2

MENU_SEMUA = [
    "Home", "Input Retur", "List Retur", "Permintaan Barang",
    "Input Pembelian", "Data Supplier", "Laporan", "Pengaturan",
]
# Ubah sesuai kebutuhan. Role yang tidak terdaftar di sini hanya mendapat "Home".
MENU_PER_ROLE = {
    "admin": MENU_SEMUA,
    "gudang": ["Home", "Input Retur", "List Retur", "Permintaan Barang"],
}


# ---------------- HASH PASSWORD ----------------
def buat_hash(password: str, iterasi: int = ITERASI) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterasi)
    return f"pbkdf2_sha256${iterasi}${salt.hex()}${dk.hex()}"


def _cek_password(password: str, hash_tersimpan: str) -> bool:
    try:
        algo, iterasi, salt_hex, hash_hex = str(hash_tersimpan).split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterasi)
        )
        return hmac.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False


# hash palsu agar waktu proses sama walau username tidak ada
_HASH_PALSU = buat_hash("palsu-" + os.urandom(8).hex(), iterasi=ITERASI)


# ---------------- DATA USER ----------------
def _ambil_users() -> dict:
    try:
        raw = st.secrets.get("users", {})
        return {str(k).strip().lower(): dict(v) for k, v in dict(raw).items()}
    except Exception:
        return {}


# ---------------- PEMBATAS PERCOBAAN GAGAL (dibagi ke semua sesi) ----------------
@st.cache_resource
def _data_gagal() -> dict:
    return {}


def _sisa_kunci(username: str) -> int:
    d = _data_gagal().get(username)
    if not d:
        return 0
    sisa = int(d.get("sampai", 0) - time.time())
    return sisa if sisa > 0 else 0


def _catat_gagal(username: str):
    data = _data_gagal()
    d = data.setdefault(username, {"n": 0, "sampai": 0})
    d["n"] += 1
    if d["n"] >= MAKS_GAGAL:
        d["sampai"] = time.time() + DURASI_KUNCI_DETIK
        d["n"] = 0


def _reset_gagal(username: str):
    _data_gagal().pop(username, None)


# ---------------- LOGOUT ----------------
def _hapus_sesi():
    for k in ("auth_user", "auth_last"):
        st.session_state.pop(k, None)


def logout():
    """Keluar dari sistem (dipanggil dari tombol di sidebar)."""
    _hapus_sesi()
    st.session_state["auth_flash"] = "Anda sudah keluar dari sistem."
    st.rerun()


# ---------------- AKSES MENU ----------------
def menu_diizinkan(user: dict) -> list:
    return MENU_PER_ROLE.get(user.get("role", ""), ["Home"])


# ---------------- HALAMAN LOGIN ----------------
def _halaman_login():
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"], [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"] { display:none !important; }
        .login-brand { text-align:center; margin: 30px 0 18px 0; }
        .login-logo { width:56px; height:56px; background:#36415A; border-radius:12px;
            display:inline-flex; align-items:center; justify-content:center;
            color:#FFFFFF; font-weight:700; font-size:20px; }
        .login-title { font-size:20px; font-weight:700; margin:10px 0 2px 0; }
        .login-sub { color:#64748B; font-size:13px; margin:0; }
        </style>
        <div class="login-brand">
            <div class="login-logo">TN</div>
            <div class="login-title">Toserba Nurja Berkah</div>
            <p class="login-sub">Sistem Manajemen Retur &amp; Supplier — silakan login</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    users = _ambil_users()
    if not users:
        st.error(
            "Belum ada akun yang dikonfigurasi. Tambahkan bagian [users.<nama>] "
            "di .streamlit/secrets.toml (lihat petunjuk di auth.py)."
        )
        return

    flash = st.session_state.pop("auth_flash", None)

    _, tengah, _ = st.columns([1, 1.2, 1])
    with tengah:
        if flash:
            st.info(flash)
        with st.form("form_login", clear_on_submit=False):
            in_user = st.text_input("Username")
            in_pass = st.text_input("Password", type="password")
            kirim = st.form_submit_button("Masuk", type="primary", use_container_width=True)

        if kirim:
            uname = (in_user or "").strip().lower()
            if not uname or not in_pass:
                st.warning("Username dan password wajib diisi.")
                return

            sisa = _sisa_kunci(uname)
            if sisa > 0:
                st.error(f"Terlalu banyak percobaan gagal. Coba lagi dalam {sisa // 60 + 1} menit.")
                return

            data_user = users.get(uname)
            hash_tersimpan = data_user.get("password_hash", "") if data_user else _HASH_PALSU
            cocok = _cek_password(in_pass, hash_tersimpan)

            if data_user and cocok:
                _reset_gagal(uname)
                st.session_state["auth_user"] = {
                    "username": uname,
                    "nama": str(data_user.get("nama", uname)),
                    "role": str(data_user.get("role", "gudang")),
                }
                st.session_state["auth_last"] = time.time()
                st.rerun()
            else:
                _catat_gagal(uname)
                st.error("Username atau password salah.")


# ---------------- GERBANG UTAMA ----------------
def wajib_login() -> dict:
    """Kembalikan data user yang sedang login. Jika belum login, tampilkan
    halaman login lalu hentikan aplikasi (st.stop)."""
    user = st.session_state.get("auth_user")
    sekarang = time.time()

    if user:
        idle = sekarang - st.session_state.get("auth_last", sekarang)
        if idle > IDLE_TIMEOUT_MENIT * 60:
            _hapus_sesi()
            st.session_state["auth_flash"] = "Sesi berakhir karena tidak ada aktivitas. Silakan login lagi."
        else:
            st.session_state["auth_last"] = sekarang
            return user

    _halaman_login()
    st.stop()


if __name__ == "__main__":
    p1 = getpass.getpass("Password baru: ")
    p2 = getpass.getpass("Ulangi password: ")
    if p1 != p2 or not p1:
        print("Password tidak sama / kosong.")
    else:
        print("\nSalin ke secrets.toml sebagai password_hash:\n")
        print(buat_hash(p1))
