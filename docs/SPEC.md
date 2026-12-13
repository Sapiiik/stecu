# Spesifikasi Teknis STECU

Ringkasan dari proposal Kelompok 5. Kalau ada yang bertentangan dengan CLAUDE.md,
aturan di CLAUDE.md yang menang.

## Alur pengguna

1. **Pengirim** membuka `index.html`, ambil foto dari kamera (`getUserMedia`) atau
   unggah file. `bacaPixel()` mengubahnya jadi `{width, height, data}` RGBA.
2. Pengirim **mengetuk 4 sudut kartu** di pratinjau (urutan: kiri-atas, kanan-atas,
   kanan-bawah, kiri-bawah; tampilkan titik dan boleh digeser).
3. Klik **Luruskan** → homografi + interpolasi bilinear → kartu 856×540 px
   (rasio KTP 85,6×54 mm). Opsi contrast stretching.
4. Atur **slider kualitas** (1–100, default 50) → kompres ke `.stecu`. Tampilkan
   ukuran asli (W×H×3 byte) vs ukuran .stecu, rasio, dan PSNR.
5. Isi **nama penerima** dan **masa berlaku** (sekali buka / 24 jam / 7 hari),
   klik **Buat Link Aman** → POST ke server → dapat link `/lihat.html?t=<token>`.
6. **Penerima** membuka link → server cek token → decode .stecu → sisipkan
   watermark terlihat + LSB → kirim BMP → ditampilkan lewat `tampilkanPixel()`.
7. **Cek Pembocor** (`cek.html`): unggah foto yang ditemukan (BMP/PNG) →
   baca LSB → cocokkan ID → tampilkan penerima & tanggal, atau "tidak terbaca".

## Modul 1: Akuisisi & Pengolahan (`web/core/perspektif.js`, `matriks.js`, `tingkatkan.js`)

- `selesaikanSPL(A, b)`: eliminasi Gauss dengan partial pivoting, 8×8.
- `hitungHomografi(titikAsal[4], titikTujuan[4])` → matriks 3×3 (h33 = 1).
  Setiap pasangan (x,y)→(u,v) memberi 2 baris:
  `[x y 1 0 0 0 -u·x -u·y] = u` dan `[0 0 0 x y 1 -v·x -v·y] = v`.
- `luruskan(pixel, sudut[4], lebar=856, tinggi=540)`: hitung homografi dari
  persegi tujuan KE sudut asal (inverse mapping), lalu untuk setiap pixel tujuan
  ambil warna dengan **interpolasi bilinear** dari 4 tetangga.
- `regangkanKontras(pixel, persenBawah=1, persenAtas=99)`: histogram luminance,
  ambil persentil, petakan linear ke 0–255.
- `jadikanGrayscale(pixel)` (opsional di UI, bawaannya mati): R = G = B = pembulatan dari
  `0.299R + 0.587G + 0.114B`. Bila kedua opsi dipilih, urutannya grayscale dulu, baru kontras.

## Modul 2: Kompresi (`web/core/kompresi.js`, `core_py/stecu_codec.py`)

Tahapan (mengikuti dasar JPEG, tapi formatnya sendiri):

1. RGB → YCbCr (rumus JFIF):
   `Y = 0.299R + 0.587G + 0.114B`,
   `Cb = 128 − 0.168736R − 0.331264G + 0.5B`,
   `Cr = 128 + 0.5R − 0.418688G − 0.081312B`.
2. Subsampling 4:2:0 untuk Cb dan Cr (rata-rata blok 2×2).
3. Padding tiap kanal ke kelipatan 8 (ulang pixel tepi), geser −128.
4. DCT 2D 8×8 (pakai tabel cosinus yang dihitung sekali).
5. Kuantisasi: tabel luminance & chrominance standar JPEG (Annex K), diskalakan
   dengan faktor kualitas cara IJG:
   `skala = q < 50 ? floor(5000/q) : 200 − 2q` (pembagian bulat seperti libjpeg; di Python
   `5000 // q`); `T = clamp(floor((Tstd·skala + 50)/100), 1, 255)`.
6. Zig-zag scan 64 koefisien.
7. RLE: koefisien DC disimpan sebagai selisih dari blok sebelumnya; AC disimpan
   sebagai pasangan (jumlahNol, nilai), akhiri blok dengan penanda EOB (0,0).
   Nilai disimpan int16, jumlahNol uint8. Pasangan dengan nilai 0 hanya boleh berupa EOB
   (0,0); pasangan (k>0, 0) dianggap file rusak dan ditolak.

### Format file .stecu (little-endian)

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

Fungsi: `kompresStecu(pixel, kualitas) → Uint8Array`,
`dekompresStecu(bytes) → pixel`, `hitungPSNR(a, b)`.
Python: `decode_stecu(bytes) → (w, h, rgb_bytes)` harus menghasilkan pixel yang
sama (selisih maksimal 1 per kanal karena pembulatan) dengan versi JS.

## Modul 3: Distribusi (`server.py`)

Stdlib saja: `http.server`, `json`, `secrets`, `hashlib`, `time`, `os`.

| Endpoint | Fungsi |
|---|---|
| `GET /` dan file statis di `web/` | sajikan halaman |
| `POST /api/bagikan` | body: biner .stecu; header `X-Penerima` (URL-encoded), `X-Berlaku` (`sekali`/`24j`/`7h`). Simpan file, buat `id` 32-bit acak unik + `token = secrets.token_urlsafe(24)`, simpan `sha256(token)` saja. Balas JSON `{link, id, berlaku_sampai}` |
| `GET /api/lihat?t=<token>` | cek hash token, kedaluwarsa, status sekali-buka. Decode .stecu, sisipkan watermark, balas `image/bmp`. Tandai `dipakai` untuk mode sekali |
| `POST /api/cek` | body: BMP. Baca ID dari LSB dengan aturan Modul 4, balas JSON `{ditemukan:true, penerima, dibuat}` atau `{ditemukan:false, alasan}` |
| `GET /api/riwayat` | 20 pembagian terakhir, yang terbaru lebih dulu. Balas JSON `[{penerima, dibuat, berlaku_sampai, sekali, status}]` |

`status` = `aktif`, `terpakai` (link sekali buka yang sudah dibuka), atau `kedaluwarsa`, dihitung dengan jam
server. Bila link sudah terpakai dan juga lewat waktu, statusnya `terpakai`. Jawaban riwayat tidak pernah
memuat `id`, `file`, `token_hash`, atau link. Tidak ada akun, jadi riwayat berisi semua pembagian di server
ini; tampil di bagian bawah `index.html`.

`data/shares.json`: daftar `{id, file, penerima, dibuat, berlaku_sampai, sekali, dipakai, token_hash}`.
Batasi ukuran unggahan (misal 2 MB) dan validasi header .stecu sebelum disimpan.

Aturan tambahan (diputuskan di Tahap 4):
- Unggahan: maksimal 2 MB, lebar × tinggi maksimal 1024 × 1024, dan .stecu harus bisa
  didecode penuh (bukan hanya header) sebelum disimpan.
- `X-Penerima` hanya boleh huruf A–Z/a–z, angka, spasi, dan `: / . - ,` (karakter font
  watermark 5×7), panjang 1–40.
- `POST /api/cek` menerima BMP 24-bit sampai 8 MB (ukuran file tangkapan
  layar 1920×1080 masih muat, tetapi kartunya harus mengisi kira-kira setengah gambar atau lebih supaya
  terbaca, jadi `cek.html` meminta pengguna memotongnya dulu). `dibuat` dalam jawabannya berupa detik
  sejak 1970. Link yang sudah kedaluwarsa atau sudah dipakai tetap dicocokkan. `cek.html` membaca foto lewat `bacaPixel()`, lalu mengirimnya sebagai BMP dari `tulisBmp()`.
- Kedua `POST` menjawab JSON `{galat}` bila kiriman ditolak: 400 untuk isi atau `Content-Length` yang
  tidak valid, 408 bila kiriman berhenti lebih dari 30 detik, dan 413 bila terlalu besar.
- Link `sekali` juga dibatasi 7 hari. Ditandai `dipakai` setelah decode berhasil, tepat
  sebelum BMP dikirim (cek ulang di bawah kunci, jadi dua pembukaan bersamaan tidak bisa
  sama-sama lolos).

## Modul 4: Keamanan (`web/core/watermark.js`, `core_py/watermark.py`)

- **Font bitmap 5×7** buatan sendiri untuk A–Z, 0–9, spasi, `:`, `/`, `.`, `-`, `,`
  (huruf kecil diubah ke kapital). Diskalakan dengan faktor bulat (nearest-neighbor).
- **Watermark terlihat:** teks `HANYA UNTUK: <PENERIMA> <DD/MM/YY>`, diulang
  diagonal (geser x setiap baris) menutupi seluruh kartu, warna merah, alpha 0.35:
  `hasil = α·warnaTeks + (1−α)·asli`.
  - Tanggal = tanggal link dibuat, selalu dalam WIB (UTC+7) di JS maupun Python.
  - Warna teks = merah stempel (180, 42, 34). Dihitung dengan bilangan bulat supaya JS dan Python
    persis sama: `hasil = floor((35·warna + 65·asli + 50) / 100)`.
  - `skala = max(1, floor(lebar / 285))`, jadi 3 untuk kartu selebar 856 (tinggi huruf 21 pixel).
  - Teks ditambah 3 spasi di belakang lalu diulang. Satu huruf memakai 6 kolom (5 kolom font + 1 kolom
    kosong) dan satu baris teks memakai 16 baris font (7 baris huruf + 9 baris kosong). Untuk pixel (x, y):
    `fx = floor(x / skala)`, `fy = floor(y / skala)`, `baris = floor(fy / 16)`,
    `kolom = (fx + 24·baris) mod (6 · panjangTeks)`. Pixel diwarnai bila font huruf ke-`floor(kolom / 6)`
    menyala di kolom `kolom mod 6`, baris `fy mod 16`.
  - Di `index.html`, versi JS dipakai untuk pratinjau setelah nama penerima diisi. PSNR tetap dihitung
    dari gambar tanpa watermark.
- **Watermark LSB (sisip):** disisipkan SETELAH watermark terlihat, ke bit terakhir **kanal biru**
  setiap pixel.
  1. Payload 40 bit = ID 32 bit + CRC-8 dari keempat byte ID. Byte dan bit paling berarti ditulis
     lebih dulu.
  2. CRC-8 memakai varian SAE-J1850: polinom `0x1D`, nilai awal `0xFF`, hasil di-XOR `0xFF`.
     Angka uji: CRC-8 dari teks `123456789` = `0x4B`; dari ID `0x12345678` = `0x2F`.
  3. Pola 80 bit = payload, lalu payload yang dibalik (0 jadi 1, 1 jadi 0).
  4. Bit untuk pixel (x, y) = `pola[(x + 7·y) mod 80]`, dan `biru = (biru & 254) | bit`.
- **Baca LSB:**
  1. Untuk setiap pixel, hitung `k = (x + 7·y) mod 80`. Bila `k ≥ 40`, balik bit-nya. Masukkan sebagai
     suara untuk posisi `k mod 40`.
  2. Voting mayoritas di setiap posisi (bit 1 bila suara 1 lebih banyak, seri dianggap 0). `kecocokan` = suara mayoritas / jumlah suara, diambil dari
     posisi yang **paling lemah**. Posisi yang tidak punya suara sama sekali berarti tidak terbaca.
  3. Gambar yang dipotong menggeser awal pola, jadi susun lagi pola 80 bit dari hasil voting lalu coba
     semua 80 titik awal. Setiap titik awal yang CRC-nya benar memberi satu calon ID; ID yang
     sama dari beberapa titik awal dihitung satu calon.
  4. ID dinyatakan ditemukan hanya bila `kecocokan ≥ 0,75` DAN **tepat satu** calon ID ada di
     `shares.json`. Selain itu hasilnya "tidak terbaca".
- **Alasan rancangan ini** (diputuskan sebelum Tahap 5, dari riset dan simulasi):
  - `x + 7·y` dihitung dari posisi pixel, bukan dari lebar gambar. Potongan dari sisi mana pun hanya
    menggeser awal pola, dan geserannya sama untuk seluruh gambar.
  - Pola dibalik selang-seling supaya area polos tidak menipu. Setelah JPEG, area polos punya LSB yang
    sama semua. Tanpa pembalikan, semua suara bisa sepakat pada bit yang salah; dengan pembalikan,
    suaranya saling meniadakan (kecocokan ≈ 0,5).
  - XOR keempat byte tidak dipakai, karena bila satu titik awal lolos maka semua geserannya ikut lolos.
    CRC-8 pun masih bisa meloloskan geseran yang salah (±26% ID), jadi pencocokan ke `shares.json`
    tetap wajib.
  - Kecocokan ≈ 1 − kerusakan/2, jadi batas 0,75 berarti kira-kira setengah gambar masih utuh. Salah
    menuduh penerima lebih buruk daripada melaporkan "tidak terbaca".
  - Keterbatasan: ID tidak terbaca bila gambar diubah ukurannya, diputar, atau dikompres ulang (JPEG).
- Karena LSB rusak oleh kompresi lossy, output ke penerima selalu BMP 24-bit.

## BMP (`web/core/bmp.js`, `core_py/bmp.py`)

BMP 24-bit tanpa kompresi: header 14 byte + DIB `BITMAPINFOHEADER` 40 byte,
urutan BGR, baris dari bawah ke atas, padding tiap baris ke kelipatan 4 byte.
Fungsi tulis dan baca di kedua bahasa.

## Kriteria pengujian (dari proposal)

| Fitur | Kriteria |
|---|---|
| Koreksi perspektif | 10 foto dummy dengan kemiringan berbeda: tepi kartu jadi lurus, teks terbaca |
| Kompresi | Rasio & PSNR tercatat untuk q=30/50/80 pada 10 foto; teks terbaca di q=50; target < 200 KB di q=50 tanpa opsi kontras |
| Encode/decode | Round-trip JS↔Python konsisten, header benar |
| Link | Sekali-buka ditolak di pembukaan kedua; link kedaluwarsa ditolak |
| LSB | ID terbaca dari BMP utuh dan yang dipotong 25% dari atas, bawah, kiri, atau kanan |
| LSB setelah JPEG | Melaporkan "tidak terbaca", bukan ID salah |
| Batas Canvas | Tidak ada pemakaian Canvas di luar canvas-io.js |
