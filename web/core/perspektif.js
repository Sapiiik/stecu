// perspektif.js: koreksi perspektif. Kartu yang difoto miring dibuat lurus.
// Gambar = { width, height, data: Uint8ClampedArray RGBA }.

import { selesaikanSPL } from './matriks.js';

/**
 * Menghitung homografi (matriks 3×3) yang memetakan 4 titik asal ke 4 titik tujuan.
 * Input : titikAsal, titikTujuan = masing-masing 4 titik [x, y].
 * Output: H = [[h11,h12,h13],[h21,h22,h23],[h31,h32,1]] (h33 ditetapkan 1).
 *
 * Rumus homografi:
 *   u = (h11·x + h12·y + h13) / (h31·x + h32·y + 1)
 *   v = (h21·x + h22·y + h23) / (h31·x + h32·y + 1)
 * Kalikan silang penyebutnya, maka tiap pasangan (x,y)→(u,v) memberi 2 persamaan linear:
 *   [x y 1 0 0 0 −u·x −u·y] · h = u
 *   [0 0 0 x y 1 −v·x −v·y] · h = v
 * 4 pasangan titik → 8 persamaan → 8 nilai h, diselesaikan dengan eliminasi Gauss.
 */
export function hitungHomografi(titikAsal, titikTujuan) {
  const A = [];
  const b = [];
  for (let i = 0; i < 4; i++) {
    const [x, y] = titikAsal[i];
    const [u, v] = titikTujuan[i];
    A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]);
    b.push(u);
    A.push([0, 0, 0, x, y, 1, -v * x, -v * y]);
    b.push(v);
  }
  const h = selesaikanSPL(A, b);
  return [
    [h[0], h[1], h[2]],
    [h[3], h[4], h[5]],
    [h[6], h[7], 1],
  ];
}

/**
 * Memetakan satu titik dengan homografi.
 * Input : H (3×3), titik (x, y).
 * Output: [u, v] dengan u = (h11·x + h12·y + h13) / w, v = (h21·x + h22·y + h23) / w,
 *         w = h31·x + h32·y + 1  (koordinat homogen dibagi w).
 */
export function terapkanHomografi(H, x, y) {
  const w = H[2][0] * x + H[2][1] * y + H[2][2];
  return [
    (H[0][0] * x + H[0][1] * y + H[0][2]) / w,
    (H[1][0] * x + H[1][1] * y + H[1][2]) / w,
  ];
}

/**
 * Interpolasi bilinear: warna di posisi pecahan (x, y) dari 4 pixel tetangga.
 * Input : gambar, x, y (koordinat pixel; pixel (i,j) berada tepat di x=i, y=j).
 * Output: tidak ada; hasil R,G,B,A ditulis ke keluaran[posisi..posisi+3].
 *
 * Dengan x0 = floor(x), y0 = floor(y), tx = x − x0, ty = y − y0:
 *   warna = (1−tx)(1−ty)·P00 + tx(1−ty)·P10 + (1−tx)ty·P01 + tx·ty·P11
 * Tetangga yang keluar batas gambar diganti pixel tepi terdekat.
 */
function ambilBilinear(gambar, x, y, keluaran, posisi) {
  const { width, height, data } = gambar;
  const x0 = Math.floor(x);
  const y0 = Math.floor(y);
  const tx = x - x0;
  const ty = y - y0;
  const kiri = Math.min(Math.max(x0, 0), width - 1);
  const kanan = Math.min(Math.max(x0 + 1, 0), width - 1);
  const atas = Math.min(Math.max(y0, 0), height - 1);
  const bawah = Math.min(Math.max(y0 + 1, 0), height - 1);
  const p00 = (atas * width + kiri) * 4;
  const p10 = (atas * width + kanan) * 4;
  const p01 = (bawah * width + kiri) * 4;
  const p11 = (bawah * width + kanan) * 4;
  const w00 = (1 - tx) * (1 - ty);
  const w10 = tx * (1 - ty);
  const w01 = (1 - tx) * ty;
  const w11 = tx * ty;
  for (let k = 0; k < 4; k++) {
    keluaran[posisi + k] = w00 * data[p00 + k] + w10 * data[p10 + k]
      + w01 * data[p01 + k] + w11 * data[p11 + k];
  }
}

/**
 * Memeriksa 4 sudut sebelum diluruskan. Melempar Error berisi pesan untuk pengguna bila:
 * - ada dua titik bertetangga yang jaraknya < 2 pixel (bertumpuk),
 * - ada sudut yang hampir lurus (3 titik hampir segaris),
 * - urutan titik tidak searah jarum jam (terbalik atau bersilang).
 *
 * Di setiap titik B (dengan A sebelumnya dan C sesudahnya) dihitung hasil kali silang
 *   z = (Bx − Ax)·(Cy − By) − (By − Ay)·(Cx − Bx)
 * lalu sin θ = z / (|AB|·|BC|), dengan θ = besar belokan di titik B.
 * Karena sumbu y layar mengarah ke bawah, urutan searah jarum jam memberi z > 0 di
 * keempat titik. sin θ mendekati 0 berarti A, B, C hampir segaris.
 */
function periksaSudut(sudut) {
  for (let i = 0; i < 4; i++) {
    const [ax, ay] = sudut[i];
    const [bx, by] = sudut[(i + 1) % 4];
    const [cx, cy] = sudut[(i + 2) % 4];
    const panjangAB = Math.hypot(bx - ax, by - ay);
    const panjangBC = Math.hypot(cx - bx, cy - by);
    if (panjangAB < 2 || panjangBC < 2) {
      throw new Error('Ada titik sudut yang bertumpuk. Geser titik ke sudut kartu masing-masing.');
    }
    const sinus = ((bx - ax) * (cy - by) - (by - ay) * (cx - bx)) / (panjangAB * panjangBC);
    if (Math.abs(sinus) < 0.1) {
      throw new Error('Ada tiga titik yang hampir segaris. Geser titik ke sudut kartu.');
    }
  }
  for (let i = 0; i < 4; i++) {
    const [ax, ay] = sudut[i];
    const [bx, by] = sudut[(i + 1) % 4];
    const [cx, cy] = sudut[(i + 2) % 4];
    if ((bx - ax) * (cy - by) - (by - ay) * (cx - bx) < 0) {
      throw new Error('Urutan titik belum benar. Tandai searah jarum jam: kiri-atas, kanan-atas, kanan-bawah, kiri-bawah.');
    }
  }
}

/**
 * Meluruskan kartu: bagian gambar di dalam 4 sudut dipetakan ke persegi lebar×tinggi.
 * Input : pixel = gambar foto, sudut = 4 titik [x, y] di foto dengan urutan
 *         kiri-atas, kanan-atas, kanan-bawah, kiri-bawah;
 *         lebar×tinggi = ukuran hasil (default 856×540, rasio KTP 85,6×54 mm).
 * Output: gambar baru berukuran lebar×tinggi.
 *
 * Cara kerja (inverse mapping):
 * 1. H = homografi dari sudut persegi TUJUAN ke sudut di FOTO ASAL.
 * 2. Untuk setiap pixel tujuan (i, j), ambil titik pusatnya (i+0.5, j+0.5),
 *    petakan dengan H ke posisi (sx, sy) di foto.
 * 3. Ambil warna di (sx−0.5, sy−0.5) dengan interpolasi bilinear
 *    (dikurangi 0.5 karena pusat pixel foto ke-i ada di koordinat i+0.5).
 * Arah tujuan→asal dipakai supaya setiap pixel hasil pasti terisi, tanpa lubang.
 * Sudut diperiksa dulu dengan periksaSudut(); bila tidak valid, Error dilempar.
 */
export function luruskan(pixel, sudut, lebar = 856, tinggi = 540) {
  periksaSudut(sudut);
  const persegi = [[0, 0], [lebar, 0], [lebar, tinggi], [0, tinggi]];
  const H = hitungHomografi(persegi, sudut);
  const data = new Uint8ClampedArray(lebar * tinggi * 4);
  for (let j = 0; j < tinggi; j++) {
    for (let i = 0; i < lebar; i++) {
      // Rumus yang sama dengan terapkanHomografi(), ditulis langsung di sini supaya
      // tidak membuat array baru untuk setiap pixel (856×540 ≈ 462 ribu kali).
      const x = i + 0.5;
      const y = j + 0.5;
      const w = H[2][0] * x + H[2][1] * y + H[2][2];
      const sx = (H[0][0] * x + H[0][1] * y + H[0][2]) / w;
      const sy = (H[1][0] * x + H[1][1] * y + H[1][2]) / w;
      ambilBilinear(pixel, sx - 0.5, sy - 0.5, data, (j * lebar + i) * 4);
    }
  }
  return { width: lebar, height: tinggi, data };
}
