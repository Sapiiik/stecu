"""Tes core_py/stecu_codec.py: decode .stecu harus sama dengan versi JS (kompresi.js).

Jalankan dari folder proyek:  python3 -m unittest discover tests
Tes kecocokan JS ↔ Python memanggil `node tests/ekspor_stecu.mjs` (dilewati bila node tidak ada).
"""

import os
import shutil
import subprocess
import tempfile
import time
import unittest

from core_py.stecu_codec import (
    TABEL_LUMINANCE,
    baca_header_stecu,
    bagi_atas,
    decode_stecu,
    ke_byte,
    tabel_kuantisasi,
)

FOLDER_TES = os.path.dirname(os.path.abspath(__file__))


def stecu_polos(w, h, dc_y=0, kualitas=50):
    """File .stecu buatan tangan: setiap blok hanya punya DC (tanpa AC).

    Blok pertama kanal Y berisi selisih DC = dc_y, blok berikutnya selisih 0
    (jadi semua blok Y ber-DC sama). Cb dan Cr ber-DC 0 → warna abu-abu netral.
    Satu blok = int16 selisih DC (2 byte) + EOB (0, 0) (3 byte) = 5 byte.
    """
    blok_y = bagi_atas(w, 8) * bagi_atas(h, 8)
    blok_c = bagi_atas(bagi_atas(w, 2), 8) * bagi_atas(bagi_atas(h, 2), 8)
    data_y = dc_y.to_bytes(2, "little", signed=True) + bytes(3) + bytes(5) * (blok_y - 1)
    data_c = bytes(5) * blok_c
    header = (b"STECU" + bytes([1]) + w.to_bytes(2, "little") + h.to_bytes(2, "little")
              + bytes([kualitas]) + len(data_y).to_bytes(4, "little")
              + len(data_c).to_bytes(4, "little") + len(data_c).to_bytes(4, "little"))
    return header + data_y + data_c + data_c


class TesTabelKuantisasi(unittest.TestCase):
    def test_sama_dengan_angka_tes_js(self):
        # Angka yang sama dengan tests/test_core.mjs
        self.assertEqual(tabel_kuantisasi(TABEL_LUMINANCE, 50)[:3], [16, 11, 10])
        self.assertEqual(tabel_kuantisasi(TABEL_LUMINANCE, 80)[:3], [6, 4, 4])
        # q = 9: 5000/9 = 555,6 → dibulatkan ke bawah 555 → T[11] = floor((19·555 + 50)/100) = 105
        self.assertEqual(tabel_kuantisasi(TABEL_LUMINANCE, 9)[11], 105)
        self.assertEqual(set(tabel_kuantisasi(TABEL_LUMINANCE, 100)), {1})
        self.assertEqual(set(tabel_kuantisasi(TABEL_LUMINANCE, 1)), {255})


class TesKeByte(unittest.TestCase):
    def test_pembulatan_sama_dengan_math_round_js(self):
        # Math.round: setengah dibulatkan ke atas. floor(x + 0.5) salah untuk 0.49999999999999994
        # (x + 0.5 dibulatkan float menjadi 1.0), Math.round JS memberi 0.
        self.assertEqual(ke_byte(0.49999999999999994), 0)
        self.assertEqual([ke_byte(x) for x in (2.5, 3.5, -0.4, 254.5, 300)], [3, 4, 0, 255, 255])


class TesDecodeStecu(unittest.TestCase):
    def test_semua_dc_nol_jadi_abu_128(self):
        # DC = 0 → setelah IDCT dan +128 semua kanal 128 → RGB (128, 128, 128)
        w, h, rgb = decode_stecu(stecu_polos(8, 8))
        self.assertEqual((w, h), (8, 8))
        self.assertEqual(rgb, bytes([128]) * (8 * 8 * 3))

    def test_dc_10_di_kualitas_50_jadi_abu_148(self):
        # Fq = 10, T[0] = 16 → F = 160. IDCT blok rata: f = ¼·C(0)²·F = F/8 = 20 → Y = 148
        w, h, rgb = decode_stecu(stecu_polos(13, 9, dc_y=10))
        self.assertEqual((w, h), (13, 9))
        self.assertEqual(rgb, bytes([148]) * (13 * 9 * 3))

    def test_header_dibaca_sesuai_tabel_spec(self):
        header = baca_header_stecu(stecu_polos(13, 9, kualitas=77))
        self.assertEqual(header["versi"], 1)
        self.assertEqual((header["width"], header["height"], header["kualitas"]), (13, 9, 77))
        self.assertEqual(header["panjang_y"], 2 * 2 * 5)   # 2×2 blok Y
        self.assertEqual(header["panjang_cb"], 1 * 1 * 5)  # Cb 7×5 → 1 blok
        self.assertEqual(header["panjang_cr"], 5)

    def test_menolak_tanpa_tanda_stecu(self):
        with self.assertRaisesRegex(ValueError, "STECU"):
            decode_stecu(b"JPEG!" + stecu_polos(8, 8)[5:])

    def test_menolak_versi_lain(self):
        isi = bytearray(stecu_polos(8, 8))
        isi[5] = 2
        with self.assertRaisesRegex(ValueError, "Versi"):
            decode_stecu(bytes(isi))

    def test_menolak_file_terpotong(self):
        with self.assertRaisesRegex(ValueError, "terpotong"):
            decode_stecu(stecu_polos(8, 8)[:-1])

    def test_menolak_data_berlebih(self):
        with self.assertRaisesRegex(ValueError, "berlebih"):
            decode_stecu(stecu_polos(8, 8) + b"\x00")

    def test_menolak_ukuran_header_palsu(self):
        isi = bytearray(stecu_polos(8, 8))
        isi[6:10] = bytes([0xFF, 0xFF, 0xFF, 0xFF])  # 65535×65535, tapi data cuma 1 blok per kanal
        with self.assertRaisesRegex(ValueError, "terlalu pendek"):
            baca_header_stecu(bytes(isi))

    def test_menolak_pasangan_nilai_nol_yang_bukan_eob(self):
        # Blok Y: DC 0, lalu pasangan (5, 0) → bukan EOB tapi nilainya 0 → rusak
        isi = bytearray(stecu_polos(8, 8))
        isi[23 + 2] = 5
        with self.assertRaisesRegex(ValueError, "rusak"):
            decode_stecu(bytes(isi))


@unittest.skipIf(shutil.which("node") is None, "node tidak ditemukan")
class TesCocokDenganJs(unittest.TestCase):
    """File .stecu buatan kompresi.js didecode Python, lalu dibandingkan dengan decode JS.

    SPEC mengizinkan selisih 1 per kanal (beda pembulatan float), tapi ke_byte() meniru Math.round
    sehingga hasilnya sama persis. Tes ini menuntut yang sama persis.
    """

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp(prefix="stecu_tes_")
        hasil = subprocess.run(
            ["node", os.path.join(FOLDER_TES, "ekspor_stecu.mjs"), cls.folder],
            capture_output=True, text=True, check=True,
        )
        cls.kasus = hasil.stdout.split()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder)

    def test_decode_python_sama_dengan_decode_js(self):
        self.assertEqual(len(self.kasus), 8)
        for nama in self.kasus:
            with self.subTest(kasus=nama):
                with open(os.path.join(self.folder, nama + ".stecu"), "rb") as f:
                    isi = f.read()
                with open(os.path.join(self.folder, nama + ".rgb"), "rb") as f:
                    rgb_js = f.read()
                mulai = time.perf_counter()
                w, h, rgb_py = decode_stecu(isi)
                lama = time.perf_counter() - mulai
                self.assertEqual(len(rgb_py), len(rgb_js))
                selisih = [abs(a - b) for a, b in zip(rgb_py, rgb_js) if a != b]
                print(f"\n  {nama}: {w}x{h}, {len(isi):,} byte, decode Python {lama:.2f} s, "
                      f"nilai berbeda {len(selisih)} dari {len(rgb_js):,}", end="")
                self.assertEqual(len(selisih), 0)


if __name__ == "__main__":
    unittest.main()
