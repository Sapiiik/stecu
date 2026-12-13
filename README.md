# STECU

**Stempel Terlacak Elektronik untuk Citra Unggahan.** Aplikasi web untuk mengamankan foto KTP yang dikirim
ke orang lain, misalnya pemilik kos, panitia, atau tempat rental.

Setiap penerima mendapat link dan salinan foto yang berbeda. Salinan itu diberi tulisan merah berisi nama
penerima dan tanggal, ditambah tanda tersembunyi berisi ID penerima. Bila fotonya bocor, halaman
**Cek Pembocor** bisa mencari link mana yang menjadi asalnya.

Tugas Besar Sistem Multimedia (CBK2CAB3), Telkom University Jakarta, Kelompok 5:
Abdullah Syafiq, Tian Nugraha, Nathan Yustisio H.

## Menjalankan

Yang dibutuhkan: Python 3.10 atau lebih baru dan browser modern (diuji di Chrome). Tidak ada yang perlu
dipasang lewat `pip` atau `npm`.

```
python server.py
```

Lalu buka <http://localhost:8000>. Di macOS atau Linux pakai `python3`. Tekan Ctrl+C untuk berhenti.

Aplikasi hanya bisa dibuka di laptop yang menjalankan server. Link dan file `.stecu` disimpan di folder
`data/`, yang dibuat otomatis.

## Panduan demo (sekitar 5 menit)

Pakai foto dummy, jangan KTP asli. `tests/fixtures/ktp_miring.bmp` sudah tersedia.

1. **Luruskan.** Di halaman utama, unggah `ktp_miring.bmp`, ketuk 4 sudut kartu mulai dari kiri-atas searah
   jarum jam, lalu klik **Luruskan Kartu**.
2. **Kompres.** Geser slider kualitas dan bandingkan ukuran, rasio, dan PSNR.
3. **Bagikan.** Buat link untuk 3 penerima, misalnya Kos Melati, Panitia Lomba, dan Rental Motor. Simpan
   ketiga link-nya.
4. **Buka link** Panitia Lomba di tab baru. Fotonya bertuliskan nama penerima. Klik kanan foto itu dan simpan
   sebagai PNG. Inilah "foto yang bocor".
5. **Buka link sekali-buka yang sama lagi.** Link ditolak karena sudah dipakai.
6. **Cek Pembocor.** Unggah PNG tadi. Hasilnya Panitia Lomba. Potong gambarnya lalu unggah lagi, hasilnya
   tetap sama.
7. **Tunjukkan batasannya.** Simpan ulang foto itu sebagai JPEG lalu unggah. Hasilnya "tidak terbaca", bukan
   nama yang salah.

Untuk demo, simpan foto lewat klik kanan. Tangkapan layar hanya bisa dilacak bila skala layar dan zoom
browser 100%.

## Cara kerja

```
foto -> bacaPixel() -> luruskan -> kompres .stecu -> server -> decode -> watermark -> BMP -> penerima
                                                                 |
foto temuan -> bacaPixel() -> BMP -> server -> baca ID dari LSB -> cocokkan penerima
```

| Modul | Algoritma (ditulis sendiri) | File |
|---|---|---|
| Akuisisi & Pengolahan | Eliminasi Gauss, homografi, interpolasi bilinear, grayscale, contrast stretching | `web/core/matriks.js`, `perspektif.js`, `tingkatkan.js` |
| Kompresi | YCbCr, subsampling 4:2:0, DCT 8×8, kuantisasi, zig-zag, RLE, format `.stecu` | `web/core/kompresi.js`, `core_py/stecu_codec.py` |
| Distribusi | Token acak per penerima, sekali buka, masa berlaku, BMP 24-bit | `server.py`, `web/core/bmp.js`, `core_py/bmp.py` |
| Keamanan | Font bitmap, alpha blending, LSB kanal biru, CRC-8, voting mayoritas | `web/core/watermark.js`, `core_py/watermark.py` |

### Tanpa library luar

- Sisi browser memakai HTML, CSS, dan JavaScript murni. Sisi server hanya memakai standard library Python.
  Tidak ada framework, CDN, atau API eksternal.
- Canvas hanya dipakai di `web/canvas-io.js`, yang berisi dua fungsi: `bacaPixel()` dan `tampilkanPixel()`.
- Semua file di `web/core/` hanya menerima dan mengembalikan array angka, tanpa Canvas atau DOM.
- Sebagian algoritma ada di dua bahasa, karena watermark dipasang di server. Tes memastikan hasilnya sama
  persis.

## Tes

```
node tests/test_core.mjs            # algoritma JS
python -m unittest discover tests   # Python, server, dan kecocokan JS dengan Python
python tests/uji_akhir.py           # uji 10 foto dari awal sampai akhir, sekitar 6-8 menit
```

Node.js hanya dibutuhkan untuk tes, bukan untuk menjalankan aplikasi.

## Dokumen

- [docs/HASIL_UJI.md](docs/HASIL_UJI.md): hasil pengujian dan batasan yang diketahui
- [docs/SPEC.md](docs/SPEC.md): spesifikasi teknis
- [docs/PROGRES.md](docs/PROGRES.md) dan [docs/ROADMAP.md](docs/ROADMAP.md): progres pengerjaan
- [docs/Proposal_STECU_Kelompok5.pdf](docs/Proposal_STECU_Kelompok5.pdf): proposal awal
