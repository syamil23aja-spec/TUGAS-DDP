import json
import uuid
from datetime import date
from pathlib import Path

import streamlit as st

# IKON MATERIAL SYMBOLS
IKON = {
    "home": ":material/home:",
    "cari": ":material/search:",
    "detail": ":material/description:",
    "tambah": ":material/add_home:",
    "simpan": ":material/save:",
    "chat": ":material/chat:",
    "sukses": ":material/check_circle:",
    "peringatan": ":material/warning:",
    "info": ":material/info:",
}

# KONFIGURASI HALAMAN
st.set_page_config(page_title="FindKost", layout="wide")

# PENYIMPANAN
FILE_DATA = Path("data_kost.json")
FOLDER_FOTO = Path("foto_kos")

DAFTAR_TIPE = ["Putra", "Putri", "Campur"]
DAFTAR_FASILITAS = [
    "WiFi", "Kasur", "Lemari", "Meja belajar", "AC", "Kipas angin",
    "Kamar mandi dalam", "Dapur bersama", "Parkir motor", "Laundry",
]

DATA_AWAL = []


def muat_data():
    if FILE_DATA.exists():
        return json.loads(FILE_DATA.read_text(encoding="utf-8"))
    return [dict(kos) for kos in DATA_AWAL]


def simpan_data(data):
    FILE_DATA.write_text(json.dumps(data, indent=2), encoding="utf-8")


# FUNGSI BANTU
def format_rupiah(angka):
    return "Rp " + f"{angka:,}".replace(",", ".")


def link_whatsapp(nomor):
    if nomor.startswith("0"):
        nomor = "62" + nomor[1:]
    return f"https://wa.me/{nomor}"


def validasi_input(nama, alamat, harga, fasilitas, kontak):
    if not nama.strip() or not alamat.strip() or not fasilitas:
        return "Mohon lengkapi nama, lokasi, dan fasilitas kos."
    if harga <= 0:
        return "Harga harus lebih dari 0."
    nomor = kontak.strip()
    if not (nomor.isdigit() and nomor.startswith(("08", "628")) and 10 <= len(nomor) <= 14):
        return "Nomor WhatsApp harus berupa angka, diawali 08 atau 628."
    return ""


def filter_kos(data, lokasi, harga_min, harga_max, tipe):
    kata = lokasi.lower().replace(",", " ").split()
    return [
        kos for kos in data
        if all(k in kos["Alamat"].lower() for k in kata)
        and harga_min <= kos["Harga"] <= harga_max
        and (tipe == "Semua" or kos["Tipe"] == tipe)
    ]


# NAVIGASI
def pindah_halaman(nama_halaman, id_kos=None):
    st.session_state.halaman = nama_halaman
    if id_kos is not None:
        st.session_state.pilihan_id = id_kos


def tampilkan_foto(kos):
    if kos["Foto"] and Path(kos["Foto"]).exists():
        st.image(kos["Foto"], width="stretch")
    else:
        st.info("Belum ada foto.", icon=IKON["info"])


def kartu_kos(data, awalan):
    kolom = st.columns(3)
    for i, kos in enumerate(data):
        with kolom[i % 3], st.container(border=True):
            tampilkan_foto(kos)
            st.subheader(kos["Nama"])
            st.write(f"**{format_rupiah(kos['Harga'])}** / bulan")
            st.caption(f"Kos {kos['Tipe']}, {kos['Alamat']}")
            st.button(
                "Lihat Detail",
                key=f"{awalan}_{kos['ID']}",
                icon=IKON["detail"],
                on_click=pindah_halaman,
                args=("Detail Kos", kos["ID"]),
            )


data_kos = muat_data()

# SIDEBAR
st.sidebar.title("FindKost")
st.sidebar.write("Aplikasi Pencarian Kos")
halaman = st.sidebar.radio(
    "MENU UTAMA",
    ["Beranda", "Cari Kos", "Detail Kos", "Tambah Kos"],
    key="halaman",
)

# TAHAP 1: BERANDA
if halaman == "Beranda":
    st.title(f"{IKON['home']} Selamat Datang di FindKost")
    st.write(
        "FindKost membantu mahasiswa mencari kos sesuai lokasi dan budget, "
        "serta membantu pemilik kos memasarkan kamarnya."
    )
    st.markdown("---")
    st.subheader("Rekomendasi Kos")
    # Rekomendasi = 3 kos yang paling baru ditambahkan
    if data_kos:
        kartu_kos(data_kos[::-1][:3], "beranda")
    else:
        st.info("Belum ada kos. Pemilik kos bisa menambahkan lewat menu Tambah Kos.", icon=IKON["info"])

# TAHAP 2: CARI KOS
elif halaman == "Cari Kos":
    st.title(f"{IKON['cari']} Cari Kos")
    lama = st.session_state.get("kriteria", ("", 500000, 1000000, "Semua"))
    pilihan_tipe = ["Semua"] + DAFTAR_TIPE

    with st.form("form_cari"):
        lokasi = st.text_input("Lokasi", value=lama[0], placeholder="Contoh: Beji, Depok")
        col1, col2 = st.columns(2)
        harga_min = col1.number_input("Harga Minimum (Rp)", min_value=0, value=lama[1], step=50000)
        harga_max = col2.number_input("Harga Maksimum (Rp)", min_value=0, value=lama[2], step=50000)
        tipe = st.selectbox("Jenis Kos", pilihan_tipe, index=pilihan_tipe.index(lama[3]))
        cari = st.form_submit_button("Cari", icon=IKON["cari"])

    if cari:
        if harga_min > harga_max:
            st.session_state.pop("kriteria", None)
            st.warning("Harga minimum tidak boleh melebihi harga maksimum.", icon=IKON["peringatan"])
        else:
            st.session_state.kriteria = (lokasi, harga_min, harga_max, tipe)

    if "kriteria" in st.session_state:
        hasil = filter_kos(data_kos, *st.session_state.kriteria)
        st.markdown("---")
        st.subheader(f"Hasil Pencarian ({len(hasil)} kos)")
        if hasil:
            kartu_kos(hasil, "cari")
        else:
            st.info("Tidak ada kos yang cocok. Coba ubah lokasi atau rentang harga.", icon=IKON["info"])

# TAHAP 3: DETAIL KOS
elif halaman == "Detail Kos":
    st.title(f"{IKON['detail']} Detail Kos")
    peta = {kos["ID"]: kos for kos in data_kos}

    if peta:
        pilihan = st.selectbox(
            "Pilih Kos",
            list(peta),
            format_func=lambda x: peta[x]["Nama"],
            key="pilihan_id",
        )
        kos = peta[pilihan]
        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            tampilkan_foto(kos)

        with col2:
            st.subheader(kos["Nama"])
            st.write("**Alamat:**", kos["Alamat"])
            st.write("**Harga per bulan:**", format_rupiah(kos["Harga"]))
            st.write("**Jenis kos:**", kos["Tipe"])
            st.write("**Fasilitas:**", ", ".join(kos["Fasilitas"]))
            st.write("**Deskripsi:**", kos["Deskripsi"] or "-")
            st.write("**Kontak pemilik:**", kos["Kontak"])
            st.link_button(
                "Hubungi via WhatsApp",
                link_whatsapp(kos["Kontak"]),
                type="primary",
                icon=IKON["chat"],
            )
    else:
        st.info("Belum ada data kos.", icon=IKON["info"])

# TAHAP 4: TAMBAH KOS
elif halaman == "Tambah Kos":
    st.title(f"{IKON['tambah']} Tambah Kos")
    st.write("Khusus pemilik kos: isi data di bawah untuk memasarkan kos kamu.")

    with st.form("form_tambah"):
        nama = st.text_input("Nama Kos")
        alamat = st.text_input("Lokasi / Alamat Lengkap", placeholder="Jalan, kecamatan, kota")
        harga = st.number_input("Harga per Bulan (Rp)", min_value=0, step=50000)
        tipe = st.selectbox("Jenis Kos", DAFTAR_TIPE)
        fasilitas = st.multiselect("Fasilitas", DAFTAR_FASILITAS)
        deskripsi = st.text_area("Deskripsi (opsional)")
        foto = st.file_uploader("Foto Kos (opsional)", type=["jpg", "jpeg", "png"])
        kontak = st.text_input("Nomor WhatsApp", placeholder="081234567890")
        submit = st.form_submit_button("Simpan", icon=IKON["simpan"])

    if submit:
        pesan_error = validasi_input(nama, alamat, harga, fasilitas, kontak)
        if pesan_error:
            st.warning(pesan_error, icon=IKON["peringatan"])
        else:
            path_foto = ""
            if foto is not None:
                FOLDER_FOTO.mkdir(exist_ok=True)
                file_foto = FOLDER_FOTO / f"{uuid.uuid4().hex}{Path(foto.name).suffix.lower()}"
                file_foto.write_bytes(foto.getvalue())
                path_foto = file_foto.as_posix()

            data_kos.append({
                "ID": max((k["ID"] for k in data_kos), default=0) + 1,
                "Nama": nama.strip(),
                "Tipe": tipe,
                "Alamat": alamat.strip(),
                "Harga": int(harga),
                "Fasilitas": fasilitas,
                "Deskripsi": deskripsi.strip(),
                "Kontak": kontak.strip(),
                "Foto": path_foto,
                "Tanggal": str(date.today()),
            })
            simpan_data(data_kos)
            st.success("Kos berhasil disimpan dan sudah bisa dicari di halaman Cari Kos.", icon=IKON["sukses"])