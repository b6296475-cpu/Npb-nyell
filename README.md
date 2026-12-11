# NPB NYELL — Program Hybrid Python + Rust (v1.62)

Repositori ini berisi program **NPB NYELL v1.62** (hybrid Python + Rust) dalam dua bentuk:

| Isi | Keterangan |
| --- | --- |
| `program_fiks_hybrid_python_rust_v1.62.zip` | Arsip utuh program (17.343.372 byte) — download 1 file ini untuk mendapatkan program persis seperti aslinya |
| `program-fiks-v1.62/` | Isi zip yang sudah diekstrak, untuk dibrowse langsung di GitHub |

## Verifikasi integritas

- File : `program_fiks_hybrid_python_rust_v1.62.zip`
- Ukuran : 17.343.372 byte
- MD5 : `33a1c36886ac3bfc1208013dfc504707`

Setelah download, verifikasi dengan:

```bash
md5sum program_fiks_hybrid_python_rust_v1.62.zip
# hasil harus: 33a1c36886ac3bfc1208013dfc504707
```

## Struktur program

```
program-fiks-v1.62/
├── NPB_NYELL.exe                     # Aplikasi utama (launcher hybrid)
├── RUN_HYBRID.bat                     # Menjalankan via hybrid engine (Python)
├── app/
│   └── index.html                     # Aplikasi web NPB NYELL
├── hybrid/
│   ├── launcher.py                    # Launcher Python
│   ├── server.py                      # Server hybrid
│   ├── rust_engine/                   # Engine Rust
│   └── tests/                         # Pengujian
├── update/                            # File update
├── backup/                            # Riwayat backup versi sebelumnya
├── BAT_UPDATE_FILTER_LINE00           # Script update filter
├── HYBRID_ENGINE_README.txt           # Dokumentasi hybrid engine
├── UPDATE_v1.24_FOLDER_DATA.txt
├── UPDATE_FILTER_LINE00_BAT.zip
├── UPDATE_FILTER_LINE00_OTOMATIS_LOGIKA_PROGRAM_FIKS.zip
└── error-log.txt                      # Catatan error
```

## Cara menjalankan

1. Download dan extract `program_fiks_hybrid_python_rust_v1.62.zip`, atau
2. Download ZIP repo ini (Code → Download ZIP), lalu
3. Jalankan `NPB_NYELL.exe` atau `RUN_HYBRID.bat` (butuh Python terpasang).
