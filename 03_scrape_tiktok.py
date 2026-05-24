"""
03_scrape_tiktok.py
====================
Scraper TikTok menggunakan TikTokApi (unofficial).
Mengambil caption video dan komentar berdasarkan hashtag.

Instalasi:
    pip install TikTokApi playwright pandas openpyxl
    python -m playwright install chromium

Cara pakai:
    python 03_scrape_tiktok.py

Catatan:
    TikTokApi menggunakan Playwright (headless browser) untuk simulasi browser asli.
    Scraping konten publik umumnya legal untuk penelitian akademis.
"""

import asyncio
import pandas as pd
from tqdm import tqdm
import re

# ── Konfigurasi ───────────────────────────────────────────────────────────────
HASHTAGS = [
    # Total 18 hashtag — di-scrape dalam 3 batch karena TikTok bot detection
    # Batch 1
    "bahasagaul", "slangIndonesia", "gaul", "genzmemang", "anak2sekarang",
    # Batch 2 (top-up #1)
    "katagaul", "generasiz", "bahasakekinian", "ngomonggaul", "katasingkat",
    # Batch 3 (top-up #2 — untuk lampaui dataset YouTube)
    "bahasajaksel", "bahasaalay", "bahasamilenial", "bahasaanakjaman",
    "genalpha", "bahasakeren", "remajaindonesia", "katakatabaru",
]
VIDEO_PER_HASHTAG   = 25    # video per hashtag
KOMENTAR_PER_VIDEO  = 30    # komentar per video
OUTPUT_FILE         = "hasil_scraping_tiktok.xlsx"
LOG_FILE            = "observasi_log_tiktok.csv"

# Daftar penanda pergeseran bahasa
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
    "plot twist","spoiler","support","challenge","trending",
}

def cek_pergeseran(teks: str) -> tuple[str, str]:
    t = teks.lower()
    gaul = [k for k in KATA_GAUL if k in t]
    ing  = [k for k in KATA_INGGRIS if k in t]
    semua = gaul + ing
    if not semua:
        return "", ""
    if gaul and ing:
        kat = "Bahasa Gaul & Interferensi"
    elif gaul:
        kat = "Bahasa Gaul"
    else:
        kat = "Interferensi Bahasa"
    return "; ".join(semua[:6]), kat


async def scrape_tiktok():
    try:
        from TikTokApi import TikTokApi
    except ImportError:
        print("❌ TikTokApi belum terinstall. Jalankan:")
        print("   pip install TikTokApi playwright")
        print("   python -m playwright install chromium")
        return

    all_data = []
    video_log = []  # untuk observasi_log_tiktok.csv (dipakai screenshot script)

    async with TikTokApi() as api:
        await api.create_sessions(num_sessions=1, sleep_after=3, headless=False)

        for hashtag_name in HASHTAGS:
            print(f"\n🔍 Hashtag: #{hashtag_name} (target: {VIDEO_PER_HASHTAG} video)")

            try:
                tag = api.hashtag(name=hashtag_name)
                video_count = 0

                async for video in tag.videos(count=VIDEO_PER_HASHTAG):
                    try:
                        desc = video.as_dict.get("desc", "")
                        create_time = video.as_dict.get("createTime", 0)
                        author = video.as_dict.get("author", {}).get("uniqueId", "")
                        stats = video.as_dict.get("stats", {})
                        video_id = video.as_dict.get("id", "")
                        video_url = f"https://www.tiktok.com/@{author}/video/{video_id}" if author and video_id else ""

                        if video_url:
                            video_log.append({
                                "timestamp_observasi": pd.Timestamp.now().isoformat(timespec="seconds"),
                                "video_id":            video_id,
                                "video_url":           video_url,
                                "video_title":         desc[:120],
                                "channel":             f"@{author}",
                                "hashtag":             f"#{hashtag_name}",
                                "jumlah_komentar_target": KOMENTAR_PER_VIDEO,
                            })

                        if desc:
                            kata_bergeser, kategori = cek_pergeseran(desc)
                            all_data.append({
                                "no":           len(all_data) + 1,
                                "tanggal":      pd.Timestamp(create_time, unit="s").strftime("%d %b %Y") if create_time else "",
                                "platform":     "TikTok",
                                "tipe":         "Caption Video",
                                "akun":         f"@{author}",
                                "hashtag":      f"#{hashtag_name}",
                                "teks_asli":    desc,
                                "likes":        stats.get("diggCount", 0),
                                "komentar_count":stats.get("commentCount", 0),
                                "shares":       stats.get("shareCount", 0),
                                "panjang_teks": len(desc),
                                "kata_bergeser":kata_bergeser,
                                "bentuk_baku":  "",
                                "kategori":     kategori,
                                "keterangan":   "",
                            })

                        # Ambil komentar video
                        kom_count = 0
                        async for comment in video.comments(count=KOMENTAR_PER_VIDEO):
                            try:
                                kom_teks = comment.as_dict.get("text", "")
                                if len(kom_teks) > 3:
                                    k_bergeser, k_kategori = cek_pergeseran(kom_teks)
                                    all_data.append({
                                        "no":           len(all_data) + 1,
                                        "tanggal":      pd.Timestamp(
                                            comment.as_dict.get("create_time", 0), unit="s"
                                        ).strftime("%d %b %Y"),
                                        "platform":     "TikTok",
                                        "tipe":         "Komentar",
                                        "akun":         comment.as_dict.get("user", {}).get("unique_id", ""),
                                        "hashtag":      f"#{hashtag_name}",
                                        "teks_asli":    kom_teks,
                                        "likes":        comment.as_dict.get("digg_count", 0),
                                        "komentar_count":0,
                                        "shares":       0,
                                        "panjang_teks": len(kom_teks),
                                        "kata_bergeser":k_bergeser,
                                        "bentuk_baku":  "",
                                        "kategori":     k_kategori,
                                        "keterangan":   "",
                                    })
                                    kom_count += 1
                            except Exception:
                                continue

                        video_count += 1
                        print(f"   Video {video_count}: @{author} — {kom_count} komentar diambil")

                    except Exception as e:
                        print(f"   ⚠️ Skip video: {e}")
                        continue

            except Exception as e:
                print(f"   ❌ Error hashtag #{hashtag_name}: {e}")
                continue

            print(f"   ✅ Selesai #{hashtag_name}: {video_count} video diproses")

    if not all_data:
        print("\n⚠️ Tidak ada data terkumpul.")
        return

    df = pd.DataFrame(all_data)
    df = df.drop_duplicates(subset=["teks_asli"])
    df["no"] = range(1, len(df) + 1)

    bergeser = df[df["kategori"] != ""]
    print(f"\n📊 Statistik:")
    print(f"   Total data     : {len(df)}")
    print(f"   Ada pergeseran : {len(bergeser)} ({len(bergeser)/len(df)*100:.1f}%)")

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Data TikTok", index=False)
        bergeser.to_excel(writer, sheet_name="Ada Pergeseran", index=False)
        
        rekap = df["kategori"].value_counts().reset_index()
        rekap.columns = ["Kategori", "Jumlah"]
        rekap["Persentase"] = (rekap["Jumlah"] / len(df) * 100).round(1).astype(str) + "%"
        rekap.to_excel(writer, sheet_name="Rekapitulasi", index=False)

        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            for col in ws.columns:
                max_len = max((len(str(cell.value or "")) for cell in col), default=10)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 60)

    # Simpan log video untuk script screenshot
    if video_log:
        log_df = pd.DataFrame(video_log).drop_duplicates(subset=["video_id"])
        log_df.to_csv(LOG_FILE, index=False, encoding="utf-8-sig")
        print(f"📋 Log {len(log_df)} video disimpan: {LOG_FILE}")

    print(f"\n✅ Selesai! Total: {len(df)} data unik")
    print(f"📁 File disimpan: {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(scrape_tiktok())
