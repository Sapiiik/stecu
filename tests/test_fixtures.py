"""Tes gambar KTP dummy di tests/fixtures/: header BMP benar dan isinya masuk akal.

Jalankan:  python3 -m unittest discover tests
"""

import json
import os
import struct
import unittest

FOLDER_FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def baca_header_bmp(path):
    """Kembalikan (lebar, tinggi, bit_per_pixel, offset_pixel, ukuran_file_di_header)."""
    with open(path, "rb") as f:
        isi = f.read(54)
    tanda, ukuran, _, _, offset = struct.unpack("<2sIHHI", isi[:14])
    assert tanda == b"BM"
    _, lebar, tinggi, _, bpp = struct.unpack("<IiiHH", isi[14:30])
    return lebar, tinggi, bpp, offset, ukuran


def warna_pixel(path, x, y):
    """Warna (R,G,B) di (x,y), y=0 di atas. BMP menyimpan baris dari bawah ke atas."""
    lebar, tinggi, _, offset, _ = baca_header_bmp(path)
    lebar_baris = (lebar * 3 + 3) // 4 * 4
    with open(path, "rb") as f:
        f.seek(offset + (tinggi - 1 - y) * lebar_baris + x * 3)
        b, g, r = f.read(3)
    return r, g, b


class TesFixture(unittest.TestCase):
    def test_ktp_lurus(self):
        path = os.path.join(FOLDER_FIXTURE, "ktp_lurus.bmp")
        lebar, tinggi, bpp, offset, ukuran = baca_header_bmp(path)
        self.assertEqual((lebar, tinggi, bpp, offset), (856, 540, 24, 54))
        self.assertEqual(ukuran, os.path.getsize(path))
        self.assertEqual(warna_pixel(path, 400, 230), (190, 220, 242))  # latar biru muda

    def test_ktp_miring(self):
        path = os.path.join(FOLDER_FIXTURE, "ktp_miring.bmp")
        with open(os.path.join(FOLDER_FIXTURE, "ktp_miring_sudut.json")) as f:
            info = json.load(f)
        lebar, tinggi, bpp, offset, ukuran = baca_header_bmp(path)
        self.assertEqual((lebar, tinggi, bpp), (info["lebar"], info["tinggi"], 24))
        self.assertEqual(ukuran, os.path.getsize(path))
        self.assertEqual(len(info["sudut"]), 4)
        # Pojok foto adalah meja (gelap), bukan kartu biru muda
        self.assertLess(sum(warna_pixel(path, 5, 5)), 400)


if __name__ == "__main__":
    unittest.main()
