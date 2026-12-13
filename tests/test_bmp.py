"""Tes core_py/bmp.py (tulis & baca BMP 24-bit).

Jalankan dari folder proyek:  python3 -m unittest discover tests
"""

import os
import unittest

from core_py.bmp import baca_bmp, tulis_bmp

FOLDER_FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


class TesTulisBmp(unittest.TestCase):
    def test_header_dan_padding_gambar_2x2(self):
        # 2×2 pixel: tiap baris 2·3 = 6 byte, dipadding jadi 8 → data pixel 16 byte, file 54 + 16 = 70
        rgb = bytes([255, 0, 0,   0, 255, 0,      # baris atas: merah, hijau
                     0, 0, 255,   255, 255, 255])  # baris bawah: biru, putih
        isi = tulis_bmp(2, 2, rgb)
        self.assertEqual(len(isi), 70)
        self.assertEqual(isi[0:2], b"BM")
        self.assertEqual(int.from_bytes(isi[2:6], "little"), 70)      # ukuran file
        self.assertEqual(int.from_bytes(isi[10:14], "little"), 54)    # awal data pixel
        self.assertEqual(int.from_bytes(isi[14:18], "little"), 40)    # BITMAPINFOHEADER
        self.assertEqual(int.from_bytes(isi[18:22], "little"), 2)     # lebar
        self.assertEqual(int.from_bytes(isi[22:26], "little"), 2)     # tinggi positif = dari bawah
        self.assertEqual(int.from_bytes(isi[28:30], "little"), 24)    # bit per pixel
        # Baris pertama di file = baris BAWAH gambar, urutan B,G,R, lalu 2 byte padding
        self.assertEqual(isi[54:62], bytes([255, 0, 0,  255, 255, 255,  0, 0]))
        self.assertEqual(isi[62:70], bytes([0, 0, 255,  0, 255, 0,  0, 0]))

    def test_tulis_lalu_baca_kembali_sama(self):
        w, h = 5, 3  # lebar ganjil supaya padding (15 → 16 byte) ikut teruji
        rgb = bytes((i * 37) % 256 for i in range(w * h * 3))
        self.assertEqual(baca_bmp(tulis_bmp(w, h, rgb)), (w, h, rgb))

    def test_tulis_menolak_panjang_rgb_yang_salah(self):
        with self.assertRaises(ValueError):
            tulis_bmp(2, 2, bytes(11))


class TesBacaBmp(unittest.TestCase):
    def test_baca_fixture_ktp_lurus(self):
        with open(os.path.join(FOLDER_FIXTURE, "ktp_lurus.bmp"), "rb") as f:
            w, h, rgb = baca_bmp(f.read())
        self.assertEqual((w, h), (856, 540))
        self.assertEqual(len(rgb), 856 * 540 * 3)

    def test_baca_menolak_bukan_bmp(self):
        with self.assertRaisesRegex(ValueError, "BM"):
            baca_bmp(b"PNG" + bytes(60))

    def test_baca_menolak_bmp_terpotong(self):
        isi = tulis_bmp(4, 4, bytes(48))
        with self.assertRaisesRegex(ValueError, "terpotong"):
            baca_bmp(isi[:-10])


if __name__ == "__main__":
    unittest.main()
