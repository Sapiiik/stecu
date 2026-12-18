# STECU

**Stempel Terlacak Elektronik untuk Citra Unggahan.** Aplikasi web untuk mengamankan foto KTP yang dikirim
ke orang lain, misalnya pemilik kos, panitia, atau tempat rental.

Foto KTP diluruskan dan dikompres ke format `.stecu` di browser, lalu dibagikan lewat link khusus untuk
setiap penerima. Salinan untuk tiap penerima diberi tulisan merah berisi nama penerima dan tanggal, ditambah
tanda tersembunyi (LSB) berisi ID penerima. Bila fotonya bocor, halaman **Cek Pembocor** bisa mencari link
mana yang menjadi asalnya.

Tugas Besar Sistem Multimedia (CBK2CAB3), Telkom University Jakarta, Kelompok 5:
Abdullah Syafiq, Tian Nugraha, Nathan Yustisio H.

## Menjalankan

Yang dibutuhkan: Python 3.10 atau lebih baru dan browser modern (diuji di Chrome dengan Python 3.11.9).
Tidak ada yang perlu dipasang lewat `pip` atau `npm`.

```
python server.py
```

Lalu buka <http://localhost:8000>. Di macOS atau Linux pakai `python3`. Tekan Ctrl+C untuk berhenti.
Link dan file `.stecu` disimpan di folder `data/`, yang dibuat otomatis.

## Panduan demo (sekitar 5 menit)

Pakai foto dummy, jangan KTP asli. `tests/fixtures/ktp_miring.bmp` sudah tersedia.

1. Di halaman utama, unggah `ktp_miring.bmp`, ketuk 4 sudut kartu mulai dari kiri-atas searah jarum jam,
   lalu klik **Luruskan Kartu**.
2. Geser slider kualitas dan bandingkan ukuran, rasio, dan PSNR.
3. Buat link untuk 3 penerima, misalnya Kos Melati, Panitia Lomba, dan Rental Motor.
4. Buka link Panitia Lomba di tab baru. Klik kanan fotonya dan simpan sebagai PNG.
5. Buka link sekali-buka yang sama lagi. Link ditolak karena sudah dipakai.
6. Di **Cek Pembocor**, unggah PNG tadi. Hasilnya Panitia Lomba. Potong gambarnya lalu unggah lagi; hasilnya
   tetap sama.
7. Simpan ulang foto itu sebagai JPEG lalu unggah. Hasilnya "tidak terbaca", bukan nama yang salah.

## Tes

```
node tests/test_core.mjs            # 46 tes algoritma JS
python -m unittest discover tests   # 83 tes Python, server, dan kecocokan JS dengan Python
python tests/uji_akhir.py           # uji 10 foto dari awal sampai akhir, sekitar 6-8 menit
```

Node.js hanya dibutuhkan untuk tes, bukan untuk menjalankan aplikasi.

## Batasan

- Server memakai `localhost`, jadi aplikasi dan link hanya bisa dibuka di laptop yang menjalankan server.
- Tanpa library pihak ketiga: browser memakai HTML, CSS, dan JavaScript murni, server hanya memakai standard
  library Python. Canvas hanya dipakai di `web/canvas-io.js` untuk membaca dan menampilkan pixel.
- Tanda tersembunyi hilang bila foto disimpan sebagai JPEG, dikirim lewat WhatsApp, diubah ukurannya, atau
  diputar. Hasilnya "tidak terbaca", bukan nama yang salah. Tulisan merahnya tetap terbaca.
- Tangkapan layar hanya bisa dilacak bila foto tampil 1:1 (skala layar dan zoom browser 100%).
- File `.stecu` di `data/` belum dienkripsi dan tidak dihapus otomatis setelah link kedaluwarsa.

## Dokumen

- [docs/LAPORAN_AKHIR.md](docs/LAPORAN_AKHIR.md): laporan akhir (perancangan, implementasi, pengujian)
- [docs/BUKU_PANDUAN_STECU.md](docs/BUKU_PANDUAN_STECU.md): buku panduan penggunaan
- [docs/HASIL_UJI.md](docs/HASIL_UJI.md): hasil pengujian lengkap
- [docs/SPEC.md](docs/SPEC.md): spesifikasi teknis
- [docs/Proposal_STECU_Kelompok5.pdf](docs/Proposal_STECU_Kelompok5.pdf): proposal awal
