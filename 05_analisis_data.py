"""
05_analisis_data.py
====================
Script untuk menggabungkan & menganalisis semua hasil scraping dari berbagai platform.
Jalankan setelah semua (atau sebagian) script 01–04 berhasil.

Instalasi:
    pip install pandas openpyxl matplotlib

Cara pakai:
    python 05_analisis_data.py
"""

import pandas as pd
import os
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUTPUT_MERGED = "DATA_GABUNGAN_FINAL.xlsx"

# File hasil scraping dari script 01-04
SOURCE_FILES = {
    "Twitter/X":     "hasil_scraping_twitter.xlsx",
    "YouTube":       "hasil_scraping_youtube.xlsx",
    "TikTok":        "hasil_scraping_tiktok.xlsx",
    "Dataset Publik":"hasil_dataset_publik.xlsx",
}

# Kolom standar output
COLS_STANDAR = [
    "no", "tanggal", "platform", "teks_asli", "panjang_teks",
    "kata_bergeser", "bentuk_baku", "kategori", "keterangan"
]

KATA_GAUL = {
    "gaskeun","baper","kepo","mager","santuy","bucin","gabut","julid",
    "anjay","wkwk","wkwkwk","auto","bgt","gak","gue","gw","lo","lu",
    "sih","deh","dong","kuy","mah","nih","lah","aja","udah","emg",
    "skrg","makasi","gimana","gmn","kpn","kmrn","receh","lebay","norak",
}
KATA_INGGRIS = {
    "healing","vibes","bestie","overthinking","self-care","ghosting",
    "worth it","no cap","literally","aesthetic","mood","insecure",
    "deadline","update","stay tuned","guys","bro","sis","fyi","btw",
    "lol","omg","ngl","hits different","glow up","toxic","red flag",
    "plot twist","spoiler","support","challenge","trending","viral",
}

def cek_pergeseran(teks: str) -> tuple[str, str]:
    import re
    if not teks:
        return "", ""
    t = teks.lower()
    gaul = [k for k in KATA_GAUL if f" {k} " in f" {t} "]
    ing  = [k for k in KATA_INGGRIS if k in t]
    sing_pola = [r"\bkpn\b",r"\bkmrn\b",r"\budh\b",r"\bblm\b",r"\bbgt\b",
                 r"\bskrg\b",r"\bgmn\b",r"\botw\b",r"\b\w+2\b"]
    sing = [re.search(p, t).group() for p in sing_pola if re.search(p, t)]
    
    cats = []
    if gaul: cats.append("Bahasa Gaul")
    if ing:  cats.append("Interferensi Bahasa")
    if sing: cats.append("Penyingkatan Tidak Baku")
    if not cats:
        return "", ""
    return "; ".join(list(dict.fromkeys(gaul + ing + sing))[:6]), " & ".join(cats)


def baca_file(filepath: str, platform: str) -> pd.DataFrame:
    """Baca file Excel hasil scraping dan normalisasi ke format standar."""
    if not os.path.exists(filepath):
        print(f"   ⚠️ File tidak ditemukan: {filepath}")
        return pd.DataFrame()
    
    try:
        # Coba baca sheet pertama atau sheet bernama tertentu
        xl = pd.ExcelFile(filepath)
        sheet = xl.sheet_names[0]
        df = pd.read_excel(filepath, sheet_name=sheet)
        
        # Cari kolom teks
        text_col = next(
            (c for c in df.columns if any(k in c.lower() for k in ["teks_asli","teks","text","tweet","content","sentence"])),
            None
        )
        if not text_col:
            print(f"   ⚠️ Kolom teks tidak ditemukan di {filepath}")
            return pd.DataFrame()

        out = pd.DataFrame()
        out["teks_asli"]    = df[text_col].astype(str)
        out["platform"]     = df["platform"].astype(str) if "platform" in df.columns else platform
        out["tanggal"]      = df["tanggal"].astype(str)  if "tanggal" in df.columns else ""
        out["panjang_teks"] = out["teks_asli"].str.len()
        
        # Gunakan kolom yang ada atau analisis ulang
        if "kata_bergeser" in df.columns:
            out["kata_bergeser"] = df["kata_bergeser"].fillna("").astype(str)
        else:
            out["kata_bergeser"] = ""
            
        if "kategori" in df.columns:
            out["kategori"] = df["kategori"].fillna("").astype(str)
        else:
            out["kategori"] = ""
            
        out["bentuk_baku"] = df["bentuk_baku"].fillna("").astype(str) if "bentuk_baku" in df.columns else ""
        out["keterangan"]  = ""

        # Isi ulang kolom yang kosong
        mask = out["kategori"] == ""
        if mask.any():
            hasil = out.loc[mask, "teks_asli"].apply(cek_pergeseran)
            out.loc[mask, "kata_bergeser"] = hasil.apply(lambda x: x[0])
            out.loc[mask, "kategori"]      = hasil.apply(lambda x: x[1])

        print(f"   ✅ {filepath}: {len(out)} baris")
        return out

    except Exception as e:
        print(f"   ❌ Error baca {filepath}: {e}")
        return pd.DataFrame()


def main():
    print("=" * 60)
    print("ANALISIS & GABUNG SEMUA HASIL SCRAPING")
    print("=" * 60)

    frames = []
    for platform, filepath in SOURCE_FILES.items():
        print(f"\n📂 Membaca: {filepath} ({platform})")
        df = baca_file(filepath, platform)
        if not df.empty:
            frames.append(df)

    if not frames:
        print("\n❌ Tidak ada file yang berhasil dibaca.")
        print("   Pastikan sudah menjalankan minimal satu script (01–04) terlebih dahulu.")
        return

    # Gabungkan semua
    df_all = pd.concat(frames, ignore_index=True)
    df_all = df_all.drop_duplicates(subset=["teks_asli"])
    df_all = df_all[df_all["teks_asli"].str.len() > 5]  # hapus teks terlalu pendek
    df_all["no"] = range(1, len(df_all) + 1)
    df_all = df_all[COLS_STANDAR]

    print(f"\n📊 Data gabungan: {len(df_all)} baris unik")

    # ── Statistik ──────────────────────────────────────────────────────────────
    bergeser = df_all[df_all["kategori"] != ""]
    print(f"\n📈 Statistik Akhir:")
    print(f"   Total data           : {len(df_all)}")
    print(f"   Ada pergeseran bahasa: {len(bergeser)} ({len(bergeser)/len(df_all)*100:.1f}%)")
    print(f"\n   Distribusi Kategori:")
    for kat, cnt in df_all["kategori"].value_counts().head(8).items():
        if kat:
            bar = "█" * min(int(cnt / max(df_all["kategori"].value_counts().values[0], 1) * 20), 20)
            print(f"   {kat:<35} {bar} {cnt}")

    print(f"\n   Distribusi Platform:")
    for plat, cnt in df_all["platform"].value_counts().items():
        print(f"   {plat:<20} {cnt} data")

    # ── Simpan ────────────────────────────────────────────────────────────────
    CATEGORY_COLORS = {
        "Bahasa Gaul":                  "E2EFDA",
        "Interferensi Bahasa":          "FCE4D6",
        "Penyingkatan Tidak Baku":      "FFF2CC",
        "Bahasa Gaul & Interferensi":   "D5F5E3",
        "Interferensi Bahasa & Penyingkatan Tidak Baku": "FDEBD0",
        "Bahasa Gaul & Interferensi Bahasa & Penyingkatan Tidak Baku": "EBF1F8",
    }

    with pd.ExcelWriter(OUTPUT_MERGED, engine="openpyxl") as writer:
        # Sheet 1: Semua data
        df_all.to_excel(writer, sheet_name="Data Gabungan", index=False)

        # Sheet 2: Hanya data dengan pergeseran
        bergeser.reset_index(drop=True).assign(no=range(1, len(bergeser)+1)).to_excel(
            writer, sheet_name="Ada Pergeseran Bahasa", index=False
        )

        # Sheet 3: Rekapitulasi per kategori
        rekap_kat = df_all["kategori"].value_counts().reset_index()
        rekap_kat.columns = ["Kategori Pergeseran", "Jumlah Data"]
        rekap_kat["Persentase (%)"] = (rekap_kat["Jumlah Data"] / len(df_all) * 100).round(2)
        rekap_kat.to_excel(writer, sheet_name="Rekap Kategori", index=False)

        # Sheet 4: Rekapitulasi per platform
        rekap_plat = df_all.groupby("platform").agg(
            total_data=("teks_asli", "count"),
            ada_pergeseran=("kategori", lambda x: (x != "").sum()),
        ).reset_index()
        rekap_plat["persen_pergeseran"] = (
            rekap_plat["ada_pergeseran"] / rekap_plat["total_data"] * 100
        ).round(1).astype(str) + "%"
        rekap_plat.to_excel(writer, sheet_name="Rekap Platform", index=False)

        # Styling Sheet 1
        wb = writer.book
        ws = wb["Data Gabungan"]
        
        HDR_FILL = PatternFill("solid", fgColor="1F3864")
        HDR_FONT = Font(name="Times New Roman", bold=True, color="FFFFFF", size=11)
        thin = Side(style="thin", color="CCCCCC")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        
        for col in range(1, len(COLS_STANDAR)+1):
            cell = ws.cell(1, col)
            cell.fill = HDR_FILL
            cell.font = HDR_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border

        # Warna baris berdasarkan kategori
        for row in range(2, len(df_all) + 2):
            kat_val = ws.cell(row, COLS_STANDAR.index("kategori") + 1).value or ""
            color = CATEGORY_COLORS.get(kat_val, "FFFFFF")
            fill = PatternFill("solid", fgColor=color)
            for col in range(1, len(COLS_STANDAR)+1):
                cell = ws.cell(row, col)
                if color != "FFFFFF":
                    cell.fill = fill
                cell.border = border
                cell.font = Font(name="Times New Roman", size=10)
                cell.alignment = Alignment(vertical="center", wrap_text=True,
                                          horizontal="center" if col in (1, 3, 5, 8) else "left")

        # Lebar kolom
        col_widths = [5, 13, 14, 55, 12, 30, 28, 28, 30]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.row_dimensions[1].height = 30
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(COLS_STANDAR))}1"

    print(f"\n✅ File gabungan disimpan: {OUTPUT_MERGED}")
    print(f"   → Sheet 1: Data Gabungan ({len(df_all)} baris)")
    print(f"   → Sheet 2: Ada Pergeseran Bahasa ({len(bergeser)} baris)")
    print(f"   → Sheet 3: Rekap Kategori")
    print(f"   → Sheet 4: Rekap Platform")
    print(f"\n💡 Langkah berikutnya:")
    print(f"   Buka {OUTPUT_MERGED}, lalu isi kolom 'bentuk_baku' secara manual")
    print(f"   untuk data yang membutuhkan koreksi ejaan/padanan kata.")


if __name__ == "__main__":
    main()
