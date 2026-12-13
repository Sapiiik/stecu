# Progres STECU — Kelompok 5

Per 13 Desember 2026. Tahap 1–5 di ROADMAP selesai, jadi semua fitur inti sudah berjalan. Yang
tersisa adalah Tahap 6 (rapikan dan dokumentasi). Semua algoritma ditulis sendiri tanpa library, framework, atau CDN.
Canvas hanya dipakai di `web/canvas-io.js` (`bacaPixel` dan `tampilkanPixel`).

## Yang sudah berjalan

Alur pengirim, penerima, dan pelacakan sudah bisa dipakai dari awal sampai akhir:

1. **Ambil foto.** Unggah file atau pakai kamera (`getUserMedia`).
2. **Luruskan kartu.**
   - Pengguna mengetuk 4 sudut kartu. Titik bisa digeser dengan mouse, jari, atau tombol panah.
   - Homografi dihitung dengan eliminasi Gauss (partial pivoting) dan diterapkan dengan
     interpolasi bilinear. Hasilnya kartu 856×540 piksel.
   - Contrast stretching opsional.
   - Titik yang bertumpuk, segaris, atau urutannya salah ditolak dengan pesan yang jelas.
3. **Kompres ke `.stecu`.**
   - Alurnya: YCbCr, subsampling 4:2:0, DCT 8×8, kuantisasi IJG, zig-zag, lalu RLE.
     Formatnya buatan sendiri.
   - Slider kualitas memperlihatkan ukuran mentah vs .stecu, rasio, PSNR, dan pratinjau
     hasil dekompresi.
4. **Bagikan.**
   - Pengirim mengisi nama penerima, memilih masa berlaku (sekali buka / 24 jam / 7 hari),
     lalu menekan **Buat Link Aman**.
   - Server menyimpan .stecu, membuat ID 32-bit acak dan token rahasia. Yang disimpan hanya
     `sha256(token)`.
5. **Penerima membuka link** (`lihat.html`).
   - Server memeriksa token, masa berlaku, dan status sekali-buka.
   - Server membuka .stecu dengan decoder Python, memasang dua watermark, lalu mengirim BMP 24-bit.
   - Watermark terlihat: `HANYA UNTUK: <PENERIMA> <DD/MM/YY>`, merah, diagonal, alpha 0,35, dengan
     font bitmap 5×7 buatan sendiri. Pengirim melihat pratinjaunya di halaman utama.
   - Watermark tersembunyi: ID penerima 32 bit + CRC-8 di bit terakhir kanal biru, diulang di
     seluruh gambar.
   - Browser membaca BMP dengan `bacaBmp()` buatan sendiri.
6. **Cek Pembocor** (`cek.html`).
   - Foto temuan dikirim ke server sebagai BMP. Server membaca ID dengan voting mayoritas, lalu
     mencocokkannya dengan daftar penerima.
   - Bila tandanya rusak, hasilnya "tidak terbaca", bukan nama penerima yang salah.

## Hasil uji

| Fitur | Hasil |
|---|---|
| Koreksi perspektif | KTP dummy miring diluruskan jadi 856×540. Rata-rata selisih dengan versi lurus aslinya 2,3/255 |
| Kompresi q=30 | 99.970 byte, rasio 13,9 : 1, PSNR 31,41 dB |
| Kompresi q=50 | 111.094 byte, rasio 12,5 : 1, PSNR 33,49 dB (syarat > 28 dB), teks terbaca |
| Kompresi q=80 | 131.227 byte, rasio 10,6 : 1, PSNR 36,57 dB |
| Encode/decode JS ↔ Python | 5 file .stecu buatan JS (q1–q100, termasuk ukuran ganjil) didecode Python. Hasilnya **identik** dengan decode JS: 0 nilai berbeda dari 1,39 juta |
| Header .stecu | Dibaca sama persis dengan tabel di SPEC. File rusak, terpotong, atau header palsu ditolak di JS dan Python |
| Link sekali buka | Pembukaan pertama tampil, pembukaan kedua ditolak (410) |
| Link 24 jam / 7 hari | Waktu disimulasikan di tes: 1 detik sebelum batas masih bisa dibuka, 1 detik sesudahnya ditolak (410) |
| Watermark JS ↔ Python | Watermark terlihat, LSB, dan file BMP **identik**: 0 nilai berbeda dari 3,9 juta byte |
| LSB utuh dan dipotong 25% (atas, bawah, kiri, kanan) | Penerima benar di 20 dari 20 ID untuk setiap kasus |
| LSB dipotong acak (sisa 428×270, 100×60, 30×30) | Benar di 100 dari 100 potongan untuk setiap ukuran |
| LSB tertimpa 40% / 60% | 20 dari 20 benar / 20 dari 20 "tidak terbaca" |
| LSB setelah JPEG kualitas 50–100 | 80 dari 80 gambar "tidak terbaca", tidak ada ID salah |
| Cek Pembocor di Chrome, 3 penerima | Salinan yang bocor menunjuk penerima yang benar |
| Batas Canvas | `grep` di `web/core/` kosong. `getContext` hanya ada di `canvas-io.js` |

Tes otomatis:
- 43 tes JS (`node tests/test_core.mjs`)
- 72 tes Python (`python3 -m unittest discover tests`)
- cek antarmuka di Chrome, termasuk tampilan HP

## Persentase kasar per modul

| Modul | Persentase | Keterangan |
|---|---|---|
| Fondasi (server, canvas-io, halaman) | 100% | |
| Modul 1: Akuisisi & Pengolahan | 100% | Kamera/unggah, 4 sudut, homografi, bilinear, contrast stretching |
| Modul 2: Kompresi | 100% | Encoder + decoder JS, decoder Python, PSNR, UI slider |
| Modul 3: Distribusi | 100% | `/api/bagikan`, `/api/lihat`, dan `/api/cek`, termasuk sekali-buka dan masa berlaku |
| BMP | 100% | Tulis + baca di JS dan Python |
| Modul 4: Keamanan (watermark) | 100% | Watermark terlihat, LSB + CRC-8, Cek Pembocor |
| Rapikan & dokumentasi | ±10% | SPEC dan ROADMAP diperbarui, laporan uji lengkap belum |
| **Total menurut ROADMAP** | **5 dari 6 tahap** | Tahap 1–5 selesai, Tahap 6 belum dimulai |

## Yang tersisa

**Tahap 6, Rapikan:**
- Semua kriteria uji di SPEC dicatat di `docs/HASIL_UJI.md`, termasuk "LSB setelah JPEG
  harus melaporkan tidak terbaca".
- Tampilan disamakan dengan mockup proposal.
- README untuk laporan dan HKI.

**Catatan teknis:**
- Decode .stecu di Python murni butuh sekitar 2 detik per kartu, jadi membuat dan membuka link
  terasa sedikit menunggu.
- Ukuran gambar dibatasi 1024×1024 dan unggahan 2 MB, supaya server tidak bisa dibuat macet.
