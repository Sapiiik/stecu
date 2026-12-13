// watermark.js: watermark terlihat (teks merah diagonal) dan watermark tersembunyi (LSB).
// Versi Python dengan isi setara: core_py/watermark.py. Keduanya harus menghasilkan byte yang sama,
// jadi kalau salah satu diubah, ubah keduanya lalu jalankan tes paritas.
// Gambar = { width, height, data: Uint8ClampedArray RGBA }.

// Font bitmap 5×7 buatan sendiri. Setiap huruf = 7 baris dari atas ke bawah, setiap baris 5 kolom.
// '1' = titik diwarnai, '0' = kosong.
const FONT = {
  'A': '01110 10001 10001 11111 10001 10001 10001',
  'B': '11110 10001 10001 11110 10001 10001 11110',
  'C': '01110 10001 10000 10000 10000 10001 01110',
  'D': '11110 10001 10001 10001 10001 10001 11110',
  'E': '11111 10000 10000 11110 10000 10000 11111',
  'F': '11111 10000 10000 11110 10000 10000 10000',
  'G': '01110 10001 10000 10111 10001 10001 01110',
  'H': '10001 10001 10001 11111 10001 10001 10001',
  'I': '01110 00100 00100 00100 00100 00100 01110',
  'J': '00111 00010 00010 00010 00010 10010 01100',
  'K': '10001 10010 10100 11000 10100 10010 10001',
  'L': '10000 10000 10000 10000 10000 10000 11111',
  'M': '10001 11011 10101 10101 10001 10001 10001',
  'N': '10001 11001 10101 10101 10011 10001 10001',
  'O': '01110 10001 10001 10001 10001 10001 01110',
  'P': '11110 10001 10001 11110 10000 10000 10000',
  'Q': '01110 10001 10001 10001 10101 10010 01101',
  'R': '11110 10001 10001 11110 10100 10010 10001',
  'S': '01111 10000 10000 01110 00001 00001 11110',
  'T': '11111 00100 00100 00100 00100 00100 00100',
  'U': '10001 10001 10001 10001 10001 10001 01110',
  'V': '10001 10001 10001 10001 10001 01010 00100',
  'W': '10001 10001 10001 10101 10101 11011 10001',
  'X': '10001 10001 01010 00100 01010 10001 10001',
  'Y': '10001 10001 01010 00100 00100 00100 00100',
  'Z': '11111 00001 00010 00100 01000 10000 11111',
  '0': '01110 10001 10011 10101 11001 10001 01110',
  '1': '00100 01100 00100 00100 00100 00100 01110',
  '2': '01110 10001 00001 00110 01000 10000 11111',
  '3': '11110 00001 00001 01110 00001 00001 11110',
  '4': '00010 00110 01010 10010 11111 00010 00010',
  '5': '11111 10000 11110 00001 00001 10001 01110',
  '6': '00110 01000 10000 11110 10001 10001 01110',
  '7': '11111 00001 00010 00100 01000 01000 01000',
  '8': '01110 10001 10001 01110 10001 10001 01110',
  '9': '01110 10001 10001 01111 00001 00010 01100',
  ':': '00000 00100 00100 00000 00100 00100 00000',
  '/': '00001 00001 00010 00100 01000 10000 10000',
  '.': '00000 00000 00000 00000 00000 01100 01100',
  '-': '00000 00000 00000 11111 00000 00000 00000',
  ',': '00000 00000 00000 00000 01100 00100 01000',
  ' ': '00000 00000 00000 00000 00000 00000 00000',
};

const MERAH_STEMPEL = [180, 42, 34]; // R, G, B
const KOLOM_HURUF = 6;   // 5 kolom font + 1 kolom kosong sebagai jarak
const BARIS_TEKS = 16;   // 7 baris huruf + 9 baris kosong
const GESER_BARIS = 24;  // geseran teks (kolom font) di setiap baris teks, supaya tampak diagonal
const WIB = 7 * 3600;    // selisih WIB dengan UTC, dalam detik

/**
 * Isi teks watermark terlihat.
 * Input : penerima = nama, waktuDetik = saat link dibuat (detik sejak 1970).
 * Output: "HANYA UNTUK: <PENERIMA> <DD/MM/YY>" dengan huruf kapital dan tanggal WIB.
 * Rumus : jam WIB = UTC + 7 jam. Waktunya ditambah 7 jam, lalu dibaca dengan getUTC...()
 *         supaya hasilnya tidak tergantung zona waktu komputer.
 */
export function teksWatermark(penerima, waktuDetik) {
  const waktu = new Date((waktuDetik + WIB) * 1000);
  const duaAngka = (n) => String(n % 100).padStart(2, '0');
  const tanggal = [waktu.getUTCDate(), waktu.getUTCMonth() + 1, waktu.getUTCFullYear()].map(duaAngka).join('/');
  return `HANYA UNTUK: ${penerima.toUpperCase()} ${tanggal}`;
}

/**
 * Susun satu baris teks menjadi 7 baris titik.
 * Input : teks (huruf kapital).
 * Output: titik[baris][kolom] = true bila diwarnai; jumlah kolom = 6 · panjang teks.
 */
function susunTitik(teks) {
  const titik = [];
  for (let baris = 0; baris < 7; baris++) {
    titik.push([]);
    for (const huruf of teks) {
      if (!(huruf in FONT)) throw new Error(`Huruf "${huruf}" tidak ada di font watermark`);
      const barisFont = FONT[huruf].split(' ')[baris];
      // Kolom ke-6 tidak ada di font, jadi otomatis kosong
      for (let kolom = 0; kolom < KOLOM_HURUF; kolom++) titik[baris].push(barisFont[kolom] === '1');
    }
  }
  return titik;
}

/**
 * Tempelkan teks merah berulang secara diagonal di seluruh gambar.
 * Input : pixel = gambar, teks = hasil teksWatermark().
 * Output: gambar baru; gambar masukan tidak diubah.
 *
 * Rumus untuk pixel (x, y):
 *   skala = max(1, floor(lebar / 285))         → satu titik font = skala × skala pixel
 *   fx = floor(x / skala), fy = floor(y / skala)
 *   baris teks = floor(fy / 16)
 *   kolom = (fx + 24·baris) mod (6 · panjang teks)   → teks berulang dan bergeser tiap baris
 *   Bila titik font di (kolom, fy mod 16) menyala, warnanya dicampur dengan alpha 0,35:
 *   hasil = floor((35·warna + 65·asli + 50) / 100)   → bilangan bulat, +50 supaya membulatkan
 */
export function pasangWatermarkTerlihat(pixel, teks) {
  const { width, height } = pixel;
  const data = new Uint8ClampedArray(pixel.data);
  const titik = susunTitik(teks + '   '); // 3 spasi sebagai jarak antarulangan
  const panjangBaris = titik[0].length;
  const skala = Math.max(1, Math.floor(width / 285));

  for (let y = 0; y < height; y++) {
    const fy = Math.floor(y / skala);
    const barisHuruf = fy % BARIS_TEKS;
    if (barisHuruf >= 7) continue; // jarak kosong antarbaris teks
    const geser = GESER_BARIS * Math.floor(fy / BARIS_TEKS);
    for (let x = 0; x < width; x++) {
      const kolom = (Math.floor(x / skala) + geser) % panjangBaris;
      if (!titik[barisHuruf][kolom]) continue;
      const i = (y * width + x) * 4;
      for (let k = 0; k < 3; k++) {
        data[i + k] = Math.floor((35 * MERAH_STEMPEL[k] + 65 * data[i + k] + 50) / 100);
      }
    }
  }
  return { width, height, data };
}

/**
 * CRC-8 varian SAE-J1850: angka pemeriksa 8 bit, berubah bila isi byte berubah.
 * Input : byte = array byte. Output: angka 0–255.
 * Cara  : mulai dari 0xFF. Setiap byte di-XOR ke crc, lalu 8 kali: geser kiri 1 bit, dan bila bit
 *         yang keluar bernilai 1, XOR dengan polinom 0x1D. Terakhir, hasilnya di-XOR 0xFF.
 */
export function crc8(byte) {
  let crc = 0xff;
  for (const b of byte) {
    crc ^= b;
    for (let i = 0; i < 8; i++) {
      crc = crc & 0x80 ? ((crc << 1) ^ 0x1d) & 0xff : crc << 1;
    }
  }
  return crc ^ 0xff;
}

/**
 * Pola LSB untuk satu ID.
 * Input : id = bilangan bulat 0 sampai 2^32 − 1.
 * Output: 80 bit = payload 40 bit (ID 32 bit + CRC-8), lalu payload yang dibalik (0 ↔ 1).
 * >>> dipakai (bukan >>) supaya byte pertama dari ID ≥ 2^31 tetap 0–255, bukan negatif.
 */
function buatPola(id) {
  const byteId = [id >>> 24, (id >>> 16) & 255, (id >>> 8) & 255, id & 255];
  const payload = [];
  for (const b of [...byteId, crc8(byteId)]) {
    for (let i = 7; i >= 0; i--) payload.push((b >> i) & 1); // bit paling berarti lebih dulu
  }
  return [...payload, ...payload.map((bit) => 1 - bit)];
}

/**
 * Sisipkan ID ke bit terakhir (LSB) kanal biru setiap pixel.
 * Input : pixel = gambar, id = bilangan bulat 0 sampai 2^32 − 1.
 * Output: gambar baru; gambar masukan tidak diubah. Nilai biru berubah paling banyak 1.
 * Rumus : bit = pola[(x + 7·y) mod 80],  biru = (biru & 254) | bit.
 */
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

/**
 * Baca watermark LSB, termasuk dari gambar yang dipotong.
 * Input : pixel = gambar.
 * Output: { kecocokan, calonId }
 *   kecocokan = 0–1, seberapa sepakat suara di posisi bit yang paling lemah,
 *   calonId   = daftar ID yang CRC-nya benar (bisa kosong atau lebih dari satu). ID baru boleh dipercaya
 *               setelah dicocokkan dengan daftar penerima di server.
 *
 * Langkah:
 * 1. k = (x + 7·y) mod 80. Bila k ≥ 40, bit-nya dibalik. Bit itu menjadi suara untuk posisi k mod 40.
 * 2. Voting: bit = 1 bila suara 1 lebih banyak. kecocokan = min(suara mayoritas / jumlah suara).
 * 3. Gambar yang dipotong menggeser awal pola, jadi pola 80 bit disusun lagi dan semua 80 titik awal
 *    dicoba. Titik awal yang benar ditandai CRC yang cocok.
 */
export function bacaLsb(pixel) {
  const { width, height, data } = pixel;
  const suaraSatu = new Array(40).fill(0);
  const jumlahSuara = new Array(40).fill(0);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const k = (x + 7 * y) % 80;
      const bit = data[(y * width + x) * 4 + 2] & 1;
      suaraSatu[k % 40] += k < 40 ? bit : 1 - bit;
      jumlahSuara[k % 40]++;
    }
  }
  if (jumlahSuara.includes(0)) return { kecocokan: 0, calonId: [] }; // gambar terlalu kecil

  const payload = [];
  let kecocokan = 1;
  for (let k = 0; k < 40; k++) {
    const satu = suaraSatu[k];
    const nol = jumlahSuara[k] - satu;
    payload.push(satu > nol ? 1 : 0);
    kecocokan = Math.min(kecocokan, Math.max(satu, nol) / jumlahSuara[k]);
  }

  const pola = [...payload, ...payload.map((bit) => 1 - bit)];
  const calonId = [];
  for (let awal = 0; awal < 80; awal++) {
    const byte = [0, 0, 0, 0, 0];
    for (let i = 0; i < 40; i++) {
      const b = Math.floor(i / 8);
      byte[b] = byte[b] * 2 + pola[(awal + i) % 80];
    }
    const byteId = byte.slice(0, 4);
    if (crc8(byteId) !== byte[4]) continue;
    // Dihitung dengan perkalian, bukan <<, supaya ID ≥ 2^31 tidak menjadi negatif
    const id = byteId.reduce((hasil, b) => hasil * 256 + b, 0);
    if (!calonId.includes(id)) calonId.push(id);
  }
  return { kecocokan, calonId };
}
