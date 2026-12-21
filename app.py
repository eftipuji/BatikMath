"""BatikMath: transformasi geometri berbasis motif batik Pekalongan.
Jalankan: streamlit run app.py
"""
import base64
import hmac
import os
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.figure import Figure

st.set_page_config(page_title="BatikMath", page_icon="🌸", layout="wide")

NILA, SOGA, DAUN, MALAM = "#1F3A68", "#A4521F", "#2F6B57", "#E9B44C"
DB = "batikmath_v2.db"

st.markdown(f"""<style>
h1, h2, h3 {{ font-family: Georgia, serif; }}
.kawung {{ height: 18px; margin-bottom: 10px; border-radius: 9px;
  background: radial-gradient(circle, {MALAM} 35%, {NILA} 40%) 0 0/22px 18px; }}
.hero {{ padding: 32px 28px; border-radius: 28px 4px 28px 4px; margin-bottom: 18px; color: white;
  border-bottom: 8px solid {MALAM};
  background: radial-gradient(circle at 50% 50%, rgba(233,180,76,.3) 0 30%, transparent 32%) 0 0/54px 54px, {NILA}; }}
.hero h1 {{ color: white; margin: 0; padding: 0; }}
.hero p {{ margin: 8px 0 0; font-size: 1.1rem; }}
.stButton button, .stFormSubmitButton button {{ border: 2px solid {MALAM}; border-radius: 20px; }}
[data-testid="stForm"] {{ border: 2px solid {MALAM}; border-radius: 16px; }}
</style><div class="kawung"></div>""", unsafe_allow_html=True)


def hero(judul, teks):
    st.markdown(f'<div class="hero"><h1>{judul}</h1><p>{teks}</p></div>', unsafe_allow_html=True)


# ---------- Penyimpanan ----------
def jalankan(sql, data=()):
    con = sqlite3.connect(DB, timeout=10)
    try:
        with con:
            return con.execute(sql, data).fetchall()
    finally:
        con.close()


jalankan("""CREATE TABLE IF NOT EXISTS jawaban(waktu TEXT, kode TEXT, kelas TEXT,
    nama TEXT, soal INTEGER, modul TEXT, pilihan TEXT, benar INTEGER, catatan TEXT)""")
jalankan("""CREATE TABLE IF NOT EXISTS refleksi(waktu TEXT, nama TEXT, kode TEXT, kelas TEXT, isi TEXT)""")


jalankan("CREATE TABLE IF NOT EXISTS aktivitas(waktu TEXT, nama TEXT, kelas TEXT, menu TEXT)")


def sekarang():
    return datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M:%S")


# ---------- Motif (ilustrasi sederhana, ganti dengan digitalisasi asli) ----------
def putar(p, derajat, pusat=(0, 0)):
    t = np.radians(derajat)
    R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
    return (p - pusat) @ R.T + pusat


def kelopak(panjang, lebar):
    t = np.linspace(0, 2 * np.pi, 40)
    return np.c_[panjang / 2 * (1 - np.cos(t)), lebar / 2 * np.sin(t)]


def motif(nama):
    """Daftar (poligon, warna) berpusat di (0, 0)."""
    if nama == "Jlamprang":
        bentuk = [(putar(kelopak(3, 1.2), a), NILA) for a in range(0, 360, 90)]
        bentuk += [(putar(kelopak(2, .7), a), SOGA) for a in range(45, 360, 90)]
    else:  # Buketan: sengaja tidak simetris agar pencerminan dan rotasi terlihat
        bentuk = [(putar(kelopak(1.5, .8), a) + (.5, 1), SOGA) for a in range(0, 360, 60)]
        bentuk += [(np.array([[-1.6, -3], [-1.3, -3], [.6, .8], [.35, .9]]), DAUN),
                   (putar(kelopak(1.8, .8), 165) + (-.5, -1.2), DAUN),
                   (putar(kelopak(1.3, .6), 10) + (-.6, -1.4), DAUN)]
    bulat = np.linspace(0, 2 * np.pi, 30)
    tengah = (0, 0) if nama == "Jlamprang" else (.5, 1)
    bentuk.append((np.c_[.45 * np.cos(bulat), .45 * np.sin(bulat)] + tengah, MALAM))
    return bentuk


def gambar(asal, hasil=None, batas=10, garis=None, pusat=None):
    fig = Figure(figsize=(6, 6))
    ax = fig.subplots()
    for p, w in asal:
        ax.fill(*p.T, color=w, alpha=.9 if hasil is None else .3)
    for p, w in hasil or []:
        ax.fill(*p.T, facecolor=w, edgecolor="black", linewidth=.8)
    if garis:
        ax.axline(garis[0], garis[1], color="crimson", linestyle="--")
    if pusat:
        ax.plot(*pusat, "x", color="crimson", markersize=10, markeredgewidth=3)
    ax.set(xlim=(-batas, batas), ylim=(-batas, batas), aspect="equal")
    ax.axhline(0, color="gray", lw=.8)
    ax.axvline(0, color="gray", lw=.8)
    ax.grid(alpha=.25)
    return fig


# ---------- Bank soal: (modul, soal, jawaban, {pengecoh: umpan balik}, petunjuk benar) ----------
SOAL = [
    ("Translasi", "Titik A(2, 3) ditranslasikan oleh (4, -1). Koordinat bayangannya?", "(6, 2)",
     {"(-2, 4)": "Translasi menjumlahkan vektor, bukan mengurangkan.",
      "(6, 4)": "Perhatikan tanda negatif pada komponen y.",
      "(1, 7)": "Komponen x dan y vektor tertukar."}, "(2+4, 3-1)."),
    ("Refleksi", "Titik (3, 5) dicerminkan terhadap sumbu X. Bayangannya?", "(3, -5)",
     {"(-3, 5)": "Itu pencerminan terhadap sumbu Y.",
      "(5, 3)": "Itu pencerminan terhadap garis y = x.",
      "(-3, -5)": "Itu rotasi 180°."}, "Terhadap sumbu X, hanya tanda y yang berubah."),
    ("Refleksi", "Titik (4, -2) dicerminkan terhadap garis y = x. Bayangannya?", "(-2, 4)",
     {"(4, 2)": "Itu pencerminan terhadap sumbu X.",
      "(-4, -2)": "Itu pencerminan terhadap sumbu Y.",
      "(2, -4)": "Itu pencerminan terhadap garis y = -x."}, "Pada y = x, nilai x dan y bertukar."),
    ("Rotasi", "Titik (3, 1) diputar 90° berlawanan jarum jam dengan pusat O. Bayangannya?", "(-1, 3)",
     {"(1, -3)": "Arah rotasimu searah jarum jam.",
      "(-3, -1)": "Itu rotasi 180°.",
      "(1, 3)": "Setelah bertukar, ada satu tanda yang harus berubah."}, "(x, y) menjadi (-y, x)."),
    ("Rotasi", "Titik (3, 2) diputar 180° dengan pusat (1, 1). Bayangannya?", "(-1, 0)",
     {"(-3, -2)": "Kamu memakai pusat O, padahal pusatnya (1, 1).",
      "(-2, -1)": "Jangan lupa menambahkan kembali koordinat pusat.",
      "(1, 0)": "Hitung ulang selisih titik terhadap pusat."}, "Selisih (2, 1) dibalik, lalu ditambah pusat."),
    ("Dilatasi", "Titik (2, -1) didilatasi dengan pusat O dan k = 3. Bayangannya?", "(6, -3)",
     {"(5, 2)": "Dilatasi mengalikan, bukan menambahkan k.",
      "(6, -1)": "Faktor skala berlaku untuk x dan y.",
      "(-6, 3)": "Tanda berbalik hanya jika k negatif."}, "Kedua koordinat dikali 3."),
    ("Dilatasi", "Persegi bersisi 10 cm diperbesar dengan k = 2. Luas barunya?", "400 cm²",
     {"200 cm²": "Luas berubah k² kali, bukan k kali.",
      "100 cm²": "Itu luas sebelum diperbesar.",
      "40 cm²": "40 adalah keliling awal, bukan luas baru."}, "Luas = 100 × 2² = 400."),
    ("Dilatasi", "Kain 2 m² memerlukan 0,3 kg malam. Jika pola dan kain diperbesar dengan k = 1,5, "
     "kebutuhan malam menjadi?", "0,675 kg",
     {"0,45 kg": "Kebutuhan bahan mengikuti luas (k²), bukan panjang (k).",
      "0,3 kg": "Luas kain berubah, jadi kebutuhan malam juga berubah.",
      "0,9 kg": "Faktor luasnya 1,5² = 2,25, bukan 3."}, "0,3 × 2,25 = 0,675."),
]

REMEDIAL = {
    "Translasi": "Geser ubin motif pada kertas berpetak; tulis vektor tiap pergeseran.",
    "Refleksi": "Lipat kertas jiplakan motif pada sumbu cermin, lalu bandingkan koordinatnya.",
    "Rotasi": "Putar jiplakan dengan jarum di titik pusat; bandingkan arah dan pusat berbeda.",
    "Dilatasi": "Hitung petak pada persegi k = 1, 2, 3 untuk membandingkan panjang dan luas.",
}

# ---------- Foto halaman awal ----------
def cari_foto(kata):
    """File gambar yang namanya memuat kata tersebut, di folder app.py atau subfoldernya."""
    return next((f for f in sorted(Path(__file__).parent.rglob("*"))
                 if kata in f.name.lower() and f.suffix.lower() in (".jpg", ".jpeg", ".png")), None)


FOTO = {nama: cari_foto(nama.lower()) for nama in ("Jlamprang", "Buketan")}


def latar(f):
    jenis = "png" if f.suffix.lower() == ".png" else "jpeg"
    return f"url(data:image/{jenis};base64,{base64.b64encode(f.read_bytes()).decode()})"


def halaman_awal():
    """Header: foto Jlamprang (kiri) dan Buketan (kanan) dengan judul di atasnya."""
    ada = [f for f in FOTO.values() if f]
    for nama, f in FOTO.items():
        if f is None:
            st.info(f"Foto {nama} belum ditemukan. Unggah {nama.lower()}.jpg di folder app.py.")
    if not ada:
        hero("BatikMath", "Jelajahi transformasi geometri lewat batik Pekalongan.")
        return
    paruh = "".join(f'<div style="flex:1; background:{latar(f)} center/cover;"></div>' for f in ada)
    st.markdown(
        f'<div style="position:relative; height:360px; border:6px solid {MALAM}; border-radius:24px; '
        f'overflow:hidden; margin-bottom:18px;">'
        f'<div style="display:flex; height:100%;">{paruh}</div>'
        f'<div style="position:absolute; inset:0; display:flex; align-items:center; justify-content:center; padding:16px;">'
        f'<div style="background:rgba(31,58,104,.9); color:white; text-align:center; padding:18px 28px; border-radius:20px;">'
        f'<h1 style="color:white; margin:0; padding:0;">BatikMath</h1>'
        f'<p style="margin:8px 0 0;">Transformasi geometri lewat batik Jlamprang dan Buketan Pekalongan</p>'
        f'</div></div></div>', unsafe_allow_html=True)


# ---------- Login ----------
KELAS = ["IX A", "IX B", "IX C", "IX D"]


def sandi_guru():
    try:
        return st.secrets["SANDI_GURU"]
    except Exception:
        return os.getenv("SANDI_GURU")


if "peran" not in st.session_state:
    halaman_awal()
    tab_siswa, tab_guru = st.tabs(["Masuk sebagai siswa", "Masuk sebagai guru"])
    with tab_siswa, st.form("login_siswa"):
        nama_in = st.text_input("Nama lengkap")
        kelas_in = st.selectbox("Kelas", KELAS)
        if st.form_submit_button("Masuk"):
            if nama_in.strip():
                st.session_state.update(peran="siswa", kode="",
                                        kelas=kelas_in,
                                        nama=" ".join(nama_in.split()).title())
                st.rerun()
            st.warning("Isi namamu dulu.")
    with tab_guru, st.form("login_guru"):
        isian = st.text_input("Sandi guru", type="password")
        if st.form_submit_button("Masuk"):
            sandi = sandi_guru()
            if not sandi:
                st.error("Login guru belum diaktifkan. Hubungi pengelola aplikasi.")
            elif hmac.compare_digest(isian.encode(), str(sandi).encode()):
                st.session_state.peran = "guru"
                st.rerun()
            else:
                st.error("Sandi salah.")
    st.stop()

peran = st.session_state.peran
kode = st.session_state.get("kode", "")
kelas = st.session_state.get("kelas", KELAS[0])
nama = st.session_state.get("nama", "")

with st.sidebar:
    st.title("BatikMath")
    belajar = ["Galeri motif", "Laboratorium transformasi", "Simulasi produksi"]
    if peran == "siswa":
        st.write(f"Halo, **{nama}** (kelas {kelas})")
        menu = st.radio("Alur belajar", belajar + ["Latihan"])
    else:
        st.write("Masuk sebagai guru")
        menu = st.radio("Menu guru", ["Dasbor guru"] + belajar)
    if st.button("Keluar"):
        st.session_state.clear()
        st.rerun()

# catat setiap kali siswa berpindah menu
if peran == "siswa" and st.session_state.get("menu_tercatat") != menu:
    jalankan("INSERT INTO aktivitas VALUES (?,?,?,?)", (sekarang(), nama, kelas, menu))
    st.session_state.menu_tercatat = menu

# ---------- Galeri ----------
if menu == "Galeri motif":
    hero("Galeri motif", "Temukan matematika yang tersembunyi di batik.")
    for kol, nama in zip(st.columns(2), ["Jlamprang", "Buketan"]):
        with kol:
            st.subheader(nama)
            st.pyplot(gambar(motif(nama), batas=4))
    st.caption("Gambar di atas adalah ilustrasi sederhana, bukan motif asli.")
    st.write("Amati: bagian mana yang berulang? Adakah yang tampak digeser, dicerminkan, "
             "diputar, atau diperbesar?")
    tanya = {"Jlamprang": "Berapa sumbu cermin satu lingkaran? Diputar berapa derajat agar tampak sama?",
             "Buketan": "Adakah rangkaian bunga yang tampak digeser berulang? Apakah satu buket simetris?"}
    for kol, (nama, f) in zip(st.columns(2), FOTO.items()):
        if f:
            with kol:
                st.subheader(f"Batik {nama}")
                st.image(str(f))
                st.write(tanya[nama])
    st.subheader("Rancang kain batikmu")
    a, b, c = st.columns(3)
    pilih_motif = a.radio("Motif dasar", ["Jlamprang", "Buketan"], horizontal=True)
    cara = b.selectbox("Cara mengulang", ["Geser", "Cermin", "Putar"])
    jumlah = c.slider("Ubin per sisi", 2, 5, 3)
    ubin = []
    for i in range(jumlah):
        for j in range(jumlah):
            for p, w in motif(pilih_motif):
                if cara == "Cermin":
                    p = p * ((-1) ** i, (-1) ** j)
                elif cara == "Putar":
                    p = putar(p, 90 * (i + j))
                ubin.append((p + (7 * i - 3.5 * (jumlah - 1), 7 * j - 3.5 * (jumlah - 1)), w))
    fig = gambar(ubin, batas=3.5 * jumlah)
    fig.axes[0].axis("off")
    st.pyplot(fig)
    foto = st.file_uploader("Unggah foto batik untuk diamati", type=["jpg", "jpeg", "png"])
    if foto:
        st.image(foto, width=500)

# ---------- Laboratorium ----------
elif menu == "Laboratorium transformasi":
    hero("Laboratorium transformasi", "Atur, tebak, lalu tekan tombol animasi.")
    panel, kanvas = st.columns([1, 2])
    with panel:
        pilihan_motif = st.radio("Motif", ["Buketan", "Jlamprang"], horizontal=True)
        jenis = st.selectbox("Transformasi", list(REMEDIAL))
        x = st.slider("Posisi awal x", -5, 5, 3)
        y = st.slider("Posisi awal y", -5, 5, 3)
        garis = pusat = None
        titik = np.array([[x, y]], dtype=float)
        if jenis == "Translasi":
            a = st.slider("Geser a (arah x)", -8, 8, -5)
            b = st.slider("Geser b (arah y)", -8, 8, -4)
            T = lambda p: p + (a, b)
            rumus = rf"(x,y)\rightarrow(x+({a}),\;y+({b}))"
        elif jenis == "Refleksi":
            cermin = st.selectbox("Cermin", ["Sumbu X", "Sumbu Y", "y = x", "y = -x", "x = h", "y = k"])
            h = st.slider("Nilai h atau k", -5, 5, 1) if cermin in ("x = h", "y = k") else 0
            T, garis, rumus = {
                "Sumbu X": (lambda p: p * (1, -1), ((0, 0), (1, 0)), r"(x,-y)"),
                "Sumbu Y": (lambda p: p * (-1, 1), ((0, 0), (0, 1)), r"(-x,y)"),
                "y = x": (lambda p: p[:, ::-1], ((0, 0), (1, 1)), r"(y,x)"),
                "y = -x": (lambda p: -p[:, ::-1], ((0, 0), (1, -1)), r"(-y,-x)"),
                "x = h": (lambda p: p * (-1, 1) + (2 * h, 0), ((h, 0), (h, 1)), rf"(2({h})-x,\;y)"),
                "y = k": (lambda p: p * (1, -1) + (0, 2 * h), ((0, h), (1, h)), rf"(x,\;2({h})-y)"),
            }[cermin]
            rumus = r"(x,y)\rightarrow" + rumus
        else:
            px = st.slider("Pusat x", -5, 5, 0)
            py = st.slider("Pusat y", -5, 5, 0)
            pusat = (px, py)
            if jenis == "Rotasi":
                sudut = st.slider("Sudut (positif = berlawanan jarum jam)", -360, 360, 90, 15)
                T = lambda p: putar(p, sudut, pusat)
                rumus = rf"R\,[({px},{py}),\;{sudut}^\circ]"
            else:
                k = st.slider("Faktor skala k", 0.25, 3.0, 2.0, 0.25)
                T = lambda p: (p - pusat) * k + pusat
                rumus = rf"(x,y)\rightarrow({px}+{k}(x-({px})),\;{py}+{k}(y-({py})))"
    asal = [(p * .6 + (x, y), w) for p, w in motif(pilihan_motif)]
    hasil = [(T(p), w) for p, w in asal]
    def antara(p, t):
        if jenis == "Rotasi":
            return putar(p, sudut * t, pusat)
        return p + (T(p) - p) * t

    with kanvas:
        animasikan = st.button("▶ Putar animasi")
        layar = st.empty()
        semua = np.abs(np.vstack([p for p, _ in asal + hasil])).max()
        if jenis == "Rotasi":  # sisakan ruang untuk lintasan putar
            semua = max(semua, max(np.linalg.norm(p - pusat, axis=1).max() for p, _ in asal)
                        + max(map(abs, pusat)))
        batas = max(10, np.ceil(semua) + 1)
        if animasikan:
            for t in np.linspace(0, 1, 15):
                layar.pyplot(gambar(asal, [(antara(p, t), w) for p, w in asal], batas, garis, pusat))
                time.sleep(.05)
        layar.pyplot(gambar(asal, hasil, batas, garis, pusat))
        st.caption("Pudar: bangun awal. Bergaris tepi: bayangan.")
    st.latex(rumus)
    bx, by = np.round(T(titik)[0], 2) + 0
    st.info(f"Titik acuan ({x}, {y}) berpindah ke ({bx:g}, {by:g}).")
    if jenis == "Dilatasi":
        st.info(f"Panjang menjadi {k:g} kali, luas menjadi {k * k:g} kali.")

# ---------- Simulasi produksi ----------
elif menu == "Simulasi produksi":
    hero("Simulasi produksi batik", "Jadilah perajin: perbesar pola dan hitung bahannya.")
    st.warning("Angka awal hanya contoh. Ganti dengan data perajin yang sudah disetujui.")
    a, b = st.columns(2)
    with a:
        p = st.number_input("Panjang kain awal (m)", 0.5, 10.0, 2.0, 0.1)
        l = st.number_input("Lebar kain awal (m)", 0.5, 3.0, 1.1, 0.05)
        k = st.slider("Faktor skala pola dan kain (k)", 0.5, 3.0, 1.5, 0.1)
        n = st.number_input("Jumlah lembar", 1, 500, 10)
    with b:
        harga_kain = st.number_input("Harga kain per m² (Rp)", 0, value=25000, step=1000)
        malam = st.number_input("Malam per m² (kg)", 0.0, value=0.15, step=0.01)
        harga_malam = st.number_input("Harga malam per kg (Rp)", 0, value=40000, step=1000)
        warna = st.number_input("Pewarna per m² (gram)", 0.0, value=10.0, step=1.0)
        harga_warna = st.number_input("Harga pewarna per gram (Rp)", 0, value=500, step=50)
    st.subheader("Perkirakan dulu, baru periksa")
    tebak = st.number_input("Menurutmu, luas tiap lembar setelah diperbesar (m²)?", 0.0, step=0.1)
    if st.toggle("Tampilkan hasil hitungan"):
        L0 = p * l
        L1 = L0 * k * k
        st.write(f"Luas awal {L0:.2f} m². Luas baru = {L0:.2f} × {k:g}² = **{L1:.2f} m²**.")
        if abs(tebak - L1) <= .05:
            st.success("Perkiraanmu tepat.")
        else:
            st.info("Perkiraanmu berbeda. Ingat, panjang dan lebar sama-sama dikali k.")

        def biaya(luas):
            return n * luas * np.array([harga_kain, malam * harga_malam, warna * harga_warna])

        tabel = pd.DataFrame({"Bahan": ["Kain", "Malam", "Pewarna"],
                              "Awal (Rp)": biaya(L0).round(), "Diperbesar (Rp)": biaya(L1).round()})
        st.dataframe(tabel, hide_index=True)
        st.metric("Total biaya bahan setelah diperbesar", f"Rp{biaya(L1).sum():,.0f}".replace(",", "."))

# ---------- Latihan ----------
elif menu == "Latihan":
    hero("Tantangan batik", "Kumpulkan satu bintang dari setiap soal yang benar.")
    papan = st.empty()

    def tampilkan_progres():
        n = jalankan("SELECT COUNT(DISTINCT soal) FROM jawaban WHERE nama=? AND kelas=? AND benar=1",
                     (nama, kelas))[0][0]
        with papan.container():
            st.progress(n / len(SOAL), text=f"{n} dari {len(SOAL)} bintang " + "⭐" * n)
        return n
    for i, (modul, tanya, benar, salah, alasan) in enumerate(SOAL):
        opsi = [benar, *salah]
        opsi = opsi[i % 4:] + opsi[:i % 4]  # posisi jawaban benar bervariasi
        with st.form(f"soal{i}"):
            st.markdown(f"**{i + 1}. {modul}.** {tanya}")
            pilih = st.radio("Jawaban", opsi, index=None, key=f"soal_{i}_jawaban")
            if st.form_submit_button("Periksa jawaban"):
                if pilih is None:
                    st.warning("Pilih satu jawaban dulu.")
                else:
                    ok = pilih == benar
                    catatan = "" if ok else salah[pilih]
                    jalankan("INSERT INTO jawaban VALUES (?,?,?,?,?,?,?,?,?)",
                             (sekarang(), kode, kelas, nama, i + 1,
                              modul, pilih, int(ok), catatan))
                    if ok:
                        st.success(f"Benar. {alasan}")
                        st.toast("Bintang untukmu!", icon="⭐")
                    else:
                        st.error(f"Belum tepat. {catatan}")
    if tampilkan_progres() == len(SOAL):
        st.success("Semua bintang terkumpul. Hebat!")
        if not st.session_state.get("rayakan"):
            st.balloons()
            st.session_state.rayakan = True
    st.subheader("Refleksi")
    isi = st.text_area("Transformasi apa yang paling sulit? Mengapa?")
    if st.button("Simpan refleksi") and isi.strip():
        jalankan("INSERT INTO refleksi VALUES (?,?,?,?,?)",
                 (sekarang(), nama, kode, kelas, isi.strip()))
        st.success("Refleksi tersimpan.")

# ---------- Dasbor guru ----------
elif peran == "guru":
    st.title("Dasbor guru")
    kelas = st.selectbox("Kelas", KELAS)
    con = sqlite3.connect(DB)
    data = pd.read_sql("SELECT * FROM jawaban ORDER BY waktu", con)
    ref = pd.read_sql("SELECT * FROM refleksi ORDER BY waktu", con)
    con.close()
    data = data[data.kelas == kelas]
    con = sqlite3.connect(DB)
    akt = pd.read_sql("SELECT * FROM aktivitas WHERE kelas=?", con, params=(kelas,))
    con.close()
    st.subheader("Rekap kegiatan siswa")
    ref_kelas = ref[ref.kelas == kelas]
    daftar = sorted(set(akt.nama) | set(data.nama) | set(ref_kelas.nama))
    if daftar:
        baris = []
        for siswa in daftar:
            a_s, j_s = akt[akt.nama == siswa], data[data.nama == siswa]
            pertama = j_s.drop_duplicates("soal")
            waktu = pd.concat([a_s.waktu, j_s.waktu, ref_kelas[ref_kelas.nama == siswa].waktu])
            baris.append({
                "Nama": siswa,
                **{m: "✅" if m in set(a_s.menu) else "–" for m in
                   ["Galeri motif", "Laboratorium transformasi", "Simulasi produksi", "Latihan"]},
                "Soal dikerjakan": f"{len(pertama)}/{len(SOAL)}",
                "Soal benar": int(j_s[j_s.benar == 1].soal.nunique()),
                "Percobaan": len(j_s),
                "Benar percobaan pertama": f"{pertama.benar.mean():.0%}" if len(pertama) else "–",
                "Refleksi": int((ref_kelas.nama == siswa).sum()),
                "Terakhir aktif (WIB)": waktu.max(),
            })
        rekap = pd.DataFrame(baris)
        st.dataframe(rekap, hide_index=True)
        st.download_button("Unduh rekap (CSV)", rekap.to_csv(index=False).encode("utf-8-sig"),
                           f"rekap_{kelas}.csv", "text/csv")
    else:
        st.info("Belum ada kegiatan siswa di kelas ini.")

    if data.empty:
        st.info("Belum ada jawaban untuk kelas ini.")
        st.stop()

    # Diagnosis memakai percobaan pertama tiap siswa pada tiap soal
    awal = data.drop_duplicates(["nama", "soal"])
    a, b, c = st.columns(3)
    a.metric("Siswa", len(awal.nama.unique()))
    b.metric("Benar pada percobaan pertama", f"{awal.benar.mean():.0%}")
    c.metric("Jawaban terekam", len(data))

    per_modul = awal.groupby("modul").benar.mean() * 100
    st.subheader("Persentase benar per modul")
    st.bar_chart(per_modul, color=NILA)
    st.subheader("Persentase benar per siswa")
    st.dataframe((awal.pivot_table(index="nama", columns="modul", values="benar") * 100).round())

    st.subheader("Kesalahan yang sering muncul")
    keliru = awal[awal.benar == 0]
    st.dataframe(keliru.groupby(["modul", "catatan"]).size().rename("jumlah siswa")
                 .sort_values(ascending=False).reset_index(), hide_index=True)

    st.subheader("Saran remedial")
    lemah = per_modul[per_modul < 70].sort_values()
    for modul, nilai in lemah.items():
        st.warning(f"{modul} ({nilai:.0f}% benar): {REMEDIAL[modul]}")
    if lemah.empty:
        st.success("Semua modul yang dikerjakan sudah mencapai 70% atau lebih.")

    with st.expander("Refleksi siswa"):
        st.dataframe(ref[ref.kelas == kelas][["nama", "isi"]], hide_index=True)
    st.download_button("Unduh data kelas (CSV)", data.drop(columns="kode").to_csv(index=False),
                       f"batikmath_{kelas}.csv", "text/csv")
