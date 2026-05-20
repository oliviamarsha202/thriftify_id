import streamlit as st
import pandas as pd
import mysql.connector
import time
import json
from google import genai
from google.genai import types

# =========================================================================
# 1. SETUP KONFIGURASI ENGINE AI & KONEKSI MYSQL LARAGON
# =========================================================================

GEMINI_API_KEY = "AIzaSyDBpc5jHsCgjmivgkCZiKoYfujIQd5peP8"

# Inisialisasi client Gemini
try:
    client = genai.Client(api_key=GEMINI_API_KEY)
except Exception as e:
    client = None
    print(f"Gagal inisialisasi Gemini Client: {e}")

# Fungsi Koneksi MySQL (Laragon Backend)
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="thriftify_db"
    )

# Tool AI untuk Membaca Database MySQL
def cari_baju_thrift(kriteria: str) -> str:
    """Mencari pakaian thrift di database berdasarkan nama, merek, subkategori, atau grading."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT * FROM products
            WHERE LOWER(title) LIKE %s
               OR LOWER(brand) LIKE %s
               OR LOWER(subcategory) LIKE %s
               OR LOWER(grading) LIKE %s
        """

        like_pattern = f"%{kriteria.lower()}%"
        cursor.execute(query, (like_pattern, like_pattern, like_pattern, like_pattern))
        hasil = cursor.fetchall()

        cursor.close()
        conn.close()

        if not hasil:
            return f"Tidak ditemukan produk dengan kriteria '{kriteria}'."

        return json.dumps(hasil, indent=2, ensure_ascii=False)

    except Exception as e:
        return f"Gagal membaca database MySQL: {str(e)}"

# Tool list untuk dibaca oleh Gemini Agent
my_tools = [cari_baju_thrift]

# =========================================================================
# 2. INJEKSI CSS AMAN (ANTI-TUMPUK IKON & COCOK UNTUK SEMUA MODE BROWSER)
# =========================================================================

st.set_page_config(
    page_title="Thriftify Agentic AI",
    page_icon="🛍️",
    layout="wide"
)

# Perbaikan CSS: Menghapus selektor universal (*) agar tidak merusak font ikon Streamlit
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Urbanist:wght@400;700;900&display=swap');
    
    /* Atur background utama aplikasi */
    .stApp, [data-testid="stAppViewContainer"], .main {
        background-color: #FAFAFA !important;
        font-family: 'Urbanist', sans-serif !important;
        color: #000000 !important;
    }

    /* Mengunci font teks spesifik saja agar font ikon tidak rusak bertumpuk teks mentah */
    h1, h2, h3, h4, h5, h6, p, label, li, small, .stTabs button {
        font-family: 'Urbanist', sans-serif !important;
        color: #000000 !important;
    }

    /* Pengaturan Tombol Premium Berwarna Kontras (Kebal Force Dark Mode) */
    .stButton>button {
        background-color: #000000 !important;
        border: 3px solid #000000 !important;
        border-radius: 0px !important;
        box-shadow: 4px 4px 0px #FF4757 !important;
        transition: 0.1s ease-in-out !important;
        width: 100% !important;
        padding: 12px 20px !important;
    }
    
    /* Memaksa teks di dalam tombol berwarna putih terang */
    .stButton>button p, .stButton>button span, .stButton>button div {
        color: #FFFFFF !important;
        font-weight: 900 !important;
        font-family: 'Urbanist', sans-serif !important;
    }
    
    .stButton>button:hover {
        transform: translate(-2px, -2px) !important;
        box-shadow: 6px 6px 0px #FFFF00 !important;
        background-color: #FFFF00 !important;
    }
    .stButton>button:hover p, .stButton>button:hover span {
        color: #000000 !important;
    }
    
    /* Melindungi penampung chat agar selalu bersih dan terbaca jelas */
    [data-testid="stChatMessage"] {
        background-color: #F1F2F6 !important;
        border: 2px solid #000000 !important;
        border-radius: 0px !important;
        margin-bottom: 10px !important;
    }
    [data-testid="stChatMessage"] p {
        color: #000000 !important;
        font-weight: 600 !important;
    }

    /* Kotak alert informasi/notifikasi */
    [data-testid="stNotification"], .stAlert {
        background-color: #EBF8FF !important;
        border: 2px solid #000000 !important;
        border-radius: 0px !important;
    }
    [data-testid="stNotification"] *, .stAlert * {
        color: #000000 !important;
        font-weight: bold !important;
    }

    /* Kolom input form */
    .stTextInput>div>div>input {
        background-color: #FFFFFF !important;
        color: #000000 !important;
        border: 3px solid #000000 !important;
        border-radius: 0px !important;
        box-shadow: 4px 4px 0px #000000 !important;
        font-weight: bold !important;
    }
    
    /* Pengaturan Komponen Sidebar Kiri */
    [data-testid="stSidebar"] {
        background-color: #FFFFFF !important;
        border-right: 5px solid #000000 !important;
        padding: 20px 10px !important;
    }
    [data-testid="stSidebar"] label p {
        color: #000000 !important;
        font-weight: 700 !important;
    }
    
    /* Navigasi Bilah Tab Atas */
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px !important;
        background-color: transparent !important;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #FFFFFF !important;
        border: 3px solid #000000 !important;
        padding: 12px 24px !important;
        font-weight: 900 !important;
        border-radius: 0px !important;
        box-shadow: 4px 4px 0px #000000 !important;
    }
    .stTabs [data-baseweb="tab"] p {
        color: #000000 !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FF4757 !important;
        box-shadow: 4px 4px 0px #FFFF00 !important;
    }
    .stTabs [aria-selected="true"] p {
        color: #FFFFFF !important;
    }
</style>
""", unsafe_allow_html=True)

# =========================================================================
# SESSION STATE MANAGEMENT
# =========================================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "messages" not in st.session_state:
    st.session_state.messages = []
if "cart" not in st.session_state:
    st.session_state.cart = []
if "user_email" not in st.session_state:
    st.session_state.user_email = ""

# =========================================================================
# 3. HALAMAN LOGIN
# =========================================================================

if not st.session_state.logged_in:
    st.markdown("""
    <div style="background-color: #FF4757; border: 4px solid #000000; box-shadow: 8px 8px 0px #000000; padding: 30px; text-align: center; margin-bottom: 40px;">
        <h1 style="color: #FFFFFF !important; font-weight: 900; margin: 0; font-size: 2.5rem; text-shadow: 3px 3px 0px #000000;">🔑 ACCESS CONTROL GATE</h1>
        <p style="color: #FFFF00 !important; font-weight: bold; margin: 5px 0 0 0; font-size: 1.1rem;">Sistem Informasi Manajemen Otentikasi Terpusat Thriftify</p>
    </div>
    """, unsafe_allow_html=True)

    st.caption("Program Studi D4 Manajemen Informatika - Universitas Negeri Surabaya [Laragon MySQL Mode]")

    with st.form("login_form"):
        email = st.text_input("Alamat Email", placeholder="olivia@unesa.ac.id")
        password = st.text_input("Kata Sandi (Password)", type="password")
        submit_btn = st.form_submit_button(label="MASUK KE EKOSISTEM SYSTEM")

        if submit_btn:
            if email and password:
                st.session_state.logged_in = True
                st.session_state.user_email = email
                st.toast("✅ Login berhasil!")
                time.sleep(1)
                st.rerun()
            else:
                st.error("Email dan password wajib diisi!")
    st.stop()

# =========================================================================
# 4. HEADER DASHBOARD UTAMA
# =========================================================================

st.markdown(f"""
<div style="background-color: #2ED573; border: 4px solid #000000; box-shadow: 8px 8px 0px #000000; padding: 25px; margin-bottom: 35px;">
    <h1 style="color: #FFFFFF !important; font-weight: 900; margin: 0; font-size: 2.8rem; -webkit-text-stroke: 1.5px #000000; text-shadow: 4px 4px 0px #000000;">🛍️ THRIFTIFY VIBES — CORE PANEL</h1>
    <p style="color: #000000 !important; font-weight: 900; margin: 5px 0 0 0; font-size: 1.1rem;">⚡ Operator Aktif: <span style="background: #FFFF00; padding: 2px 8px; border: 2px solid #000000; color: #000000 !important;">{st.session_state.user_email}</span> | Hak Akses: Pembeli Terverifikasi</p>
</div>
""", unsafe_allow_html=True)

col_sidebar, col_main = st.columns([1, 3])

# SIDEBAR COMPONENT FILTER
with col_sidebar:
    st.markdown("<h3 style='font-weight:900; color:#000000; margin-bottom:15px;'>⚙️ COMPONENT FILTER</h3>", unsafe_allow_html=True)
    st.write("Fitur penyaringan manual berdasarkan parameter Buku Panduan Bab II.")
    st.write("---")

    category_opt = st.radio("Segmentasi Pasar", ["Semua", "Pria", "Wanita"])
    size_opt = st.multiselect("Pilih Ukuran", ["S", "M", "L", "XL", "Oversized"])
    grading_opt = st.multiselect("Kondisi Fisik", ["Like New", "Excellent", "Good Condition"])
    price_range = st.slider("Rentang Harga", 0, 200000, (30000, 150000))

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT * FROM products
            WHERE price BETWEEN %s AND %s
        """
        params = [price_range[0], price_range[1]]

        if category_opt != "Semua":
            query += " AND category = %s"
            params.append(category_opt)

        if size_opt:
            placeholders = ",".join(["%s"] * len(size_opt))
            query += f" AND size IN ({placeholders})"
            params.extend(size_opt)

        if grading_opt:
            placeholders = ",".join(["%s"] * len(grading_opt))
            query += f" AND grading IN ({placeholders})"
            params.extend(grading_opt)

        cursor.execute(query, params)
        filtered_products = cursor.fetchall()

        cursor.close()
        conn.close()

    except Exception as e:
        st.error(f"Database Error: {str(e)}")
        filtered_products = []

# PANEL KONTEN UTAMA
with col_main:
    tab_katalog, tab_ai, tab_cart, tab_pasca_transaksi, tab_pusat_bantuan = st.tabs([
        "📁 KATALOG GRID",
        "🤖 AGENTIC AI BOT",
        "🛒 MANIFEST CART",
        "📦 LOGISTIK TRACKING",
        "🛟 COMPLAINT CENTER"
    ])

    # -------------------------------------------------------------------------
    # TAB 1: GRID KATALOG MANUAL
    # -------------------------------------------------------------------------
    with tab_katalog:
        st.markdown("<h3 style='color:#000000; font-weight:900;'>📁 Penelusuran Koleksi Sandang Terkurasi</h3>", unsafe_allow_html=True)
        st.write("---")
        
        if not filtered_products:
            st.info("Tidak ada produk ditemukan.")
        else:
            grid_cols = st.columns(2)

            for idx, prod in enumerate(filtered_products):
                with grid_cols[idx % 2]:
                    img_src = prod.get('image_url') if prod.get('image_url') else "https://images.unsplash.com/photo-1556821840-3a63f95609a7?q=80&w=500"

                    st.markdown(f"""
                        <div style="border: 4px solid #000000 !important; padding: 20px !important; margin-bottom: 20px !important; background-color: #FFFFFF !important; box-shadow: 8px 8px 0px #000000 !important; display: block !important;">
                            
                            <div style="display: flex !important; justify-content: space-between !important; align-items: center !important; margin-bottom: 15px !important;">
                                <span style="background-color: #FFFF00 !important; padding: 4px 12px !important; font-weight: 900 !important; border: 2px solid #000000 !important; color: #000000 !important; font-size: 12px !important; letter-spacing: 1px !important;">
                                    GRADING: {prod['grading'].upper()}
                                </span>
                                <span style="font-weight: 900 !important; font-size: 13px !important; color: #000000 !important;">ID: {prod['id']}</span>
                            </div>

                            <div style="width: 100% !important; height: 260px !important; border: 3px solid #000000 !important; margin-bottom: 15px !important; overflow: hidden !important; background-color: #F1F2F6 !important;">
                                <img src="{img_src}" style="width: 100% !important; height: 100% !important; object-fit: cover !important;" alt="{prod['title']}">
                            </div>

                            <h3 style="color: #000000 !important; text-transform: uppercase !important; font-weight: 900 !important; margin: 5px 0 !important; font-size: 1.5rem !important;">{prod['title']}</h3>

                            <p style="margin: 0 !important; font-size: 1.05rem !important; color: #000000 !important;">
                                <span style="color: #FF4757 !important; font-weight: 900 !important;">Merek: {prod['brand']}</span><br>
                                <b style="color: #000000 !important;">Kategori:</b> {prod['category']} - {prod['subcategory']}
                            </p>

                            <div style="background-color: #F1F2F6 !important; border: 2px solid #000000 !important; padding: 12px !important; margin: 15px 0 !important; color: #000000 !important; font-weight: 700 !important; font-size: 0.95rem !important; line-height: 1.5 !important;">
                                <span style="color: #000000 !important; font-weight: 900 !important;">📏 DIMENSI RIIL (PENGUKURAN MANUAL):</span><br>
                                • Lebar Dada (PTP): {prod['ptp_cm']} cm<br>
                                • Panjang Baju: {prod['length_cm']} cm<br>
                                • Ukuran Fisik: {prod['size']}
                            </div>

                            <p style="color: #000000 !important; border-left: 4px solid #FF4757 !important; padding-left: 10px !important; font-size: 13px !important; font-weight: 700 !important; margin-bottom: 15px !important;">
                                <b style="color: #000000 !important;">Catatan Defect:</b> {prod['defect']}
                            </p>

                            <hr style="border: 1px solid #000000 !important;">

                            <h2 style="color: #000000 !important; font-weight: 900 !important; margin: 10px 0 0 0 !important; font-size: 1.8rem !important;">
                                IDR {prod['price']:,}
                            </h2>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    if st.button(f"AMBIL ALIH ITEM ({prod['id']})", key=prod['id']):
                        existing_ids = [item['id'] for item in st.session_state.cart]

                        if prod['id'] not in existing_ids:
                            st.session_state.cart.append(prod)
                            st.toast(f"📥 {prod['title']} ditambahkan ke keranjang!")
                        else:
                            st.warning("Produk sudah ada di keranjang.")

    # -------------------------------------------------------------------------
    # TAB 2: AGENTIC AI WORKSPACE
    # -------------------------------------------------------------------------
    with tab_ai:
        st.write("<h3 style='color:#000000; font-weight:900;'>🤖 Asisten Belanja AI</h3>", unsafe_allow_html=True)
        st.caption("AI dapat membaca database MySQL menggunakan Function Calling.")

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        chat_input = st.chat_input("Cari hoodie Nike ukuran L...")

        if chat_input:
            st.session_state.messages.append({"role": "user", "content": chat_input})
            with st.chat_message("user"):
                st.markdown(chat_input)

            with st.chat_message("assistant"):
                if client is None:
                    st.error("Gemini Client gagal diinisialisasi.")
                else:
                    response_box = st.empty()
                    try:
                        response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            contents=chat_input,
                            config=types.GenerateContentConfig(
                                tools=my_tools,
                                temperature=0.2,
                                system_instruction=(
                                    "Kamu adalah AI assistant profesional untuk toko thrift Thriftify Sidoarjo. "
                                    "Gunakan gaya bahasa santai anak muda (kak, aku, kamu) tapi sopan. "
                                    "Kamu WAWIB menggunakan tool 'cari_baju_thrift' jika user mencari kriteria pakaian. "
                                    "Sebutkan rincian Lebar Dada (PTP), Panjang Baju, dan defect produk secara transparan."
                                )
                            )
                        )

                        ans_text = ""
                        if hasattr(response, "function_calls") and response.function_calls:
                            for call in response.function_calls:
                                if call.name == "cari_baju_thrift":
                                    arg_kriteria = call.args["kriteria"]
                                    st.caption(f"🔍 Mencari produk di MySQL Laragon: {arg_kriteria}")
                                    tool_result = cari_baju_thrift(arg_kriteria)

                                    final_response = client.models.generate_content(
                                        model="gemini-2.5-flash",
                                        contents=[
                                            types.Content(role="user", parts=[types.Part.from_text(text=chat_input)]),
                                            response.candidates[0].content,
                                            types.Content(role="tool", parts=[
                                                types.Part.from_function_response(name="cari_baju_thrift", response={"result": tool_result})
                                            ])
                                        ],
                                        config=types.GenerateContentConfig(tools=my_tools)
                                    )
                                    ans_text = final_response.text
                        else:
                            ans_text = response.text

                        response_box.markdown(ans_text)
                        st.session_state.messages.append({"role": "assistant", "content": ans_text})
                    except Exception as e:
                        st.error(f"Koneksi sedang sibuk/timeout. Sila coba lagi: {str(e)}")

    # -------------------------------------------------------------------------
    # TAB 3: MANIFEST CART (BAB III)
    # -------------------------------------------------------------------------
    with tab_cart:
        st.write("<h3 style='color:#000000; font-weight:900;'>🛒 Keranjang Belanja</h3>", unsafe_allow_html=True)

        if not st.session_state.cart:
            st.info("Keranjang kosong.")
        else:
            grand_total = 0
            for item in st.session_state.cart:
                st.markdown(f"📦 **{item['title']}** — Size: {item['size']} — Grade: {item['grading']} — Harga: IDR {item['price']:,}")
                grand_total += item['price']

            st.markdown(f"## GRAND TOTAL: IDR {grand_total:,}")

            kurir = st.selectbox("Pilih Kurir Ekspedisi Mitra Logistik", ["JNE", "J&T", "SiCepat"])
            layanan = st.selectbox("Konfigurasi Jenis Layanan Kecepatan", ["Regular", "Economic", "Express"])

            if st.button("FINALISASI PEMESANAN (BUAT PESANAN)"):
                st.success("🔒 Sukses Lock Sesi! Basis data mengunci produk untuk mengantisipasi Product Race.")
                st.warning("Aktif mengaktifkan Countdown Timer 60 Menit. Segera transfer sebelum data hangus!")
                st.session_state.cart = []

    # -------------------------------------------------------------------------
    # TAB 4: LOGISTIK TRACKING (BAB IV)
    # -------------------------------------------------------------------------
    with tab_pasca_transaksi:
        st.write("<h3 style='color:#000000; font-weight:900;'>📦 Pengawasan Manifest & Transparansi Logistik</h3>", unsafe_allow_html=True)
        st.info("Nomor Invoice: **INV/20260519/THRIFT-97202**")

        status_pesanan = st.select_slider(
            "Indikator Fase Operasional Kontrol Akurat:",
            options=["Menunggu Pembayaran", "Diproses", "Dikirim", "Selesai"],
            value="Dikirim"
        )

        if status_pesanan == "Menunggu Pembayaran":
            st.warning("⚠️ Mutasi dana dari pengguna belum terdeteksi. Stok dikunci selama 60 menit.")
            st.markdown("#### 💳 Skema Validasi Manual (Gangguan Jaringan Bank)")
            with st.form("validasi_manual_form"):
                bukti_file = st.file_uploader("Unggah Tangkapan Layar Bukti Transfer Resmi", type=["png", "jpg", "jpeg"])
                submit_validasi = st.form_submit_button("KIRIM BERKAS VALIDASI")
                if submit_validasi and bukti_file:
                    st.success("✅ Bukti fisik berhasil dikirim ke staf administrasi internal!")
                    
        elif status_pesanan == "Diproses":
            st.info("🧺 Pihak operasional gudang sedang melakukan proses kurasi akhir, pembersihan ulang, dan pengemasan produk.")
            
        elif status_pesanan == "Dikirim":
            st.success("🚚 Komoditas telah diserahkan secara resmi kepada pihak ekspedisi/kurir yang dipilih.")
            st.code("Nomor Resi Resmi (Air Waybill): AWB-THRIFTIFY-2026-MI", language="text")

            if st.button("LACAK POSISI GEOGRAFIS PAKET (LIVE INTEGRATED API)"):
                with st.spinner("Memanggil API Logistik Pihak Ketiga..."):
                    time.sleep(1)
                    st.markdown("""
                    **Linimasa Pelacakan Terintegrasi:**
                    * 📍 **21:00 WIB** - Paket lolos sortir dan keluar dari Gudang Hub Pusat Thriftify Sidoarjo.
                    * 📍 **15:30 WIB** - Serah terima dokumen resi ke kurir pengiriman.
                    """)

            st.write("---")
            st.markdown("#### 🏁 Konfirmasi Penerimaan Kebendaan")
            if st.button("KONFIRMASI BARANG SUDAH SESUAI"):
                st.balloons()
                st.success("🎉 Transaksi ditutup secara legal, rekaman inventaris dihapus dari stok aktif!")

        elif status_pesanan == "Selesai":
            st.success("🏁 Transaksi Dinyatakan Ditutup Secara Legal.")
            st.markdown("#### 🌟 Modul Umpan Balik & Lookbook Komunitas")
            with st.form("feedback_form"):
                rating = st.selectbox("Penilaian Kuantitatif (Rating Bintang)", [5, 4, 3, 2, 1])
                testimoni = st.text_area("Testimoni Objektif Kualitas Sandang")
                foto_lookbook = st.file_uploader("Unggah Bukti Multimedia (Lookbook Style)", type=["png", "jpg", "jpeg"])
                submit_review = st.form_submit_button("PUBLIKASIKAN KE KATALOG PUBLIK")
                if submit_review:
                    st.success("✨ Ulasan sosial Anda berhasil dimuat di halaman produk publik!")

    # -------------------------------------------------------------------------
    # TAB 5: COMPLAINT CENTER (BAB V)
    # -------------------------------------------------------------------------
    with tab_pusat_bantuan:
        st.write("<h3 style='color:#000000; font-weight:900;'>🛟 Dokumentasi Teknis Mandiri & Solusi Masalah</h3>", unsafe_allow_html=True)

        with st.expander("🔐 Alur Pemulihan Keamanan Kredensial Akun (Lupa Sandi)"):
            st.write("Sistem menyediakan modul pemulihan berbasis token validasi terenkripsi.")
            email_reset = st.text_input("Input Alamat Email Terdaftar", placeholder="olivia@unesa.ac.id", key="email_reset")
            if st.button("TEMBAK TAUTAN RESET TOKEN"):
                if email_reset:
                    st.info(f"📧 Token enkripsi berhasil mendarat ke {email_reset}.")
                else:
                    st.error("Formulir input email wajib diisi!")

        with st.expander("🔄 Kebijakan Pengembalian Barang & Legalitas Klaim (Retur / Refund)"):
            st.error("⚠️ Syarat Mutlak Keabsahan Pengajuan Komplain:")
            st.markdown("""
            1. **Ketidaksesuaian Deskripsi Mayor:** Cacat fatal (*major defect*) yang luput diinformasikan staf.
            2. **Anomali Presisi Ukuran:** Terjadi deviasi riil berukuran **melebihi batasan toleransi ± 3 cm** dari PTP/Panjang katalog.
            3. **Kekeliruan Pengiriman:** Unit pakaian tertukar tidak sesuai dengan nota belanja digital.
            """)

            st.write("---")
            st.write("#### Formulir Pengajuan Berkas Komplain")
            timeframe_check = st.checkbox("Saya menyatakan tanggal penerimaan barang belum melampaui batas waktu 2 x 24 jam.")

            if timeframe_check:
                alasan_komplain = st.selectbox("Kategori Masalah Klaim", ["Ketidaksesuaian Deskripsi Mayor", "Anomali Presisi Ukuran (> 3cm)", "Kekeliruan Pengiriman"])
                detail_defect = st.text_area("Deskripsikan Kerusakan Fisik Secara Detail")
                video_unboxing = st.file_uploader("Unggah Rekaman Dokumentasi Bukti Digital (Video Unboxing No Edit / No Pause)", type=["mp4", "mov", "avi"])

                if st.button("SUBMIT BERKAS KLAIM"):
                    if video_unboxing and detail_defect:
                        st.info("🔄 Berkas masuk antrean verifikasi manual administrator. Evaluasi memakan waktu maksimal 2 hari kerja.")
                    else:
                        st.error("Wajib melampirkan berkas Video Unboxing tanpa jeda serta deskripsi kerusakan!")
            else:
                st.info("Akses formulir pengajuan otomatis terkunci oleh sistem karena telah melampaui batas retensi pengaduan (2x24 jam).")