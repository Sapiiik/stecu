# Buku Panduan Penggunaan Aplikasi STECU

**Stempel Terlacak Elektronik untuk Citra Unggahan**

Tugas Besar Sistem Multimedia (CBK2CAB3), Fakultas Informatika, Telkom University Jakarta, 2026.

Disusun oleh: Abdullah Syafiq (103062500186), Tian Nugraha (103062500182), Nathan Yustisio H (103062500127),
Siti Zahrotul Fajriyah.

Semua tangkapan layar di buku ini memakai KTP dummy (`tests/fixtures/ktp_miring.bmp`) dengan data palsu.
Versi DOCX/PDF buku ini dibuat dari file Markdown ini.

---

## BAB 1 PENDAHULUAN

### 1.1 Mengenal STECU

Foto KTP diminta hampir di setiap urusan: daftar kos, sewa motor atau kamera, pendaftaran lomba, sampai
kepanitiaan. Biasanya foto itu dikirim begitu saja lewat chat. Setelah terkirim, pemiliknya tidak tahu lagi
foto itu disimpan di mana dan dipakai untuk apa. Kalau suatu hari foto itu muncul di tempat yang tidak
semestinya, pemiliknya juga tidak punya cara untuk tahu dari siapa foto itu bocor.

STECU (Stempel Terlacak Elektronik untuk Citra Unggahan) adalah aplikasi web untuk mengirim foto KTP dengan
lebih aman. Fotonya diluruskan dan dikompres di browser, lalu dibagikan lewat link khusus untuk setiap
penerima. Setiap penerima melihat salinan yang berbeda: ada tulisan merah berisi nama penerima dan tanggal,
serta tanda tersembunyi berisi kode penerima. Kalau salinan itu tersebar, halaman **Cek Pembocor** bisa
mencari link siapa yang menjadi asalnya.

### 1.2 Tujuan Aplikasi dan Buku Panduan

Aplikasi STECU dibuat untuk:

- meluruskan foto KTP yang diambil miring supaya rapi seperti hasil pindaian;
- memperkecil ukuran foto dengan format kompresi `.stecu` yang kualitasnya bisa diatur;
- membagikan foto lewat link per penerima yang bisa dibatasi sekali buka, 24 jam, atau 7 hari;
- memberi tanda pada setiap salinan supaya asal salinan yang bocor bisa dilacak.

Buku panduan ini menjelaskan cara menyiapkan, menjalankan, dan memakai ketiga halaman STECU langkah demi
langkah, ditambah tips dan jawaban untuk masalah yang sering muncul.

### 1.3 Sasaran Pengguna

Tabel 1. Pengguna STECU dan halaman yang dipakai

| Pengguna | Keperluan | Halaman |
|---|---|---|
| Pengirim | Pemilik KTP yang ingin mengirim fotonya ke pihak lain | `index.html` (Kirim foto) |
| Penerima | Pihak yang butuh foto KTP untuk verifikasi, misalnya pemilik kos atau panitia | `lihat.html` (lewat link) |
| Pemilik | Pengirim yang menemukan fotonya tersebar dan ingin tahu asalnya | `cek.html` (Cek Pembocor) |

---

## BAB 2 SPESIFIKASI PROGRAM DAN PERSIAPAN SISTEM

### 2.1 Kebutuhan Perangkat Keras

Tabel 2. Kebutuhan perangkat keras

| Perangkat | Keterangan |
|---|---|
| Laptop atau PC | Satu perangkat untuk menjalankan server dan membuka halaman STECU. Pengujian akhir memakai laptop Intel Core i5-1135G7 dengan RAM 16 GB. |
| Mouse atau trackpad | Untuk menandai dan menggeser 4 titik sudut kartu. |
| Kamera atau webcam | Opsional. Foto juga bisa diunggah dari file. |

### 2.2 Kebutuhan Perangkat Lunak

Tabel 3. Kebutuhan perangkat lunak

| Perangkat lunak | Keterangan |
|---|---|
| Sistem operasi | Windows, Linux, atau macOS. Pengujian akhir dilakukan di Windows 11. |
| Python | Python 3.10 atau lebih baru. Versi yang sudah diuji adalah Python 3.11.9. |
| Browser | Browser modern seperti Google Chrome, Microsoft Edge, atau Firefox. Yang sudah diuji adalah Google Chrome. |
| Library tambahan | Tidak ada. STECU tidak memakai paket `pip`, paket `npm`, framework, atau CDN. |

Tidak ada yang perlu dipasang selain Python. Server hanya memakai standard library Python, dan halaman web
memakai HTML, CSS, serta JavaScript murni. Node.js hanya dibutuhkan kalau ingin menjalankan tes otomatis,
bukan untuk memakai aplikasi.

### 2.3 Persiapan Folder

Pastikan folder proyek `stecu/` sudah ada di laptop, misalnya hasil unduhan dari repositori (lihat Lampiran 1).
Folder `data/` tidak perlu dibuat sendiri. Server membuatnya otomatis untuk menyimpan file `.stecu` dan daftar
link (`shares.json`).

---

## BAB 3 CARA MENJALANKAN PROGRAM

### 3.1 Membuka Terminal di Folder Proyek

1. Buka folder `stecu/` di File Explorer (Windows) atau Finder (macOS).
2. Buka terminal di folder itu. Di Windows, klik kanan di ruang kosong folder lalu pilih **Open in Terminal**,
   atau ketik `cmd` di address bar File Explorer lalu tekan Enter. Di macOS atau Linux, buka Terminal lalu
   pindah ke folder dengan perintah `cd`.
3. Pastikan Python sudah terpasang dengan perintah `python --version` (atau `python3 --version`).

### 3.2 Menjalankan Server

Ketik perintah berikut lalu tekan Enter:

```
python server.py
```

Di macOS atau Linux, pakai `python3 server.py`. Biarkan jendela terminal tetap terbuka selama aplikasi
dipakai. Untuk menghentikan server, tekan **Ctrl+C** di terminal.

### 3.3 Membuka Aplikasi di Browser

Buka browser lalu ketik alamat berikut:

```
http://localhost:8000
```

Halaman utama **Kirim foto** akan tampil. Di bagian atas ada menu **Kirim foto** dan **Cek Pembocor** untuk
berpindah halaman. Halaman penerima tidak ada di menu, karena hanya dibuka lewat link.

Server memakai alamat `localhost`, jadi aplikasi hanya bisa dibuka di laptop yang menjalankan server. Link
yang dibuat juga hanya bisa dibuka dari laptop yang sama.

---

## BAB 4 PETUNJUK PENGGUNAAN PROGRAM

### 4.1 Halaman Utama: Kirim Foto (`index.html`)

**Langkah 1: Ambil foto KTP**

1. Klik **Unggah foto** lalu pilih foto KTP (JPG, PNG, atau BMP).
2. Atau klik **Pakai kamera**. Browser akan meminta izin kamera; pilih **Allow** atau **Izinkan**. Setelah
   gambar kamera muncul, arahkan kartu lalu klik **Ambil foto**. Klik **Matikan kamera** bila batal.

Foto diolah di browser dan baru dikirim ke server saat link dibuat.

**Langkah 2: Tandai 4 sudut kartu**

1. Klik keempat sudut kartu di foto secara berurutan **searah jarum jam**: kiri-atas, kanan-atas, kanan-bawah,
   lalu kiri-bawah. Petunjuk di bawah judul **Tandai sudut kartu** memberi tahu sudut mana yang berikutnya.
2. Bila ada titik yang meleset, geser titik itu ke sudut kartu. Untuk mengulang dari awal, klik
   **Ulangi titik**.

![Gambar 1 Menandai 4 sudut kartu di halaman utama](../../stecu_simpan/laporan/gambar/ss1_sudut.png)

Gambar 1 memperlihatkan foto KTP dummy yang miring dengan keempat titik sudut bernomor 1 sampai 4. Garis
merah menghubungkan titik-titik itu mengikuti tepi kartu.

**Langkah 3: Luruskan kartu**

1. Bila perlu, centang **Jadikan abu-abu** dan/atau **Perjelas kontras hasil**. Keduanya mati secara bawaan.
   Abu-abu membuat file sedikit lebih kecil. Perjelas kontras membantu foto yang redup, tetapi pada foto yang
   sangat gelap ukuran file bisa membesar.
2. Klik **Luruskan Kartu**. Kartu diluruskan menjadi 856×540 pixel. Selama proses tampil tulisan
   "Memproses…".

**Langkah 4: Atur kualitas `.stecu`**

1. Geser slider **Kualitas** (1–100, bawaan 50). Kualitas rendah membuat file lebih kecil, tetapi tulisan di
   kartu bisa kabur.
2. Baca angka di bawah slider: **Ukuran mentah**, **Ukuran .stecu**, **Rasio**, dan **Kemiripan (PSNR)**.
   PSNR di atas 30 dB biasanya tidak terlihat bedanya oleh mata. Pada pengujian, kualitas 50 menghasilkan
   file rata-rata 113,8 KB dengan rasio 12,0 : 1 dan PSNR 34,84 dB.

**Langkah 5: Buat link aman**

1. Isi **Nama penerima**, misalnya `Kos Melati`. Nama berisi 1–40 karakter: huruf, angka, spasi, dan tanda
   `: / . - ,`. Pratinjau watermark untuk penerima itu langsung tampil di panel kanan.
2. Pilih masa berlaku: **Sekali buka**, **24 jam**, atau **7 hari**. Link sekali buka juga hanya berlaku
   paling lama 7 hari.
3. Klik **Buat Link Aman**. Link muncul di bawah tombol, lengkap dengan batas waktunya.
4. Klik **Salin** lalu kirim link itu ke penerima. Buat satu link terpisah untuk setiap penerima.

![Gambar 2 Hasil pelurusan, slider kualitas, dan link yang sudah dibuat](../../stecu_simpan/laporan/gambar/ss2_kompres.png)

Gambar 2 memperlihatkan panel kompresi di kiri dan kartu hasil pelurusan beserta pratinjau watermark di kanan.
Link untuk penerima Panitia Lomba sudah dibuat dan siap disalin.

**Langkah 6: Lihat riwayat pembagian**

Tabel **Riwayat pembagian** di bagian bawah halaman menampilkan 20 pembagian terakhir, yang terbaru di atas.
Kolomnya: Penerima, Dibuat, Berlaku sampai, Jenis link, dan Status (**Masih aktif**, **Sudah dibuka**, atau
**Kedaluwarsa**). Link aslinya tidak ditampilkan lagi di riwayat, jadi salin link sesaat setelah dibuat.

![Gambar 3 Tabel riwayat pembagian](../../stecu_simpan/laporan/gambar/ss3_riwayat.png)

Gambar 3 memperlihatkan tiga pembagian dummy untuk Kos Melati, Rental Motor, dan Panitia Lomba dengan masa
berlaku yang berbeda.

### 4.2 Halaman Penerima (`lihat.html`)

1. Penerima membuka link dari pengirim di browser. Halaman menampilkan tulisan "Membuka foto…" lalu foto KTP.
2. Foto tampil pada ukuran aslinya (1:1). Di seluruh kartu ada tulisan merah miring
   `HANYA UNTUK: <NAMA PENERIMA> <DD/MM/YY>`, dengan tanggal saat link dibuat.
3. Untuk menyimpan foto, **klik kanan foto lalu pilih Save image as / Simpan gambar sebagai**. Jangan
   menyimpan lewat tangkapan layar, karena tangkapan layar yang diperbesar atau diperkecil merusak tanda
   tersembunyi di foto.

![Gambar 4 Halaman penerima dengan watermark nama penerima](../../stecu_simpan/laporan/gambar/ss4_lihat.png)

Gambar 4 memperlihatkan salinan untuk Panitia Lomba. Tulisan `HANYA UNTUK: PANITIA LOMBA 18/12/26` diulang di
seluruh kartu, jadi tidak bisa dihilangkan hanya dengan memotong satu bagian.

Link sekali buka hanya bisa dibuka satu kali. Pada pembukaan berikutnya, atau setelah masa berlakunya habis,
halaman menampilkan pesan agar penerima meminta link baru ke pengirim.

### 4.3 Halaman Cek Pembocor (`cek.html`)

1. Klik menu **Cek Pembocor** di bagian atas halaman utama.
2. Klik **Unggah foto temuan** lalu pilih foto yang ditemukan, sebaiknya file **BMP atau PNG**. Pemeriksaan
   langsung berjalan setelah foto dipilih, dengan tulisan "Memeriksa…".
3. Baca hasilnya:
   - **Asal foto ditemukan**: halaman menampilkan nama penerima dan waktu link itu dibuat. Hasil ini
     menunjukkan asal salinannya, bukan bukti siapa yang menyebarkannya.
   - **Asal foto tidak diketahui**: tanda tersembunyi tidak terbaca, misalnya karena foto sudah dikompres
     ulang ke JPEG, diubah ukurannya, atau diputar. Hasil ini tidak menunjuk penerima mana pun. Tulisan merah
     di foto, bila masih terlihat, tetap bisa dibaca langsung.

![Gambar 5 Hasil Cek Pembocor untuk salinan Panitia Lomba](../../stecu_simpan/laporan/gambar/ss5_cek.png)

Gambar 5 memperlihatkan hasil pemeriksaan salinan milik Panitia Lomba. Halaman menunjuk Panitia Lomba beserta
waktu link dibuat. Foto temuan tampil di panel kanan.

---

## BAB 5 FITUR UTAMA DAN TIPS PENGGUNAAN

### 5.1 Fitur Utama

- **Koreksi perspektif.** Foto KTP yang miring diluruskan dari 4 titik sudut menjadi kartu 856×540 pixel.
  Pada pengujian, 10 dari 10 foto dummy miring berhasil diluruskan, termasuk yang miring 48° dan diputar 15°.
- **Kompresi `.stecu`.** Format kompresi buatan sendiri dengan kualitas yang bisa diatur, lengkap dengan
  ukuran, rasio, dan PSNR. Di kualitas 50, ukuran terbesar pada foto uji 125,3 KB.
- **Link per penerima.** Setiap penerima mendapat link sendiri dengan pilihan sekali buka, 24 jam, atau 7 hari.
  Pada pengujian, 50 dari 50 pembukaan kedua link sekali buka ditolak.
- **Watermark terlihat.** Tulisan merah `HANYA UNTUK: <PENERIMA> <DD/MM/YY>` menutupi seluruh kartu. Tulisan
  ini tetap terbaca walaupun foto dikirim lewat WhatsApp atau disimpan sebagai JPEG.
- **Watermark tersembunyi (LSB) yang tahan dipotong.** Kode penerima disisipkan di bit terakhir warna biru
  setiap pixel. Kode ini tetap terbaca dari foto utuh, potongan dari sisi mana pun, sampai potongan 30×30
  pixel.
- **Cek Pembocor.** Membaca kode tersembunyi dari foto temuan dan mencocokkannya dengan daftar penerima. Di
  seluruh pengujian tidak pernah ada penerima yang salah disebut.

### 5.2 Tips agar Hasil Pelacakan Akurat

- Simpan dan periksa foto dalam format **PNG atau BMP**. Jangan memakai JPEG.
- Kalau ingin menguji pelacakan, jangan mengirim foto lewat WhatsApp atau aplikasi chat lain, karena foto
  dikompres ulang menjadi JPEG dan tanda tersembunyinya hilang.
- Simpan foto dari halaman penerima lewat klik kanan, bukan tangkapan layar.
- Kalau terpaksa memakai tangkapan layar, pastikan **zoom browser 100%** dan skala tampilan Windows 100%,
  dan foto tampil 1:1. Di Chrome dengan skala 100%, kartu tampil ukuran asli pada jendela selebar 1280 pixel
  atau lebih.
- Potong foto temuan sampai kartu mengisi sebagian besar gambar. Jangan memperbesar atau memperkecil
  gambarnya.
- Pakai kualitas sekitar 50. Pada pengujian, teks kartu masih terbaca di kualitas 50, sedangkan kualitas yang
  lebih rendah membuat tulisan bisa kabur.
- Selalu pakai KTP dummy saat mencoba aplikasi, misalnya `ktp_miring.bmp` di folder `tests/fixtures/`.

---

## BAB 6 TROUBLESHOOTING DAN FAQ

**T: Muncul pesan "Izin kamera ditolak". Apa yang harus dilakukan?**

J: Browser memblokir kamera. Klik ikon kamera atau gembok di address bar, ubah izin kamera menjadi
**Allow/Izinkan**, lalu muat ulang halaman. Kalau muncul "Tidak ada kamera di perangkat ini" atau "Kamera
tidak bisa dibuka", tutup aplikasi lain yang memakai kamera, atau pakai **Unggah foto** saja. Catatan:
pengambilan foto lewat kamera belum termasuk dalam pengujian akhir.

**T: Muncul pesan "Urutan titik belum benar" saat meluruskan.**

J: Titik harus ditandai searah jarum jam: kiri-atas, kanan-atas, kanan-bawah, kiri-bawah. Klik
**Ulangi titik** lalu tandai lagi. Pesan "Ada titik sudut yang bertumpuk" atau "Ada tiga titik yang hampir
segaris" berarti ada titik yang tidak berada di sudut kartu; geser titik itu ke sudut yang benar.

**T: Muncul pesan "File .stecu lebih dari 2 MB".**

J: Server hanya menerima file `.stecu` sampai 2 MB. Turunkan slider kualitas, atau matikan opsi
**Perjelas kontras hasil**, lalu buat link lagi.

**T: Muncul pesan "Gambar ini terlalu besar untuk diperiksa" di Cek Pembocor.**

J: Foto temuan dibatasi 8 MB setelah diubah ke BMP. Potong foto sampai kartu mengisi sebagian besar gambar,
lalu unggah lagi. Jangan memperkecil fotonya, karena tanda tersembunyinya akan hilang.

**T: Link tidak bisa dibuka.**

J: Baca pesan di halaman penerima:

- "Link tidak dikenal" (kode 404): alamat link salah atau terpotong saat disalin. Salin ulang link lengkapnya.
- "Link ini hanya bisa dibuka sekali dan sudah dibuka" (kode 410): link sekali buka sudah dipakai.
- "Link ini sudah kedaluwarsa" (kode 410): masa berlaku link sudah habis.

Untuk dua kasus terakhir, pengirim perlu membuat link baru. Pastikan juga link dibuka di laptop yang
menjalankan server.

**T: Hasil Cek Pembocor "Asal foto tidak diketahui". Kenapa?**

J: Tanda tersembunyi di foto tidak terbaca. Penyebab yang umum:

- foto pernah disimpan sebagai JPEG atau dikirim lewat WhatsApp;
- foto diperkecil, diperbesar, atau diputar;
- foto berasal dari tangkapan layar yang tidak 1:1, misalnya dari layar HP (kartu tampil lebih kecil dari
  ukuran aslinya). Tangkapan layar dengan zoom browser selain 100% atau skala tampilan Windows 125%/150%
  diperkirakan juga tidak terbaca, karena gambarnya ikut diperbesar; kondisi ini belum diuji langsung;
- kartu hanya mengisi bagian kecil dari gambar, atau lebih dari separuh foto tertutup atau rusak.

Aplikasi sengaja menjawab "tidak diketahui" daripada menebak, supaya tidak salah menuduh penerima. Pada
pengujian, 500 dari 500 foto JPEG dilaporkan tidak terbaca, dan tidak ada satu pun yang menunjuk penerima
yang salah. Tulisan merah di foto tetap bisa dibaca untuk mengetahui nama penerimanya.

**T: Muncul pesan "Server tidak bisa dihubungi".**

J: `server.py` belum dijalankan atau sudah dihentikan. Jalankan `python server.py` di folder `stecu/`
(Bab 3.2), pastikan terminalnya tetap terbuka, lalu coba lagi.

---

## BAB 7 PENUTUP

Buku panduan ini menjelaskan cara menjalankan STECU dan memakai ketiga halamannya: mengirim foto KTP lewat
link aman, membuka foto sebagai penerima, dan melacak asal salinan yang bocor. Watermark terlihat menjadi
perlindungan utama karena tetap terbaca dalam kondisi apa pun, sedangkan watermark tersembunyi membantu
melacak asal salinan selama fotonya disimpan tanpa kompresi ulang.

STECU masih punya batasan. Aplikasi hanya bisa dibuka di laptop yang menjalankan server, file `.stecu` di
server belum dienkripsi, dan tanda tersembunyi hilang bila foto dikompres ulang ke JPEG. STECU juga tidak
menggantikan verifikasi identitas resmi. Kritik dan saran untuk pengembangan aplikasi ini sangat kami
harapkan.

---

## LAMPIRAN

### Lampiran 1. Tautan Repositori

Kode sumber dan dokumentasi STECU: https://github.com/Sapiiik/stecu

### Lampiran 2. Cuplikan Kode Inti

**Batas Canvas (`web/canvas-io.js`).** Canvas hanya dipakai di file ini, untuk membaca dan menampilkan pixel.
Semua pengolahan gambar dikerjakan kode buatan sendiri di `web/core/`.

```
export function bacaPixel(sumber) {
  const width = sumber.naturalWidth || sumber.videoWidth || sumber.width;
  const height = sumber.naturalHeight || sumber.videoHeight || sumber.height;
  const kanvas = document.createElement('canvas');
  kanvas.width = width;
  kanvas.height = height;
  const ctx = kanvas.getContext('2d');
  ctx.drawImage(sumber, 0, 0); // ukuran asli, tanpa crop dan tanpa skala
  const gambar = ctx.getImageData(0, 0, width, height);
  return { width, height, data: gambar.data };
}

export function tampilkanPixel(canvasEl, pixel) {
  canvasEl.width = pixel.width;
  canvasEl.height = pixel.height;
  const ctx = canvasEl.getContext('2d');
  ctx.putImageData(new ImageData(pixel.data, pixel.width, pixel.height), 0, 0);
}
```

**Menyisipkan kode penerima ke LSB (`web/core/watermark.js`).** Setiap pixel menyimpan satu bit dari pola
80 bit di bit terakhir warna biru. Posisi bit dihitung dari `(x + 7·y) mod 80`, sehingga pola tetap bisa
ditemukan walaupun gambar dipotong.

```
export function sisipkanLsb(pixel, id) {
  const { width, height } = pixel;
  const data = new Uint8ClampedArray(pixel.data);
  const pola = buatPola(id);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const i = (y * width + x) * 4 + 2;
      data[i] = (data[i] & 254) | pola[(x + 7 * y) % 80];
    }
  }
  return { width, height, data };
}
```

**Keputusan Cek Pembocor (`core_py/watermark.py`).** Penerima hanya disebut bila kecocokan minimal 0,75 dan
tepat satu calon kode terdaftar. Selain itu hasilnya "tidak terbaca".

```
def putuskan_id(hasil_baca, id_terdaftar):
    kecocokan, calon_id = hasil_baca
    cocok = [calon for calon in calon_id if calon in id_terdaftar]
    if kecocokan >= BATAS_KECOCOKAN and len(cocok) == 1:
        return cocok[0]
    return None
```
