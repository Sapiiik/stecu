// Pembantu tes kecocokan JS ↔ Python (dipanggil oleh tests/test_stecu_codec.py).
// Mengompres beberapa gambar dengan kompresi.js, lalu menyimpan untuk setiap kasus:
//   <nama>.stecu  file buatan JS
//   <nama>.rgb    hasil dekompres JS, 3 byte (R,G,B) per pixel, baris dari atas
// Pemakaian:  node tests/ekspor_stecu.mjs <folder-tujuan>

import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { bacaBmp } from '../web/core/bmp.js';
import { kompresStecu, dekompresStecu } from '../web/core/kompresi.js';

const folder = process.argv[2];
const ktp = bacaBmp(new Uint8Array(readFileSync(new URL('./fixtures/ktp_lurus.bmp', import.meta.url))));

// Gambar kecil dengan pola warna tajam (banyak koefisien AC, tepi padding).
function polaTajam(width, height) {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let i = 0; i < width * height; i++) {
    data[i * 4] = (i * 53) % 256;
    data[i * 4 + 1] = (i * 97 + 40) % 256;
    data[i * 4 + 2] = i % 2 ? 255 : 0;
    data[i * 4 + 3] = 255;
  }
  return { width, height, data };
}
const ganjil = polaTajam(37, 23);

const kasus = [
  ['ktp_q30', ktp, 30],
  ['ktp_q50', ktp, 50],
  ['ktp_q80', ktp, 80],
  ['ganjil_q1', ganjil, 1],
  ['ganjil_q100', ganjil, 100],
  ['satu_pixel_q50', polaTajam(1, 1), 50],
  ['sempit_q70', polaTajam(3, 65), 70],
  ['lebar_q95', polaTajam(129, 17), 95],
];

for (const [nama, pixel, kualitas] of kasus) {
  const file = kompresStecu(pixel, kualitas);
  const hasil = dekompresStecu(file);
  const rgb = new Uint8Array(hasil.width * hasil.height * 3);
  for (let i = 0; i < hasil.width * hasil.height; i++) {
    rgb[i * 3] = hasil.data[i * 4];
    rgb[i * 3 + 1] = hasil.data[i * 4 + 1];
    rgb[i * 3 + 2] = hasil.data[i * 4 + 2];
  }
  writeFileSync(join(folder, `${nama}.stecu`), file);
  writeFileSync(join(folder, `${nama}.rgb`), rgb);
}
console.log(kasus.map(([nama]) => nama).join(' '));
