// matriks.js: menyelesaikan sistem persamaan linear (SPL) A·x = b.
// Dipakai perspektif.js untuk mencari 8 koefisien homografi.

/**
 * Eliminasi Gauss dengan partial pivoting.
 * Input : A = matriks n×n (array of array angka), b = vektor n angka.
 * Output: x = vektor n angka sehingga A·x = b.
 *
 * Langkah:
 * 1. Eliminasi maju: untuk setiap kolom k, pilih baris dengan |A[i][k]| terbesar
 *    (partial pivoting, supaya tidak membagi dengan angka nol/sangat kecil),
 *    tukar ke baris k, lalu nolkan elemen di bawahnya:
 *    baris_i = baris_i − (A[i][k] / A[k][k]) · baris_k
 * 2. Substitusi mundur: dari baris terakhir ke atas,
 *    x[i] = (b[i] − Σ_{j>i} A[i][j]·x[j]) / A[i][i]
 *
 * Melempar Error bila matriks singular (tidak punya solusi tunggal).
 * Pivot dianggap nol bila |pivot| < 1e-10 × (elemen terbesar di A). Batasnya relatif
 * terhadap besar angka di A, karena untuk homografi elemen A bisa sampai ~10^6
 * (koordinat pixel dikali koordinat pixel). Sudut yang segaris atau urutannya salah
 * diperiksa lebih awal di perspektif.js, sebelum SPL dibuat.
 */
export function selesaikanSPL(A, b) {
  const n = b.length;
  // Salin supaya matriks masukan tidak ikut berubah
  const M = A.map((baris) => baris.slice());
  const y = b.slice();
  let terbesar = 0;
  for (const baris of A) for (const nilai of baris) terbesar = Math.max(terbesar, Math.abs(nilai));
  const batasNol = 1e-10 * terbesar;

  // 1. Eliminasi maju
  for (let k = 0; k < n; k++) {
    let pivot = k;
    for (let i = k + 1; i < n; i++) {
      if (Math.abs(M[i][k]) > Math.abs(M[pivot][k])) pivot = i;
    }
    if (Math.abs(M[pivot][k]) <= batasNol) {
      throw new Error('Matriks singular: SPL tidak punya solusi tunggal');
    }
    [M[k], M[pivot]] = [M[pivot], M[k]];
    [y[k], y[pivot]] = [y[pivot], y[k]];

    for (let i = k + 1; i < n; i++) {
      const faktor = M[i][k] / M[k][k];
      for (let j = k; j < n; j++) M[i][j] -= faktor * M[k][j];
      y[i] -= faktor * y[k];
    }
  }

  // 2. Substitusi mundur
  const x = new Array(n);
  for (let i = n - 1; i >= 0; i--) {
    let jumlah = y[i];
    for (let j = i + 1; j < n; j++) jumlah -= M[i][j] * x[j];
    x[i] = jumlah / M[i][i];
  }
  return x;
}
