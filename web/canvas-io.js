// canvas-io.js: satu-satunya tempat STECU memakai Canvas.
//
// Aturan dosen: Canvas hanya untuk MEMBACA dan MENAMPILKAN pixel.
// File ini berisi tepat dua fungsi. Semua pengolahan gambar (meluruskan,
// kompresi, watermark) dilakukan oleh kode kita sendiri di web/core/,
// yang hanya bekerja dengan objek { width, height, data: Uint8ClampedArray }.
// Di sini tidak ada filter, transformasi, resize, crop, maupun toBlob/toDataURL.

/**
 * Membaca pixel dari gambar atau video.
 * Input : sumber = <img> yang sudah dimuat, atau <video> yang sedang berjalan.
 * Output: { width, height, data } dengan data berisi R,G,B,A untuk tiap pixel
 *         (panjang data = width × height × 4), ukuran sama dengan ukuran asli sumber.
 */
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

/**
 * Menampilkan pixel ke elemen <canvas> apa adanya (1 pixel data = 1 pixel canvas).
 * Input : canvasEl = elemen <canvas>, pixel = { width, height, data } RGBA.
 * Output: tidak ada; canvas diubah ukurannya mengikuti pixel lalu diisi.
 */
export function tampilkanPixel(canvasEl, pixel) {
  canvasEl.width = pixel.width;
  canvasEl.height = pixel.height;
  const ctx = canvasEl.getContext('2d');
  ctx.putImageData(new ImageData(pixel.data, pixel.width, pixel.height), 0, 0);
}
