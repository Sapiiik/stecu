# Roadmap STECU

Target dosen saat ini: **sistem minimal 50% berjalan**. Kerjakan tahap 1–4 dulu.
Centang `[x]` setiap tugas yang selesai dan sudah dites.

## Tahap 1 — Fondasi (≈10%)
- [x] Struktur folder sesuai CLAUDE.md, `.gitignore` untuk `data/`
- [x] `server.py` menyajikan file statis dari `web/`
- [x] `canvas-io.js`: `bacaPixel()` dan `tampilkanPixel()`
- [x] `index.html`: unggah file / kamera → tampil di layar
- [x] `tests/fixtures/`: buat 2–3 gambar KTP dummy (data palsu), salah satunya miring

## Tahap 2 — Akuisisi & Pengolahan (≈15%)
- [x] `matriks.js` (eliminasi Gauss) + tes
- [x] `perspektif.js` (homografi, interpolasi bilinear) + tes
- [x] UI ketuk & geser 4 sudut, tombol Luruskan
- [x] `tingkatkan.js` contrast stretching (opsional di UI)

## Tahap 3 — Kompresi (≈15%)
- [x] `kompresi.js`: YCbCr, subsampling, DCT, kuantisasi, zig-zag, RLE
- [x] Encode/decode `.stecu` + tes round-trip
- [x] PSNR dan tampilan ukuran/rasio di UI, slider kualitas

## Tahap 4 — Distribusi dasar (≈10%)  ← batas 50%
- [x] `POST /api/bagikan` menyimpan .stecu + shares.json, mengembalikan link
- [x] `core_py/stecu_codec.py` + `bmp.py`, tes kecocokan dengan JS
- [x] `GET /api/lihat` mengirim BMP (tanpa watermark dulu), `lihat.html` menampilkannya
- [x] Mode sekali buka & masa berlaku

## Tahap 5 — Keamanan (Sprint 2)
- [x] Font bitmap 5×7, watermark terlihat (JS untuk pratinjau, Python di server)
- [x] LSB sisip & baca + voting + checksum, tes crop 25%
- [x] `POST /api/cek` + `cek.html`

## Tahap 6 — Rapikan (90%)
- [x] Semua kriteria pengujian di SPEC lulus, hasilnya dicatat di `docs/HASIL_UJI.md`
- [x] Tampilan sesuai mockup proposal (3 layar), responsif di HP
- [x] README cara menjalankan, untuk laporan dan HKI
- [x] 10 foto KTP dummy miring dan uji dari awal sampai akhir (`tests/uji_akhir.py`)
- [x] Grayscale opsional dan riwayat pembagian (fitur pendukung di proposal)
