// kompresi.js: kompresi lossy buatan sendiri ke format .stecu (mengikuti dasar JPEG).
// Gambar = { width, height, data: Uint8ClampedArray RGBA }.
//
// Alur kompres:  RGB → YCbCr → subsampling 4:2:0 (Cb, Cr) → blok 8×8 (padding, −128)
//                → DCT 2D → kuantisasi → zig-zag → RLE → file .stecu
// Alur dekompres: kebalikannya.
//
// Format file .stecu (little-endian), sama persis dengan docs/SPEC.md:
//   offset 0  : 5 byte ASCII "STECU"
//   offset 5  : 1 byte versi (= 1)
//   offset 6  : uint16 lebar
//   offset 8  : uint16 tinggi
//   offset 10 : 1 byte kualitas (1–100)
//   offset 11 : uint32 panjang data Y
//   offset 15 : uint32 panjang data Cb
//   offset 19 : uint32 panjang data Cr
//   offset 23 : data Y, lalu data Cb, lalu data Cr
// Data tiap kanal = blok-blok 8×8 berurutan (kiri→kanan, atas→bawah), tiap blok:
//   int16 selisih DC, lalu pasangan (uint8 jumlahNol, int16 nilai), ditutup EOB (0, 0).

const PANJANG_HEADER = 23;
const VERSI = 1;

// Tabel kuantisasi standar JPEG (ITU-T T.81 Annex K), urutan baris demi baris.
// Angka besar di kanan-bawah = frekuensi tinggi dibuang lebih banyak (mata kurang peka).
export const TABEL_LUMINANCE = [
  16, 11, 10, 16, 24, 40, 51, 61,
  12, 12, 14, 19, 26, 58, 60, 55,
  14, 13, 16, 24, 40, 57, 69, 56,
  14, 17, 22, 29, 51, 87, 80, 62,
  18, 22, 37, 56, 68, 109, 103, 77,
  24, 35, 55, 64, 81, 104, 113, 92,
  49, 64, 78, 87, 103, 121, 120, 101,
  72, 92, 95, 98, 112, 100, 103, 99,
];

export const TABEL_KROMINANS = [
  17, 18, 24, 47, 99, 99, 99, 99,
  18, 21, 26, 66, 99, 99, 99, 99,
  24, 26, 56, 99, 99, 99, 99, 99,
  47, 66, 99, 99, 99, 99, 99, 99,
  99, 99, 99, 99, 99, 99, 99, 99,
  99, 99, 99, 99, 99, 99, 99, 99,
  99, 99, 99, 99, 99, 99, 99, 99,
  99, 99, 99, 99, 99, 99, 99, 99,
];

// Urutan zig-zag: ZIGZAG[k] = indeks (baris·8 + kolom) koefisien ke-k.
// Membaca blok secara diagonal dari kiri-atas (frekuensi rendah) ke kanan-bawah
// (frekuensi tinggi), supaya angka nol hasil kuantisasi berkumpul di akhir.
const ZIGZAG = [
  0, 1, 8, 16, 9, 2, 3, 10,
  17, 24, 32, 25, 18, 11, 4, 5,
  12, 19, 26, 33, 40, 48, 41, 34,
  27, 20, 13, 6, 7, 14, 21, 28,
  35, 42, 49, 56, 57, 50, 43, 36,
  29, 22, 15, 23, 30, 37, 44, 51,
  58, 59, 52, 45, 38, 31, 39, 46,
  53, 60, 61, 54, 47, 55, 62, 63,
];

// Tabel cosinus dihitung sekali: COS[x][u] = cos((2x+1)·u·π / 16), dan C(0) = 1/√2, C(u>0) = 1.
const COS = [];
for (let x = 0; x < 8; x++) {
  COS.push([]);
  for (let u = 0; u < 8; u++) COS[x].push(Math.cos(((2 * x + 1) * u * Math.PI) / 16));
}
const C = [Math.SQRT1_2, 1, 1, 1, 1, 1, 1, 1];

/**
 * Tabel kuantisasi untuk kualitas tertentu (cara IJG / libjpeg).
 * Input : tabelStandar (64 angka), kualitas 1–100.
 * Output: 64 angka bulat 1–255.
 * Rumus: skala = q < 50 ? 5000/q : 200 − 2q   (5000/q dibagi bulat, seperti libjpeg)
 *        T = clamp(floor((Tstd·skala + 50) / 100), 1, 255)
 * q kecil → T besar → lebih banyak koefisien jadi nol → file kecil, kualitas turun.
 */
export function tabelKuantisasi(tabelStandar, kualitas) {
  const skala = kualitas < 50 ? Math.floor(5000 / kualitas) : 200 - 2 * kualitas;
  return tabelStandar.map((t) => Math.min(255, Math.max(1, Math.floor((t * skala + 50) / 100))));
}

/**
 * DCT 2D blok 8×8.
 * Input : blok = 64 angka f(x,y), indeks y·8 + x.
 * Output: 64 koefisien F(u,v), indeks v·8 + u (u = frekuensi mendatar, v = tegak).
 * Rumus: F(u,v) = ¼·C(u)·C(v)·Σx Σy f(x,y)·cos((2x+1)uπ/16)·cos((2y+1)vπ/16)
 * Dihitung dua tahap (karena dua cos bisa dipisah): DCT 1D tiap baris, lalu tiap kolom.
 */
export function dct8x8(blok) {
  // Tahap 1: G[y][u] = Σx f(x,y)·cos((2x+1)uπ/16)
  const G = new Float64Array(64);
  for (let y = 0; y < 8; y++) {
    for (let u = 0; u < 8; u++) {
      let jumlah = 0;
      for (let x = 0; x < 8; x++) jumlah += blok[y * 8 + x] * COS[x][u];
      G[y * 8 + u] = jumlah;
    }
  }
  // Tahap 2: F(u,v) = ¼·C(u)·C(v)·Σy G[y][u]·cos((2y+1)vπ/16)
  const F = new Float64Array(64);
  for (let v = 0; v < 8; v++) {
    for (let u = 0; u < 8; u++) {
      let jumlah = 0;
      for (let y = 0; y < 8; y++) jumlah += G[y * 8 + u] * COS[y][v];
      F[v * 8 + u] = 0.25 * C[u] * C[v] * jumlah;
    }
  }
  return F;
}

/**
 * IDCT 2D blok 8×8 (kebalikan dct8x8).
 * Input : F = 64 koefisien, indeks v·8 + u.  Output: 64 angka f(x,y), indeks y·8 + x.
 * Rumus: f(x,y) = ¼·Σu Σv C(u)·C(v)·F(u,v)·cos((2x+1)uπ/16)·cos((2y+1)vπ/16)
 * Juga dihitung dua tahap: per baris koefisien, lalu per kolom.
 */
export function idct8x8(F) {
  // Tahap 1: H[v][x] = Σu C(u)·F(u,v)·cos((2x+1)uπ/16)
  const H = new Float64Array(64);
  for (let v = 0; v < 8; v++) {
    for (let x = 0; x < 8; x++) {
      let jumlah = 0;
      for (let u = 0; u < 8; u++) jumlah += C[u] * F[v * 8 + u] * COS[x][u];
      H[v * 8 + x] = jumlah;
    }
  }
  // Tahap 2: f(x,y) = ¼·Σv C(v)·H[v][x]·cos((2y+1)vπ/16)
  const f = new Float64Array(64);
  for (let y = 0; y < 8; y++) {
    for (let x = 0; x < 8; x++) {
      let jumlah = 0;
      for (let v = 0; v < 8; v++) jumlah += C[v] * H[v * 8 + x] * COS[y][v];
      f[y * 8 + x] = 0.25 * jumlah;
    }
  }
  return f;
}

// Tulis bilangan bulat bertanda 16-bit (int16), little-endian: byte rendah dulu.
function tulisInt16(byte, nilai) {
  byte.push(nilai & 0xff, (nilai >> 8) & 0xff);
}

// Baca int16 little-endian. Nilai ≥ 32768 berarti negatif (komplemen dua): dikurangi 65536.
function bacaInt16(byte, posisi) {
  const nilai = byte[posisi] | (byte[posisi + 1] << 8);
  return nilai >= 32768 ? nilai - 65536 : nilai;
}

/**
 * Mengodekan satu blok koefisien yang sudah dikuantisasi (zig-zag + RLE).
 * Input : koef = 64 bilangan bulat (indeks baris·8 + kolom), dcSebelum = DC blok sebelumnya.
 * Output: array byte.
 * Isi: int16 (DC − dcSebelum), lalu untuk setiap koefisien AC bukan nol menurut urutan
 * zig-zag: uint8 jumlahNol (banyak nol sebelum koefisien ini) + int16 nilai.
 * Ditutup EOB = (0, 0); semua koefisien setelah EOB bernilai nol.
 * DC disimpan sebagai selisih karena DC blok bertetangga biasanya mirip → angkanya kecil.
 */
export function kodekanBlok(koef, dcSebelum) {
  const byte = [];
  tulisInt16(byte, koef[0] - dcSebelum);
  let jumlahNol = 0;
  for (let k = 1; k < 64; k++) {
    const nilai = koef[ZIGZAG[k]];
    if (nilai === 0) {
      jumlahNol++;
    } else {
      byte.push(jumlahNol);
      tulisInt16(byte, nilai);
      jumlahNol = 0;
    }
  }
  byte.push(0);
  tulisInt16(byte, 0); // EOB
  return byte;
}

/**
 * Kebalikan kodekanBlok.
 * Input : byte = Uint8Array data satu kanal, posisi = awal blok, dcSebelum.
 * Output: { koef: 64 bilangan bulat (indeks baris·8 + kolom), posisi: awal blok berikutnya }.
 */
export function dekodekanBlok(byte, posisi, dcSebelum) {
  const rusak = () => new Error('Data .stecu rusak: isi blok tidak valid');
  if (posisi + 2 > byte.length) throw rusak();
  const koef = new Array(64).fill(0);
  koef[0] = dcSebelum + bacaInt16(byte, posisi);
  posisi += 2;
  let k = 1;
  for (;;) {
    if (posisi + 3 > byte.length) throw rusak();
    const jumlahNol = byte[posisi];
    const nilai = bacaInt16(byte, posisi + 1);
    posisi += 3;
    if (jumlahNol === 0 && nilai === 0) break; // EOB
    if (nilai === 0) throw rusak(); // nilai 0 hanya boleh muncul sebagai EOB
    k += jumlahNol;
    if (k > 63) throw rusak();
    koef[ZIGZAG[k]] = nilai;
    k++;
  }
  return { koef, posisi };
}

/**
 * RGB → YCbCr (rumus JFIF). Input: gambar RGBA. Output: { Y, Cb, Cr } masing-masing
 * Float64Array width×height.
 *   Y  = 0.299R + 0.587G + 0.114B                 (kecerahan)
 *   Cb = 128 − 0.168736R − 0.331264G + 0.5B        (selisih biru)
 *   Cr = 128 + 0.5R − 0.418688G − 0.081312B        (selisih merah)
 */
function rgbKeYCbCr({ width, height, data }) {
  const n = width * height;
  const Y = new Float64Array(n);
  const Cb = new Float64Array(n);
  const Cr = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const R = data[i * 4];
    const G = data[i * 4 + 1];
    const B = data[i * 4 + 2];
    Y[i] = 0.299 * R + 0.587 * G + 0.114 * B;
    Cb[i] = 128 - 0.168736 * R - 0.331264 * G + 0.5 * B;
    Cr[i] = 128 + 0.5 * R - 0.418688 * G - 0.081312 * B;
  }
  return { Y, Cb, Cr };
}

/**
 * Subsampling 4:2:0: setiap blok 2×2 pixel diganti rata-ratanya.
 * Input : kanal (width×height). Output: kanal ceil(width/2) × ceil(height/2).
 * Bila lebar/tinggi ganjil, pixel tepi dipakai ulang sebagai pasangannya.
 * Mata lebih peka pada kecerahan daripada warna, jadi warna boleh beresolusi setengah.
 */
function subsampel(kanal, width, height) {
  const lebarKecil = Math.ceil(width / 2);
  const tinggiKecil = Math.ceil(height / 2);
  const hasil = new Float64Array(lebarKecil * tinggiKecil);
  for (let y = 0; y < tinggiKecil; y++) {
    const y0 = 2 * y;
    const y1 = Math.min(2 * y + 1, height - 1);
    for (let x = 0; x < lebarKecil; x++) {
      const x0 = 2 * x;
      const x1 = Math.min(2 * x + 1, width - 1);
      hasil[y * lebarKecil + x] = (kanal[y0 * width + x0] + kanal[y0 * width + x1]
        + kanal[y1 * width + x0] + kanal[y1 * width + x1]) / 4;
    }
  }
  return hasil;
}

/**
 * Mengompres satu kanal: padding ke kelipatan 8, geser −128, DCT, kuantisasi, RLE.
 * Input : kanal (width×height), tabel kuantisasi.  Output: array byte.
 * Padding: pixel di luar gambar diisi pixel tepi terdekat (diulang).
 * Kuantisasi: Fq = round(F / T). Di sinilah informasi dibuang (lossy).
 */
function kodekanKanal(kanal, width, height, tabel) {
  const byte = [];
  const blok = new Float64Array(64);
  const koef = new Array(64);
  let dcSebelum = 0;
  for (let by = 0; by < Math.ceil(height / 8); by++) {
    for (let bx = 0; bx < Math.ceil(width / 8); bx++) {
      for (let y = 0; y < 8; y++) {
        const py = Math.min(by * 8 + y, height - 1);
        for (let x = 0; x < 8; x++) {
          const px = Math.min(bx * 8 + x, width - 1);
          blok[y * 8 + x] = kanal[py * width + px] - 128;
        }
      }
      const F = dct8x8(blok);
      for (let i = 0; i < 64; i++) koef[i] = Math.round(F[i] / tabel[i]);
      for (const b of kodekanBlok(koef, dcSebelum)) byte.push(b);
      dcSebelum = koef[0];
    }
  }
  return byte;
}

/**
 * Kebalikan kodekanKanal: RLE → dekuantisasi (F = Fq·T) → IDCT → +128 → buang padding.
 * Input : byte = Uint8Array data kanal, width, height, tabel.  Output: Float64Array width×height.
 */
function dekodekanKanal(byte, width, height, tabel) {
  const kanal = new Float64Array(width * height);
  const F = new Float64Array(64);
  let posisi = 0;
  let dcSebelum = 0;
  for (let by = 0; by < Math.ceil(height / 8); by++) {
    for (let bx = 0; bx < Math.ceil(width / 8); bx++) {
      const hasil = dekodekanBlok(byte, posisi, dcSebelum);
      posisi = hasil.posisi;
      dcSebelum = hasil.koef[0];
      for (let i = 0; i < 64; i++) F[i] = hasil.koef[i] * tabel[i];
      const f = idct8x8(F);
      for (let y = 0; y < 8; y++) {
        const py = by * 8 + y;
        if (py >= height) break;
        for (let x = 0; x < 8; x++) {
          const px = bx * 8 + x;
          if (px >= width) break;
          kanal[py * width + px] = f[y * 8 + x] + 128;
        }
      }
    }
  }
  if (posisi !== byte.length) throw new Error('Data .stecu rusak: panjang data kanal tidak cocok');
  return kanal;
}

/**
 * Mengompres gambar ke .stecu.
 * Input : pixel = gambar RGBA, kualitas 1–100.  Output: Uint8Array isi file .stecu.
 */
export function kompresStecu(pixel, kualitas) {
  const { width, height } = pixel;
  if (width < 1 || height < 1 || width > 65535 || height > 65535) {
    throw new Error('Ukuran gambar harus 1–65535 pixel');
  }
  if (!Number.isFinite(kualitas)) throw new Error('Kualitas harus berupa angka 1–100');
  const q = Math.min(100, Math.max(1, Math.round(kualitas)));
  const lebarC = Math.ceil(width / 2);
  const tinggiC = Math.ceil(height / 2);
  const { Y, Cb, Cr } = rgbKeYCbCr(pixel);
  const tabelY = tabelKuantisasi(TABEL_LUMINANCE, q);
  const tabelC = tabelKuantisasi(TABEL_KROMINANS, q);
  const dataY = kodekanKanal(Y, width, height, tabelY);
  const dataCb = kodekanKanal(subsampel(Cb, width, height), lebarC, tinggiC, tabelC);
  const dataCr = kodekanKanal(subsampel(Cr, width, height), lebarC, tinggiC, tabelC);

  const file = new Uint8Array(PANJANG_HEADER + dataY.length + dataCb.length + dataCr.length);
  const view = new DataView(file.buffer);
  file.set([0x53, 0x54, 0x45, 0x43, 0x55], 0); // "STECU"
  file[5] = VERSI;
  view.setUint16(6, width, true);
  view.setUint16(8, height, true);
  file[10] = q;
  view.setUint32(11, dataY.length, true);
  view.setUint32(15, dataCb.length, true);
  view.setUint32(19, dataCr.length, true);
  file.set(dataY, PANJANG_HEADER);
  file.set(dataCb, PANJANG_HEADER + dataY.length);
  file.set(dataCr, PANJANG_HEADER + dataY.length + dataCb.length);
  return file;
}

/**
 * Membaca dan memeriksa header .stecu.
 * Input : Uint8Array file.  Output: { versi, width, height, kualitas, panjangY, panjangCb, panjangCr }.
 * Melempar Error bila tanda "STECU" tidak ada, versi/ukuran/kualitas tidak valid,
 * atau panjang file tidak sama dengan 23 + panjang ketiga data kanal.
 */
export function bacaHeaderStecu(byte) {
  const tanda = [0x53, 0x54, 0x45, 0x43, 0x55];
  if (byte.length < PANJANG_HEADER || tanda.some((t, i) => byte[i] !== t)) {
    throw new Error('Bukan file .stecu (tanda "STECU" tidak ada)');
  }
  const view = new DataView(byte.buffer, byte.byteOffset, byte.byteLength);
  const header = {
    versi: byte[5],
    width: view.getUint16(6, true),
    height: view.getUint16(8, true),
    kualitas: byte[10],
    panjangY: view.getUint32(11, true),
    panjangCb: view.getUint32(15, true),
    panjangCr: view.getUint32(19, true),
  };
  if (header.versi !== VERSI) throw new Error(`Versi .stecu ${header.versi} tidak dikenal`);
  if (header.width < 1 || header.height < 1) throw new Error('Ukuran gambar di header .stecu tidak valid');
  if (header.kualitas < 1 || header.kualitas > 100) throw new Error('Kualitas di header .stecu tidak valid');
  const panjangTotal = PANJANG_HEADER + header.panjangY + header.panjangCb + header.panjangCr;
  if (panjangTotal > byte.length) throw new Error('File .stecu terpotong: data lebih pendek dari header');
  if (panjangTotal < byte.length) throw new Error('File .stecu rusak: ada data berlebih setelah kanal Cr');
  // Setiap blok minimal 5 byte (2 byte DC + 3 byte EOB). Diperiksa sebelum memori untuk
  // gambar dialokasikan, supaya header palsu (misal 65535×65535) langsung ditolak.
  const blokY = Math.ceil(header.width / 8) * Math.ceil(header.height / 8);
  const blokC = Math.ceil(Math.ceil(header.width / 2) / 8) * Math.ceil(Math.ceil(header.height / 2) / 8);
  if (header.panjangY < 5 * blokY || header.panjangCb < 5 * blokC || header.panjangCr < 5 * blokC) {
    throw new Error('File .stecu rusak: data terlalu pendek untuk ukuran gambar di header');
  }
  return header;
}

// Pembulatan ke bilangan bulat terdekat lalu dipotong ke 0–255.
function keByte(nilai) {
  return Math.min(255, Math.max(0, Math.round(nilai)));
}

/**
 * Membuka file .stecu kembali menjadi gambar.
 * Input : Uint8Array file.  Output: gambar RGBA { width, height, data }.
 * Cb dan Cr dibesarkan lagi 2× (setiap nilai dipakai untuk blok 2×2 pixel), lalu
 * YCbCr → RGB (rumus JFIF):
 *   R = Y + 1.402·(Cr−128)
 *   G = Y − 0.344136·(Cb−128) − 0.714136·(Cr−128)
 *   B = Y + 1.772·(Cb−128)
 */
export function dekompresStecu(byte) {
  const h = bacaHeaderStecu(byte);
  const { width, height } = h;
  const lebarC = Math.ceil(width / 2);
  const tinggiC = Math.ceil(height / 2);
  const tabelY = tabelKuantisasi(TABEL_LUMINANCE, h.kualitas);
  const tabelC = tabelKuantisasi(TABEL_KROMINANS, h.kualitas);
  const awalCb = PANJANG_HEADER + h.panjangY;
  const awalCr = awalCb + h.panjangCb;
  const Y = dekodekanKanal(byte.subarray(PANJANG_HEADER, awalCb), width, height, tabelY);
  const Cb = dekodekanKanal(byte.subarray(awalCb, awalCr), lebarC, tinggiC, tabelC);
  const Cr = dekodekanKanal(byte.subarray(awalCr, awalCr + h.panjangCr), lebarC, tinggiC, tabelC);

  const data = new Uint8ClampedArray(width * height * 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const i = y * width + x;
      const j = (y >> 1) * lebarC + (x >> 1); // posisi di kanal warna yang setengah ukuran
      const yy = Y[i];
      const cb = Cb[j] - 128;
      const cr = Cr[j] - 128;
      data[i * 4] = keByte(yy + 1.402 * cr);
      data[i * 4 + 1] = keByte(yy - 0.344136 * cb - 0.714136 * cr);
      data[i * 4 + 2] = keByte(yy + 1.772 * cb);
      data[i * 4 + 3] = 255;
    }
  }
  return { width, height, data };
}

/**
 * PSNR (Peak Signal-to-Noise Ratio): ukuran kemiripan dua gambar berukuran sama.
 * Input : a, b = gambar RGBA.  Output: PSNR dalam dB (Infinity bila identik).
 * MSE  = rata-rata (a − b)² untuk kanal R, G, B semua pixel (alpha diabaikan)
 * PSNR = 10·log10(255² / MSE). Makin besar makin mirip; > 30 dB umumnya sulit dibedakan mata.
 */
export function hitungPSNR(a, b) {
  let jumlah = 0;
  for (let i = 0; i < a.data.length; i += 4) {
    for (let k = 0; k < 3; k++) {
      const selisih = a.data[i + k] - b.data[i + k];
      jumlah += selisih * selisih;
    }
  }
  const mse = jumlah / (a.width * a.height * 3);
  return mse === 0 ? Infinity : 10 * Math.log10((255 * 255) / mse);
}
