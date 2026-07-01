# Auto Cut 🎬✂️

Aplikasi untuk **download video YouTube dari link** lalu **memotongnya otomatis**
menjadi beberapa bagian yang sama panjang. Hasilnya disimpan rapi di dalam folder.

## Cara kerja pembagian

Default tiap bagian **±30 menit**:

| Durasi video | Jumlah bagian |
|--------------|---------------|
| 1 jam        | 2 bagian (@30 mnt) |
| 1,5 jam      | 3 bagian (@30 mnt) |
| 2 jam        | 4 bagian (@30 mnt) |
| 45 menit     | 2 bagian (@22,5 mnt) |

Video **tidak harus tepat 1 jam** — jumlah bagian dihitung otomatis dari durasi.

## Cara pakai

### Cara mudah (Windows)
```
potong.bat https://www.youtube.com/watch?v=XXXX
```
Atau jalankan `potong.bat` lalu tempel linknya saat diminta.

### Lewat Python
```bash
python auto_cut.py "https://www.youtube.com/watch?v=XXXX"
```

### Menu pilihan durasi

Kalau dijalankan tanpa `-m` atau `-n`, akan muncul menu untuk memilih durasi
tiap potongan:

```
Pilih durasi tiap potongan:
  1) 9 menit
  2) 18 menit
  3) 27 menit
  4) Lain (ketik sendiri)
Pilihan [1-4] (default 1):
```

Contoh: video 1 jam + pilih **18 menit** → jadi 4 bagian (18+18+18+6 → dibagi rata).

## Opsi

| Opsi | Fungsi | Default |
|------|--------|---------|
| `-o, --output` | Folder output utama | `./hasil` |
| `-m, --minutes` | Durasi tiap bagian (menit) | tampil menu |
| `-n, --parts` | Jumlah bagian (paksa, abaikan `-m`) | otomatis |
| `--accurate` | Potongan presisi per detik (re-encode, lebih lambat) | mati |
| `--no-caption` | Matikan pembuatan caption + hashtag | caption aktif |

### Contoh
```bash
# Potong tiap 20 menit
python auto_cut.py "LINK" -m 20

# Paksa jadi tepat 4 bagian sama panjang
python auto_cut.py "LINK" -n 4

# Simpan ke folder lain
python auto_cut.py "LINK" -o "D:/VideoSaya"
```

## Fitur Caption Viral + Hashtag 🚀

Setiap potongan otomatis dapat **file caption (.txt)** siap copy‑paste untuk posting
di TikTok / Reels / Shorts, berisi:

- **Hook viral** (kalimat pembuka yang bikin penasaran, dirotasi tiap bagian)
- **Judul + nomor bagian** (mis. "Bagian 1/2")
- **Cuplikan deskripsi** video
- **Call to action** (follow, like, komen)
- **Hashtag relevan** — diambil dari tag asli video + hashtag viral wajib
  (`#fyp #viral #masukberanda #foryou` dll)

Selain file per bagian, ada juga `SEMUA CAPTION.txt` berisi gabungan semuanya.
Matikan fitur ini dengan `--no-caption`.

## Hasil

```
hasil/
├── Judul Video.mp4                     <- video utuh
└── Judul Video - potongan/
    ├── Judul Video - bagian 01.mp4
    ├── Judul Video - bagian 01.txt     <- caption + hashtag
    ├── Judul Video - bagian 02.mp4
    ├── Judul Video - bagian 02.txt
    ├── ...
    └── SEMUA CAPTION.txt               <- gabungan semua caption
```

## Kebutuhan

- **Python 3** (sudah terpasang)
- **ffmpeg** (sudah terpasang)
- **yt-dlp** — install dengan: `pip install yt-dlp`

## Catatan

- Default memakai `-c copy` (tanpa re-encode) jadi **cepat** & **tanpa turun kualitas**,
  tapi titik potong menempel ke *keyframe* terdekat (bisa meleset beberapa detik).
- Pakai `--accurate` kalau ingin tiap bagian **tepat sama panjang** (proses lebih lama
  karena video di-encode ulang).
- Hanya gunakan untuk video yang Anda punya hak/izinnya.
