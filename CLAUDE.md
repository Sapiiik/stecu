# STECU — Stempel Terlacak Elektronik untuk Citra Unggahan

Tugas Besar Sistem Multimedia (CBK2CAB3), Telkom University Jakarta, Kelompok 5:
Abdullah Syafiq, Tian Nugraha, Nathan Yustisio H.

Aplikasi web untuk mengamankan foto KTP yang dikirim ke orang lain (kos, panitia,
rental). Foto diluruskan, dikompres ke format sendiri (.stecu), dibagikan lewat link
per penerima, dan diberi watermark terlihat + watermark tersembunyi (LSB) berisi ID
penerima. Kalau foto bocor, halaman "Cek Pembocor" bisa menemukan penerima asalnya.

Spesifikasi lengkap: `docs/SPEC.md`. Rencana kerja: `docs/ROADMAP.md`.

## ATURAN DOSEN (WAJIB, JANGAN DILANGGAR)

1. **Tidak boleh library atau API pihak ketiga.** Tidak ada npm package, tidak ada
   pip package, tidak ada CDN, tidak ada framework (React, Vue, Flask, FastAPI, dll.),
   tidak ada API eksternal. Jangan pernah menjalankan `npm install` atau `pip install`.
2. **Boleh:** HTML/CSS/JavaScript murni di browser, dan standard library Python
   (`http.server`, `json`, `secrets`, `hashlib`, `os`, `time`, dll.).
   Catatan: izin standard library Python belum dikonfirmasi eksplisit oleh dosen;
   tetap pakai, tapi jaga supaya pemakaiannya sedikit dan mudah dijelaskan.
3. **Canvas hanya untuk membaca dan menampilkan pixel.** Dosen meminta batas ini
   terlihat jelas di kode:
   - Semua pemakaian Canvas HANYA di `web/canvas-io.js`, berisi tepat dua fungsi:
     `bacaPixel(sumber)` dan `tampilkanPixel(canvasEl, pixel)`.
   - `drawImage` hanya boleh dengan ukuran asli (tanpa parameter crop/scale).
   - DILARANG: `ctx.filter`, `rotate`, `scale`, `translate`, `transform`,
     `setTransform`, `drawImage` dengan crop/resize, `toBlob`/`toDataURL`
     (itu kompresi bawaan), `imageSmoothing`, `getImageData` di luar canvas-io.js.
   - Semua file di `web/core/` hanya menerima dan mengembalikan array angka /
     objek `{ width, height, data: Uint8ClampedArray }`. Kata `canvas`, `ctx`,
     `document`, `window` tidak boleh muncul di `web/core/`.
4. Semua algoritma multimedia (homografi, interpolasi, DCT, kuantisasi, RLE,
   watermark, LSB, BMP) ditulis sendiri dan harus bisa dijelaskan mahasiswa
   semester 3 saat presentasi. Utamakan kode yang jelas daripada pintar.

## Struktur proyek

```
stecu/
├── server.py              # server HTTP, stdlib Python saja
├── data/                  # file .stecu + shares.json (dibuat otomatis, di-.gitignore)
├── web/
│   ├── index.html         # Ambil & Luruskan → Kompres & Stempel
│   ├── lihat.html         # halaman penerima (buka link)
│   ├── cek.html           # Cek Pembocor
│   ├── style.css
│   ├── app.js             # logika index.html, memanggil canvas-io + core
│   ├── lihat.js           # logika lihat.html
│   ├── cek.js             # logika cek.html
│   ├── canvas-io.js       # ← SATU-SATUNYA batas Canvas
│   └── core/              # algoritma buatan sendiri, tanpa DOM
│       ├── matriks.js     # eliminasi Gauss
│       ├── perspektif.js  # homografi + interpolasi bilinear
│       ├── tingkatkan.js  # grayscale, contrast stretching
│       ├── kompresi.js    # YCbCr, DCT, kuantisasi, zig-zag, RLE, .stecu
│       ├── watermark.js   # font bitmap, alpha blending, LSB
│       └── bmp.js         # tulis/baca BMP 24-bit
├── core_py/               # versi Python dari decode .stecu, watermark, BMP
│   ├── stecu_codec.py     #   (server butuh ini untuk menyisipkan watermark)
│   ├── watermark.py
│   └── bmp.py
└── tests/                 # tes JS (jalankan dengan node) dan Python (unittest)
```

Kode JS di `web/core/` memakai ES modules (`export function ...`) supaya bisa
dites dengan `node` tanpa browser.

## Gaya kode

- Nama fungsi dan komentar dalam Bahasa Indonesia (`bacaPixel`, `hitungHomografi`,
  `kompresStecu`). Variabel matematika boleh pendek (`x`, `y`, `u`, `v`).
- Setiap fungsi algoritma diberi komentar singkat: apa inputnya, apa outputnya,
  dan rumus yang dipakai. Ini dipakai saat presentasi ke dosen.
- Tidak ada kode yang tidak dipakai. Tidak ada fitur di luar SPEC tanpa ditanya.
- Format .stecu dan isi watermark harus SAMA PERSIS antara JS dan Python;
  kalau mengubah salah satu, ubah keduanya dan jalankan tes round-trip.

## Menjalankan

```
python3 server.py            # buka http://localhost:8000
node tests/test_core.mjs     # tes algoritma JS
python3 -m unittest discover tests
```

## Verifikasi setelah setiap perubahan

- Jalankan tes yang relevan.
- Cek batas Canvas: `grep -rnE "canvas|ctx|document|window" web/core/` harus kosong,
  dan `grep -rn "getContext" web/` hanya boleh menemukan `canvas-io.js`.
- Cek tidak ada library: tidak ada `package.json`, `node_modules`, `requirements.txt`,
  tag `<script src="http...">`, atau `import` Python di luar standard library.

## Data uji

Jangan pakai foto KTP asli siapa pun. Gunakan KTP dummy (`tests/fixtures/`),
misalnya gambar buatan sendiri yang meniru tata letak KTP dengan data palsu.
