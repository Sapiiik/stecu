# Progres STECU — Kelompok 5

Per 13 Desember 2026. Tahap 1–6 di ROADMAP selesai. Semua fitur inti dan pendukung di
proposal sudah berjalan, sudah diuji, dan sudah didokumentasikan. Riwayat pembagian dibuat per server, bukan per
pengguna, karena tidak ada akun. Semua algoritma ditulis sendiri tanpa library, framework, atau CDN.
Canvas hanya dipakai di `web/canvas-io.js` (`bacaPixel` dan `tampilkanPixel`).

## Yang sudah berjalan

Alur pengirim, penerima, dan pelacakan sudah bisa dipakai dari awal sampai akhir:

1. **Ambil foto.** Unggah file atau pakai kamera (`getUserMedia`).
2. **Luruskan kartu.**
   - Pengguna mengetuk 4 sudut kartu. Titik bisa digeser dengan mouse, jari, atau tombol panah.
   - Homografi dihitung dengan eliminasi Gauss (partial pivoting) dan diterapkan dengan
     interpolasi bilinear. Hasilnya kartu 856×540 piksel.
   - Grayscale dan contrast stretching opsional.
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
   - Riwayat 20 pembagian terakhir tampil di bawah halaman utama, lengkap dengan status link.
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

Rincian lengkap dan batasan ada di [HASIL_UJI.md](HASIL_UJI.md).

| Fitur | Hasil |
|---|---|
| Koreksi perspektif | 10 dari 10 foto dummy miring menjadi lurus dan teksnya terbaca |
| Kompresi q=30 / 50 / 80 | Rata-rata 95 / 114 / 189 KB, rasio 14,4 / 12,0 / 7,2 : 1, PSNR 33,5 / 34,8 / 37,0 dB |
| Decode JS dan Python | Identik: 0 nilai berbeda dari 41,6 juta |
| Link | Pembukaan kedua link sekali buka dan link kedaluwarsa ditolak |
| Cek Pembocor, utuh dan dipotong 25% | 150 dari 150 menunjuk penerima yang benar |
| Cek Pembocor setelah JPEG | 500 dari 500 "tidak terbaca", tidak ada ID salah |
| Batas Canvas | Canvas hanya dipakai di `canvas-io.js` |

Tes otomatis: 46 tes JS (`node tests/test_core.mjs`) dan 83 tes Python
(`python3 -m unittest discover tests`).

## Persentase per modul

| Modul | Persentase | Keterangan |
|---|---|---|
| Fondasi (server, canvas-io, halaman) | 100% | |
| Modul 1: Akuisisi & Pengolahan | 100% | Kamera/unggah, 4 sudut, homografi, bilinear, grayscale, contrast stretching |
| Modul 2: Kompresi | 100% | Encoder + decoder JS, decoder Python, PSNR, slider kualitas |
| Modul 3: Distribusi | 100% | Link per penerima, sekali buka, masa berlaku, riwayat |
| BMP | 100% | Tulis + baca di JS dan Python |
| Modul 4: Keamanan (watermark) | 100% | Watermark terlihat, LSB + CRC-8, Cek Pembocor |
| Rapikan & dokumentasi | 100% | HASIL_UJI, README, SPEC |

Persentase dihitung terhadap SPEC dan ROADMAP.

## Yang tersisa di luar kode

- Kuesioner singkat ke mahasiswa kelas S1IT-KJ-25-04 (rencana Sprint 1 di proposal), bila belum dilakukan.
- Laporan akhir, naskah, dan video demo.
- Rencana lanjutan yang belum dibuat: enkripsi file `.stecu` dan penghapusan otomatis setelah link kedaluwarsa.
