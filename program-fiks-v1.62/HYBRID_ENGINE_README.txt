UPGRADE HYBRID PROGRAM FIKS — PYTHON + RUST

RINGKASAN
- Aplikasi utama, tampilan, aturan bisnis, kalkulasi, dan format hasil tetap memakai kode lama.
- Python menjadi koordinator lokal dan parser file teks kecil.
- Rust menjadi parser file teks besar (CSV/TSV/TXT) mulai ukuran 1 MiB.
- Parsing Excel XLSX tetap memakai pembaca XLSX yang sudah ada agar format nilai dan hasilnya tidak berubah.
- Bila layanan Python atau binary Rust tidak tersedia, aplikasi kembali memakai parser JavaScript lama.

YANG DIPINDAHKAN
1. Jalur pembacaan CSV/TSV/TXT bersama (fitur PLAN PICK/JADWAL/PBRO dan DPD ID DOUBLE).
2. File di bawah 1 MiB diproses oleh Python.
3. File 1 MiB atau lebih diproses oleh Rust bila Rust Engine berhasil dibangun.
4. Seluruh perhitungan setelah data baris dibaca tetap memakai fungsi/aturan aplikasi lama.

CARA MENJALANKAN
1. Ekstrak ZIP Program Fiks ke folder yang bisa ditulis.
2. Pasang Python 3.8 atau lebih baru.
3. (Opsional tetapi diperlukan agar file besar diproses Rust) Pasang Rust melalui rustup, sehingga perintah cargo tersedia.
4. Jalankan RUN_HYBRID.bat.
5. Tutup aplikasi seperti biasa. Layanan Python akan ikut dihentikan.

CATATAN
- Saat pertama kali dijalankan, launcher mencoba membangun Rust Engine dengan Cargo. Proyek Rust ini tidak memakai crate pihak ketiga.
- Jika Cargo tidak tersedia/build gagal, aplikasi tetap berjalan; Python menangani parsing dan parser lama tetap menjadi fallback.
- Menjalankan NPB_NYELL.exe langsung tetap didukung. Dalam mode itu, parser lama dipakai karena layanan hybrid tidak berjalan.
- File XLSX tidak dipaksa pindah ke parser baru. Ini sengaja dilakukan untuk menjaga hasil sheet dan nilai tetap sama.
- Tidak ada perubahan pada logika bisnis DPD (DOUBLE/TIDAK URUT/GESER ID/KOSONG/ROLING), perbandingan JadwalSync, filter PLU, maupun format CSV keluaran.

PENGUJIAN
- Python test: py -3 -m unittest discover -s hybrid\tests
- Build Rust: cd hybrid\rust_engine lalu cargo test
