**🌐 Bahasa:** [English](./README.md) | [中文](./README.zh-CN.md) | **Bahasa Indonesia**

---

# BioPrep Validator

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Bioengineering](https://img.shields.io/badge/Bioengineering-Wet--Lab-2E7D32)](https://en.wikipedia.org/wiki/Bioengineering)
[![AI-Augmented](https://img.shields.io/badge/AI--Augmented-Safety%20Checker-7B1FA2)](https://github.com/graenvao/bioprep-validator)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit%20Cloud-FF4B4B?logo=streamlit&logoColor=white)](https://sulrr6ewwsnhffusbpqvr8.streamlit.app/)

**Kalkulator Wet-Lab & Pemeriksa Keamanan Protokol Kimia**

BioPrep Validator membantu mahasiswa biologi molekuler dan mikrobiologi menyiapkan reagen dengan benar — dan menangkap kesalahan berbahaya *sebelum* sampai ke meja lab.

> Dibuat sebagai proyek portofolio oleh mahasiswa Bioengineering tahun ke-2 di Dalian University of Technology (DUT).

## Demo Langsung

**Coba di sini — tanpa instalasi:** [https://sulrr6ewwsnhffusbpqvr8.streamlit.app/](https://sulrr6ewwsnhffusbpqvr8.streamlit.app/)

Di-deploy di Streamlit Community Cloud dari repositori ini (`graenvao/bioprep-validator`, branch `main`, file utama `app.py`).

---

## Masalah

Pekerjaan wet-lab terlihat sederhana di atas kertas, tetapi kesalahan kecil dalam persiapan cepat menumpuk:

- **Perhitungan molaritas dan pengenceran rawan salah.** Mengonversi M, mM, µM, nM, mg/mL, µg/mL, dan % (w/v) secara manual — terutama saat terburu-buru — menyebabkan konsentrasi stok yang salah dan eksperimen yang gagal.
- **Resep buffer dan media tidak konsisten.** 1× PBS, Tris-HCl, EDTA, TAE, dan kaldu LB sering dibuat dari ingatan, tangkapan layar, atau catatan lab yang tersebar, tanpa penyesuaian untuk volume target.
- **Ketidakcocokan bahan kimia mudah terlewat.** Pemutih + asam, natrium azida + asam atau logam berat, monomer akrilamida, etidium bromida, fenol/kloroform — bahayanya nyata, tetapi jarang diperiksa secara sistematis sebelum protokol dimulai.
- **Urutan pencampuran itu penting.** Menambahkan air ke asam pekat, menambahkan enzim sebelum buffer siap, atau menambahkan TEMED/APS di waktu yang salah dapat merusak gel atau menimbulkan insiden keamanan.

BioPrep Validator menyatukan perhitungan, resep, dan pemeriksaan keamanan dalam satu tempat, sehingga persiapan menjadi dapat direproduksi dan ditinjau.

## Pembaruan workbench

Empat ruang kerja dengan contoh NaCl untuk pembelajaran, hasil yang tetap
tersimpan selama input tidak berubah, ekspor JSON, dan identitas SHA-256
file referensi. Status tanpa kecocokan tidak berarti aman.

## Fitur

### 1. Kalkulator Molaritas & Pengenceran

- Kalkulator pengenceran menggunakan `C₁V₁ = C₂V₂`, dengan konversi satuan otomatis untuk M, mM, µM, nM, mg/mL, µg/mL, dan % (w/v).
- Kalkulator massa reagen padat: masukkan molaritas dan volume, dan berat molekul akan diambil otomatis dari basis data reagen.
- Kartu info reagen untuk reagen yang dipilih: rumus, berat molekul, suhu penyimpanan, kode bahaya GHS, dan catatan keamanan praktis.

### 2. Pembuat Resep Buffer & Media Standar

Resep otomatis yang disesuaikan dengan volume untuk lima standar lab:

- 1× PBS
- 1 M Tris-HCl, pH 8.0
- 0.5 M EDTA, pH 8.0
- 1× TAE
- LB Broth

Masukkan volume target dan dapatkan daftar bahan yang sudah disesuaikan, langkah persiapan, dan resep yang dapat diunduh.

### 3. Validator Keamanan & Langkah Protokol

- **Protocol Safety & Step Validator:** pilih reagen yang akan digunakan dan tempel draf protokol. Validator mencocokkan kombinasi reagen dan urutan langkah dengan basis data aturan keamanan yang dikurasi.
- **Status tinjauan:** HIGH dan MEDIUM memerlukan tinjauan; ADVISORY, NO RULE MATCHES, dan NOT ASSESSED adalah status yang berbeda. Tidak ada status yang menjamin keselamatan.
- **Laporan protokol yang dapat diunduh:** ekspor hasil validasi sebagai laporan `.md` untuk buku catatan lab atau tinjauan pembimbing.

## Data

Aplikasi ini berbasis data — perhitungan dan pemeriksaan membaca file lokal, bukan nilai yang di-hardcode:

| File | Contents |
|---|---|
| `data/reagents_db.csv` | **35 common reagents** for molecular biology and microbiology, with formula, molecular weight, category, water solubility, storage temperature, GHS hazard codes, and safety notes. Molecular weights and formulas verified against PubChem. |
| `data/safety_rules.json` | **30 safety rules** — 18 chemical-incompatibility rules and 12 critical mixing-order rules. Each rule has `rule_id`, `trigger_reagents`, `severity` (`HIGH` / `MEDIUM` / `LOW`), `warning_message`, and `mitigation_advice`. |

Contoh yang dicakup meliputi natrium azida + asam / logam berat, pemutih + asam (gas klorin) dan pemutih + amonia, neurotoksisitas monomer akrilamida, mutagenisitas etidium bromida, pencampuran asam ke dalam air, dan penambahan enzim terakhir setelah buffer siap.

## Arsitektur Sistem

```mermaid
flowchart TD
    User([User<br/>Student / Researcher]) --> App[app.py<br/>Streamlit UI<br/>4 tabs]

    App --> Calc[src/calculator.py<br/>Dilution C1V1=C2V2<br/>Mass from molarity<br/>Buffer recipes]
    App --> Val[src/validator.py<br/>Incompatibility check<br/>Mixing-order check<br/>Markdown report]

    Calc --> CSV[(data/reagents_db.csv<br/>35 reagents<br/>PubChem-verified MW)]
    Val --> JSON[(data/safety_rules.json<br/>30 rules<br/>18 incompatibility + 12 mixing-order)]

    Calc --> Out1[Calculated mass / volume<br/>Scaled recipe table]
    Val --> Out2[Rule-matched alerts<br/>Protocol report .md]

    Tests[tests/test_calculator.py<br/>pytest] --> Calc
```

**Alur dalam satu kalimat:** antarmuka Streamlit mengumpulkan input pengguna, `calculator.py` melakukan perhitungan berbasis satuan dan penyesuaian resep, `validator.py` memeriksa reagen yang dipilih dan teks protokol terhadap aturan keamanan, dan hasilnya ditampilkan sebagai angka, tabel, dan peringatan berkode warna.

## Struktur Proyek

```text
bioprep-validator/
├── app.py                      # Streamlit app — 4 tabs
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── LINKEDIN_POST.md            # LinkedIn drafts for this project
├── data/
│   ├── reagents_db.csv         # 35 reagents, PubChem-verified
│   └── safety_rules.json       # 30 safety rules
├── src/
│   ├── __init__.py
│   ├── calculator.py           # Dilution, mass, unit conversion, recipes
│   └── validator.py            # Incompatibility + mixing-order validation
└── tests/
    └── test_calculator.py      # pytest unit tests for calculator.py
```

## Instalasi & Menjalankan Secara Lokal

### Prasyarat

- Python 3.10+
- `pip`

### 1. Clone repositori

```bash
git clone https://github.com/graenvao/bioprep-validator.git
cd bioprep-validator
```

### 2. Instal dependensi

```bash
pip install -r requirements.txt
```

### 3. Jalankan aplikasi

```bash
streamlit run app.py
```

Streamlit akan menampilkan URL lokal (biasanya `http://localhost:8501`). Buka di browser — aplikasi ini ramah untuk ponsel.

### 4. Jalankan pengujian

```bash
pytest
```

Untuk output yang lebih detail:

```bash
pytest tests/test_calculator.py -v
```

Rangkaian pengujian mencakup konversi satuan, pengenceran (`C₁V₁ = C₂V₂`), perhitungan massa dengan pencarian berat molekul otomatis, penyesuaian resep buffer, dan validasi input.

## Cara Penggunaan

1. **Tab 1 — Molarity & Dilution Calculator:** pilih reagen, periksa penyimpanan dan kartu GHS-nya, lalu hitung massa yang harus ditimbang atau volume stok yang harus dipipet.
2. **Tab 2 — Buffer & Media Recipe Builder:** pilih 1× PBS, 1 M Tris-HCl pH 8.0, 0.5 M EDTA pH 8.0, 1× TAE, atau LB Broth, masukkan volume target, dan ikuti resep yang sudah disesuaikan.
3. **Tab 3 — Protocol Safety & Step Validator:** pilih reagen yang akan digunakan, tempel langkah draf protokol, klik validate, dan tinjau peringatan yang cocok dan cakupan referensi. Unduh laporan `.md` untuk pembimbing; tanpa kecocokan bukan persetujuan.

## Teknologi yang Digunakan

- **Bahasa:** Python 3.10+
- **Antarmuka web:** Streamlit
- **Data:** CSV + JSON (lokal, dikontrol versi, tanpa panggilan API eksternal saat runtime)
- **Pengujian:** pytest
- **Sumber:** PubChem untuk rumus dan berat molekul reagen; OSHA dan panduan keselamatan lab biokimia standar untuk aturan keamanan.

## Rencana Pengembangan

- [ ] Tambah lebih banyak reagen dan resep media kultur sel
- [ ] Tambah tautan SDS untuk setiap reagen
- [ ] Tambah riwayat protokol yang disimpan
- [ ] Tambah opsi laporan PDF yang dapat dicetak

## Penafian Keselamatan Laboratorium

**BioPrep Validator adalah proyek portofolio edukasi. Ini bukan pengganti Safety Data Sheet (SDS), panduan Environmental Health & Safety (EHS) institusi Anda, atau instruksi pembimbing Anda.**

- Selalu baca SDS untuk setiap bahan kimia yang Anda gunakan.
- Selalu kenakan APD yang diwajibkan lab Anda, bekerja di lemari asam bila diwajibkan, dan ikuti aturan pembuangan limbah institusi Anda.
- Aturan keamanan dalam proyek ini adalah titik awal yang dikurasi, bukan penilaian bahaya yang lengkap. Jika ada aturan yang bertentangan dengan SOP lab Anda, ikuti SOP lab Anda dan tanyakan ke pembimbing.
- Penulis tidak bertanggung jawab atas cedera, kerusakan, atau eksperimen gagal akibat penggunaan alat ini.

## Penulis

**Muhammad Revo Akbar Alrasyid (Revo)** — Mahasiswa Bioengineering tahun ke-2, Dalian University of Technology (DUT), Dalian, Tiongkok.

GitHub: [github.com/graenvao](https://github.com/graenvao)

## Lisensi

MIT — lihat [`LICENSE`](LICENSE).
