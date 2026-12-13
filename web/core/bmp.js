// bmp.js: menulis dan membaca file BMP 24-bit tanpa kompresi.
// Versi Python dengan isi setara: core_py/bmp.py. tulisBmp() dipakai cek.html untuk mengirim
// foto temuan ke server, bacaBmp() dipakai lihat.html untuk membaca gambar dari server.
//
// Struktur BMP: header file 14 byte + header DIB (BITMAPINFOHEADER) 40 byte + data pixel.
// Data pixel urutan B,G,R; baris disimpan dari bawah ke atas (bila tinggi positif);
// panjang tiap baris dipadding sampai kelipatan 4 byte.

const PANJANG_HEADER = 14 + 40;

/**
 * Input : pixel = { width, height, data: RGBA }. Alpha tidak disimpan.
 * Output: Uint8Array isi file .bmp (tinggi positif = baris dari bawah ke atas).
 * Rumus lebar baris: lebarBaris = ceil(width·3 / 4)·4. Angka di header little-endian.
 */
export function tulisBmp(pixel) {
  const { width, height, data } = pixel;
  if (data.length !== width * height * 4) {
    throw new Error('Panjang data tidak sama dengan lebar × tinggi × 4');
  }
  const lebarBaris = Math.ceil((width * 3) / 4) * 4;
  const ukuranPixel = lebarBaris * height;
  const bytes = new Uint8Array(PANJANG_HEADER + ukuranPixel); // yang tidak diisi bernilai 0
  const view = new DataView(bytes.buffer);
  // Header file
  bytes[0] = 0x42; // "B"
  bytes[1] = 0x4d; // "M"
  view.setUint32(2, bytes.length, true);
  view.setUint32(10, PANJANG_HEADER, true); // awal data pixel
  // Header DIB
  view.setUint32(14, 40, true);             // ukuran header DIB
  view.setInt32(18, width, true);
  view.setInt32(22, height, true);
  view.setUint16(26, 1, true);              // 1 plane
  view.setUint16(28, 24, true);             // 24 bit per pixel
  view.setUint32(34, ukuranPixel, true);
  view.setUint32(38, 2835, true);           // 2835 pixel/m ≈ 72 dpi
  view.setUint32(42, 2835, true);
  // Data pixel: R,G,B → B,G,R, baris atas gambar = baris terakhir file
  for (let y = 0; y < height; y++) {
    let p = PANJANG_HEADER + (height - 1 - y) * lebarBaris;
    for (let x = 0; x < width; x++) {
      const i = (y * width + x) * 4;
      bytes[p] = data[i + 2];
      bytes[p + 1] = data[i + 1];
      bytes[p + 2] = data[i];
      p += 3;
    }
  }
  return bytes;
}

/**
 * Input : bytes = Uint8Array isi file .bmp.
 * Output: { width, height, data: Uint8ClampedArray RGBA }.
 * Rumus lebar baris: lebarBaris = ceil(width·3 / 4)·4.
 */
export function bacaBmp(bytes) {
  if (bytes.length < PANJANG_HEADER || bytes[0] !== 0x42 || bytes[1] !== 0x4d) {
    throw new Error('Bukan file BMP (tanda "BM" tidak ada atau header terlalu pendek)');
  }
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const offsetPixel = view.getUint32(10, true);
  const ukuranDib = view.getUint32(14, true);
  const width = view.getInt32(18, true);
  const tinggiTertulis = view.getInt32(22, true); // negatif = baris dari atas ke bawah
  const bitPerPixel = view.getUint16(28, true);
  const kompresi = view.getUint32(30, true);
  if (ukuranDib < 40 || bitPerPixel !== 24 || kompresi !== 0) {
    throw new Error('Hanya BMP 24-bit tanpa kompresi yang didukung');
  }
  if (width <= 0 || tinggiTertulis === 0) throw new Error('Ukuran gambar di header BMP tidak valid');

  const height = Math.abs(tinggiTertulis);
  const dariBawah = tinggiTertulis > 0;
  const lebarBaris = Math.ceil((width * 3) / 4) * 4;
  if (offsetPixel + lebarBaris * height > bytes.length) {
    throw new Error('File BMP terpotong: data pixel lebih pendek dari ukuran di header');
  }
  const data = new Uint8ClampedArray(width * height * 4);
  for (let y = 0; y < height; y++) {
    const barisFile = dariBawah ? height - 1 - y : y;
    let p = offsetPixel + barisFile * lebarBaris;
    for (let x = 0; x < width; x++) {
      const i = (y * width + x) * 4;
      data[i] = bytes[p + 2];     // R
      data[i + 1] = bytes[p + 1]; // G
      data[i + 2] = bytes[p];     // B
      data[i + 3] = 255;          // A
      p += 3;
    }
  }
  return { width, height, data };
}
