# Hasil Uji STECU (Kelompok 5)

Pengujian akhir, 13 Desember 2026. Semua foto memakai KTP dummy dengan data palsu, bukan KTP asli.

Mesin: Intel Core i5-1135G7, RAM 16 GB, Windows 11, Node v24.19.0, Python 3.11.9, Google Chrome.
1 KB = 1024 byte.

## 1. Ringkasan

Kriteria diambil dari Tabel 5 di proposal dan `docs/SPEC.md`.

| Fitur | Kriteria | Hasil | Status |
|---|---|---|---|
| Koreksi perspektif | Tepi kartu lurus dan teks terbaca pada 10 foto miring | 10 dari 10. Selisih dengan kartu lurus pembanding 2,1–3,6 dari 255 | Lulus |
| Kompresi `.stecu` | Rasio dan PSNR tercatat untuk q=30/50/80; teks terbaca di q=50 | Di q=50 rata-rata 113,8 KB, rasio 12,0 : 1, PSNR 34,84 dB. Teks terbaca di 10 foto | Lulus |
| Ukuran file | Di bawah 200 KB di q=50 tanpa opsi kontras | Terbesar 125,3 KB | Lulus |
| Encode/decode | Ukuran gambar dan header selalu benar walau diulang | 10 putaran pada 10 foto, semuanya benar | Lulus |
| Paritas JS–Python | Selisih paling banyak 1 | 0 dari 41.601.600 nilai berbeda | Lulus |
| Link | Pembukaan kedua link sekali buka dan link kedaluwarsa ditolak | Pembukaan kedua ditolak 50 dari 50. Link kedaluwarsa ditolak (tes otomatis, waktu disimulasikan) | Lulus |
| Watermark LSB | ID terbaca dari gambar utuh dan yang dipotong 25% | 150 dari 150 | Lulus |
| LSB setelah JPEG | Melaporkan "tidak terbaca", bukan ID salah | 500 dari 500 "tidak terbaca" | Lulus |
| Batas Canvas | Tidak ada Canvas di luar `canvas-io.js` | Pencarian kata di `web/core/` kosong | Lulus |

Di seluruh pengujian tidak pernah ada penerima yang salah disebut.

## 2. Cara mengulang

```
python tests/uji_akhir.py          # bagian 3, 4, 6 (tanpa JPEG), dan 7; sekitar 6-8 menit
node tests/test_core.mjs           # tes algoritma JS
python -m unittest discover tests  # tes Python dan paritas
```

Di macOS atau Linux pakai `python3`. Sepuluh foto uji dibuat otomatis oleh `tests/buat_foto_uji.py` ke
`tests/fixtures/foto_uji/`. Hasilnya selalu sama, jadi angka dari skrip ini bisa diulang, kecuali waktu.
Tabel JPEG di bagian 6 dibuat dengan skrip terpisah di luar proyek, karena memakai encoder JPEG bawaan Windows.

Alur yang diuji sama dengan alur aplikasi: foto miring, `luruskan()`, `kompresStecu()`,
`POST /api/bagikan`, `GET /api/lihat`, lalu `POST /api/cek` ke server sungguhan.

## 3. Koreksi perspektif pada 10 foto

| Foto | Ukuran foto | Variasi | Selisih kartu | Selisih tepi 8 px |
|---|---|---|---|---|
| foto_01 | 1000×750 | sisi kanan menjauh 30°, cahaya normal | 2,85 | 3,19 |
| foto_02 | 1280×960 | sisi kiri menjauh 30°, redup | 2,67 | 2,55 |
| foto_03 | 1600×1200 | sisi atas menjauh 35°, terlalu terang | 2,10 | 2,52 |
| foto_04 | 800×600 | sisi bawah menjauh 35°, kontras rendah | 2,48 | 3,54 |
| foto_05 | 1200×900 | diputar +12°, gradasi bayangan | 2,64 | 2,55 |
| foto_06 | 1024×768 | diputar −20°, rona hangat | 3,35 | 3,27 |
| foto_07 | 900×1200 | foto potret, sisi kanan dan atas menjauh 20°, diputar +8° | 3,20 | 3,67 |
| foto_08 | 640×480 | foto kecil, sisi kiri dan atas menjauh 15°, sangat redup | 2,75 | 3,77 |
| foto_09 | 1600×1200 | ekstrem: sisi kanan menjauh 48°, bawah 25°, diputar +15° | 2,28 | 2,36 |
| foto_10 | 1280×720 | sisi kiri menjauh 25°, bawah 20°, diputar −9°, hangat dan berbayang | 3,62 | 3,36 |

Selisih adalah rata-rata beda R, G, B (skala 0–255) antara hasil `luruskan()` dan kartu lurus pembanding
dengan cahaya yang sama. Derau sensor ikut terhitung. Batas lulus < 6 ditetapkan setelah melihat data.
Batas ini menangkap kesalahan besar, tetapi tidak semua kesalahan kecil: bila sudut kiri-atas digeser keluar 0,5%
lebar foto ke arah x dan y, selisih tepi naik menjadi 7,4–34,4, sedangkan pada geseran ke satu arah saja 49 dari
160 percobaan masih di bawah 6. Karena itu kelurusan tepi dan keterbacaan teks juga dinilai dengan mata
dari gambar hasil q=50.

## 4. Kompresi

### Ringkasan: rata-rata (terkecil–terbesar)

| q | Ukuran (KB) | Rasio | PSNR (dB) | Foto < 200 KB |
|---|---|---|---|---|
| 30 | 95,2 (79,7–105,3) | 14,4 (12,9–17,0) | 33,50 (31,67–36,98) | 10 dari 10 |
| 50 | 113,8 (97,2–125,3) | 12,0 (10,8–13,9) | 34,84 (32,67–38,06) | 10 dari 10 |
| 80 | 188,9 (166,0–230,2) | 7,2 (5,9–8,2) | 37,00 (34,92–39,74) | 8 dari 10 |

### Per foto

| Foto | q | Mentah (byte) | .stecu (byte) | KB | Rasio | PSNR (dB) | < 200 KB |
|---|---|---|---|---|---|---|---|
| foto_01 | 30 | 1.386.720 | 107.107 | 104,6 | 12,9× | 32,31 | ya |
| foto_01 | 50 | 1.386.720 | 126.916 | 123,9 | 10,9× | 33,95 | ya |
| foto_01 | 80 | 1.386.720 | 184.882 | 180,5 | 7,5× | 36,75 | ya |
| foto_02 | 30 | 1.386.720 | 85.690 | 83,7 | 16,2× | 34,89 | ya |
| foto_02 | 50 | 1.386.720 | 99.577 | 97,2 | 13,9× | 35,82 | ya |
| foto_02 | 80 | 1.386.720 | 176.026 | 171,9 | 7,9× | 37,52 | ya |
| foto_03 | 30 | 1.386.720 | 104.878 | 102,4 | 13,2× | 32,98 | ya |
| foto_03 | 50 | 1.386.720 | 125.848 | 122,9 | 11,0× | 34,79 | ya |
| foto_03 | 80 | 1.386.720 | 175.333 | 171,2 | 7,9× | 37,45 | ya |
| foto_04 | 30 | 1.386.720 | 86.017 | 84,0 | 16,1× | 36,25 | ya |
| foto_04 | 50 | 1.386.720 | 104.257 | 101,8 | 13,3× | 38,06 | ya |
| foto_04 | 80 | 1.386.720 | 183.460 | 179,2 | 7,6× | 39,74 | ya |
| foto_05 | 30 | 1.386.720 | 94.798 | 92,6 | 14,6× | 33,51 | ya |
| foto_05 | 50 | 1.386.720 | 111.070 | 108,5 | 12,5× | 34,86 | ya |
| foto_05 | 80 | 1.386.720 | 186.454 | 182,1 | 7,4× | 37,14 | ya |
| foto_06 | 30 | 1.386.720 | 106.135 | 103,6 | 13,1× | 31,67 | ya |
| foto_06 | 50 | 1.386.720 | 125.224 | 122,3 | 11,1× | 32,67 | ya |
| foto_06 | 80 | 1.386.720 | 219.304 | 214,2 | 6,3× | 34,92 | **tidak** |
| foto_07 | 30 | 1.386.720 | 107.803 | 105,3 | 12,9× | 32,13 | ya |
| foto_07 | 50 | 1.386.720 | 128.260 | 125,3 | 10,8× | 33,54 | ya |
| foto_07 | 80 | 1.386.720 | 202.072 | 197,3 | 6,9× | 36,12 | ya |
| foto_08 | 30 | 1.386.720 | 81.661 | 79,7 | 17,0× | 36,98 | ya |
| foto_08 | 50 | 1.386.720 | 102.811 | 100,4 | 13,5× | 37,79 | ya |
| foto_08 | 80 | 1.386.720 | 201.250 | 196,5 | 6,9× | 38,99 | ya |
| foto_09 | 30 | 1.386.720 | 102.766 | 100,4 | 13,5× | 31,90 | ya |
| foto_09 | 50 | 1.386.720 | 120.364 | 117,5 | 11,5× | 33,62 | ya |
| foto_09 | 80 | 1.386.720 | 169.996 | 166,0 | 8,2× | 36,31 | ya |
| foto_10 | 30 | 1.386.720 | 97.744 | 95,5 | 14,2× | 32,36 | ya |
| foto_10 | 50 | 1.386.720 | 120.688 | 117,9 | 11,5× | 33,34 | ya |
| foto_10 | 80 | 1.386.720 | 235.774 | 230,2 | 5,9× | 35,02 | **tidak** |

PSNR dihitung terhadap kartu lurus sebelum dikompres, sama seperti di halaman utama.

### Pengaruh opsi kontras dan grayscale di q=50 (ukuran KB / PSNR dB)

| Foto | tanpa pilihan | kontras | grayscale | grayscale + kontras |
|---|---|---|---|---|
| foto_01 | 123,9 / 33,95 | 140,5 / 32,82 | 117,1 / 37,87 | 132,7 / 37,30 |
| foto_02 | 97,2 / 35,82 | 178,4 / 29,79 | 94,3 / 39,18 | 191,6 / 33,00 |
| foto_03 | 122,9 / 34,79 | 141,9 / 32,69 | 114,6 / 39,13 | 131,8 / 37,78 |
| foto_04 | 101,8 / 38,06 | **223,4** / 30,26 | 99,7 / 41,60 | **236,0** / 34,59 |
| foto_05 | 108,5 / 34,86 | 125,4 / 33,04 | 104,2 / 37,80 | 119,7 / 36,05 |
| foto_06 | 122,3 / 32,67 | 144,2 / 31,48 | 113,0 / 36,84 | 139,3 / 34,78 |
| foto_07 | 125,3 / 33,54 | 144,4 / 32,23 | 118,7 / 36,86 | 137,0 / 35,59 |
| foto_08 | 100,4 / 37,79 | **306,9** / 27,43 | 99,4 / 41,58 | **303,6** / 33,20 |
| foto_09 | 117,5 / 33,62 | 131,3 / 32,47 | 111,1 / 37,14 | 124,0 / 36,31 |
| foto_10 | 117,9 / 33,34 | 165,9 / 30,29 | 110,5 / 37,60 | 156,5 / 34,80 |

Angka tebal berarti 200 KB atau lebih. PSNR dihitung terhadap gambar yang sudah diberi opsi itu.

### Kualitas tertinggi yang masih di bawah 200 KB

| Foto | q maks | Ukuran q=100 (KB) | q maks + kontras | Ukuran q=100 + kontras (KB) |
|---|---|---|---|---|
| foto_01 | 83 | 1.176 | 79 | 1.078 |
| foto_02 | 82 | 1.538 | 56 | 1.837 |
| foto_03 | 86 | 954 | 79 | 1.278 |
| foto_04 | 82 | 1.227 | 42 | 1.778 |
| foto_05 | 82 | 1.443 | 76 | 1.588 |
| foto_06 | 77 | 1.454 | 73 | 1.243 |
| foto_07 | 80 | 1.230 | 74 | 1.124 |
| foto_08 | 80 | 1.312 | 27 | 1.885 |
| foto_09 | 85 | 1.205 | 82 | 1.107 |
| foto_10 | 76 | 1.644 | 60 | 1.798 |

Tanpa kontras, q ≤ 76 selalu di bawah 200 KB pada foto uji ini. Di q=100 semuanya masih di bawah batas
unggahan 2 MB.

### Kompres lalu dekompres 10 kali di q=50 (PSNR dB terhadap kartu awal)

| Foto | Putaran 1 | Putaran 2 | Putaran 3 | Putaran 5 | Putaran 10 | Ukuran .stecu putaran 1 → 10 (byte) | Ukuran gambar dan header benar |
|---|---|---|---|---|---|---|---|
| foto_01 | 33,95 | 33,94 | 33,94 | 33,94 | 33,94 | 126.916 → 126.142 | 10 dari 10 |
| foto_02 | 35,82 | 35,81 | 35,81 | 35,81 | 35,81 | 99.577 → 99.151 | 10 dari 10 |
| foto_03 | 34,79 | 33,84 | 33,46 | 33,16 | 33,06 | 125.848 → 125.896 | 10 dari 10 |
| foto_04 | 38,06 | 37,97 | 37,96 | 37,94 | 37,89 | 104.257 → 103.966 | 10 dari 10 |
| foto_05 | 34,86 | 34,85 | 34,85 | 34,85 | 34,84 | 111.070 → 110.560 | 10 dari 10 |
| foto_06 | 32,67 | 32,64 | 32,60 | 32,59 | 32,59 | 125.224 → 124.414 | 10 dari 10 |
| foto_07 | 33,54 | 33,52 | 33,52 | 33,52 | 33,51 | 128.260 → 127.300 | 10 dari 10 |
| foto_08 | 37,79 | 37,76 | 37,75 | 37,72 | 37,63 | 102.811 → 102.325 | 10 dari 10 |
| foto_09 | 33,62 | 33,61 | 33,61 | 33,61 | 33,61 | 120.364 → 119.806 | 10 dari 10 |
| foto_10 | 33,34 | 33,34 | 33,34 | 33,33 | 33,33 | 120.688 → 120.265 | 10 dari 10 |

foto_03 turun 1,7 dB karena warna yang mentok di 255 terpotong lagi di setiap putaran.

## 5. Paritas JS–Python

| Yang dibandingkan | Kasus | Nilai berbeda |
|---|---|---|
| Decode `.stecu` | 30 file dari foto uji (q=30/50/80) | 0 dari 41.601.600 |
| Decode `.stecu` | 8 kasus: q1–q100, ukuran ganjil, 1×1 | 0 |
| Watermark terlihat, LSB, dan BMP | 7 kasus: ukuran ganjil, ID 0, `0x80000000`, `0xFFFFFFFF`, dekat tengah malam WIB | 0 dari 3.912.684 byte |
| Hasil baca LSB | gambar utuh, potongan, dan tanpa watermark | 0 |

## 6. Ketahanan watermark tersembunyi

Setiap foto dibagikan ke 5 penerima, jadi ada 50 penerima terdaftar saat foto dicek.

| Perlakuan | Percobaan | ID benar | Tidak terbaca | ID salah | Harapan |
|---|---|---|---|---|---|
| utuh | 30 | 30 | 0 | 0 | terbaca |
| potong 25% atas | 30 | 30 | 0 | 0 | terbaca |
| potong 25% bawah | 30 | 30 | 0 | 0 | terbaca |
| potong 25% kiri | 30 | 30 | 0 | 0 | terbaca |
| potong 25% kanan | 30 | 30 | 0 | 0 | terbaca |
| potong acak, sisa 428×270 | 30 | 30 | 0 | 0 | terbaca |
| potong acak, sisa 100×60 | 30 | 30 | 0 | 0 | terbaca |
| potong acak, sisa 30×30 | 30 | 30 | 0 | 0 | terbaca |
| tertimpa 20% | 30 | 30 | 0 | 0 | terbaca |
| tertimpa 40% | 30 | 30 | 0 | 0 | terbaca |
| tertimpa 60% | 30 | 0 | 30 | 0 | bebas, asal tidak salah orang |
| tanpa LSB (hanya teks merah) | 30 | 0 | 30 | 0 | tidak terbaca |
| utuh, q=30 | 10 | 10 | 0 | 0 | terbaca |
| utuh, q=80 | 10 | 10 | 0 | 0 | terbaca |

Batas kecocokan 0,75 berarti kira-kira setengah gambar harus masih utuh. Karena itu hasil "tidak terbaca"
pada gambar yang tertimpa 60% memang sesuai rancangan.

### Disimpan ulang sebagai JPEG

50 penerima, dengan 1.050 ID terdaftar. Yang ada di proyek hanya satu contoh hasil JPEG untuk tes otomatis
(`tests/fixtures/ktp_watermark_jpeg90.bmp`).

| Gambar | Kualitas JPEG | ID benar | Tidak terbaca | ID salah | Kecocokan min–maks |
|---|---|---|---|---|---|
| utuh | 50 | 0 | 50 | 0 | 0,500–0,501 |
| utuh | 75 | 0 | 50 | 0 | 0,500–0,500 |
| utuh | 90 | 0 | 50 | 0 | 0,500–0,501 |
| utuh | 95 | 0 | 50 | 0 | 0,500–0,501 |
| utuh | 100 | 0 | 50 | 0 | 0,500–0,520 |
| dipotong 600×400 | 50 | 0 | 50 | 0 | 0,500–0,500 |
| dipotong 600×400 | 75 | 0 | 50 | 0 | 0,500–0,501 |
| dipotong 600×400 | 90 | 0 | 50 | 0 | 0,500–0,501 |
| dipotong 600×400 | 95 | 0 | 50 | 0 | 0,500–0,501 |
| dipotong 600×400 | 100 | 0 | 50 | 0 | 0,500–0,527 |

Kecocokan tertinggi 0,527, masih jauh dari batas 0,75.

## 7. Waktu proses (median)

| Foto | luruskan JS (ms) | kompres JS q=50 (ms) | dekompres JS q=50 (ms) | buka link: decode + watermark (s) | cek pembocor (s) |
|---|---|---|---|---|---|
| foto_01 | 38 | 78 | 60 | 1,51 | 0,10 |
| foto_02 | 33 | 80 | 65 | 1,49 | 0,11 |
| foto_03 | 45 | 71 | 61 | 1,51 | 0,12 |
| foto_04 | 28 | 64 | 57 | 1,48 | 0,10 |
| foto_05 | 52 | 53 | 54 | 1,48 | 0,11 |
| foto_06 | 41 | 75 | 68 | 1,51 | 0,12 |
| foto_07 | 27 | 67 | 54 | 1,51 | 0,10 |
| foto_08 | 44 | 80 | 86 | 1,50 | 0,10 |
| foto_09 | 49 | 85 | 56 | 1,50 | 0,11 |
| foto_10 | 38 | 63 | 48 | 1,54 | 0,10 |

JS dijalankan di Node, 5 ulangan. Server diukur lewat 5 permintaan HTTP per foto. Pada pengujian lain di
laptop yang sama, membuka link makan 1,55–3,16 detik, jadi waktunya bergantung pada beban laptop.

## 8. Uji di Chrome

Dijalankan manual di Chrome dengan server sungguhan dan folder data sementara. Lebar HP diuji dengan bingkai
360 piksel di Chrome, bukan HP sungguhan.

| Yang diuji | Hasil |
|---|---|
| Luruskan foto_09 (paling miring), lalu buat link untuk beberapa penerima | Berhasil |
| Urutan titik salah | Pesan galat tampil di bawah layar dan selalu terlihat |
| Tulisan "Memproses…" | Sempat tampil sebelum gambar selesai diproses |
| Opsi abu-abu dan kontras, sendiri dan bersamaan | Ukuran dan PSNR ikut berubah, kembali sama saat opsi dimatikan |
| Slider digeser saat link sedang dibuat | Hanya satu permintaan terkirim, link versi lama tidak tampil |
| Link sekali buka | Pembukaan kedua ditolak, statusnya di riwayat menjadi "Sudah dibuka" |
| 3 penerima, salinan Panitia Lomba bocor (PNG utuh, potong 25% tiap sisi, potongan 123×77) | Semua menunjuk Panitia Lomba |
| Foto temuan JPEG atau yang diperkecil 70% | "Tidak terbaca" |
| File rusak, gambar terlalu besar, server mati | Pesan galat masing-masing |
| Ukuran tampil di halaman penerima | 1:1 pada jendela 1280×600 sampai 1920×950 |
| Lebar 360 piksel: ketiga halaman, nama 40 huruf tanpa spasi | Tidak ada yang meluber |

## 9. Batasan yang Diketahui

**Watermark tersembunyi (LSB)**
- Hilang bila foto disimpan sebagai JPEG, dikirim lewat WhatsApp, diubah ukurannya, atau diputar. Hasilnya
  "tidak terbaca". Watermark terlihat tetap bisa dibaca dan menjadi perlindungan utama.
- **Tangkapan layar hanya bisa dilacak bila foto tampil 1:1.** Di Chrome dengan skala 100%, kartu 856×540
  tampil ukuran asli pada jendela selebar 1280 piksel atau lebih. Pada skala tampilan Windows 125% atau 150%,
  layar memperbesar gambar sehingga LSB diperkirakan rusak; kondisi ini belum diuji langsung. Zoom browser
  selain 100% berdampak sama.
- **Layar HP memperkecil gambar.** Di lebar 360 piksel kartu tampil sekitar 265×167, jadi tangkapan layar dari
  HP tidak bisa dilacak.
- Kartu harus mengisi kira-kira setengah gambar atau lebih. Tangkapan layar penuh perlu dipotong dulu.
- Penerima tetap bisa memotret layar dengan kamera lain. Hasil Cek Pembocor menunjukkan asal salinan, bukan
  bukti siapa yang menyebarkannya.

**Foto dan kompresi**
- Opsi kontras pada foto gelap atau pucat ikut memperkuat derau, jadi filenya bisa melewati 200 KB di q=50
  (foto_04: 223 KB, foto_08: 307 KB). Turunkan kualitas bila perlu.
- Pada foto yang sangat gelap atau pucat, tulisan merah bisa menutupi sebagian angka NIK di gambar penerima.
- Foto uji dibuat dengan program. Isi kartunya sama, dan sudutnya diambil dari data, bukan ketukan tangan.
  Foto kamera sungguhan yang buram atau memantulkan cahaya belum diuji.

**Server**
- **Hanya bisa dibuka di laptop yang menjalankannya**, karena server memakai alamat `localhost`. Link belum
  bisa dibuka dari HP atau laptop lain.
- Tidak ada akun, jadi riwayat menampilkan semua pembagian di server ini dan siapa pun yang memakai laptop itu
  bisa melihatnya.
- File `.stecu` di folder `data/` belum dienkripsi dan tidak dihapus otomatis setelah link kedaluwarsa.
  Keduanya rencana lanjutan di proposal.

**Belum diuji:** pengambilan foto lewat kamera, HP sungguhan, browser selain Chrome, dan pembaca layar.

## 10. Perbedaan dengan proposal

| Proposal | Yang dibuat | Alasan |
|---|---|---|
| Header `.stecu` 6 byte setelah penanda | Header 18 byte | Perlu panjang data Y, Cb, dan Cr supaya file rusak bisa ditolak |
| Teks "Hanya untuk: [penerima], [tanggal]" | `HANYA UNTUK: <PENERIMA> <DD/MM/YY>` | Font bitmap hanya punya huruf kapital |
| Mockup hasil Cek Pembocor menampilkan ID dan keutuhan | Menampilkan penerima serta tanggal dan jam link dibuat | Cukup untuk mengenali asal foto; ID adalah data internal |
| Riwayat pembagian per pengguna | Satu riwayat untuk seluruh server | Tidak ada akun pengguna; akun memang di luar cakupan |
| Kontras selalu diperbaiki setelah kartu diluruskan | Opsi yang bawaannya mati | Pada foto gelap, kontras memperbesar derau dan ukuran file |
| Mockup tiga layar, dengan tombol "Baca Watermark" | Layar 1 dan 2 digabung di halaman utama; foto temuan langsung diperiksa setelah diunggah | Langkahnya lebih sedikit |
| Enkripsi dan penghapusan otomatis "jika waktunya cukup" | Belum dibuat | Lihat batasan di atas |
