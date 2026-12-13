// Pembantu tests/uji_akhir.py: menjalankan bagian JavaScript untuk 10 foto uji.
// Untuk setiap foto: bacaBmp → luruskan → kompresStecu q=30/50/80 → dekompresStecu, lalu mengukur
// ukuran, PSNR, dan waktu. Yang ditulis ke <folder-hasil>:
//   foto_NN_q50.stecu  file yang nanti dikirim ke server
//   foto_NN_q50.rgb    hasil dekompres JS (R,G,B per pixel), dibandingkan dengan decode Python
//   hasil.json         semua angka
// Pemakaian:  node tests/uji_akhir.mjs <folder-foto> <folder-hasil>

import { readFileSync, writeFileSync } from 'node:fs';
import { cpus } from 'node:os';
import { join } from 'node:path';
import { bacaBmp } from '../web/core/bmp.js';
import { bacaHeaderStecu, dekompresStecu, hitungPSNR, kompresStecu } from '../web/core/kompresi.js';
import { luruskan } from '../web/core/perspektif.js';
import { jadikanGrayscale, regangkanKontras } from '../web/core/tingkatkan.js';

const KUALITAS = [30, 50, 80];
const ULANGAN = 5;                  // setiap waktu = median dari 5 kali menjalankan
const PUTARAN = 10;                 // kompres → dekompres berulang
const BATAS_UKURAN = 200 * 1024;    // target < 200 KB

const [folderFoto, folderHasil] = process.argv.slice(2);
const bacaGambar = (nama) => bacaBmp(new Uint8Array(readFileSync(join(folderFoto, nama))));

// Jalankan fungsi ULANGAN kali. Output: hasil terakhir dan median waktunya (milidetik).
function ukur(fungsi) {
  const waktu = [];
  let hasil;
  for (let i = 0; i < ULANGAN; i++) {
    const mulai = performance.now();
    hasil = fungsi();
    waktu.push(performance.now() - mulai);
  }
  waktu.sort((a, b) => a - b);
  return { hasil, ms: waktu[(ULANGAN - 1) / 2] };
}

// Rata-rata selisih mutlak R, G, B: seluruh kartu, dan khusus bingkai 8 pixel paling tepi.
// Kalau tepi kartu tidak lurus, meja ikut masuk ke bingkai sehingga selisih tepinya besar.
function rataSelisih(a, b) {
  const jumlah = { kartu: 0, tepi: 0 };
  const banyak = { kartu: 0, tepi: 0 };
  for (let y = 0; y < a.height; y++) {
    for (let x = 0; x < a.width; x++) {
      const i = (y * a.width + x) * 4;
      const selisih = (Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i + 1] - b.data[i + 1])
        + Math.abs(a.data[i + 2] - b.data[i + 2])) / 3;
      jumlah.kartu += selisih;
      banyak.kartu++;
      if (x < 8 || y < 8 || x >= a.width - 8 || y >= a.height - 8) {
        jumlah.tepi += selisih;
        banyak.tepi++;
      }
    }
  }
  return { kartu: jumlah.kartu / banyak.kartu, tepi: jumlah.tepi / banyak.tepi };
}

function headerBenar(file, gambar, kualitas) {
  const h = bacaHeaderStecu(file);
  return h.versi === 1 && h.width === gambar.width && h.height === gambar.height && h.kualitas === kualitas;
}

function tanpaAlpha({ width, height, data }) {
  const rgb = new Uint8Array(width * height * 3);
  for (let i = 0; i < width * height; i++) rgb.set(data.subarray(i * 4, i * 4 + 3), i * 3);
  return rgb;
}

// Kualitas tertinggi yang ukurannya masih di bawah 200 KB, dan ukuran file pada kualitas 100.
function cariBatas(gambar) {
  const ukuranQ100 = kompresStecu(gambar, 100).length;
  let kualitasMaks = 99;
  while (kualitasMaks > 1 && kompresStecu(gambar, kualitasMaks).length >= BATAS_UKURAN) kualitasMaks--;
  return { kualitasMaks, ukuranQ100 };
}

function ujiFoto({ nama, sudut }) {
  const foto = bacaGambar(`${nama}.bmp`);
  const { hasil: kartu, ms: msLuruskan } = ukur(() => luruskan(foto, sudut));
  const selisih = rataSelisih(kartu, bacaGambar(nama.replace('foto', 'lurus') + '.bmp'));

  const kualitas = {};
  for (const q of KUALITAS) {
    const { hasil: file, ms: msKompres } = ukur(() => kompresStecu(kartu, q));
    const { hasil: kembali, ms: msDekompres } = ukur(() => dekompresStecu(file));
    kualitas[q] = {
      ukuran: file.length, psnr: hitungPSNR(kartu, kembali), msKompres, msDekompres,
      headerBenar: headerBenar(file, kartu, q),
    };
    writeFileSync(join(folderHasil, `${nama}_q${q}.stecu`), file);
    writeFileSync(join(folderHasil, `${nama}_q${q}.rgb`), tanpaAlpha(kembali));
  }

  // Pengaruh pilihan kontras dan grayscale pada q=50. PSNR dibandingkan dengan gambar sebelum dikompres.
  const berkontras = regangkanKontras(kartu);
  const abu = jadikanGrayscale(kartu);
  const varian = {};
  for (const [jenis, gambar] of [
    ['kontras', berkontras], ['grayscale', abu], ['grayscale + kontras', regangkanKontras(abu)],
  ]) {
    const file = kompresStecu(gambar, 50);
    varian[jenis] = { ukuran: file.length, psnr: hitungPSNR(gambar, dekompresStecu(file)) };
  }

  // Kompres lalu dekompres berulang kali: hasil putaran sebelumnya dikompres lagi
  const putaran = [];
  let gambar = kartu;
  for (let i = 0; i < PUTARAN; i++) {
    const file = kompresStecu(gambar, 50);
    gambar = dekompresStecu(file);
    putaran.push({
      ukuran: file.length, psnr: hitungPSNR(kartu, gambar),
      benar: headerBenar(file, kartu, 50) && gambar.width === kartu.width && gambar.height === kartu.height,
    });
  }

  return {
    nama, msLuruskan, selisih, kualitas, varian, putaran,
    batas: cariBatas(kartu), batasKontras: cariBatas(berkontras),
    ukuranMentah: kartu.width * kartu.height * 3,
  };
}

const daftar = JSON.parse(readFileSync(join(folderFoto, 'sudut_foto.json'), 'utf8'));
writeFileSync(join(folderHasil, 'hasil.json'), JSON.stringify({
  cpu: cpus()[0].model.trim(), node: process.version, foto: daftar.map(ujiFoto),
}));
