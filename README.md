# id-socmedia-langshift-scraper

Pipeline scraping dan analisis komentar publik dari **YouTube** dan **TikTok** berbahasa Indonesia untuk mendeteksi tiga bentuk pergeseran bahasa:

1. **Bahasa gaul** (baper, mager, santuy, bucin, gabut, julid, dll.)
2. **Interferensi bahasa asing** — terutama bahasa Inggris (healing, vibes, bestie, mood, toxic, overthinking, dll.)
3. **Penyingkatan tidak baku** (yg, bgt, udh, otw, kpn, gmn, dll.)

Klasifikasi dilakukan berbasis kamus kata kunci yang disusun dari literatur sosiolinguistik dan dapat diperluas.

---

## Stack

- Python 3.11+
- `pandas`, `openpyxl` — pengolahan data tabular
- `yt-dlp` + `youtube-comment-downloader` — scraping YouTube
- `playwright` — scraping TikTok (headless browser)
- `tqdm`, `dateparser`

Lihat [requirements.txt](requirements.txt) untuk versi pasti.

---

## Quick start

```bash
# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# Jalankan pipeline
python 02_scrape_youtube.py     # → hasil_scraping_youtube.xlsx
python 03_scrape_tiktok.py      # → hasil_scraping_tiktok.xlsx
python 05_analisis_data.py      # → DATA_GABUNGAN_FINAL.xlsx
```

---

## Output

### `hasil_scraping_youtube.xlsx`
Hasil scraping komentar dari ±50 video YouTube viral berbahasa Indonesia (kreator populer, podcast, video reaksi, berita).

### `hasil_scraping_tiktok.xlsx`
Hasil scraping komentar dari video TikTok yang ditemukan via hashtag (`#bahasagaul`, `#katasingkat`, `#anak2sekarang`, `#genzmemang`, dll.).

### `DATA_GABUNGAN_FINAL.xlsx`
File akhir berisi 4 sheet:

| Sheet | Isi |
|---|---|
| Data Gabungan | Semua komentar dari YT+TT dengan kolom `platform`, `teks_asli`, `kata_bergeser`, `bentuk_baku`, `kategori` |
| Ada Pergeseran Bahasa | Subset komentar yang mengandung satu/lebih bentuk pergeseran |
| Rekap Kategori | Frekuensi tiap kategori (Bahasa Gaul, Interferensi, Penyingkatan, kombinasi) |
| Rekap Platform | Distribusi pergeseran per platform (YouTube vs TikTok) |

---

## Kategori klasifikasi

Komentar diklasifikasikan ke kategori tunggal atau kombinasi, mis. `"Bahasa Gaul & Penyingkatan Tidak Baku"`. Daftar lengkap kamus kata kunci terdapat di [05_analisis_data.py](05_analisis_data.py).

---

## Etika scraping

- Hanya mengakses **konten publik** (komentar yang dapat dilihat tanpa login).
- Tidak menyimpan data identitas pengguna (username dapat di-anonimkan sebelum publikasi).
- Mematuhi `robots.txt` dan rate-limit platform.
- Output digunakan untuk **penelitian akademik / sosiolinguistik** non-komersial.

---

## Lisensi

MIT
