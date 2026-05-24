"""
02_scrape_youtube.py
====================
Scraper komentar YouTube — JALUR OBSERVASI.

Berbeda dari versi lama, script ini AUTO-DISCOVER video Indonesia viral
menggunakan yt-dlp (tanpa API key). Jadi Anda TIDAK perlu paste URL manual.

Instalasi:
    pip install -r requirements.txt

Cara pakai:
    python 02_scrape_youtube.py

Output:
    - hasil_scraping_youtube.xlsx  (data komentar)
    - observasi_log.csv            (log observasi: URL, judul, waktu, dll)
"""
from __future__ import annotations

import re
import sys
import time
from datetime import datetime

import pandas as pd
from tqdm import tqdm

# ── Konfigurasi ───────────────────────────────────────────────────────────────
SEARCH_QUERIES = [
    "viral indonesia 2025",
    "bahasa gaul anak muda",
    "podcast indonesia close the door",
    "reaction video indonesia",
    "vlog indonesia lucu",
    "berita viral hari ini indonesia",
    "konten kreator indonesia gen z",
    "tiktok lucu indonesia kompilasi",
    "stand up comedy indonesia",
    "review film indonesia",
]
VIDEOS_PER_QUERY  = 6        # auto-discover N video per kata kunci
LIMIT_PER_VIDEO   = 90       # komentar per video
TARGET_ROWS       = 2500     # berhenti setelah target tercapai
OUTPUT_FILE       = "hasil_scraping_youtube.xlsx"
LOG_FILE          = "observasi_log.csv"

# ── Penanda pergeseran bahasa ────────────────────────────────────────────────
KATA_GAUL = {
    "gaskeun", "baper", "kepo", "mager", "santuy", "bucin", "gabut", "julid",
    "ngab", "anjay", "wkwk", "wkwkwk", "wkwkw", "hehe", "xixi", "auto",
    "gue", "gw", "lo", "lu", "elo", "sih", "deh", "dong", "kuy", "yuk",
    "mah", "nih", "lah", "kan", "aja", "udah", "abis", "emg",
    "makasih", "makasi", "gimana", "receh", "lebay", "norak",
    "curcol", "modus", "baperan", "alay", "kesel", "bokap", "nyokap",
    "mantul", "ngab", "sokap", "nolep", "boomer", "cuy", "anjir", "anjirr",
    "buset", "njir", "jir", "kocak", "ngakak", "geleng", "salty",
}
KATA_INGGRIS = {
    "healing", "vibes", "bestie", "overthinking", "self care", "ghosting",
    "worth it", "no cap", "literally", "aesthetic", "mood", "playlist",
    "insecure", "deadline", "update", "stay tuned", "guys", "bro", "sis",
    "fyi", "btw", "lol", "omg", "ngl", "imo", "ikr", "smh", "tbh",
    "hits different", "glow up", "toxic", "red flag", "green flag",
    "plot twist", "spoiler", "trigger warning", "support", "challenge",
    "trending", "viral", "content", "endorse", "followers", "following",
    "feed", "story", "reels", "live", "streaming", "influencer",
    "fix you", "save", "anyway", "thanks", "thank you", "please",
    "amazing", "awesome", "cool", "weird", "random",
}
SINGKATAN_POLA = [
    r"\bbgt\b", r"\bbgtt\b", r"\bbgtu\b", r"\bkpn\b", r"\bkmrn\b",
    r"\budh\b", r"\bblm\b", r"\bbsk\b", r"\byg\b", r"\btp\b",
    r"\bbngt\b", r"\bskrg\b", r"\bdmn\b", r"\bgmn\b", r"\botw\b",
    r"\bwtf\b", r"\bgak\b", r"\bga\b", r"\bgk\b", r"\bsy\b",
    r"\bdr\b", r"\bdgn\b", r"\bjd\b", r"\bkrn\b", r"\bjg\b",
    r"\bsm\b", r"\b\w+2\b",   # kata berulang2 (teman2, anak2)
]


def cek_pergeseran(teks: str) -> tuple[str, str]:
    """Return (kata_bergeser, kategori). Kategori bisa gabungan dengan ' & '."""
    if not teks:
        return "", ""
    t = teks.lower()
    t_pad = f" {t} "

    gaul = [k for k in KATA_GAUL if f" {k} " in t_pad or t.startswith(k + " ") or t.endswith(" " + k)]
    ing  = [k for k in KATA_INGGRIS if k in t]
    sing = []
    for pola in SINGKATAN_POLA:
        m = re.search(pola, t)
        if m:
            sing.append(m.group())

    cats = []
    if gaul: cats.append("Bahasa Gaul")
    if ing:  cats.append("Interferensi Bahasa")
    if sing: cats.append("Penyingkatan Tidak Baku")
    if not cats:
        return "", ""

    semua = list(dict.fromkeys(gaul + ing + sing))[:6]
    return "; ".join(semua), " & ".join(cats)


# ── Auto-discover video Indonesia ─────────────────────────────────────────────
def discover_videos() -> list[dict]:
    """Pakai yt-dlp untuk mencari video Indonesia tanpa API key."""
    try:
        import yt_dlp
    except ImportError:
        print("❌ yt-dlp belum terinstall. Jalankan: pip install yt-dlp")
        sys.exit(1)

    ydl_opts = {
        "extract_flat": True,
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "default_search": "ytsearch",
    }

    videos = []
    print("🔍 Auto-discover video YouTube Indonesia...")
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for q in SEARCH_QUERIES:
            search_url = f"ytsearch{VIDEOS_PER_QUERY}:{q}"
            try:
                info = ydl.extract_info(search_url, download=False)
                entries = info.get("entries", []) or []
                added = 0
                for entry in entries:
                    if not entry or "id" not in entry:
                        continue
                    vid = entry["id"]
                    videos.append({
                        "id":     vid,
                        "url":    f"https://www.youtube.com/watch?v={vid}",
                        "title":  entry.get("title", "") or "",
                        "channel":entry.get("channel", "") or entry.get("uploader", "") or "",
                        "views":  entry.get("view_count") or 0,
                        "query":  q,
                    })
                    added += 1
                print(f"   ✓ '{q}': {added} video")
            except Exception as e:
                print(f"   ⚠️ Gagal '{q}': {e}")

    # Dedup
    seen, out = set(), []
    for v in videos:
        if v["id"] not in seen:
            seen.add(v["id"])
            out.append(v)
    print(f"   📺 Total unik: {len(out)} video\n")
    return out


# ── Scraping komentar per video ──────────────────────────────────────────────
def scrape_comments(video_url: str, limit: int) -> list[dict]:
    from youtube_comment_downloader import YoutubeCommentDownloader
    dl = YoutubeCommentDownloader()
    out = []
    try:
        gen = dl.get_comments_from_url(video_url, sort_by=0)  # 0=top
        for i, c in enumerate(gen):
            if i >= limit:
                break
            out.append(c)
    except Exception as e:
        print(f"     ⚠️ scrape error: {e}")
    return out


def main():
    try:
        import youtube_comment_downloader  # noqa
    except ImportError:
        print("❌ youtube-comment-downloader belum terinstall.")
        print("   pip install youtube-comment-downloader")
        return

    videos = discover_videos()
    if not videos:
        print("❌ Tidak ada video ditemukan. Cek koneksi internet.")
        return

    log_rows, all_data = [], []
    pbar = tqdm(videos, desc="Scraping", unit="video")
    for v in pbar:
        if len(all_data) >= TARGET_ROWS:
            pbar.set_description(f"Target {TARGET_ROWS} tercapai")
            break

        pbar.set_postfix({"rows": len(all_data)})
        comments = scrape_comments(v["url"], LIMIT_PER_VIDEO)
        n_taken = 0

        for c in comments:
            teks = (c.get("text") or "").strip()
            if len(teks) < 5:
                continue
            kata_bergeser, kategori = cek_pergeseran(teks)
            all_data.append({
                "no":           len(all_data) + 1,
                "tanggal":      c.get("time", "") or "",
                "platform":     "YouTube",
                "video_id":     v["id"],
                "video_title":  v["title"],
                "channel":      v["channel"],
                "akun":         c.get("author", "") or "",
                "teks_asli":    teks,
                "likes":        c.get("votes", 0) or 0,
                "replies":      c.get("reply_count", 0) or 0,
                "panjang_teks": len(teks),
                "kata_bergeser":kata_bergeser,
                "bentuk_baku":  "",
                "kategori":     kategori,
                "keterangan":   "",
            })
            n_taken += 1

        log_rows.append({
            "timestamp_observasi":     datetime.now().isoformat(timespec="seconds"),
            "video_id":                v["id"],
            "video_url":               v["url"],
            "video_title":              v["title"],
            "channel":                  v["channel"],
            "kata_kunci_pencarian":     v["query"],
            "jumlah_komentar_terambil": n_taken,
        })

        # rate limit antar video
        time.sleep(0.5)

    # Simpan log observasi
    pd.DataFrame(log_rows).to_csv(LOG_FILE, index=False, encoding="utf-8-sig")
    print(f"\n📝 Log observasi → {LOG_FILE}")

    if not all_data:
        print("❌ Tidak ada komentar terkumpul.")
        return

    # Dedup & nomor ulang
    df = pd.DataFrame(all_data)
    df = df.drop_duplicates(subset=["teks_asli"])
    df["no"] = range(1, len(df) + 1)

    bergeser = df[df["kategori"] != ""]
    print(f"\n📊 Statistik:")
    print(f"   Video diobservasi   : {len(log_rows)}")
    print(f"   Total komentar unik : {len(df)}")
    print(f"   Ada pergeseran      : {len(bergeser)} ({len(bergeser)/len(df)*100:.1f}%)")
    print(f"\n   Distribusi kategori:")
    for kat, cnt in df["kategori"].value_counts().head(6).items():
        if kat:
            print(f"     {kat:<40} {cnt}")

    # Simpan Excel
    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Semua Komentar", index=False)
        bergeser.to_excel(writer, sheet_name="Ada Pergeseran Bahasa", index=False)

        rekap = df["kategori"].value_counts().reset_index()
        rekap.columns = ["Kategori", "Jumlah"]
        rekap["Persentase"] = (rekap["Jumlah"] / len(df) * 100).round(1).astype(str) + "%"
        rekap.to_excel(writer, sheet_name="Rekapitulasi", index=False)

        pd.DataFrame(log_rows).to_excel(writer, sheet_name="Log Observasi", index=False)

        for sn in writer.sheets:
            ws = writer.sheets[sn]
            for col in ws.columns:
                max_len = max((len(str(cell.value or "")) for cell in col), default=10)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 60)

    print(f"\n✅ {OUTPUT_FILE} tersimpan")
    print(f"   → Semua Komentar ({len(df)})")
    print(f"   → Ada Pergeseran Bahasa ({len(bergeser)})")
    print(f"   → Rekapitulasi & Log Observasi")


if __name__ == "__main__":
    main()
