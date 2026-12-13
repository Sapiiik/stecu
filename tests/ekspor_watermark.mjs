// Pembantu tes paritas JS ↔ Python (dipanggil oleh tests/test_watermark.py).
// Membaca <folder>/kasus.json dan <nama>.rgb (3 byte R,G,B per pixel), lalu menulis untuk setiap kasus:
//   <nama>.terlihat.bmp  gambar + watermark terlihat
//   <nama>.kartu.bmp     gambar + watermark terlihat + LSB
// Teks watermark dan hasil bacaLsb dicetak sebagai JSON.
// Pemakaian:  node tests/ekspor_watermark.mjs <folder>

import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { tulisBmp } from '../web/core/bmp.js';
import {
  teksWatermark, pasangWatermarkTerlihat, sisipkanLsb, bacaLsb,
} from '../web/core/watermark.js';

const folder = process.argv[2];

function bacaRgb(nama, width, height) {
  const rgb = readFileSync(join(folder, `${nama}.rgb`));
  const data = new Uint8ClampedArray(width * height * 4);
  for (let i = 0; i < width * height; i++) {
    data.set([rgb[i * 3], rgb[i * 3 + 1], rgb[i * 3 + 2], 255], i * 4);
  }
  return { width, height, data };
}

// Buang seperempat bagian kiri dan atas.
function potong({ width, height, data }) {
  const x0 = Math.floor(width / 4);
  const y0 = Math.floor(height / 4);
  const hasil = new Uint8ClampedArray((width - x0) * (height - y0) * 4);
  for (let y = y0; y < height; y++) {
    hasil.set(data.subarray((y * width + x0) * 4, (y + 1) * width * 4), (y - y0) * (width - x0) * 4);
  }
  return { width: width - x0, height: height - y0, data: hasil };
}

const jawaban = {};
for (const { nama, width, height, penerima, waktu, id } of JSON.parse(readFileSync(join(folder, 'kasus.json'), 'utf8'))) {
  const asli = bacaRgb(nama, width, height);
  const teks = teksWatermark(penerima, waktu);
  const terlihat = pasangWatermarkTerlihat(asli, teks);
  const kartu = sisipkanLsb(terlihat, id);
  writeFileSync(join(folder, `${nama}.terlihat.bmp`), tulisBmp(terlihat));
  writeFileSync(join(folder, `${nama}.kartu.bmp`), tulisBmp(kartu));
  jawaban[nama] = { teks, utuh: bacaLsb(kartu), potongan: bacaLsb(potong(kartu)), asli: bacaLsb(asli) };
}
console.log(JSON.stringify(jawaban));
