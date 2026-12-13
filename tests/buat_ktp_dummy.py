"""Membuat gambar KTP DUMMY untuk pengujian (data palsu, bukan KTP asli).

Hasil (di tests/fixtures/):
  ktp_lurus.bmp         kartu 856x540 px, tampak depan lurus
  ktp_miring.bmp        kartu yang sama difoto miring (perspektif) di atas meja, 1000x750 px
  ktp_miring_sudut.json posisi 4 sudut kartu di ktp_miring.bmp
                        (urutan: kiri-atas, kanan-atas, kanan-bawah, kiri-bawah)

Hanya memakai standard library Python. BMP ditulis sendiri byte demi byte.
Jalankan:  python3 tests/buat_ktp_dummy.py
"""

import json
import os
import struct

FOLDER_FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")

LEBAR_KARTU = 856  # rasio KTP 85,6 x 54 mm
TINGGI_KARTU = 540

# Sudut kartu di foto miring: kiri-atas, kanan-atas, kanan-bawah, kiri-bawah.
# Sisi atas lebih pendek dari sisi bawah, seperti kartu difoto dari arah bawah.
SUDUT_MIRING = [(230, 110), (820, 170), (900, 640), (90, 600)]
LEBAR_FOTO, TINGGI_FOTO = 1000, 750

BIRU_MUDA = (190, 220, 242)
BIRU_TEPI = (110, 160, 205)
TINTA = (30, 40, 60)
ABU_TEKS = (95, 110, 130)
MERAH_FOTO = (200, 60, 60)
MERAH_TEKS = (180, 30, 30)

# Font 5x7 kecil, hanya huruf yang dipakai di kartu dummy. '#' = titik tinta.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
}


class Gambar:
    """Gambar RGB sederhana: lebar, tinggi, dan bytearray berisi R,G,B per pixel."""

    def __init__(self, lebar, tinggi, warna):
        self.lebar = lebar
        self.tinggi = tinggi
        self.data = bytearray(warna) * (lebar * tinggi)

    def titik(self, x, y, warna):
        if 0 <= x < self.lebar and 0 <= y < self.tinggi:
            i = (y * self.lebar + x) * 3
            self.data[i:i + 3] = bytes(warna)

    def ambil(self, x, y):
        i = (y * self.lebar + x) * 3
        return self.data[i], self.data[i + 1], self.data[i + 2]

    def kotak(self, x0, y0, x1, y1, warna):
        """Isi persegi panjang dari (x0,y0) sampai sebelum (x1,y1)."""
        baris = bytes(warna) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.lebar + x0) * 3
            self.data[i:i + len(baris)] = baris

    def elips(self, cx, cy, rx, ry, warna, batas):
        """Isi elips: titik (x,y) di dalam jika ((x-cx)/rx)^2 + ((y-cy)/ry)^2 <= 1.
        batas = (x0, y0, x1, y1), bagian di luar batas tidak digambar."""
        x0, y0, x1, y1 = batas
        for y in range(max(y0, cy - ry), min(y1, cy + ry + 1)):
            for x in range(max(x0, cx - rx), min(x1, cx + rx + 1)):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    self.titik(x, y, warna)

    def teks(self, x, y, isi, skala, warna):
        """Tulis teks dengan FONT 5x7; tiap titik font menjadi kotak skala x skala."""
        for huruf in isi:
            pola = FONT[huruf]
            for baris in range(7):
                for kolom in range(5):
                    if pola[baris][kolom] == "#":
                        px, py = x + kolom * skala, y + baris * skala
                        self.kotak(px, py, px + skala, py + skala, warna)
            x += 6 * skala  # 5 kolom huruf + 1 kolom jarak


def lebar_teks(isi, skala):
    return len(isi) * 6 * skala - skala


def buat_kartu():
    """Gambar kartu KTP dummy 856x540: latar biru muda, teks, garis teks blok, kotak foto."""
    k = Gambar(LEBAR_KARTU, TINGGI_KARTU, BIRU_MUDA)

    # Bingkai tepi kartu
    tebal = 8
    k.kotak(0, 0, LEBAR_KARTU, tebal, BIRU_TEPI)
    k.kotak(0, TINGGI_KARTU - tebal, LEBAR_KARTU, TINGGI_KARTU, BIRU_TEPI)
    k.kotak(0, 0, tebal, TINGGI_KARTU, BIRU_TEPI)
    k.kotak(LEBAR_KARTU - tebal, 0, LEBAR_KARTU, TINGGI_KARTU, BIRU_TEPI)

    # Judul di tengah atas
    for teks, y in (("PROVINSI CONTOH", 30), ("KOTA DUMMY", 72)):
        x = (LEBAR_KARTU - lebar_teks(teks, 4)) // 2
        k.teks(x, y, teks, 4, TINTA)
    k.kotak(30, 118, LEBAR_KARTU - 30, 121, BIRU_TEPI)

    # Data utama (palsu)
    k.teks(40, 142, "NIK : 1234567890123456", 4, TINTA)
    k.teks(40, 202, "NAMA : BUDI CONTOH", 3, TINTA)

    # Baris "teks blok": label pendek + isian dengan panjang berbeda-beda
    panjang_isian = [260, 190, 300, 150, 230, 210]
    for i, panjang in enumerate(panjang_isian):
        y = 250 + i * 38
        k.kotak(40, y, 150, y + 14, ABU_TEKS)
        k.kotak(175, y, 175 + panjang, y + 14, TINTA)

    # Kotak pas foto: latar merah dengan siluet kepala dan bahu
    fx0, fy0, fx1, fy1 = 630, 150, 800, 380
    k.kotak(fx0, fy0, fx1, fy1, MERAH_FOTO)
    batas = (fx0, fy0, fx1, fy1)
    k.elips(715, 385, 75, 70, TINTA, batas)  # bahu
    k.elips(715, 240, 38, 46, TINTA, batas)  # kepala

    # Tanda tangan (blok) di bawah foto
    k.kotak(650, 405, 780, 417, ABU_TEKS)
    k.kotak(665, 430, 765, 440, ABU_TEKS)

    k.teks(40, 490, "DATA PALSU", 3, MERAH_TEKS)
    return k


def homografi_persegi_ke_segiempat(sudut):
    """Matriks 3x3 H yang memetakan persegi satuan ke segi empat sudut[0..3]:
    (0,0)->sudut0, (1,0)->sudut1, (1,1)->sudut2, (0,1)->sudut3.
    x = (a*u + b*v + c) / (g*u + h*v + 1),  y = (d*u + e*v + f) / (g*u + h*v + 1).
    Rumus tertutup (Heckbert, 1989), tanpa menyelesaikan SPL."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = sudut
    sx, sy = x0 - x1 + x2 - x3, y0 - y1 + y2 - y3
    dx1, dx2, dy1, dy2 = x1 - x2, x3 - x2, y1 - y2, y3 - y2
    penyebut = dx1 * dy2 - dx2 * dy1
    g = (sx * dy2 - dx2 * sy) / penyebut
    h = (dx1 * sy - sx * dy1) / penyebut
    return [
        [x1 - x0 + g * x1, x3 - x0 + h * x3, x0],
        [y1 - y0 + g * y1, y3 - y0 + h * y3, y0],
        [g, h, 1.0],
    ]


def invers_3x3(m):
    """Invers matriks 3x3 dengan rumus adjoin / determinan."""
    (a, b, c), (d, e, f), (g, h, i) = m
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    adj = [
        [e * i - f * h, c * h - b * i, b * f - c * e],
        [f * g - d * i, a * i - c * g, c * d - a * f],
        [d * h - e * g, b * g - a * h, a * e - b * d],
    ]
    return [[nilai / det for nilai in baris] for baris in adj]


def ambil_bilinear(gambar, x, y):
    """Warna di posisi pecahan (x,y): rata-rata berbobot 4 pixel tetangga."""
    x = min(max(x, 0.0), gambar.lebar - 1.001)
    y = min(max(y, 0.0), gambar.tinggi - 1.001)
    x0, y0 = int(x), int(y)
    tx, ty = x - x0, y - y0
    p00, p10 = gambar.ambil(x0, y0), gambar.ambil(x0 + 1, y0)
    p01, p11 = gambar.ambil(x0, y0 + 1), gambar.ambil(x0 + 1, y0 + 1)
    return tuple(
        round((1 - tx) * (1 - ty) * p00[k] + tx * (1 - ty) * p10[k]
              + (1 - tx) * ty * p01[k] + tx * ty * p11[k])
        for k in range(3)
    )


def buat_foto_miring(kartu, sudut=SUDUT_MIRING, lebar=LEBAR_FOTO, tinggi=TINGGI_FOTO):
    """Tempel kartu ke foto lebar x tinggi secara perspektif dengan inverse mapping:
    untuk tiap pixel foto, cari (u,v) di kartu lewat invers homografi, lalu ambil warnanya."""
    foto = Gambar(lebar, tinggi, (0, 0, 0))
    # Latar meja: abu kecokelatan, sedikit lebih terang ke bawah, dengan garis serat diagonal
    for y in range(tinggi):
        dasar = 70 + y * 30 // tinggi
        for x in range(lebar):
            serat = 8 if (x + 2 * y) % 23 < 3 else 0
            foto.titik(x, y, (dasar + 20 + serat, dasar + 10 + serat, dasar + serat))

    h_inv = invers_3x3(homografi_persegi_ke_segiempat(sudut))
    for y in range(tinggi):
        for x in range(lebar):
            px, py = x + 0.5, y + 0.5  # pusat pixel
            w = h_inv[2][0] * px + h_inv[2][1] * py + h_inv[2][2]
            u = (h_inv[0][0] * px + h_inv[0][1] * py + h_inv[0][2]) / w
            v = (h_inv[1][0] * px + h_inv[1][1] * py + h_inv[1][2]) / w
            if 0 <= u < 1 and 0 <= v < 1:
                warna = ambil_bilinear(kartu, u * LEBAR_KARTU - 0.5, v * TINGGI_KARTU - 0.5)
                foto.titik(x, y, warna)
    return foto


def tulis_bmp(path, gambar):
    """BMP 24-bit tanpa kompresi: header file 14 byte + BITMAPINFOHEADER 40 byte,
    pixel urutan B,G,R, baris dari bawah ke atas, tiap baris dipadding ke kelipatan 4 byte."""
    lebar, tinggi = gambar.lebar, gambar.tinggi
    padding = (4 - (lebar * 3) % 4) % 4
    ukuran_pixel = (lebar * 3 + padding) * tinggi
    header_file = struct.pack("<2sIHHI", b"BM", 54 + ukuran_pixel, 0, 0, 54)
    header_dib = struct.pack("<IiiHHIIiiII", 40, lebar, tinggi, 1, 24, 0, ukuran_pixel, 2835, 2835, 0, 0)
    isi = bytearray()
    for y in range(tinggi - 1, -1, -1):
        for x in range(lebar):
            r, g, b = gambar.ambil(x, y)
            isi += bytes((b, g, r))
        isi += b"\x00" * padding
    with open(path, "wb") as f:
        f.write(header_file + header_dib + isi)


def main():
    os.makedirs(FOLDER_FIXTURE, exist_ok=True)
    kartu = buat_kartu()
    tulis_bmp(os.path.join(FOLDER_FIXTURE, "ktp_lurus.bmp"), kartu)
    tulis_bmp(os.path.join(FOLDER_FIXTURE, "ktp_miring.bmp"), buat_foto_miring(kartu))
    with open(os.path.join(FOLDER_FIXTURE, "ktp_miring_sudut.json"), "w") as f:
        json.dump({"sudut": SUDUT_MIRING, "lebar": LEBAR_FOTO, "tinggi": TINGGI_FOTO}, f, indent=2)
    print("Selesai: ktp_lurus.bmp, ktp_miring.bmp, ktp_miring_sudut.json di", FOLDER_FIXTURE)


if __name__ == "__main__":
    main()
