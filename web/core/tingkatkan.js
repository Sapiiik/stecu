// tingkatkan.js: perbaikan kualitas gambar.
// Gambar = { width, height, data: Uint8ClampedArray RGBA }.

/**
 * Mengubah gambar berwarna menjadi abu-abu (grayscale).
 * Input : pixel = gambar.
 * Output: gambar baru dengan R = G = B; alpha sama dan gambar masukan tidak diubah.
 * Rumus : Y = 0.299·R + 0.587·G + 0.114·B (dibulatkan), lalu R = G = B = Y.
 * Bobot hijau paling besar karena mata manusia paling peka terhadap cahaya hijau.
 * Bila dipakai bersama regangkanKontras(), fungsi ini dijalankan lebih dulu.
 */
export function jadikanGrayscale(pixel) {
  const { width, height, data } = pixel;
  const hasil = new Uint8ClampedArray(data);
  for (let i = 0; i < data.length; i += 4) {
    const Y = Math.round(0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]);
    hasil[i] = Y;
    hasil[i + 1] = Y;
    hasil[i + 2] = Y;
  }
  return { width, height, data: hasil };
}

/**
 * Contrast stretching (peregangan kontras) berdasarkan histogram luminance.
 * Input : pixel = gambar, persenBawah & persenAtas = persentil (default 1 dan 99).
 * Output: gambar baru; gambar masukan tidak diubah.
 *
 * Langkah:
 * 1. Luminance tiap pixel: Y = 0.299·R + 0.587·G + 0.114·B, dibulatkan 0–255.
 * 2. Histogram: hitung berapa pixel untuk setiap nilai Y.
 * 3. Jumlahkan histogram dari 0 ke atas (kumulatif):
 *    bawah = nilai Y saat jumlah mencapai persenBawah% dari semua pixel,
 *    atas  = nilai Y saat jumlah mencapai persenAtas%.
 * 4. Petakan linear setiap kanal R, G, B: baru = (lama − bawah) · 255 / (atas − bawah),
 *    lalu dipotong ke 0–255. Alpha tidak diubah.
 * Persentil dipakai (bukan min/maks) supaya beberapa pixel ekstrem tidak menggagalkan peregangan.
 */
export function regangkanKontras(pixel, persenBawah = 1, persenAtas = 99) {
  const { width, height, data } = pixel;
  const jumlahPixel = width * height;

  // 1–2. Histogram luminance
  const histogram = new Array(256).fill(0);
  for (let i = 0; i < data.length; i += 4) {
    const Y = Math.round(0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]);
    histogram[Y]++;
  }

  // 3. Cari nilai bawah dan atas dari histogram kumulatif
  const batasBawah = (jumlahPixel * persenBawah) / 100;
  const batasAtas = (jumlahPixel * persenAtas) / 100;
  let bawah = -1;
  let atas = 255;
  let kumulatif = 0;
  for (let nilai = 0; nilai < 256; nilai++) {
    kumulatif += histogram[nilai];
    if (bawah < 0 && kumulatif >= batasBawah && kumulatif > 0) bawah = nilai;
    if (kumulatif >= batasAtas) { atas = nilai; break; }
  }

  // Gambar hampir satu warna: tidak ada rentang untuk diregangkan
  const hasil = new Uint8ClampedArray(data);
  if (atas <= bawah) return { width, height, data: hasil };

  // 4. Pemetaan linear (Uint8ClampedArray otomatis memotong ke 0–255 dan membulatkan)
  const skala = 255 / (atas - bawah);
  for (let i = 0; i < data.length; i += 4) {
    hasil[i] = (data[i] - bawah) * skala;
    hasil[i + 1] = (data[i + 1] - bawah) * skala;
    hasil[i + 2] = (data[i + 2] - bawah) * skala;
  }
  return { width, height, data: hasil };
}
