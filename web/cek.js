// cek.js: halaman Cek Pembocor. Foto temuan dibaca pixel-nya, ditulis ulang sebagai BMP 24-bit
// dengan tulisBmp() buatan sendiri, lalu dikirim ke server. Server yang membaca watermark LSB
// dan mencocokkan ID-nya, karena daftar penerima hanya ada di server.
// Pixel dibaca dan ditampilkan HANYA lewat canvas-io.js.

import { bacaPixel, tampilkanPixel } from './canvas-io.js';
import { tulisBmp } from './core/bmp.js';

const inputTemuan = document.getElementById('input-temuan');
const statusCek = document.getElementById('status-cek');
const hasilDitemukan = document.getElementById('hasil-ditemukan');
const namaPenerima = document.getElementById('nama-penerima');
const tanggalLink = document.getElementById('tanggal-link');
const hasilTidakTerbaca = document.getElementById('hasil-tidak-terbaca');
const alasanCek = document.getElementById('alasan-cek');
const galatCek = document.getElementById('galat-cek');
const kosong = document.getElementById('kosong');
const lembarTemuan = document.getElementById('lembar-temuan');
const kanvasTemuan = document.getElementById('kanvas-temuan');
const infoTemuan = document.getElementById('info-temuan');

// Batas ukuran foto untuk POST /api/cek (SPEC Modul 3).
const BATAS_FOTO_CEK = 8 * 1024 * 1024;

// Nomor foto yang terakhir dipilih. Setiap pemeriksaan mengingat nomornya sendiri; bila nomornya
// sudah bukan yang terakhir, hasilnya milik foto lama dan tidak boleh ditampilkan.
let nomorTerakhir = 0;

// Kosongkan ketiga keadaan hasil (ditemukan, tidak terbaca, gagal) dan isi baris status.
function bersihkanHasil(teksStatus) {
  statusCek.textContent = teksStatus;
  hasilDitemukan.hidden = true;
  hasilTidakTerbaca.hidden = true;
  galatCek.textContent = '';
}

function tampilkanGalat(teks) {
  bersihkanHasil('');
  galatCek.textContent = teks;
}

// Waktu dari server (detik sejak 1970) dalam WIB, sama dengan tanggal di watermark terlihat.
function formatWaktuWib(detik) {
  const teks = new Date(detik * 1000).toLocaleString('id-ID', {
    day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit',
    timeZone: 'Asia/Jakarta',
  });
  return `${teks} WIB`;
}

// Ukuran file yang akan dibuat tulisBmp(): header 54 byte + baris yang dipadding ke kelipatan 4.
function ukuranBmp(lebar, tinggi) {
  return 54 + Math.ceil((lebar * 3) / 4) * 4 * tinggi;
}

// Buka file gambar lewat <img> lalu baca pixel-nya. Melempar galat bila bukan gambar.
async function bukaGambar(file) {
  const alamat = URL.createObjectURL(file);
  const img = new Image();
  img.src = alamat;
  try {
    await img.decode();
    return bacaPixel(img);
  } finally {
    URL.revokeObjectURL(alamat);
  }
}

function tampilkanJawaban(isi) {
  if (isi.ditemukan === true) {
    bersihkanHasil('');
    namaPenerima.textContent = isi.penerima;
    tanggalLink.textContent = `Link dibuat ${formatWaktuWib(isi.dibuat)}.`;
    hasilDitemukan.hidden = false;
  } else if (isi.ditemukan === false) {
    bersihkanHasil('');
    alasanCek.textContent = isi.alasan;
    hasilTidakTerbaca.hidden = false;
  } else {
    tampilkanGalat('Jawaban server tidak lengkap. Unggah fotonya sekali lagi.');
  }
}

async function periksa(file) {
  const nomor = ++nomorTerakhir;
  bersihkanHasil('Memeriksa…');
  lembarTemuan.hidden = true;
  kosong.hidden = false;

  let pixel;
  try {
    pixel = await bukaGambar(file);
  } catch {
    if (nomor === nomorTerakhir) {
      tampilkanGalat('File ini tidak bisa dibaca sebagai gambar. Pilih file BMP atau PNG.');
    }
    return;
  }
  if (nomor !== nomorTerakhir) return;
  tampilkanPixel(kanvasTemuan, pixel);
  infoTemuan.textContent = `${pixel.width} × ${pixel.height} piksel`;
  kosong.hidden = true;
  lembarTemuan.hidden = false;

  if (ukuranBmp(pixel.width, pixel.height) > BATAS_FOTO_CEK) {
    tampilkanGalat('Gambar ini terlalu besar untuk diperiksa. Potong sampai kartu mengisi sebagian besar '
      + 'gambar, lalu unggah lagi. Jangan diperkecil, karena tanda tersembunyinya akan hilang.');
    return;
  }

  let jawaban;
  try {
    jawaban = await fetch('/api/cek', {
      method: 'POST',
      headers: { 'Content-Type': 'image/bmp' },
      body: tulisBmp(pixel),
    });
  } catch {
    if (nomor === nomorTerakhir) {
      tampilkanGalat('Server tidak bisa dihubungi. Pastikan server.py berjalan, lalu unggah fotonya lagi.');
    }
    return;
  }
  const isi = await jawaban.json().catch(() => ({}));
  if (nomor !== nomorTerakhir) return;
  if (jawaban.ok) tampilkanJawaban(isi);
  else tampilkanGalat(`Foto belum bisa diperiksa. ${isi.galat || `Server menjawab ${jawaban.status}.`}`);
}

inputTemuan.addEventListener('change', () => {
  const file = inputTemuan.files[0];
  if (!file) return;
  inputTemuan.value = ''; // supaya file yang sama bisa dipilih lagi
  periksa(file);
});
