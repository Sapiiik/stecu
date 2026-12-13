// Tes algoritma JS di web/core/. Jalankan:  node tests/test_core.mjs
// Tanpa library tes: cukup fungsi uji() kecil di bawah.

import { readFileSync } from 'node:fs';
import { selesaikanSPL } from '../web/core/matriks.js';
import { hitungHomografi, terapkanHomografi, luruskan } from '../web/core/perspektif.js';
import { jadikanGrayscale, regangkanKontras } from '../web/core/tingkatkan.js';
import { bacaBmp, tulisBmp } from '../web/core/bmp.js';
import {
  teksWatermark, pasangWatermarkTerlihat, crc8, sisipkanLsb, bacaLsb,
} from '../web/core/watermark.js';
import {
  TABEL_LUMINANCE, TABEL_KROMINANS, tabelKuantisasi, dct8x8, idct8x8,
  kodekanBlok, dekodekanBlok, kompresStecu, dekompresStecu, bacaHeaderStecu, hitungPSNR,
} from '../web/core/kompresi.js';

const FIXTURE = new URL('./fixtures/', import.meta.url);
let gagal = 0;

function uji(nama, fungsi) {
  try {
    fungsi();
    console.log(`  lulus  ${nama}`);
  } catch (galat) {
    gagal++;
    console.log(`  GAGAL  ${nama}\n         ${galat.message}`);
  }
}

function pastikan(kondisi, pesan) {
  if (!kondisi) throw new Error(pesan);
}

function bacaFixture(nama) {
  return bacaBmp(new Uint8Array(readFileSync(new URL(nama, FIXTURE))));
}

// Rata-rata selisih mutlak R,G,B dua gambar berukuran sama.
function rataSelisih(a, b) {
  let total = 0;
  for (let i = 0; i < a.data.length; i += 4) {
    total += Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i + 1] - b.data[i + 1])
      + Math.abs(a.data[i + 2] - b.data[i + 2]);
  }
  return total / (a.width * a.height * 3);
}

console.log('matriks.js');

uji('selesaikanSPL menemukan solusi yang diketahui (butuh tukar baris)', () => {
  // Elemen A[0][0] = 0, jadi tanpa partial pivoting akan gagal (bagi nol).
  const A = [[0, 2, 1], [1, 1, 1], [2, 1, 3]];
  const xBenar = [1, 2, 3];
  const b = A.map((baris) => baris.reduce((s, a, j) => s + a * xBenar[j], 0));
  const x = selesaikanSPL(A, b);
  x.forEach((nilai, i) => pastikan(Math.abs(nilai - xBenar[i]) < 1e-9, `x[${i}] = ${nilai}`));
});

uji('selesaikanSPL menolak matriks singular', () => {
  let ditolak = false;
  try { selesaikanSPL([[1, 2], [2, 4]], [3, 6]); } catch { ditolak = true; }
  pastikan(ditolak, 'seharusnya melempar galat');
});

console.log('perspektif.js');

uji('homografi memetakan 4 titik asal ke 4 titik tujuan, error < 0.01 px', () => {
  const asal = [[0, 0], [856, 0], [856, 540], [0, 540]];
  const tujuan = [[230, 110], [820, 170], [900, 640], [90, 600]];
  const H = hitungHomografi(asal, tujuan);
  pastikan(H[2][2] === 1, 'h33 harus 1');
  asal.forEach(([x, y], i) => {
    const [u, v] = terapkanHomografi(H, x, y);
    const error = Math.hypot(u - tujuan[i][0], v - tujuan[i][1]);
    pastikan(error < 0.01, `titik ${i}: error ${error}`);
  });
});

uji('homografi titik acak (bukan persegi) juga tepat', () => {
  const asal = [[12.5, 40], [300, 8], [350, 260], [5, 230]];
  const tujuan = [[0, 0], [856, 0], [856, 540], [0, 540]];
  const H = hitungHomografi(asal, tujuan);
  asal.forEach(([x, y], i) => {
    const [u, v] = terapkanHomografi(H, x, y);
    pastikan(Math.hypot(u - tujuan[i][0], v - tujuan[i][1]) < 0.01, `titik ${i}`);
  });
});

uji('luruskan fixture KTP miring menghasilkan 856×540 yang mirip KTP lurus', () => {
  const miring = bacaFixture('ktp_miring.bmp');
  const { sudut } = JSON.parse(readFileSync(new URL('ktp_miring_sudut.json', FIXTURE), 'utf8'));
  const hasil = luruskan(miring, sudut);
  pastikan(hasil.width === 856 && hasil.height === 540, `ukuran ${hasil.width}×${hasil.height}`);
  pastikan(hasil.data.length === 856 * 540 * 4, 'panjang data salah');
  pastikan(hasil.data instanceof Uint8ClampedArray, 'data harus Uint8ClampedArray');
  const selisih = rataSelisih(hasil, bacaFixture('ktp_lurus.bmp'));
  console.log(`         rata-rata selisih dengan ktp_lurus.bmp: ${selisih.toFixed(2)} (dari 255)`);
  pastikan(selisih < 6, `terlalu beda: ${selisih}`);
});

uji('luruskan dengan sudut = tepi gambar mengembalikan gambar yang sama', () => {
  const lurus = bacaFixture('ktp_lurus.bmp');
  const hasil = luruskan(lurus, [[0, 0], [856, 0], [856, 540], [0, 540]]);
  pastikan(rataSelisih(hasil, lurus) < 0.01, 'seharusnya identik');
});

// Pastikan fungsi melempar Error yang pesannya mengandung kataKunci.
function pastikanDitolak(fungsi, kataKunci) {
  try {
    fungsi();
  } catch (galat) {
    pastikan(galat.message.includes(kataKunci), `pesan tidak sesuai: "${galat.message}"`);
    return;
  }
  throw new Error('seharusnya melempar galat');
}

const fotoKecil = { width: 400, height: 400, data: new Uint8ClampedArray(400 * 400 * 4) };

uji('luruskan menolak 3 sudut segaris', () => {
  pastikanDitolak(() => luruskan(fotoKecil, [[0, 0], [100, 0], [200, 0], [50, 300]]), 'segaris');
});

uji('luruskan menolak sudut yang urutannya bersilang', () => {
  pastikanDitolak(() => luruskan(fotoKecil, [[0, 0], [300, 300], [300, 0], [0, 300]]), 'Urutan');
});

uji('luruskan menolak urutan berlawanan jarum jam', () => {
  pastikanDitolak(() => luruskan(fotoKecil, [[0, 0], [0, 300], [300, 300], [300, 0]]), 'Urutan');
});

uji('luruskan menolak titik yang bertumpuk', () => {
  pastikanDitolak(() => luruskan(fotoKecil, [[10, 10], [10.3, 10], [300, 300], [0, 300]]), 'bertumpuk');
});

console.log('bmp.js');

uji('bacaBmp menolak file yang terpotong', () => {
  const utuh = new Uint8Array(readFileSync(new URL('ktp_lurus.bmp', FIXTURE)));
  pastikanDitolak(() => bacaBmp(utuh.slice(0, 1000)), 'terpotong');
});

uji('bacaBmp menolak file bukan BMP', () => {
  pastikanDitolak(() => bacaBmp(new Uint8Array(100)), 'Bukan file BMP');
});

uji('tulisBmp: header, urutan B,G,R, baris dari bawah, dan padding gambar 2×2', () => {
  // Baris atas merah, hijau; baris bawah biru, putih. Satu baris 2·3 = 6 byte, dipadding jadi 8.
  const data = new Uint8ClampedArray([255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 255, 255, 255, 255]);
  const file = tulisBmp({ width: 2, height: 2, data });
  pastikan(file.length === 70, `panjang ${file.length}`);
  // "BM", ukuran file 70, 0, awal data pixel 54
  pastikan([...file.slice(0, 14)].join() === '66,77,70,0,0,0,0,0,0,0,54,0,0,0', 'header file');
  const isi = [...file.slice(54)].join();
  pastikan(isi === '255,0,0,255,255,255,0,0,0,0,255,0,255,0,0,0', `data pixel ${isi}`);
});

uji('tulisBmp lalu bacaBmp mengembalikan gambar yang sama (lebar ganjil)', () => {
  const data = new Uint8ClampedArray(5 * 3 * 4);
  for (let i = 0; i < data.length; i++) data[i] = i % 4 === 3 ? 255 : (i * 37) % 256;
  const hasil = bacaBmp(tulisBmp({ width: 5, height: 3, data }));
  pastikan(hasil.width === 5 && hasil.height === 3, 'ukuran');
  pastikan(hasil.data.join() === data.join(), 'isi pixel');
});

uji('tulisBmp(bacaBmp(fixture)) sama byte demi byte dengan fixture', () => {
  const asli = readFileSync(new URL('ktp_lurus.bmp', FIXTURE));
  pastikan(asli.equals(tulisBmp(bacaBmp(new Uint8Array(asli)))), 'seharusnya identik');
});

uji('tulisBmp menolak panjang data yang tidak sesuai ukuran', () => {
  pastikanDitolak(() => tulisBmp({ width: 2, height: 2, data: new Uint8ClampedArray(12) }), 'Panjang data');
});

console.log('watermark.js');

// Gambar satu warna untuk tes watermark.
function gambarPolos(width, height, nilai) {
  const data = new Uint8ClampedArray(width * height * 4).fill(nilai);
  for (let i = 3; i < data.length; i += 4) data[i] = 255;
  return { width, height, data };
}

uji('teksWatermark: huruf kapital dan tanggal WIB di sekitar tengah malam', () => {
  // 1797094800 = 13/12/2026 00:00:00 WIB = 12/12/2026 17:00:00 UTC
  const teks = teksWatermark('Budi Santoso', 1797094800);
  pastikan(teks === 'HANYA UNTUK: BUDI SANTOSO 13/12/26', teks);
  pastikan(teksWatermark('Budi', 1797094799) === 'HANYA UNTUK: BUDI 12/12/26', 'satu detik sebelumnya');
});

uji('font: semua huruf punya gambar yang berbeda, hanya spasi yang kosong', () => {
  const pola = new Map();
  for (const huruf of 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 :/.-,') {
    const { data } = pasangWatermarkTerlihat(gambarPolos(6, 7, 255), huruf);
    let titik = '';
    for (let i = 0; i < data.length; i += 4) titik += data[i] === 255 ? '.' : '#';
    pastikan(titik.includes('#') === (huruf !== ' '), `huruf "${huruf}"`);
    pastikan(!pola.has(titik), `"${huruf}" sama dengan "${pola.get(titik)}"`);
    pola.set(titik, huruf);
  }
});

uji('pasangWatermarkTerlihat: warna bilangan bulat, masukan tidak berubah', () => {
  // Huruf I menyala di kolom 2 baris 0. floor((35·180 + 65·255 + 50)/100) = 229, dst.
  const asli = gambarPolos(6, 7, 255);
  const { data } = pasangWatermarkTerlihat(asli, 'I');
  pastikan([...data.slice(8, 12)].join() === '229,180,178,255', [...data.slice(8, 12)].join());
  pastikan(asli.data.every((nilai) => nilai === 255), 'gambar masukan berubah');
});

uji('pasangWatermarkTerlihat menolak huruf di luar font', () => {
  pastikanDitolak(() => pasangWatermarkTerlihat(gambarPolos(6, 7, 0), 'A!'), 'font');
});

uji('crc8: angka uji SPEC', () => {
  pastikan(crc8([...'123456789'].map((h) => h.charCodeAt(0))) === 0x4b, 'teks 123456789');
  pastikan(crc8([0x12, 0x34, 0x56, 0x78]) === 0x2f, 'ID 0x12345678');
});

uji('sisipkanLsb: contoh hitungan tangan, masukan tidak berubah', () => {
  // ID 0x12345678 → payload 12 34 56 78 2F, byte 0x12 = 00010010. k = (x + 7y) mod 80:
  // (3,0) k=3 → 1 | (2,0) k=2 → 0 | (39,0) bit terakhir 0x2F → 1 | (40,0) kebalikan pola[0] → 1
  // (0,6) k=42 → kebalikan pola[2] → 1 | (6,11) k=83 mod 80=3 → 1
  const asli = gambarPolos(41, 12, 200);
  const { data } = sisipkanLsb(asli, 0x12345678);
  for (const [x, y, bit] of [[3, 0, 1], [2, 0, 0], [39, 0, 1], [40, 0, 1], [0, 6, 1], [6, 11, 1]]) {
    const i = (y * 41 + x) * 4;
    pastikan([...data.slice(i, i + 4)].join() === `200,200,${200 + bit},255`, `pixel (${x}, ${y})`);
  }
  pastikan(asli.data[3 * 4 + 2] === 200, 'gambar masukan berubah');
});

uji('bacaLsb membaca kembali ID, termasuk ID ≥ 2^31 (tanpa tanda)', () => {
  for (const id of [0, 1, 0x7fffffff, 0x80000000, 0xffffffff, 0x89abcdef]) {
    const { kecocokan, calonId } = bacaLsb(sisipkanLsb(gambarPolos(120, 80, 90), id));
    pastikan(kecocokan === 1, `ID ${id}: kecocokan ${kecocokan}`);
    pastikan(calonId.includes(id), `ID ${id}: calon ${calonId}`);
  }
});

uji('bacaLsb: suara seri dianggap 0', () => {
  // Gambar 80×1: setiap posisi punya tepat 2 suara. Bit di (0, 0) dibalik → posisi 0 seri 1 : 1.
  for (const [id, terbaca] of [[0x12345678, true], [0x89abcdef, false]]) { // bit pertama ID: 0 dan 1
    const gambar = sisipkanLsb(gambarPolos(80, 1, 90), id);
    gambar.data[2] ^= 1;
    const { kecocokan, calonId } = bacaLsb(gambar);
    pastikan(kecocokan === 0.5 && calonId.includes(id) === terbaca, `ID ${id}: ${kecocokan}, ${calonId}`);
  }
});

uji('bacaLsb: ID yang sama dari beberapa titik awal dicatat sekali', () => {
  // CRC-8 dari EB 14 EB 14 = EB, dan 14 kebalikan EB, jadi polanya berulang setiap 16 bit.
  const { calonId } = bacaLsb(sisipkanLsb(gambarPolos(80, 12, 90), 0xeb14eb14));
  pastikan(calonId.join() === String(0xeb14eb14), `calon ${calonId}`);
});

uji('bacaLsb: area polos kecocokan 0,5; gambar terlalu kecil tidak terbaca', () => {
  pastikan(bacaLsb(gambarPolos(160, 80, 201)).kecocokan === 0.5, 'area polos');
  const kecil = bacaLsb(gambarPolos(5, 3, 0));
  pastikan(kecil.kecocokan === 0 && kecil.calonId.length === 0, JSON.stringify(kecil));
});

console.log('tingkatkan.js');

uji('regangkanKontras melebarkan rentang 100–150 menjadi 0–255', () => {
  const width = 51, height = 1;
  const data = new Uint8ClampedArray(width * 4);
  for (let x = 0; x < width; x++) data.set([100 + x, 100 + x, 100 + x, 255], x * 4);
  const hasil = regangkanKontras({ width, height, data }, 0, 100);
  pastikan(hasil.data[0] === 0, `pixel gelap jadi ${hasil.data[0]}`);
  pastikan(hasil.data[(width - 1) * 4] === 255, `pixel terang jadi ${hasil.data[(width - 1) * 4]}`);
  pastikan(hasil.data[3] === 255, 'alpha harus tetap 255');
  pastikan(data[0] === 100, 'gambar masukan tidak boleh berubah');
});

uji('regangkanKontras gambar satu warna tidak berubah', () => {
  const data = new Uint8ClampedArray([80, 90, 100, 255, 80, 90, 100, 255]);
  const hasil = regangkanKontras({ width: 2, height: 1, data });
  pastikan(hasil.data.join() === data.join(), 'seharusnya sama');
});

uji('jadikanGrayscale: R = G = B = luminance (dihitung manual), alpha dan masukan tetap', () => {
  // merah    0.299·255 = 76.245  → 76     hijau 0.587·255 = 149.685 → 150
  // biru     0.114·255 = 29.07   → 29     putih 255 → 255 (tidak boleh 254 atau meluap)
  // campuran 0.299·190 + 0.587·220 + 0.114·242 = 56.81 + 129.14 + 27.588 = 213.538 → 214
  const data = new Uint8ClampedArray([
    255, 0, 0, 255, 0, 255, 0, 128, 0, 0, 255, 0, 255, 255, 255, 255, 190, 220, 242, 7,
  ]);
  const salinan = data.join();
  const hasil = jadikanGrayscale({ width: 5, height: 1, data });
  pastikan(hasil.width === 5 && hasil.height === 1, 'ukuran harus tetap');
  const harapan = '76,76,76,255,150,150,150,128,29,29,29,0,255,255,255,255,214,214,214,7';
  pastikan(hasil.data.join() === harapan, `dapat ${hasil.data.join()}`);
  pastikan(data.join() === salinan, 'gambar masukan tidak boleh berubah');
});

uji('jadikanGrayscale lalu regangkanKontras: hasil tetap abu-abu dan rentangnya penuh', () => {
  // Merah gelap (100,0,0) → 29.9 → 30;  kuning muda (200,200,100) → 59.8 + 117.4 + 11.4 = 188.6 → 189
  const data = new Uint8ClampedArray([100, 0, 0, 255, 200, 200, 100, 255]);
  const abu = jadikanGrayscale({ width: 2, height: 1, data });
  pastikan(abu.data.join() === '30,30,30,255,189,189,189,255', `abu ${abu.data.join()}`);
  const hasil = regangkanKontras(abu, 0, 100);
  pastikan(hasil.data.join() === '0,0,0,255,255,255,255,255', `kontras ${hasil.data.join()}`);
});

console.log('kompresi.js');

uji('tabelKuantisasi mengikuti rumus IJG (nilai dihitung manual)', () => {
  // q=50 → skala 100 → tabel standar apa adanya
  pastikan(tabelKuantisasi(TABEL_LUMINANCE, 50).slice(0, 3).join() === '16,11,10', 'q=50');
  // q=80 → skala 40: floor((16·40+50)/100)=6, floor((11·40+50)/100)=4, floor((10·40+50)/100)=4
  pastikan(tabelKuantisasi(TABEL_LUMINANCE, 80).slice(0, 3).join() === '6,4,4', 'q=80');
  // q=30 → skala 5000/30: floor((16·166.67+50)/100)=27, floor((11·166.67+50)/100)=18
  pastikan(tabelKuantisasi(TABEL_LUMINANCE, 30).slice(0, 2).join() === '27,18', 'q=30');
  // q=9 membedakan pembagian bulat dan desimal: skala = floor(5000/9) = 555,
  // Tstd=19 (indeks 11): floor((19·555+50)/100) = 105. Dengan 5000/9 = 555.56 hasilnya 106 (salah).
  pastikan(tabelKuantisasi(TABEL_LUMINANCE, 9)[11] === 105, `q=9: ${tabelKuantisasi(TABEL_LUMINANCE, 9)[11]}`);
  // q=100 → skala 0 → semua dipotong ke 1; q=1 → skala 5000 → semua dipotong ke 255
  pastikan(tabelKuantisasi(TABEL_KROMINANS, 100).every((t) => t === 1), 'q=100');
  pastikan(tabelKuantisasi(TABEL_KROMINANS, 1).every((t) => t === 255), 'q=1');
});

uji('DCT blok rata bernilai 10 → hanya DC = 8·10 = 80', () => {
  const F = dct8x8(new Array(64).fill(10));
  pastikan(Math.abs(F[0] - 80) < 1e-9, `DC = ${F[0]}`);
  for (let i = 1; i < 64; i++) pastikan(Math.abs(F[i]) < 1e-9, `AC[${i}] = ${F[i]}`);
});

uji('DCT gelombang cos mendatar → hanya koefisien (v=0, u=1) yang tidak nol', () => {
  // f(x,y) = 100·cos((2x+1)π/16). Hitung manual:
  // F(0,1) = ¼·C(0)·C(1)·Σy Σx 100·cos²(...) = ¼·(1/√2)·1·8·100·4 = 565.685...
  const blok = [];
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) blok.push(100 * Math.cos(((2 * x + 1) * Math.PI) / 16));
  const F = dct8x8(blok);
  pastikan(Math.abs(F[1] - 565.685424949238) < 1e-6, `F[1] = ${F[1]}`);
  for (let i = 0; i < 64; i++) if (i !== 1) pastikan(Math.abs(F[i]) < 1e-9, `F[${i}] = ${F[i]}`);
});

uji('IDCT(DCT(blok)) mengembalikan blok semula', () => {
  const blok = [];
  for (let i = 0; i < 64; i++) blok.push(((i * 37) % 255) - 128);
  const kembali = idct8x8(dct8x8(blok));
  for (let i = 0; i < 64; i++) pastikan(Math.abs(kembali[i] - blok[i]) < 1e-9, `posisi ${i}`);
});

uji('kodekanBlok: zig-zag + selisih DC + pasangan (jumlahNol, nilai) + EOB, byte persis', () => {
  // Koefisien urutan biasa (baris demi baris): DC=-5, indeks 8 (zig-zag ke-2) = 3,
  // indeks 2 (zig-zag ke-5) = -2. DC blok sebelumnya = 2.
  const koef = new Array(64).fill(0);
  koef[0] = -5; koef[8] = 3; koef[2] = -2;
  const byte = kodekanBlok(koef, 2);
  // DC: -5-2 = -7 → int16 F9 FF | (1 nol, 3) → 01 03 00 | (2 nol, -2) → 02 FE FF | EOB → 00 00 00
  const harapan = [0xf9, 0xff, 0x01, 0x03, 0x00, 0x02, 0xfe, 0xff, 0x00, 0x00, 0x00];
  pastikan(byte.join() === harapan.join(), `dapat ${byte.join()}`);
  const { koef: hasil, posisi } = dekodekanBlok(new Uint8Array(byte), 0, 2);
  pastikan(posisi === 11, `posisi ${posisi}`);
  pastikan(hasil.join() === koef.join(), 'dekode tidak sama');
});

uji('kodekanBlok: koefisien terakhir (indeks 63) tidak nol tetap diakhiri EOB', () => {
  const koef = new Array(64).fill(0);
  koef[0] = 4; koef[63] = -1;
  const byte = kodekanBlok(koef, 4);
  // DC selisih 0 → 00 00 | (62 nol, -1) → 3E FF FF | EOB → 00 00 00
  pastikan(byte.join() === [0, 0, 62, 0xff, 0xff, 0, 0, 0].join(), `dapat ${byte.join()}`);
  pastikan(dekodekanBlok(new Uint8Array(byte), 0, 4).koef.join() === koef.join(), 'dekode');
});

const ktpLurus = bacaFixture('ktp_lurus.bmp');

uji('header .stecu sesuai tabel SPEC (little-endian)', () => {
  const byte = kompresStecu(ktpLurus, 50);
  // "STECU", versi 1, lebar 856 = 0x0358, tinggi 540 = 0x021C, kualitas 50
  const harapan = [0x53, 0x54, 0x45, 0x43, 0x55, 1, 0x58, 0x03, 0x1c, 0x02, 50];
  pastikan([...byte.slice(0, 11)].join() === harapan.join(), `header ${[...byte.slice(0, 11)].join()}`);
  const h = bacaHeaderStecu(byte);
  pastikan(h.versi === 1 && h.width === 856 && h.height === 540 && h.kualitas === 50, JSON.stringify(h));
  pastikan(23 + h.panjangY + h.panjangCb + h.panjangCr === byte.length, 'panjang data tidak cocok dengan ukuran file');
});

uji('gambar grayscale tetap abu-abu setelah kompres-dekompres q=50', () => {
  const abu = jadikanGrayscale(ktpLurus);
  const file = kompresStecu(abu, 50);
  const hasil = dekompresStecu(file);
  let bedaTerbesar = 0;
  for (let i = 0; i < hasil.data.length; i += 4) {
    const [r, g, b] = [hasil.data[i], hasil.data[i + 1], hasil.data[i + 2]];
    bedaTerbesar = Math.max(bedaTerbesar, Math.abs(r - g), Math.abs(g - b), Math.abs(r - b));
  }
  pastikan(bedaTerbesar <= 1, `beda antarkanal ${bedaTerbesar}`); // 1 = toleransi pembulatan
  pastikan(hitungPSNR(abu, hasil) > 30, `PSNR ${hitungPSNR(abu, hasil)}`);
  pastikan(file.length < kompresStecu(ktpLurus, 50).length, 'tanpa warna, filenya harus lebih kecil');
});

uji('round-trip fixture lurus q=30/50/80: ukuran, rasio, PSNR', () => {
  const mentah = ktpLurus.width * ktpLurus.height * 3;
  const catatan = [];
  for (const q of [30, 50, 80]) {
    const byte = kompresStecu(ktpLurus, q);
    const hasil = dekompresStecu(byte);
    pastikan(hasil.width === 856 && hasil.height === 540, `q=${q}: ukuran ${hasil.width}×${hasil.height}`);
    pastikan(hasil.data.length === 856 * 540 * 4, `q=${q}: panjang data`);
    const h = bacaHeaderStecu(byte);
    pastikan(h.width === 856 && h.height === 540 && h.kualitas === q, `q=${q}: header berubah`);
    catatan.push({ q, ukuran: byte.length, rasio: mentah / byte.length, psnr: hitungPSNR(ktpLurus, hasil) });
  }
  console.log(`         mentah ${mentah} byte (856×540×3)`);
  for (const c of catatan) {
    console.log(`         q=${c.q}: ${c.ukuran} byte, rasio ${c.rasio.toFixed(1)}:1, PSNR ${c.psnr.toFixed(2)} dB`);
  }
  const [q30, q50, q80] = catatan;
  pastikan(q50.psnr > 28, `PSNR q=50 = ${q50.psnr}`);
  pastikan(q30.ukuran < q50.ukuran && q50.ukuran < q80.ukuran, 'kualitas lebih tinggi harus lebih besar');
  pastikan(q30.psnr < q50.psnr && q50.psnr < q80.psnr, 'kualitas lebih tinggi harus lebih mirip');
});

uji('round-trip ukuran ganjil 13×9 (padding dan subsampling di tepi)', () => {
  const width = 13, height = 9;
  const data = new Uint8ClampedArray(width * height * 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) data.set([x * 18, y * 25, 120, 255], (y * width + x) * 4);
  }
  const hasil = dekompresStecu(kompresStecu({ width, height, data }, 90));
  pastikan(hasil.width === 13 && hasil.height === 9, `ukuran ${hasil.width}×${hasil.height}`);
  const psnr = hitungPSNR({ width, height, data }, hasil);
  pastikan(psnr > 30, `PSNR ${psnr}`);
});

uji('hitungPSNR: gambar identik = Infinity, selisih 10 di semua kanal = 28.13 dB', () => {
  const a = { width: 2, height: 1, data: new Uint8ClampedArray([0, 0, 0, 255, 0, 0, 0, 255]) };
  const b = { width: 2, height: 1, data: new Uint8ClampedArray([10, 10, 10, 255, 10, 10, 10, 0]) };
  pastikan(hitungPSNR(a, a) === Infinity, 'identik');
  // MSE = 100 → PSNR = 10·log10(255²/100) = 28.1308 (alpha diabaikan)
  pastikan(Math.abs(hitungPSNR(a, b) - 28.1308) < 1e-3, `PSNR ${hitungPSNR(a, b)}`);
});

uji('dekompresStecu menolak file tanpa tanda STECU', () => {
  pastikanDitolak(() => dekompresStecu(new Uint8Array(40)), 'Bukan file .stecu');
});

uji('dekodekanBlok menolak pasangan (jumlahNol > 0, nilai 0) yang bukan EOB', () => {
  // DC selisih 0 → 00 00 | (5, 0) → 05 00 00 | EOB
  pastikanDitolak(() => dekodekanBlok(new Uint8Array([0, 0, 5, 0, 0, 0, 0, 0]), 0, 0), 'rusak');
});

uji('kompresStecu menolak kualitas yang bukan angka', () => {
  const kecil = { width: 8, height: 8, data: new Uint8ClampedArray(256) };
  pastikanDitolak(() => kompresStecu(kecil, NaN), 'Kualitas');
  pastikanDitolak(() => kompresStecu(kecil, undefined), 'Kualitas');
});

uji('bacaHeaderStecu menolak ukuran gambar yang tidak sesuai panjang data', () => {
  // Header sah 65535×65535, tiap kanal hanya 5 byte (cukup untuk 1 blok, bukan jutaan blok)
  const byte = new Uint8Array(23 + 15);
  byte.set([0x53, 0x54, 0x45, 0x43, 0x55, 1, 0xff, 0xff, 0xff, 0xff, 50, 5, 0, 0, 0, 5, 0, 0, 0, 5, 0, 0, 0]);
  pastikanDitolak(() => bacaHeaderStecu(byte), 'terlalu pendek');
});

uji('dekompresStecu menolak file yang terpotong', () => {
  const byte = kompresStecu(ktpLurus, 50);
  pastikanDitolak(() => dekompresStecu(byte.slice(0, 500)), 'terpotong');
});

console.log(gagal ? `\n${gagal} tes GAGAL` : '\nSemua tes lulus');
process.exit(gagal ? 1 : 0);
