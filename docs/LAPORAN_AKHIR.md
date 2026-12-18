# Laporan Akhir STECU

**STECU (Stempel Terlacak Elektronik untuk Citra Unggahan): Aplikasi Web Pengaman Foto KTP dengan
Watermark Terlacak**

Tugas Besar Sistem Multimedia (CBK2CAB3), Telkom University Jakarta, 2026/2027 Ganjil.
Kelompok 5: Abdullah Syafiq (103062500186), Tian Nugraha (103062500182), Nathan Yustisio H (103062500127).

Semua angka di laporan ini diambil dari repositori: `docs/HASIL_UJI.md` (pengujian akhir 13 Desember 2026),
`docs/SPEC.md`, kode di `web/`, `core_py/`, `server.py`, dan `tests/`. Semua foto memakai KTP dummy dengan
data palsu.

---

## BAB 1 PENDAHULUAN

### 1.1 Latar Belakang

Foto KTP sekarang diminta hampir di setiap urusan: daftar kos, sewa kendaraan atau kamera, pendaftaran lomba
dan kepanitiaan, sampai pembuatan akun daring. Fotonya biasanya dikirim lewat WhatsApp atau diunggah ke
formulir tanpa tanda apa pun. Setelah terkirim, foto itu tersimpan di HP atau server penerima, dan pemiliknya
tidak tahu lagi foto itu dipakai untuk apa.

Risikonya nyata. Pada Juli 2024 OJK menerima pengaduan konsumen yang NIK, foto KTP, dan foto wajahnya dipakai
orang lain untuk membuka rekening dan pinjaman daring (CNBC Indonesia, 2024; Bisnis.com, 2024). Pada Juni 2021
foto KTP beserta swafoto pemiliknya ditemukan diperjualbelikan di media sosial (CNN Indonesia, 2021a;
Bisnis.com, 2021). Dirjen Dukcapil juga mengingatkan bahwa foto KTP-el dan swafoto dengan KTP-el rentan dijual
kembali (DDTCNews, 2022).

Kominfo menganjurkan agar foto KTP diberi watermark berisi tanggal dan nama penerima (Kompas.com, 2021;
detikNews, 2024). Masalahnya, watermark seperti itu dibuat manual lewat aplikasi edit foto. Tulisannya bisa
dipotong atau ditutup, dan kalau fotonya sudah tersebar, pemilik tetap tidak punya bukti foto itu bocor dari
siapa.

### 1.2 Rumusan Masalah

1. Bagaimana meluruskan foto KTP yang diambil miring supaya rapi seperti hasil pindaian, tanpa library
   pengolah citra?
2. Bagaimana memperkecil ukuran foto dengan format kompresi buatan sendiri, dengan kualitas yang bisa diatur
   dan terukur?
3. Bagaimana membagikan foto lewat link per penerima yang bisa dibatasi waktu atau sekali buka, supaya file
   asli tidak tersebar?
4. Bagaimana memberi setiap penerima salinan yang berbeda, sehingga sumber salinan yang bocor bisa dilacak
   tanpa pernah salah menuduh penerima lain?

### 1.3 Tujuan

1. Membuat aplikasi web yang meluruskan foto KTP dari 4 titik sudut kartu (homografi dan interpolasi
   bilinear).
2. Membuat format file `.stecu` dengan kompresi lossy berbasis DCT, lengkap dengan pengukuran rasio kompresi
   dan PSNR.
3. Membuat server yang membagikan foto lewat link per penerima dengan mode sekali buka, 24 jam, atau 7 hari.
4. Menyisipkan watermark terlihat dan watermark tersembunyi (LSB) berisi ID penerima, serta halaman Cek
   Pembocor untuk membacanya kembali.

### 1.4 Ruang Lingkup dan Ketentuan Dosen

Ketentuan dosen yang menjadi batas pengerjaan:

- Tidak boleh memakai library, framework, CDN, atau API pihak ketiga. Tidak ada npm atau pip package.
- Yang dipakai hanya HTML, CSS, dan JavaScript murni di browser, serta standard library Python di server.
  Izin standard library Python belum dikonfirmasi eksplisit oleh dosen, jadi pemakaiannya dijaga sedikit.
- Canvas hanya boleh dipakai untuk membaca dan menampilkan pixel. Semua pemakaian Canvas dikumpulkan di satu
  file, `web/canvas-io.js`.
- Semua algoritma multimedia (homografi, interpolasi, DCT, kuantisasi, RLE, watermark, LSB, BMP) ditulis
  sendiri.

Di luar cakupan tugas besar ini (sesuai prioritas di proposal): deteksi sudut kartu otomatis, watermark di
domain DCT, akun pengguna, enkripsi file `.stecu`, dan penghapusan otomatis file setelah link kedaluwarsa.
STECU juga tidak dimaksudkan menggantikan verifikasi identitas resmi (e-KYC).

### 1.5 Pembagian Peran

Pembagian di bawah adalah rencana yang tertulis di proposal. Pengujian dan penyusunan laporan dikerjakan
bersama.

| Anggota | Tanggung jawab utama |
|---|---|
| Abdullah Syafiq | Akuisisi dan pengolahan citra (`canvas-io.js`, homografi, interpolasi bilinear, contrast stretching), antarmuka pemilihan 4 sudut |
| Tian Nugraha | Kompresi (YCbCr, DCT, kuantisasi, RLE), format `.stecu`, pengukuran rasio kompresi dan PSNR |
| Nathan Yustisio H | Server dan distribusi link, watermark terlihat dan LSB, halaman Cek Pembocor, koordinasi pengujian |

---

## BAB 2 PERANCANGAN SISTEM

### 2.1 Arsitektur

STECU terdiri dari dua bagian. Browser mengerjakan pengolahan foto milik pengirim, sehingga foto mentah tidak
pernah dikirim ke server. Server hanya menerima file `.stecu` yang sudah lurus dan terkompres, lalu memasang
watermark setiap kali link dibuka.

```mermaid
flowchart LR
    subgraph Browser
        UI[index.html / lihat.html / cek.html<br>app.js, lihat.js, cek.js]
        CIO[canvas-io.js<br>bacaPixel, tampilkanPixel]
        CORE[web/core/<br>matriks, perspektif, tingkatkan,<br>kompresi, watermark, bmp]
        UI --> CIO
        UI --> CORE
    end
    subgraph Server Python
        SRV[server.py<br>http.server]
        CPY[core_py/<br>stecu_codec, watermark, bmp]
        DATA[(data/<br>file .stecu + shares.json)]
        SRV --> CPY
        SRV --> DATA
    end
    UI -- "POST /api/bagikan (.stecu)" --> SRV
    UI -- "GET /api/lihat?t=token" --> SRV
    SRV -- "BMP 24-bit" --> UI
    UI -- "POST /api/cek (BMP)" --> SRV
    UI -- "GET /api/riwayat" --> SRV
```

Versi ASCII:

```
BROWSER                                              SERVER (Python standard library)
+--------------------------------------------+       +-----------------------------------+
| index.html / lihat.html / cek.html         |       | server.py (http.server)           |
|   app.js, lihat.js, cek.js                 |       |   POST /api/bagikan               |
|      |                    |                | HTTP  |   GET  /api/lihat                 |
|      v                    v                |<----->|   POST /api/cek                   |
| canvas-io.js         web/core/             |       |   GET  /api/riwayat               |
| (bacaPixel,          (algoritma, tanpa     |       |      |                            |
|  tampilkanPixel)      Canvas dan DOM)      |       | core_py/ (decode, watermark, BMP) |
+--------------------------------------------+       | data/ (.stecu + shares.json)      |
                                                     +-----------------------------------+
```

Sebagian algoritma ada dalam dua bahasa. Decode `.stecu`, watermark, dan BMP ditulis di JavaScript (untuk
pratinjau dan tes) dan di Python (karena watermark dipasang di server). Tes memastikan hasil keduanya sama
persis (Bab 5.4).

### 2.2 Struktur Folder Final

```
stecu/
├── server.py              # server HTTP, standard library Python saja
├── README.md              # cara menjalankan dan panduan demo
├── data/                  # file .stecu + shares.json (dibuat otomatis, tidak masuk git)
├── web/
│   ├── index.html         # Ambil & Luruskan → Kompres & Stempel → Riwayat
│   ├── lihat.html         # halaman penerima
│   ├── cek.html           # Cek Pembocor
│   ├── style.css
│   ├── app.js, lihat.js, cek.js
│   ├── canvas-io.js       # satu-satunya batas Canvas
│   └── core/              # algoritma buatan sendiri, tanpa DOM
│       ├── matriks.js     # eliminasi Gauss
│       ├── perspektif.js  # homografi + interpolasi bilinear
│       ├── tingkatkan.js  # grayscale, contrast stretching
│       ├── kompresi.js    # YCbCr, DCT, kuantisasi, zig-zag, RLE, .stecu
│       ├── watermark.js   # font bitmap, alpha blending, LSB, CRC-8
│       └── bmp.js         # tulis/baca BMP 24-bit
├── core_py/
│   ├── stecu_codec.py     # decode .stecu
│   ├── watermark.py       # watermark terlihat, LSB, pembacaan LSB
│   └── bmp.py             # tulis/baca BMP 24-bit
├── tests/
│   ├── test_core.mjs      # 46 tes algoritma JS
│   ├── test_bmp.py, test_stecu_codec.py, test_watermark.py,
│   │   test_server.py, test_fixtures.py, test_foto_uji.py   # 83 tes Python
│   ├── buat_ktp_dummy.py, buat_foto_uji.py                 # pembuat KTP dummy
│   ├── ekspor_stecu.mjs, ekspor_watermark.mjs              # pembanding JS untuk tes paritas
│   ├── uji_akhir.py, uji_akhir.mjs                         # uji 10 foto dari awal sampai akhir
│   └── fixtures/          # KTP dummy (foto_uji/ dibuat ulang otomatis, tidak masuk git)
└── docs/
    ├── SPEC.md, ROADMAP.md, PROGRES.md, HASIL_UJI.md, LAPORAN_AKHIR.md
    └── Proposal_STECU_Kelompok5.pdf
```

Kode aplikasi (`web/*.js`, `web/core/*.js`, `core_py/*.py`, `server.py`) berjumlah 2.797 baris.

### 2.3 Aktor dan Use Case

Ada tiga aktor. **Pengirim** adalah pemilik KTP yang membagikan fotonya. **Penerima** adalah pihak yang
membutuhkan foto KTP, misalnya pemilik kos atau panitia. **Pemilik** adalah pengirim yang sama, ketika ia
menemukan fotonya tersebar dan ingin tahu asalnya.

```mermaid
flowchart LR
    P([Pengirim])
    R([Penerima])
    O([Pemilik])
    UC1((UC1 Membuat link aman))
    UC2((UC2 Membuka foto ber-watermark))
    UC3((UC3 Melacak pembocor))
    UC4((Melihat riwayat pembagian))
    P --- UC1
    P --- UC4
    R --- UC2
    O --- UC3
```

```
  Pengirim ----- (UC1 Membuat link aman)          index.html -> POST /api/bagikan
  Pengirim ----- (Melihat riwayat pembagian)      index.html -> GET  /api/riwayat
  Penerima ----- (UC2 Membuka foto ber-watermark) lihat.html -> GET  /api/lihat
  Pemilik  ----- (UC3 Melacak pembocor)           cek.html   -> POST /api/cek
```

### 2.4 Use Case 1: Pengirim Membuat Link Aman

| Bagian | Isi |
|---|---|
| Aktor | Pengirim |
| Halaman dan endpoint | `index.html` (`app.js`) → `POST /api/bagikan` |
| Prasyarat | Server berjalan; pengirim punya foto KTP (kamera atau file) |
| Hasil | Link `/lihat.html?t=<token>` khusus satu penerima, tercatat di riwayat |

**Alur utama**

1. Pengirim mengunggah foto atau memakai kamera (`getUserMedia`). `bacaPixel()` mengubahnya menjadi
   `{width, height, data}` RGBA.
2. Pengirim mengetuk 4 sudut kartu searah jarum jam mulai dari kiri-atas. Titik bisa digeser.
3. Pengirim mengklik **Luruskan Kartu**. `luruskan()` menghasilkan kartu 856×540 pixel.
4. Bila dipilih, `jadikanGrayscale()` lalu `regangkanKontras()` dijalankan. Bawaannya keduanya mati.
5. `kompresStecu()` mengompres kartu dengan kualitas dari slider (1–100, bawaan 50). Halaman menampilkan
   ukuran mentah, ukuran `.stecu`, rasio, dan PSNR. Selama proses tampil tulisan "Memproses…".
6. Pengirim mengisi nama penerima (1–40 karakter: huruf, angka, spasi, `: / . - ,`) dan masa berlaku
   (sekali buka, 24 jam, atau 7 hari). Pratinjau watermark terlihat muncul.
7. Pengirim mengklik **Buat Link Aman**. Browser mengirim file `.stecu` dengan header `X-Penerima` dan
   `X-Berlaku`.
8. Server memeriksa ukuran (maksimal 2 MB), header, ukuran gambar (maksimal 1024×1024), dan mendecode
   `.stecu` sampai selesai. Server lalu membuat ID 32-bit acak yang unik dan token
   `secrets.token_urlsafe(24)`. Yang disimpan hanya `sha256(token)`.
9. Server menjawab `{link, id, berlaku_sampai}`. Link ditampilkan dan riwayat diperbarui.

**Alur galat**

- Urutan titik sudut salah: pesan galat di bawah layar, kartu tidak diluruskan.
- Nama kosong, lebih dari 40 karakter, atau berisi karakter lain: 400.
- File `.stecu` rusak atau gambar terlalu besar: 400. Lebih dari 2 MB: 413. Kiriman berhenti lebih dari
  30 detik: 408.
- Slider digeser saat link sedang dibuat: tombol dikunci, hanya satu permintaan terkirim.

```mermaid
sequenceDiagram
    actor P as Pengirim
    participant B as Browser (app.js + web/core)
    participant S as server.py
    participant D as data/
    P->>B: unggah foto / ambil dari kamera
    B->>B: bacaPixel()
    P->>B: ketuk 4 sudut, klik Luruskan
    B->>B: luruskan() → 856×540
    B->>B: [opsional] jadikanGrayscale(), regangkanKontras()
    B->>B: kompresStecu(q) + hitungPSNR()
    P->>B: nama penerima, masa berlaku, Buat Link Aman
    B->>S: POST /api/bagikan (.stecu, X-Penerima, X-Berlaku)
    S->>S: validasi + decode penuh
    S->>D: simpan .stecu dan {id, penerima, dibuat, berlaku_sampai, sekali, token_hash}
    S-->>B: 200 {link, id, berlaku_sampai}
    B-->>P: tampilkan link + muat ulang riwayat
```

```
Pengirim          Browser (app.js, web/core)                 server.py                  data/
   | foto/kamera ----> bacaPixel()                                |                          |
   | 4 sudut --------> luruskan() -> 856x540                      |                          |
   |                   [grayscale] [kontras]                      |                          |
   | slider q -------> kompresStecu(q), hitungPSNR()              |                          |
   | nama, berlaku --> POST /api/bagikan ------------------------> validasi, decode penuh   |
   |                                                              | id acak, token, sha256 ->|
   | <---------------- {link, id, berlaku_sampai} <---------------|                          |
```

### 2.5 Use Case 2: Penerima Membuka Foto Ber-watermark

| Bagian | Isi |
|---|---|
| Aktor | Penerima |
| Halaman dan endpoint | `lihat.html?t=<token>` (`lihat.js`) → `GET /api/lihat?t=<token>` |
| Prasyarat | Penerima mendapat link dari pengirim |
| Hasil | Foto kartu dengan watermark khusus penerima itu, tampil 1:1 |

**Alur utama**

1. Penerima membuka link. `lihat.js` meminta `GET /api/lihat?t=<token>`.
2. Server menghitung `sha256(token)` dan mencari catatannya, lalu memeriksa masa berlaku dan status sekali
   buka.
3. Server mendecode `.stecu` dengan `decode_stecu()`.
4. Server memasang watermark terlihat `HANYA UNTUK: <PENERIMA> <DD/MM/YY>` (tanggal link dibuat, WIB), lalu
   menyisipkan ID penerima ke LSB kanal biru.
5. Untuk link sekali buka, catatan ditandai `dipakai` tepat sebelum BMP dikirim. Pemeriksaan ulang dilakukan
   di bawah kunci, jadi dua pembukaan bersamaan tidak bisa sama-sama lolos.
6. Server mengirim BMP 24-bit. `lihat.js` membacanya dengan `bacaBmp()` dan menampilkannya lewat
   `tampilkanPixel()`.

**Alur galat**

- Token tidak ada di alamat: 400. Token tidak dikenal: 404.
- Link sekali buka yang sudah dibuka, atau link yang kedaluwarsa: 410, dengan pesan agar meminta link baru.
- File `.stecu` di server rusak: 500.

```mermaid
sequenceDiagram
    actor R as Penerima
    participant B as Browser (lihat.js)
    participant S as server.py
    participant D as data/
    R->>B: buka /lihat.html?t=token
    B->>S: GET /api/lihat?t=token
    S->>D: cari sha256(token)
    alt tidak dikenal
        S-->>B: 404 {galat}
    else kedaluwarsa / sudah dibuka
        S-->>B: 410 {galat}
    else berlaku
        S->>S: decode_stecu()
        S->>S: watermark terlihat + sisipkan LSB(ID)
        S->>D: tandai dipakai (mode sekali)
        S-->>B: 200 image/bmp
        B->>B: bacaBmp() → tampilkanPixel()
        B-->>R: foto bertanda nama penerima
    end
```

```
Penerima      Browser (lihat.js)            server.py                              data/
   | buka link -> GET /api/lihat?t=... ----> sha256(token) ----------------------> cari catatan
   |                                         | tidak dikenal            -> 404
   |                                         | sudah dibuka/kedaluwarsa -> 410
   |                                         | decode .stecu -> teks merah -> LSB(ID)
   |                                         | mode sekali: tandai dipakai ------> simpan
   | <---------- bacaBmp(), tampilkanPixel() <- BMP 24-bit
```

### 2.6 Use Case 3: Pemilik Melacak Pembocor

| Bagian | Isi |
|---|---|
| Aktor | Pemilik (pengirim yang menemukan fotonya tersebar) |
| Halaman dan endpoint | `cek.html` (`cek.js`) → `POST /api/cek` |
| Prasyarat | Foto temuan berupa PNG atau BMP yang belum diubah ukurannya |
| Hasil | Nama penerima dan waktu link dibuat, atau "tidak terbaca" |

**Alur utama**

1. Pemilik mengunggah foto temuan. `bacaPixel()` membacanya, lalu `tulisBmp()` mengubahnya menjadi BMP 24-bit.
2. Browser mengirim BMP ke `POST /api/cek` (maksimal 8 MB). Pengecekan berjalan langsung setelah unggah.
3. Server membaca LSB dengan `baca_lsb()`: voting mayoritas pada 40 posisi bit, menghitung kecocokan, lalu
   mencoba 80 titik awal pola dan mengumpulkan calon ID yang CRC-8-nya benar.
4. `putuskan_id()` menyatakan ID ditemukan hanya bila kecocokan ≥ 0,75 **dan** tepat satu calon ID terdaftar
   di `shares.json`. Link yang sudah kedaluwarsa atau sudah dipakai tetap ikut dicocokkan.
5. Server menjawab `{ditemukan: true, penerima, dibuat}` atau `{ditemukan: false, alasan}`.

**Alur galat**

- File bukan gambar atau bukan BMP yang valid: 400. Lebih dari 8 MB: 413.
- Foto pernah disimpan sebagai JPEG, diperkecil, diputar, atau lebih dari separuhnya rusak: "tidak terbaca".

```mermaid
sequenceDiagram
    actor O as Pemilik
    participant B as Browser (cek.js)
    participant S as server.py
    participant D as data/shares.json
    O->>B: unggah foto temuan (PNG/BMP)
    B->>B: bacaPixel() → tulisBmp()
    B->>S: POST /api/cek (BMP)
    S->>S: baca_bmp() → baca_lsb(): voting, kecocokan, 80 titik awal, CRC-8
    S->>D: cocokkan calon ID
    alt kecocokan ≥ 0,75 dan tepat 1 ID terdaftar
        S-->>B: {ditemukan: true, penerima, dibuat}
        B-->>O: "Asal foto ditemukan: <penerima>"
    else selain itu
        S-->>B: {ditemukan: false, alasan}
        B-->>O: "Tidak terbaca"
    end
```

```
Pemilik     Browser (cek.js)                 server.py                              shares.json
  | foto ---> bacaPixel() -> tulisBmp()       |                                          |
  |           POST /api/cek ----------------> baca_bmp() -> baca_lsb()                   |
  |                                           | voting 40 bit, kecocokan, 80 titik awal  |
  |                                           | calon ID dengan CRC-8 benar ------------>| cocokkan
  |                                           | >= 0,75 dan tepat 1 ID -> ditemukan      |
  | <-------- nama penerima / "tidak terbaca" <- selain itu -> tidak terbaca             |
```

### 2.7 Data yang Disimpan

Server menyimpan file `.stecu` dan `data/shares.json`. Setiap catatan berisi
`{id, file, penerima, dibuat, berlaku_sampai, sekali, dipakai, token_hash}`. Token asli tidak pernah disimpan,
jadi orang yang membaca `shares.json` tidak bisa membuat link. NIK dan isi kartu tidak dibaca server; server
hanya memperlakukan foto sebagai pixel.

`GET /api/riwayat` menampilkan 20 pembagian terakhir dengan status `aktif`, `terpakai`, atau `kedaluwarsa`.
Jawabannya tidak pernah memuat `id`, nama file, `token_hash`, atau link.

---

## BAB 3 JUSTIFIKASI TEKNIS

### 3.1 Kenapa Memakai Stack Ini

**Vanilla HTML, CSS, dan JavaScript.** Ketentuan dosen melarang framework dan library. Selain itu, browser
modern sudah cukup: modul ES (`export function`) memisahkan kode, `fetch` menangani HTTP, dan `getUserMedia`
membuka kamera. Karena `web/core/` ditulis sebagai modul ES tanpa DOM, file yang sama bisa dites langsung
dengan Node tanpa browser.

**Python standard library di server.** `http.server`, `json`, `secrets`, `hashlib`, `os`, dan `time` sudah
cukup untuk server kecil ini. `secrets` memberi token acak yang aman, dan `hashlib` memberi SHA-256 untuk
menyimpan token sebagai hash. Aplikasi tidak perlu instalasi apa pun selain Python 3.10 ke atas.

**Tanpa library pengolah citra.** Tujuan mata kuliah adalah memahami algoritmanya. Kalau homografi, DCT, atau
LSB diserahkan ke library, kelompok tidak bisa menjelaskan atau mengendalikan hasilnya. Contohnya, watermark
LSB harus bit-per-bit sama antara JS dan Python. Ini hanya bisa dijamin bila kedua sisi ditulis sendiri
dengan rumus bilangan bulat yang sama.

**Batas ketat `web/canvas-io.js`.** Canvas punya fungsi yang diam-diam mengolah gambar: `drawImage` bisa
memotong dan mengubah ukuran, `ctx.filter` bisa mengubah kontras, dan `toBlob`/`toDataURL` adalah kompresi
bawaan. Bila fungsi seperti itu dipakai, tidak jelas lagi mana kerja kelompok dan mana kerja browser. Karena
itu Canvas hanya dipakai di satu file berisi dua fungsi:

- `bacaPixel(sumber)`: menggambar gambar atau frame video **pada ukuran asli**, lalu mengambil pixel RGBA.
- `tampilkanPixel(canvasEl, pixel)`: menaruh array pixel ke layar.

Semua file di `web/core/` hanya menerima dan mengembalikan `{width, height, data: Uint8ClampedArray}`. Kata
`canvas`, `ctx`, `document`, dan `window` tidak boleh muncul di sana. Batas ini dicek otomatis oleh
`cek-stecu` (Bab 5.1).

### 3.2 Kenapa Memakai Ekstensi Ini

**`.stecu` untuk penyimpanan.** Kartu 856×540 dalam bentuk mentah berukuran 856 × 540 × 3 = 1.386.720 byte.
Di kualitas 50, file `.stecu` rata-rata 113,8 KB (rasio 12,0 : 1) dengan PSNR 34,84 dB, dan teks kartu masih
terbaca. Ukuran ini menghemat penyimpanan di server dan kuota pengirim.

Format JPEG standar tidak dipakai karena encoder JPEG lengkap (Huffman, marker, JFIF) jauh lebih rumit, dan
encoder bawaan browser (`toBlob`) dilarang. `.stecu` memakai tahapan dasar JPEG (YCbCr, DCT, kuantisasi,
zig-zag, RLE) tetapi dengan format sendiri yang sederhana:

| Offset | Ukuran | Isi |
|---|---|---|
| 0 | 5 | ASCII `STECU` |
| 5 | 1 | versi = 1 |
| 6 | 2 | lebar (uint16) |
| 8 | 2 | tinggi (uint16) |
| 10 | 1 | kualitas (1–100) |
| 11 | 4 | panjang data Y (uint32) |
| 15 | 4 | panjang data Cb (uint32) |
| 19 | 4 | panjang data Cr (uint32) |
| 23 | … | data Y, lalu Cb, lalu Cr |

Panjang tiap kanal disimpan supaya server bisa menolak file yang terpotong atau rusak sebelum disimpan.

**BMP 24-bit untuk pengiriman ke penerima.** Watermark LSB hanya mengubah bit terakhir kanal biru. Kompresi
lossy seperti JPEG membulatkan nilai pixel, jadi bit itu hilang. Pengujian menunjukkan ID tidak terbaca pada
500 dari 500 gambar yang disimpan ulang sebagai JPEG, bahkan di kualitas 100 (Bab 5.5). BMP 24-bit tidak
dikompresi, sehingga setiap bit sampai ke penerima persis seperti yang disisipkan server. Strukturnya juga
mudah ditulis sendiri: header 14 byte, `BITMAPINFOHEADER` 40 byte, urutan BGR, baris dari bawah ke atas, dan
padding tiap baris ke kelipatan 4 byte.

PNG juga lossless, tetapi menulis PNG sendiri butuh kompresi DEFLATE dan CRC-32. Di sisi pemilik, PNG tetap
diterima sebagai foto temuan karena dibaca oleh browser lewat `bacaPixel()` lalu diubah ke BMP.

### 3.3 Kenapa Memerlukan Pemrosesan Gambar

**Koreksi perspektif (homografi).** Foto KTP dari tangan hampir selalu miring. Homografi 3×3 memetakan 4
sudut kartu di foto ke persegi panjang 856×540 (rasio KTP 85,6 × 54 mm). Selain membuat foto rapi, ukuran
yang selalu sama membuat watermark punya tata letak tetap, dan background di luar kartu ikut terbuang.

**Grayscale dan contrast stretching (opsional).** Grayscale membuat file lebih kecil dan PSNR lebih tinggi
(foto_01: 117,1 KB dan 37,87 dB, dibanding 123,9 KB dan 33,95 dB tanpa opsi). Contrast stretching membantu
foto yang redup atau pucat. Keduanya dibuat opsional dan bawaannya mati, karena pada foto gelap kontras ikut
memperkuat derau (foto_08 menjadi 306,9 KB).

**Watermark terlihat (efek jera).** Teks `HANYA UNTUK: <PENERIMA> <DD/MM/YY>` diulang miring menutupi seluruh
kartu, sehingga tidak bisa dihilangkan dengan memotong satu bagian. Tulisan ini memberi tahu siapa pun yang
melihat salinannya bahwa foto itu bukan untuk mereka, sesuai anjuran Kominfo. Watermark terlihat tetap
terbaca walaupun foto dikirim lewat WhatsApp atau disimpan sebagai JPEG, jadi inilah perlindungan utama.

**Watermark tak terlihat LSB `(x + 7·y) mod 80` + CRC-8.** Lapisan ini menjawab pertanyaan "salinan ini
berasal dari link siapa". Alasan setiap pilihannya:

- **Posisi bit dihitung dari `(x + 7·y) mod 80`.** Rumusnya tidak bergantung pada lebar gambar. Kalau gambar
  dipotong dari sisi mana pun, polanya hanya bergeser, dan geserannya sama di seluruh gambar. Pembaca cukup
  mencoba 80 titik awal. Ini yang membuat ID tetap terbaca pada potongan sekecil 30×30 pixel.
- **Pola 80 bit = payload 40 bit lalu kebalikannya.** Setelah JPEG, area polos punya LSB yang sama semua.
  Tanpa pembalikan, area polos bisa "sepakat" pada bit yang salah. Dengan pembalikan, suaranya saling
  meniadakan sehingga kecocokan mendekati 0,5.
- **CRC-8 (SAE-J1850), bukan XOR.** Dengan checksum XOR keempat byte, bila satu titik awal lolos maka semua
  geserannya ikut lolos. CRC-8 tidak punya sifat itu. CRC-8 pun masih bisa meloloskan geseran yang salah
  (sekitar 26% ID), jadi setiap calon ID tetap dicocokkan ke `shares.json`.
- **Ambang kecocokan 0,75 dan tepat satu calon.** Kecocokan ≈ 1 − kerusakan/2, jadi 0,75 berarti kira-kira
  separuh gambar masih utuh. Salah menuduh penerima jauh lebih buruk daripada melaporkan "tidak terbaca".
  Hasilnya, tidak ada satu pun ID salah di seluruh pengujian, termasuk 500 gambar JPEG yang kecocokan
  tertingginya hanya 0,527.

---

## BAB 4 IMPLEMENTASI

### 4.1 Modul 1: Akuisisi dan Pengolahan

File: `web/canvas-io.js`, `web/core/matriks.js`, `web/core/perspektif.js`, `web/core/tingkatkan.js`.

- **Akuisisi.** Foto diambil dari file (`<input type="file">`) atau kamera (`getUserMedia`, kamera belakang
  bila ada). `bacaPixel()` mengambil pixel RGBA pada ukuran asli.
- **`selesaikanSPL(A, b)`.** Eliminasi Gauss dengan partial pivoting untuk sistem 8×8.
- **`hitungHomografi(titikAsal, titikTujuan)`.** Setiap pasangan (x, y) → (u, v) memberi dua persamaan:
  `[x y 1 0 0 0 −u·x −u·y] = u` dan `[0 0 0 x y 1 −v·x −v·y] = v`. Empat pasangan memberi 8 persamaan
  dengan h33 = 1.
- **`luruskan(pixel, sudut, 856, 540)`.** Homografi dihitung dari persegi tujuan ke sudut asal (inverse
  mapping). Untuk setiap pixel tujuan, posisinya di foto asli dicari, lalu warnanya diambil dengan
  interpolasi bilinear dari 4 tetangga. Cara ini tidak meninggalkan lubang.
- **`jadikanGrayscale(pixel)`.** R = G = B = pembulatan `0,299R + 0,587G + 0,114B`.
- **`regangkanKontras(pixel, 1, 99)`.** Histogram luminance, ambil persentil 1 dan 99, lalu petakan linear
  ke 0–255. Bila kedua opsi dipilih, grayscale dijalankan lebih dulu.

### 4.2 Modul 2: Kompresi

File: `web/core/kompresi.js` (encoder dan decoder), `core_py/stecu_codec.py` (decoder).

1. RGB → YCbCr (rumus JFIF): `Y = 0,299R + 0,587G + 0,114B`, `Cb = 128 − 0,168736R − 0,331264G + 0,5B`,
   `Cr = 128 + 0,5R − 0,418688G − 0,081312B`.
2. Subsampling 4:2:0 untuk Cb dan Cr (rata-rata blok 2×2).
3. Padding tiap kanal ke kelipatan 8 dengan mengulang pixel tepi, lalu geser −128.
4. DCT 2D 8×8 (`dct8x8`) dengan tabel cosinus yang dihitung sekali.
5. Kuantisasi dengan tabel standar JPEG Annex K, diskalakan cara IJG:
   `skala = q < 50 ? floor(5000/q) : 200 − 2q`, `T = clamp(floor((Tstd·skala + 50)/100), 1, 255)`.
6. Zig-zag scan 64 koefisien.
7. RLE (`kodekanBlok`): DC disimpan sebagai selisih dari blok sebelumnya, AC sebagai pasangan
   (jumlahNol, nilai), diakhiri EOB (0,0). Pasangan (k > 0, 0) dianggap file rusak.

`hitungPSNR(a, b)` menghitung `10·log10(255² / MSE)`. PSNR di halaman utama dihitung terhadap kartu sebelum
dikompres dan sebelum watermark.

### 4.3 Modul 3: Distribusi

File: `server.py`. Server memakai `http.server` dan hanya mendengarkan `localhost` (port 8000).

| Endpoint | Fungsi | Jawaban |
|---|---|---|
| `GET /`, file statis di `web/` | sajikan halaman | file |
| `POST /api/bagikan` | simpan `.stecu`, buat ID dan token | `{link, id, berlaku_sampai}`; 400/408/413 |
| `GET /api/lihat?t=<token>` | cek token, decode, pasang watermark | `image/bmp`; 400/404/410/500 |
| `POST /api/cek` | baca ID dari LSB foto temuan | `{ditemukan, penerima, dibuat}` atau `{ditemukan: false, alasan}`; 400/408/413 |
| `GET /api/riwayat` | 20 pembagian terakhir | `[{penerima, dibuat, berlaku_sampai, sekali, status}]` |

Aturan tambahan: masa berlaku `sekali` juga dibatasi 7 hari, kiriman yang berhenti lebih dari 30 detik
dijawab 408, dan `Content-Length` yang tidak valid dijawab 400.

### 4.4 Modul 4: Keamanan (Watermark)

File: `web/core/watermark.js`, `core_py/watermark.py`.

**Watermark terlihat**

- Font bitmap 5×7 buatan sendiri untuk A–Z, 0–9, spasi, dan `: / . - ,`. Huruf kecil diubah ke kapital.
- `skala = max(1, floor(lebar/285))`, jadi 3 untuk kartu 856 pixel (tinggi huruf 21 pixel).
- Satu huruf memakai 6 kolom, satu baris teks 16 baris font, dan setiap baris digeser 24 kolom sehingga
  teksnya miring.
- Alpha blending dengan bilangan bulat supaya JS dan Python sama persis:
  `hasil = floor((35·warna + 65·asli + 50) / 100)`, warna merah stempel (180, 42, 34), setara α = 0,35.
- Tanggal = tanggal link dibuat, selalu WIB (UTC+7).

**Watermark LSB**

1. Payload 40 bit = ID 32 bit + CRC-8 (polinom `0x1D`, nilai awal `0xFF`, hasil di-XOR `0xFF`). Angka uji:
   CRC-8 dari teks `123456789` = `0x4B`.
2. Pola 80 bit = payload, lalu payload yang dibalik.
3. Untuk pixel (x, y): `biru = (biru & 254) | pola[(x + 7·y) mod 80]`. LSB disisipkan setelah watermark
   terlihat.

**Pembacaan LSB (`baca_lsb`, `putuskan_id`)**

1. Hitung `k = (x + 7·y) mod 80`. Bila `k ≥ 40`, balik bit-nya. Masukkan sebagai suara untuk posisi `k mod 40`.
2. Voting mayoritas di setiap posisi. Kecocokan diambil dari posisi yang paling lemah.
3. Susun ulang pola 80 bit, coba 80 titik awal, dan kumpulkan ID yang CRC-8-nya benar.
4. Ditemukan hanya bila kecocokan ≥ 0,75 dan tepat satu calon ID terdaftar.

### 4.5 BMP 24-bit

`tulisBmp`/`bacaBmp` (JS) dan `tulis_bmp`/`baca_bmp` (Python) menulis dan membaca header 14 byte,
`BITMAPINFOHEADER` 40 byte, urutan BGR, baris dari bawah ke atas, dan padding baris ke kelipatan 4 byte.

### 4.6 Antarmuka

Tiga halaman memakai tema kertas, tinta, dan stempel yang sama.

- **`index.html`** menggabungkan layar Ambil & Luruskan dan Kompres & Stempel. Isinya: unggah atau kamera,
  4 titik sudut, opsi abu-abu dan kontras, slider kualitas dengan ukuran/rasio/PSNR, form penerima, link
  hasil, dan tabel riwayat. Di HP, tiap baris riwayat menjadi kartu.
- **`lihat.html`** menampilkan foto untuk penerima pada ukuran asli (1:1), supaya LSB tetap utuh bila
  disimpan.
- **`cek.html`** menerima foto temuan dan langsung menampilkan hasil: asal foto ditemukan atau tidak terbaca.
- Pesan galat dan status tampil di lembar kecil di bawah layar, sehingga selalu terlihat. Saat proses berat
  berjalan, tampil tulisan "Memproses…".

Rancangan ini sedikit berbeda dari mockup proposal (Bab 5.7).

### 4.7 Paritas JavaScript dan Python

Decode `.stecu`, watermark terlihat, LSB, dan BMP ada di dua bahasa. Semua pembagian ditulis dengan bilangan
bulat yang sama di kedua sisi (misalnya `5000 // q` di Python untuk `floor(5000/q)` di JS). `ekspor_stecu.mjs`
dan `ekspor_watermark.mjs` menghasilkan keluaran JS yang dibandingkan tes Python byte per byte.

---

## BAB 5 PENGUJIAN

Pengujian akhir dilakukan 13 Desember 2026 pada Intel Core i5-1135G7, RAM 16 GB, Windows 11, Node v24.19.0,
Python 3.11.9, dan Google Chrome. 1 KB = 1024 byte.

### 5.1 Tes Otomatis dan Cek Aturan Dosen

Skill `cek-stecu` menjalankan semua tes dan pemeriksaan aturan dosen. Hasil terakhir: **SEMUA LULUS**.

| Pemeriksaan | Hasil |
|---|---|
| Tes JS (`node tests/test_core.mjs`) | 46 tes lulus |
| Tes Python (`python -m unittest discover tests`) | 83 tes lulus |
| `web/core/` tanpa Canvas dan DOM | Lulus |
| Canvas hanya di `canvas-io.js` | Lulus |
| `canvas-io.js` berisi tepat dua fungsi | Lulus |
| Tanpa API Canvas terlarang | Lulus |
| `drawImage` tanpa crop dan resize | Lulus |
| Tanpa sumber dari luar | Lulus |
| Tanpa paket npm/pip | Lulus |
| Import Python hanya standard library | Lulus |

### 5.2 Ringkasan terhadap Kriteria Proposal

| Fitur | Kriteria | Hasil | Status |
|---|---|---|---|
| Koreksi perspektif | Tepi lurus dan teks terbaca pada 10 foto miring | 10 dari 10, selisih 2,1–3,6 dari 255 | Lulus |
| Kompresi | Rasio dan PSNR tercatat di q=30/50/80, teks terbaca di q=50 | q=50: 113,8 KB, 12,0 : 1, 34,84 dB | Lulus |
| Ukuran file | < 200 KB di q=50 tanpa opsi kontras | Terbesar 125,3 KB | Lulus |
| Encode/decode | Ukuran gambar dan header selalu benar | 10 putaran × 10 foto benar | Lulus |
| Paritas JS–Python | Selisih paling banyak 1 | 0 dari 41.601.600 nilai berbeda | Lulus |
| Link | Sekali buka dan kedaluwarsa ditolak | 50 dari 50 pembukaan kedua ditolak | Lulus |
| Watermark LSB | Terbaca dari gambar utuh dan dipotong 25% | 150 dari 150 | Lulus |
| LSB setelah JPEG | "Tidak terbaca", bukan ID salah | 500 dari 500 | Lulus |
| Batas Canvas | Tidak ada Canvas di luar `canvas-io.js` | Kosong | Lulus |

### 5.3 Uji 10 Foto KTP Dummy

Sepuluh foto miring dibuat oleh `tests/buat_foto_uji.py` dengan sudut, pencahayaan, dan ukuran berbeda.
Hasilnya selalu sama setiap dibuat ulang. Alur yang diuji sama dengan aplikasi: foto miring, `luruskan()`,
`kompresStecu()`, `POST /api/bagikan`, `GET /api/lihat`, lalu `POST /api/cek` ke server sungguhan
(`tests/uji_akhir.py`).

| Foto | Ukuran | Variasi | Selisih kartu | Selisih tepi 8 px |
|---|---|---|---|---|
| foto_01 | 1000×750 | sisi kanan menjauh 30°, cahaya normal | 2,85 | 3,19 |
| foto_02 | 1280×960 | sisi kiri menjauh 30°, redup | 2,67 | 2,55 |
| foto_03 | 1600×1200 | sisi atas menjauh 35°, terlalu terang | 2,10 | 2,52 |
| foto_04 | 800×600 | sisi bawah menjauh 35°, kontras rendah | 2,48 | 3,54 |
| foto_05 | 1200×900 | diputar +12°, gradasi bayangan | 2,64 | 2,55 |
| foto_06 | 1024×768 | diputar −20°, rona hangat | 3,35 | 3,27 |
| foto_07 | 900×1200 | potret, kanan dan atas menjauh 20°, diputar +8° | 3,20 | 3,67 |
| foto_08 | 640×480 | kecil, kiri dan atas menjauh 15°, sangat redup | 2,75 | 3,77 |
| foto_09 | 1600×1200 | ekstrem: kanan menjauh 48°, bawah 25°, diputar +15° | 2,28 | 2,36 |
| foto_10 | 1280×720 | kiri menjauh 25°, bawah 20°, diputar −9°, berbayang | 3,62 | 3,36 |

Selisih adalah rata-rata beda R, G, B (skala 0–255) antara hasil `luruskan()` dan kartu lurus pembanding.
Batas lulus < 6 menangkap kesalahan besar, tetapi tidak semua kesalahan kecil: pada geseran satu sudut 0,5%
lebar foto ke satu arah, 49 dari 160 percobaan masih di bawah 6. Karena itu kelurusan tepi dan keterbacaan
teks juga dinilai dengan mata.

**Kompresi, rata-rata (terkecil–terbesar)**

| q | Ukuran (KB) | Rasio | PSNR (dB) | < 200 KB |
|---|---|---|---|---|
| 30 | 95,2 (79,7–105,3) | 14,4 (12,9–17,0) | 33,50 (31,67–36,98) | 10 dari 10 |
| 50 | 113,8 (97,2–125,3) | 12,0 (10,8–13,9) | 34,84 (32,67–38,06) | 10 dari 10 |
| 80 | 188,9 (166,0–230,2) | 7,2 (5,9–8,2) | 37,00 (34,92–39,74) | 8 dari 10 |

Ukuran mentah setiap kartu 1.386.720 byte. Di q=80, foto_06 (214,2 KB) dan foto_10 (230,2 KB) melewati
200 KB. Tanpa opsi kontras, q ≤ 76 selalu di bawah 200 KB pada foto uji ini.

**Opsi grayscale dan kontras di q=50 (ukuran KB / PSNR dB), contoh tiga foto**

| Foto | Tanpa opsi | Kontras | Grayscale | Grayscale + kontras |
|---|---|---|---|---|
| foto_01 | 123,9 / 33,95 | 140,5 / 32,82 | 117,1 / 37,87 | 132,7 / 37,30 |
| foto_04 | 101,8 / 38,06 | 223,4 / 30,26 | 99,7 / 41,60 | 236,0 / 34,59 |
| foto_08 | 100,4 / 37,79 | 306,9 / 27,43 | 99,4 / 41,58 | 303,6 / 33,20 |

Tabel lengkap untuk 10 foto ada di `docs/HASIL_UJI.md` bagian 4.

**Kompres dan dekompres berulang.** Sepuluh putaran di q=50 pada 10 foto selalu menghasilkan ukuran gambar dan
header yang benar. PSNR hampir tidak berubah, kecuali foto_03 yang turun dari 34,79 ke 33,06 dB karena warna
yang mentok di 255 terpotong lagi di setiap putaran.

**Waktu proses (median).** `luruskan()` 27–52 ms, kompres q=50 53–85 ms, dan dekompres 48–86 ms di Node.
Membuka link (decode + watermark di server) 1,48–1,54 detik, dan Cek Pembocor 0,10–0,12 detik. Pada
pengujian lain di laptop yang sama, membuka link makan 1,55–3,16 detik, jadi waktunya bergantung pada beban
laptop.

### 5.4 Paritas JavaScript dan Python

| Yang dibandingkan | Kasus | Nilai berbeda |
|---|---|---|
| Decode `.stecu` | 30 file dari foto uji (q=30/50/80) | 0 dari 41.601.600 |
| Decode `.stecu` | 8 kasus: q1–q100, ukuran ganjil, 1×1 | 0 |
| Watermark terlihat, LSB, BMP | 7 kasus: ukuran ganjil, ID 0, `0x80000000`, `0xFFFFFFFF`, dekat tengah malam WIB | 0 dari 3.912.684 byte |
| Hasil baca LSB | gambar utuh, potongan, tanpa watermark | 0 |

### 5.5 Ketahanan Watermark (Potong, Timpa, JPEG)

Setiap foto dibagikan ke 5 penerima, jadi ada 50 penerima terdaftar saat foto dicek.

| Perlakuan | Percobaan | ID benar | Tidak terbaca | ID salah |
|---|---|---|---|---|
| Utuh | 30 | 30 | 0 | 0 |
| Potong 25% atas / bawah / kiri / kanan | 4 × 30 | 120 | 0 | 0 |
| Potong acak, sisa 428×270 | 30 | 30 | 0 | 0 |
| Potong acak, sisa 100×60 | 30 | 30 | 0 | 0 |
| Potong acak, sisa 30×30 | 30 | 30 | 0 | 0 |
| Tertimpa 20% | 30 | 30 | 0 | 0 |
| Tertimpa 40% | 30 | 30 | 0 | 0 |
| Tertimpa 60% | 30 | 0 | 30 | 0 |
| Tanpa LSB (hanya teks merah) | 30 | 0 | 30 | 0 |
| Utuh, q=30 dan q=80 | 2 × 10 | 20 | 0 | 0 |

Hasil "tidak terbaca" pada gambar yang tertimpa 60% sesuai rancangan, karena ambang 0,75 membutuhkan kira-kira
separuh gambar masih utuh.

**Disimpan ulang sebagai JPEG.** Gambar dari 50 penerima (1.050 ID terdaftar) disimpan ulang dengan encoder
JPEG bawaan Windows di kualitas 50, 75, 90, 95, dan 100, utuh maupun dipotong 600×400. Hasilnya 500 dari 500
"tidak terbaca", 0 ID salah, dengan kecocokan tertinggi 0,527. Tabel ini dibuat dengan skrip terpisah di
luar repositori. Di repositori hanya ada satu contoh hasil JPEG untuk tes otomatis
(`tests/fixtures/ktp_watermark_jpeg90.bmp`).

Di seluruh pengujian tidak pernah ada penerima yang salah disebut.

### 5.6 Uji Link dan Uji di Chrome

Pembukaan kedua link sekali buka ditolak 50 dari 50. Link kedaluwarsa ditolak pada tes otomatis dengan waktu
yang disimulasikan.

Uji manual di Chrome dengan server sungguhan (lebar HP diuji dengan bingkai 360 pixel, bukan HP sungguhan):

| Yang diuji | Hasil |
|---|---|
| Luruskan foto_09, buat link untuk beberapa penerima | Berhasil |
| Urutan titik salah | Pesan galat tampil di bawah layar dan selalu terlihat |
| Tulisan "Memproses…" | Tampil sebelum gambar selesai diproses |
| Opsi abu-abu dan kontras | Ukuran dan PSNR berubah, kembali sama saat opsi dimatikan |
| Slider digeser saat link sedang dibuat | Hanya satu permintaan terkirim |
| Dua foto dipilih berurutan cepat | Foto yang dipilih terakhir yang tampil |
| Link sekali buka | Pembukaan kedua ditolak, riwayat menampilkan "Sudah dibuka" |
| Salinan Panitia Lomba bocor (PNG utuh, potong 25% tiap sisi, potongan 123×77) | Semua menunjuk Panitia Lomba |
| Foto temuan JPEG atau diperkecil 70% | "Tidak terbaca" |
| File rusak, gambar terlalu besar, server mati | Pesan galat masing-masing |
| Ukuran tampil di halaman penerima | 1:1 pada jendela 1280×600 sampai 1920×950 |
| Lebar 360 pixel, nama 40 huruf tanpa spasi | Tidak ada yang meluber |

### 5.7 Perbedaan dengan Proposal

| Proposal | Yang dibuat | Alasan |
|---|---|---|
| Header `.stecu` 6 byte setelah penanda | Header 18 byte setelah penanda | Panjang data Y, Cb, Cr dibutuhkan untuk menolak file rusak |
| Teks "Hanya untuk: [penerima], [tanggal]" | `HANYA UNTUK: <PENERIMA> <DD/MM/YY>` | Font bitmap hanya punya huruf kapital |
| Hasil Cek Pembocor menampilkan ID dan keutuhan | Menampilkan penerima dan waktu link dibuat | ID adalah data internal |
| Riwayat pembagian per pengguna | Satu riwayat untuk seluruh server | Tidak ada akun; akun di luar cakupan |
| Kontras selalu diperbaiki | Opsi, bawaannya mati | Pada foto gelap kontras memperbesar derau dan ukuran |
| Mockup tiga layar dengan tombol "Baca Watermark" | Layar 1 dan 2 digabung; foto temuan langsung diperiksa | Langkahnya lebih sedikit |
| Enkripsi dan penghapusan otomatis "jika waktunya cukup" | Belum dibuat | Lihat Bab 6.1 |

---

## BAB 6 BATASAN DAN PENUTUP

### 6.1 Batasan yang Diketahui

**Watermark tersembunyi**

- Hilang bila foto disimpan sebagai JPEG, dikirim lewat WhatsApp, diubah ukurannya, atau diputar. Hasilnya
  "tidak terbaca", bukan ID salah. Watermark terlihat tetap terbaca.
- Tangkapan layar hanya bisa dilacak bila foto tampil 1:1. Di Chrome dengan skala 100%, kartu tampil ukuran
  asli pada jendela selebar 1280 pixel atau lebih. Pada skala tampilan Windows 125% atau 150%, gambar
  diperbesar sehingga LSB diperkirakan rusak; kondisi ini belum diuji langsung. Zoom browser selain 100%
  berdampak sama.
- Layar HP memperkecil gambar. Di lebar 360 pixel kartu tampil sekitar 265×167, jadi tangkapan layar dari HP
  tidak bisa dilacak.
- Kartu harus mengisi kira-kira setengah gambar atau lebih. Tangkapan layar penuh perlu dipotong dulu.
- Penerima tetap bisa memotret layar dengan kamera lain. Hasil Cek Pembocor menunjukkan asal salinan, bukan
  bukti siapa yang menyebarkannya.

**Foto dan kompresi**

- Opsi kontras pada foto gelap atau pucat bisa membuat file melewati 200 KB di q=50 (foto_04: 223 KB,
  foto_08: 307 KB).
- Pada foto yang sangat gelap atau pucat, tulisan merah bisa menutupi sebagian angka NIK di gambar penerima.
- Foto uji dibuat dengan program, dan sudutnya diambil dari data, bukan ketukan tangan. Foto kamera
  sungguhan yang buram atau memantulkan cahaya belum diuji.

**Server**

- Hanya bisa dibuka di laptop yang menjalankannya, karena server memakai alamat `localhost`.
- Tidak ada akun, jadi siapa pun yang memakai laptop itu bisa melihat riwayat.
- File `.stecu` di `data/` belum dienkripsi dan tidak dihapus otomatis setelah link kedaluwarsa.

**Belum diuji:** pengambilan foto lewat kamera, HP sungguhan, browser selain Chrome, pembaca layar, dan
Python 3.10 (yang diuji hanya 3.11.9).

### 6.2 Kesimpulan

1. Koreksi perspektif dengan homografi dan interpolasi bilinear buatan sendiri meluruskan 10 dari 10 foto
   dummy miring, termasuk yang miring 48° dan diputar 15°.
2. Format `.stecu` menghasilkan file rata-rata 113,8 KB di q=50 (rasio 12,0 : 1, PSNR 34,84 dB) dengan teks
   tetap terbaca, dan decoder Python menghasilkan pixel yang identik dengan decoder JS.
3. Link per penerima bekerja sesuai rancangan: token hanya disimpan sebagai hash, link sekali buka ditolak
   pada pembukaan kedua, dan link kedaluwarsa ditolak.
4. Watermark LSB terbaca dari gambar utuh, potongan dari sisi mana pun, sampai potongan 30×30 pixel. Pada
   gambar yang rusak (JPEG, tertimpa 60%) hasilnya "tidak terbaca". Tidak ada penerima yang salah disebut di
   seluruh pengujian.
5. Seluruh aplikasi berjalan tanpa library pihak ketiga, dan Canvas hanya dipakai di `web/canvas-io.js`.

### 6.3 Saran

- Enkripsi file `.stecu` di server dan penghapusan otomatis setelah link kedaluwarsa.
- Watermark di domain DCT supaya ID tetap terbaca setelah kompresi ulang JPEG.
- Deteksi sudut kartu otomatis.
- Server yang bisa diakses dari perangkat lain (bukan hanya `localhost`), dengan HTTPS.
- Uji pada HP dan kamera sungguhan, serta kuesioner pengguna seperti direncanakan di proposal.

---

## DAFTAR PUSTAKA

Bisnis.com. (2019, 6 Agustus). *Bandar data ilegal bobol fintech lending*.
https://finansial.bisnis.com/read/20190806/89/1132988/bandar-data-ilegal-bobol-fintech-lending

Bisnis.com. (2021, 28 Juni). *Awas! Jangan sembarang kirim swafoto KTP, ini bahayanya*.
https://teknologi.bisnis.com/read/20210628/84/1411041/awas-jangan-sembarang-kirim-swafoto-ktp-ini-bahayanya

Bisnis.com. (2024, 9 Juli). *OJK: NIK, KTP hingga foto wajah bisa disalahgunakan untuk utang pinjol*.
https://finansial.bisnis.com/read/20240709/563/1780588/ojk-nik-ktp-hingga-foto-wajah-bisa-disalahgunakan-untuk-utang-pinjol

CNBC Indonesia. (2024, 31 Juli). *Waspada, data KTP & foto wajah bisa dicuri buat buka rekening pinjol*.
https://www.cnbcindonesia.com/market/20240731081555-17-559072/waspada-data-ktp-foto-wajah-bisa-dicuri-buat-buka-rekening-pinjol

CNN Indonesia. (2021a, 26 Juni). *Kominfo-polisi turun tangan ungkap jual beli foto selfie KTP*.
https://www.cnnindonesia.com/teknologi/20210626085012-185-659651/kominfo-polisi-turun-tangan-ungkap-jual-beli-foto-selfie-ktp

CNN Indonesia. (2021b, 18 Oktober). *Cara agar foto eKTP tidak disalahgunakan*.
https://www.cnnindonesia.com/teknologi/20211014125330-185-707721/cara-agar-foto-ektp-tidak-disalahgunakan

Cox, I. J., Miller, M. L., Bloom, J. A., Fridrich, J., & Kalker, T. (2008). *Digital watermarking and
steganography* (2nd ed.). Morgan Kaufmann.

DDTCNews. (2022, 18 Januari). *Heboh NFT selfie KTP dijual jutaan, Dirjen Dukcapil ingatkan bahayanya*.
https://news.ddtc.co.id/berita/nasional/36198/heboh-nft-selfie-ktp-dijual-jutaan-dirjen-dukcapil-ingatkan-bahayanya

detikNews. (2024, 13 Juli). *Takut data disalahgunakan? Ini cara buat watermark di KTP*.
https://news.detik.com/berita/d-7437446/takut-data-disalahgunakan-ini-cara-buat-watermark-di-ktp

Gonzalez, R. C., & Woods, R. E. (2018). *Digital image processing* (4th ed.). Pearson.

[PERLU DICEK] Hamilton, E. (1992). *JPEG file interchange format, version 1.02*. C-Cube Microsystems.

Hartley, R., & Zisserman, A. (2004). *Multiple view geometry in computer vision* (2nd ed.). Cambridge
University Press.

[PERLU DICEK] International Telecommunication Union. (1992). *Recommendation T.81: Information technology,
digital compression and coding of continuous-tone still images, requirements and guidelines*. ITU-T.

Kompas.com. (2021, 15 September). *Watermark KTP elektronik untuk cegah penyalahgunaan data*.
https://www.kompas.com/tren/copy/2021/09/15/094247065/twitter.com

[PERLU DICEK] Microsoft. (t.t.). *BITMAPINFOHEADER structure (wingdi.h)*. Microsoft Learn.
https://learn.microsoft.com/en-us/windows/win32/api/wingdi/ns-wingdi-bitmapinfoheader

[PERLU DICEK] Python Software Foundation. (t.t.). *http.server: HTTP servers*. Python 3 documentation.
https://docs.python.org/3/library/http.server.html

Republik Indonesia. (2022). *Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi*. Lembaran
Negara Republik Indonesia Tahun 2022 Nomor 196.

Wallace, G. K. (1991). The JPEG still picture compression standard. *Communications of the ACM, 34*(4),
30–44. https://doi.org/10.1145/103085.103089

Sumber bertanda [PERLU DICEK] adalah tambahan di luar proposal (dasar rumus YCbCr JFIF, tabel kuantisasi
Annex K, struktur BMP, dan `http.server`). Tanda ini dihapus setelah sumbernya diperiksa.

---

## LAMPIRAN

### Lampiran 1. Cara Menjalankan

Butuh Python 3.10 atau lebih baru. Node.js hanya dibutuhkan untuk tes JS.

```
python server.py                    # buka http://localhost:8000
node tests/test_core.mjs            # 46 tes algoritma JS
python -m unittest discover tests   # 83 tes Python, server, dan paritas
python tests/uji_akhir.py           # uji 10 foto dari awal sampai akhir, sekitar 6-8 menit
```

Di macOS atau Linux pakai `python3`.

### Lampiran 2. Panduan Demo

Pakai foto dummy `tests/fixtures/ktp_miring.bmp`, jangan KTP asli.

1. Di halaman utama, unggah `ktp_miring.bmp`, ketuk 4 sudut kartu mulai dari kiri-atas searah jarum jam, lalu
   klik **Luruskan Kartu**.
2. Geser slider kualitas dan bandingkan ukuran, rasio, dan PSNR.
3. Buat link untuk 3 penerima, misalnya Kos Melati, Panitia Lomba, dan Rental Motor.
4. Buka link Panitia Lomba di tab baru, klik kanan fotonya, dan simpan sebagai PNG.
5. Buka link sekali buka yang sama lagi. Link ditolak.
6. Di Cek Pembocor, unggah PNG tadi. Hasilnya Panitia Lomba. Potong gambarnya dan unggah lagi; hasilnya tetap.
7. Simpan ulang foto itu sebagai JPEG lalu unggah. Hasilnya "tidak terbaca", bukan nama yang salah.

Simpan foto lewat klik kanan. Tangkapan layar hanya bisa dilacak bila skala layar dan zoom browser 100%.
