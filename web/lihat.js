// lihat.js: halaman penerima. Minta gambar ke server lewat token di link, lalu tampilkan.
// Server mengirim BMP 24-bit; dibaca dengan bacaBmp() buatan sendiri dan ditampilkan
// HANYA lewat tampilkanPixel() di canvas-io.js.

import { tampilkanPixel } from './canvas-io.js';
import { bacaBmp } from './core/bmp.js';

const status = document.getElementById('status');
const lembar = document.getElementById('lembar-lihat');
const kanvas = document.getElementById('kanvas-lihat');
const info = document.getElementById('info-lihat');
const meja = document.getElementById('meja-lihat');

// Tampilkan alasan gagal; meja foto disembunyikan karena tidak ada yang bisa ditampilkan.
function tampilkanGalat(teks) {
  status.textContent = teks;
  status.classList.add('galat');
  meja.hidden = true;
}

async function bukaFoto() {
  const token = new URLSearchParams(location.search).get('t');
  if (!token) {
    tampilkanGalat('Link tidak lengkap. Salin ulang seluruh link dari pengirim.');
    return;
  }
  let jawaban;
  try {
    jawaban = await fetch(`/api/lihat?t=${encodeURIComponent(token)}`, { cache: 'no-store' });
  } catch {
    tampilkanGalat('Server tidak bisa dihubungi. Periksa koneksi internet, lalu muat ulang halaman.');
    return;
  }
  if (!jawaban.ok) {
    // Server menjelaskan alasannya dalam JSON {galat}: tidak dikenal, kedaluwarsa, atau sudah dibuka
    const isi = await jawaban.json().catch(() => ({}));
    tampilkanGalat(isi.galat || 'Foto tidak bisa dibuka.');
    return;
  }
  try {
    const pixel = bacaBmp(new Uint8Array(await jawaban.arrayBuffer()));
    tampilkanPixel(kanvas, pixel);
    info.textContent = `${pixel.width} × ${pixel.height} piksel`;
  } catch {
    tampilkanGalat('Foto yang diterima rusak. Minta pengirim membuat link baru.');
    return;
  }
  status.textContent = '';
  lembar.hidden = false;
}

bukaFoto();
