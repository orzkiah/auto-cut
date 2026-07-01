#!/usr/bin/env python3
"""
Auto Cut - Download video YouTube dari link lalu potong otomatis
menjadi beberapa bagian yang sama panjang.

Aturan default: setiap bagian ~30 menit.
  - Video 1 jam       -> 2 bagian (masing-masing 30 menit)
  - Video 1,5 jam     -> 3 bagian (masing-masing 30 menit)
  - Video 45 menit    -> 2 bagian (masing-masing ~22,5 menit)

Hasil potongan disimpan di dalam folder sendiri.
"""

import argparse
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import yt_dlp

# Pastikan output konsol mendukung UTF-8 (emoji/karakter non-ASCII) di Windows
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass


def sanitize_filename(name: str) -> str:
    """Bersihkan karakter yang tidak valid untuk nama folder/file Windows."""
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    name = name.strip().strip(".")
    return name[:120] or "video"


def format_time(seconds: float) -> str:
    """Ubah detik menjadi format HH:MM:SS untuk ffmpeg."""
    seconds = int(round(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def download_video(url: str, output_dir: Path) -> tuple[Path, dict]:
    """Download video YouTube. Kembalikan (path_file, info_metadata)."""
    output_dir.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        # Ambil mp4 kualitas terbaik yang bisa digabung
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "merge_output_format": "mp4",
        "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,
    }

    print(f"\n[1/3] Mengunduh video dari: {url}")
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)

    # Setelah merge, ekstensi bisa berubah ke mp4
    file_path = Path(filename)
    if not file_path.exists():
        mp4_candidate = file_path.with_suffix(".mp4")
        if mp4_candidate.exists():
            file_path = mp4_candidate

    print(f"      Selesai diunduh: {file_path.name}")
    return file_path, info


def get_duration(file_path: Path) -> float:
    """Ambil durasi video (detik) menggunakan ffprobe."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(file_path),
        ],
        capture_output=True, text=True,
    )
    return float(result.stdout.strip())


# Kata umum yang dibuang saat membuat hashtag dari judul (ID + EN)
STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "untuk", "dengan", "ini", "itu", "atau",
    "pada", "adalah", "akan", "tidak", "ada", "saya", "kamu", "kita", "mereka",
    "dia", "aku", "bisa", "juga", "saja", "agar", "karena", "tapi", "namun",
    "the", "and", "for", "with", "this", "that", "you", "your", "are", "was",
    "how", "what", "why", "from", "into", "official", "video", "full", "part",
}

# Hashtag viral wajib (Indonesia + global) yang selalu ditambahkan
VIRAL_HASHTAGS = [
    "#fyp", "#fypシ", "#viral", "#viralvideo", "#masukberanda", "#foryou",
    "#foryoupage", "#trending", "#shorts", "#reels", "#tiktok",
]

# Hook pembuka yang menarik perhatian, dirotasi tiap potongan
VIRAL_HOOKS = [
    "🔥 Bagian ini bikin nagih, wajib nonton sampai habis!",
    "😱 Gak nyangka bakal sekeren ini...",
    "✨ Part paling seru ada di sini!",
    "👀 Jangan skip, momen pentingnya di bagian ini!",
    "🤯 Ini yang ditunggu-tunggu, cek sekarang!",
    "💥 Auto greget nonton bagian ini!",
]


def make_hashtags(info: dict, limit: int = 18) -> list[str]:
    """Buat daftar hashtag dari judul, tags, dan kategori video + hashtag viral."""
    seen = set()
    tags: list[str] = []

    def add(word: str):
        clean = re.sub(r"[^0-9a-zA-Z]", "", word).lower()
        if len(clean) < 3 or clean in STOPWORDS:
            return
        key = clean
        if key not in seen:
            seen.add(key)
            tags.append(f"#{clean}")

    # 1) dari tag asli video (paling relevan)
    for t in (info.get("tags") or [])[:15]:
        add(t.replace(" ", ""))
    # 2) dari kategori
    for c in info.get("categories") or []:
        add(c.replace(" ", ""))
    # 3) dari kata-kata di judul
    for w in re.split(r"\s+", info.get("title", "")):
        add(w)

    # 4) tambahkan hashtag viral wajib
    for h in VIRAL_HASHTAGS:
        key = h.lstrip("#").lower()
        if key not in seen:
            seen.add(key)
            tags.append(h)

    return tags[:limit]


def generate_caption(info: dict, part_index: int, num_parts: int) -> str:
    """Susun caption viral siap-posting untuk satu potongan video."""
    title = info.get("title", "Video")
    uploader = info.get("uploader", "")
    desc = (info.get("description") or "").strip()
    # Ambil 1 kalimat pertama deskripsi sebagai cuplikan (maks 150 karakter)
    snippet = re.split(r"[\n.!?]", desc)[0].strip()[:150] if desc else ""

    hook = VIRAL_HOOKS[part_index % len(VIRAL_HOOKS)]
    hashtags = " ".join(make_hashtags(info))

    lines = [hook, ""]
    if num_parts > 1:
        lines.append(f"🎬 {title} — Bagian {part_index + 1}/{num_parts}")
    else:
        lines.append(f"🎬 {title}")
    if snippet:
        lines += ["", snippet]
    if uploader:
        lines += ["", f"🎥 Sumber: {uploader}"]
    lines += [
        "",
        "👉 Follow & simpan biar gak ketinggalan part berikutnya!",
        "❤️ Like + komen pendapatmu di bawah!",
        "",
        ".",
        ".",
        ".",
        hashtags,
    ]
    return "\n".join(lines)


def write_captions(info: dict, parts: list[Path], parts_dir: Path) -> Path:
    """Tulis file caption .txt untuk tiap potongan + satu file gabungan."""
    num_parts = len(parts)
    combined = []
    for i, part in enumerate(parts):
        caption = generate_caption(info, i, num_parts)
        cap_file = part.with_suffix(".txt")
        cap_file.write_text(caption, encoding="utf-8")
        combined.append(f"===== {part.name} =====\n{caption}\n")

    all_file = parts_dir / "SEMUA CAPTION.txt"
    all_file.write_text("\n".join(combined), encoding="utf-8")
    return all_file


def split_video(
    file_path: Path,
    title: str,
    output_dir: Path,
    part_minutes: float = 30.0,
    num_parts: int | None = None,
    accurate: bool = False,
) -> list[Path]:
    """Potong video menjadi beberapa bagian sama panjang.

    Jika num_parts diberikan -> bagi tepat sebanyak itu.
    Jika tidak -> hitung dari part_minutes (dibulatkan ke atas).
    """
    total = get_duration(file_path)
    total_min = total / 60
    print(f"\n[2/3] Durasi video: {format_time(total)} ({total_min:.1f} menit)")

    if num_parts is None:
        num_parts = max(1, math.ceil(total / (part_minutes * 60)))

    seg_len = total / num_parts  # panjang tiap bagian (detik), dibagi rata
    print(f"      Dibagi menjadi {num_parts} bagian, "
          f"masing-masing ~{seg_len / 60:.1f} menit.")

    safe_title = sanitize_filename(title)
    parts_dir = output_dir / f"{safe_title} - potongan"
    parts_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n[3/3] Memotong video ke folder: {parts_dir}")
    outputs = []
    for i in range(num_parts):
        start = i * seg_len
        out_file = parts_dir / f"{safe_title} - bagian {i + 1:02d}.mp4"

        if accurate:
            # Presisi per detik: re-encode (lebih lambat, potongan tepat)
            cmd = [
                "ffmpeg", "-y",
                "-i", str(file_path),
                "-ss", format_time(start),
                "-t", format_time(seg_len),
                "-c:v", "libx264", "-preset", "veryfast",
                "-c:a", "aac",
                str(out_file),
            ]
        else:
            # Cepat: copy tanpa re-encode (potong di keyframe terdekat)
            cmd = [
                "ffmpeg", "-y",
                "-ss", format_time(start),
                "-i", str(file_path),
                "-t", format_time(seg_len),
                "-c", "copy",
                "-avoid_negative_ts", "make_zero",
                str(out_file),
            ]
        print(f"      -> bagian {i + 1}/{num_parts} "
              f"({format_time(start)} - {format_time(min(start + seg_len, total))})")
        subprocess.run(cmd, capture_output=True, text=True)
        outputs.append(out_file)

    return outputs


# Pilihan durasi cepat (menit) yang ditawarkan di menu
DURASI_PRESET = [9, 18, 27]


def pilih_durasi() -> float:
    """Tampilkan menu pilihan durasi tiap potongan. Kembalikan durasi (menit)."""
    print("\nPilih durasi tiap potongan:")
    for i, d in enumerate(DURASI_PRESET, start=1):
        print(f"  {i}) {d} menit")
    print(f"  {len(DURASI_PRESET) + 1}) Lain (ketik sendiri)")

    while True:
        pilihan = input(f"Pilihan [1-{len(DURASI_PRESET) + 1}] (default 1): ").strip()
        if pilihan == "":
            return float(DURASI_PRESET[0])
        if pilihan.isdigit():
            n = int(pilihan)
            if 1 <= n <= len(DURASI_PRESET):
                return float(DURASI_PRESET[n - 1])
            if n == len(DURASI_PRESET) + 1:
                custom = input("Ketik durasi dalam menit: ").strip()
                try:
                    val = float(custom.replace(",", "."))
                    if val > 0:
                        return val
                except ValueError:
                    pass
        print("  Pilihan tidak valid, coba lagi.")


def main():
    parser = argparse.ArgumentParser(
        description="Download video YouTube dan potong otomatis jadi beberapa bagian."
    )
    parser.add_argument("url", help="Link video YouTube")
    parser.add_argument(
        "-o", "--output", default="hasil",
        help="Folder output utama (default: ./hasil)",
    )
    parser.add_argument(
        "-m", "--minutes", type=float, default=None,
        help="Durasi tiap bagian dalam menit (mis. 9, 18, 27). "
             "Kalau tidak diisi, akan muncul menu pilihan.",
    )
    parser.add_argument(
        "-n", "--parts", type=int, default=None,
        help="Jumlah bagian (kalau diisi, mengabaikan --minutes)",
    )
    parser.add_argument(
        "--accurate", action="store_true",
        help="Potong presisi per detik (re-encode, lebih lambat tapi tepat)",
    )
    parser.add_argument(
        "--no-caption", action="store_true",
        help="Jangan buat file caption + hashtag",
    )
    parser.add_argument(
        "--keep", action="store_true",
        help="Simpan file video utuh (default: tetap disimpan juga)",
    )
    args = parser.parse_args()

    output_dir = Path(args.output).resolve()

    # Tentukan durasi tiap potongan
    part_minutes = args.minutes
    if args.parts is None and part_minutes is None:
        if sys.stdin.isatty():
            part_minutes = pilih_durasi()   # tampilkan menu interaktif
        else:
            part_minutes = float(DURASI_PRESET[0])  # non-interaktif: pakai 9 menit
    elif part_minutes is None:
        part_minutes = float(DURASI_PRESET[0])

    try:
        file_path, info = download_video(args.url, output_dir)
        title = info.get("title", "video")
        parts = split_video(
            file_path, title, output_dir,
            part_minutes=part_minutes, num_parts=args.parts,
            accurate=args.accurate,
        )
        if not args.no_caption:
            print("\n[4/4] Membuat caption viral + hashtag...")
            all_cap = write_captions(info, parts, parts[0].parent)
            print(f"      Caption tersimpan (per bagian + {all_cap.name})")
    except Exception as e:
        print(f"\n[ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    print(f"\n✅ Selesai! {len(parts)} bagian tersimpan di:")
    print(f"   {parts[0].parent}")
    for p in parts:
        size_mb = p.stat().st_size / (1024 * 1024) if p.exists() else 0
        cap = "  +caption" if not args.no_caption else ""
        print(f"   - {p.name} ({size_mb:.1f} MB){cap}")


if __name__ == "__main__":
    main()
