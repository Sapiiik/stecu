"""Tes pembuat 10 foto uji (tests/buat_foto_uji.py) memakai gambar kecil supaya cepat.

Jalankan dari folder proyek:  python3 -m unittest discover tests
"""

import random
import unittest

from tests.buat_foto_uji import DAFTAR_FOTO, beri_derau, sudut_dari_kamera, terapkan_cahaya
from tests.buat_ktp_dummy import Gambar


class TesFotoUji(unittest.TestCase):
    def test_kamera_tegak_lurus_memberi_persegi_panjang_di_tengah(self):
        # Kartu mengisi 86% foto: lebar 860 → tinggi 860·540/856 = 542,5; sisanya dibagi dua
        self.assertEqual(sudut_dari_kamera(1000, 800, 0, 0, 0), [(70, 129), (930, 129), (930, 671), (70, 671)])

    def test_arah_kemiringan(self):
        kiri_atas, kanan_atas, kanan_bawah, kiri_bawah = sudut_dari_kamera(1000, 800, 30, 0, 0)
        self.assertGreater(kiri_bawah[1] - kiri_atas[1], kanan_bawah[1] - kanan_atas[1])  # sisi kanan menjauh
        kiri_atas, kanan_atas, kanan_bawah, kiri_bawah = sudut_dari_kamera(1000, 800, 0, 30, 0)
        self.assertGreater(kanan_atas[0] - kiri_atas[0], kanan_bawah[0] - kiri_bawah[0])  # sisi bawah menjauh
        kiri_atas, kanan_atas, _, _ = sudut_dari_kamera(1000, 800, 0, 0, 10)
        self.assertGreater(kanan_atas[1], kiri_atas[1])  # diputar searah jarum jam

    def test_sepuluh_foto_berbeda_dan_kartunya_utuh_di_dalam_foto(self):
        self.assertEqual(len(DAFTAR_FOTO), 10)
        semua_sudut = []
        for foto in DAFTAR_FOTO:
            with self.subTest(foto=foto["nama"]):
                sudut = sudut_dari_kamera(foto["lebar"], foto["tinggi"], *foto["kamera"])
                semua_sudut.append(tuple(sudut))
                for x, y in sudut:
                    self.assertTrue(0 < x < foto["lebar"] and 0 < y < foto["tinggi"], sudut)
        self.assertEqual(len(set(semua_sudut)), 10)

    def test_terapkan_cahaya_dihitung_manual(self):
        kartu = Gambar(2, 1, (100, 200, 40))
        # Tanpa bayangan: 100·0,5+10 = 60, 200·0,5+10 = 110, 40·0,5+10 = 30
        self.assertEqual(bytes(terapkan_cahaya(kartu, (0.5, 0.5, 0.5), 10, 0).data), bytes((60, 110, 30)) * 2)
        # Bayangan 0,5: pixel kiri × 1; pixel kanan (x/lebar = 0,5) × (1 − 0,5·0,7·0,5) = 0,825
        self.assertEqual(bytes(terapkan_cahaya(kartu, (1, 1, 2), 0, 0.5).data), bytes((100, 200, 80, 83, 165, 66)))
        # Terlalu terang dipotong di 255
        self.assertEqual(bytes(terapkan_cahaya(kartu, (2, 2, 2), 0, 0).data), bytes((200, 255, 80)) * 2)
        self.assertEqual(bytes(kartu.data), bytes((100, 200, 40)) * 2)  # masukan tidak berubah

    def test_derau_selalu_sama_untuk_seed_yang_sama(self):
        hasil = []
        for seed in (1, 1, 2):
            foto = Gambar(50, 40, (128, 128, 128))
            beri_derau(foto, 3, random.Random(seed))
            hasil.append(bytes(foto.data))
        self.assertEqual(hasil[0], hasil[1])
        self.assertNotEqual(hasil[0], hasil[2])
        rata = sum(hasil[0]) / len(hasil[0])
        simpangan = (sum((nilai - rata) ** 2 for nilai in hasil[0]) / len(hasil[0])) ** 0.5
        self.assertAlmostEqual(rata, 128, delta=0.5)
        self.assertAlmostEqual(simpangan, 3, delta=0.5)


if __name__ == "__main__":
    unittest.main()
