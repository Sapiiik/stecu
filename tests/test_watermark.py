"""Tes core_py/watermark.py: font 5×7, watermark terlihat, dan watermark LSB (SPEC Modul 4).

Jalankan dari folder proyek:  python3 -m unittest discover tests
Tes paritas JS ↔ Python memanggil `node tests/ekspor_watermark.mjs` (dilewati bila node tidak ada).
"""

import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest

import server
from core_py.bmp import baca_bmp, tulis_bmp
from core_py.watermark import (
    baca_lsb,
    crc8,
    pasang_watermark_terlihat,
    putuskan_id,
    sisipkan_lsb,
    teks_watermark,
)

FOLDER_TES = os.path.dirname(os.path.abspath(__file__))
SEMUA_HURUF = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 :/.-,"
ID_UJI = 0x89ABCDEF  # lebih besar dari 2^31: di JS mudah berubah jadi negatif

# 13/12/2026 00:00:00 WIB = 12/12/2026 17:00:00 UTC
TENGAH_MALAM_WIB = 1_797_094_800


def baca_fixture(nama):
    with open(os.path.join(FOLDER_TES, "fixtures", nama), "rb") as f:
        return baca_bmp(f.read())


def potong(lebar, rgb, x0, y0, lebar_baru, tinggi_baru):
    """Ambil persegi mulai (x0, y0). Output: (lebar_baru, tinggi_baru, rgb)."""
    baris = [rgb[((y0 + y) * lebar + x0) * 3:((y0 + y) * lebar + x0 + lebar_baru) * 3]
             for y in range(tinggi_baru)]
    return lebar_baru, tinggi_baru, b"".join(baris)


def gambar_acak(lebar, tinggi, benih):
    return random.Random(benih).randbytes(lebar * tinggi * 3)


class TesTeksWatermark(unittest.TestCase):
    def test_isi_dan_huruf_kapital(self):
        self.assertEqual(teks_watermark("Budi Santoso", TENGAH_MALAM_WIB),
                         "HANYA UNTUK: BUDI SANTOSO 13/12/26")

    def test_tanggal_memakai_wib(self):
        # Di UTC kedua waktu ini tanggal 12; di WIB yang kedua sudah tanggal 13
        self.assertTrue(teks_watermark("A", TENGAH_MALAM_WIB - 1).endswith(" 12/12/26"))
        self.assertTrue(teks_watermark("A", TENGAH_MALAM_WIB).endswith(" 13/12/26"))


class TesWatermarkTerlihat(unittest.TestCase):
    def pola_huruf(self, huruf):
        """Posisi pixel yang diwarnai bila satu huruf digambar di gambar putih 6×7."""
        _, _, rgb = pasang_watermark_terlihat(6, 7, b"\xff" * (6 * 7 * 3), huruf)
        return tuple(i for i in range(6 * 7) if rgb[i * 3:i * 3 + 3] != b"\xff\xff\xff")

    def test_semua_huruf_nama_penerima_punya_gambar_yang_berbeda(self):
        self.assertEqual({huruf.upper() for huruf in server.HURUF_NAMA}, set(SEMUA_HURUF))
        pola = {huruf: self.pola_huruf(huruf) for huruf in SEMUA_HURUF}
        self.assertEqual(len(set(pola.values())), len(SEMUA_HURUF))
        for huruf, posisi in pola.items():
            self.assertEqual(posisi == (), huruf == " ", huruf)          # hanya spasi yang kosong
            self.assertTrue(all(i % 6 != 5 for i in posisi), huruf)      # kolom ke-6 = jarak antarhuruf

    def test_huruf_di_luar_font_ditolak(self):
        with self.assertRaisesRegex(ValueError, "font"):
            pasang_watermark_terlihat(6, 7, bytes(6 * 7 * 3), "A!")

    def test_warna_dihitung_dengan_bilangan_bulat(self):
        # Huruf I menyala di kolom 2 baris 0. hasil = floor((35·warna + 65·asli + 50) / 100):
        # asli 255 → (229, 180, 178); asli 0 → (63, 15, 12)
        for asli, harapan in ((255, (229, 180, 178)), (0, (63, 15, 12))):
            _, _, rgb = pasang_watermark_terlihat(6, 7, bytes([asli]) * (6 * 7 * 3), "I")
            self.assertEqual(tuple(rgb[2 * 3:3 * 3]), harapan)

    def test_teks_bergeser_di_baris_kedua(self):
        # "AB" + 3 spasi = 5 huruf = 30 kolom. Baris teks ke-1 (y = 16): kolom = (x + 24) mod 30,
        # jadi huruf A yang di baris ke-0 mulai dari x = 0 sekarang mulai dari x = 6.
        lebar, tinggi = 30, 32
        _, _, rgb = pasang_watermark_terlihat(lebar, tinggi, bytes(lebar * tinggi * 3), "AB")
        menyala = lambda x, y: rgb[(y * lebar + x) * 3] > 0
        for y in range(7):
            for x in range(5):
                self.assertEqual(menyala(x, y), menyala(x + 6, y + 16), (x, y))
        self.assertFalse(any(menyala(x, y) for y in range(7, 16) for x in range(lebar)))

    def test_skala_mengikuti_lebar_gambar(self):
        # Lebar 570 → skala 2: setiap titik font menjadi 2×2 pixel. Lebar 569 → masih skala 1.
        def lebar_titik(lebar):
            _, _, rgb = pasang_watermark_terlihat(lebar, 1, bytes(lebar * 3), "I")
            # Baris atas huruf I: kolom 1–3 menyala
            return sum(rgb[x * 3] > 0 for x in range(12)) // 3
        self.assertEqual(lebar_titik(569), 1)
        self.assertEqual(lebar_titik(570), 2)


class TesCrc8(unittest.TestCase):
    def test_angka_uji_spec(self):
        self.assertEqual(crc8(b"123456789"), 0x4B)
        self.assertEqual(crc8((0x12345678).to_bytes(4, "big")), 0x2F)


class TesLsb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lebar, cls.tinggi, cls.asli = baca_fixture("ktp_lurus.bmp")
        teks = teks_watermark("Kos Melati", TENGAH_MALAM_WIB)
        _, _, cls.terlihat = pasang_watermark_terlihat(cls.lebar, cls.tinggi, cls.asli, teks)
        _, _, cls.kartu = sisipkan_lsb(cls.lebar, cls.tinggi, cls.terlihat, ID_UJI)
        acak = random.Random(5)
        cls.terdaftar = {ID_UJI} | {acak.getrandbits(32) for _ in range(1000)}

    def cek(self, lebar, tinggi, rgb, terdaftar=None):
        return putuskan_id(baca_lsb(lebar, tinggi, rgb), self.terdaftar if terdaftar is None else terdaftar)

    def test_contoh_hitungan_tangan(self):
        # ID 0x12345678 → payload 12 34 56 78 2F. Byte 0x12 = 00010010, jadi pola[3] = 1.
        # (3,0): k = 3 → 1 | (2,0): k = 2 → 0 | (39,0): bit terakhir 0x2F → 1
        # (40,0): kebalikan pola[0] → 1 | (0,6): k = 42 → kebalikan pola[2] → 1 | (6,11): k = 83 mod 80 = 3 → 1
        lebar, tinggi = 41, 12
        _, _, rgb = sisipkan_lsb(lebar, tinggi, bytes([200]) * (lebar * tinggi * 3), 0x12345678)
        for (x, y), bit in {(3, 0): 1, (2, 0): 0, (39, 0): 1, (40, 0): 1, (0, 6): 1, (6, 11): 1}.items():
            i = (y * lebar + x) * 3
            self.assertEqual(tuple(rgb[i:i + 3]), (200, 200, 200 + bit), (x, y))  # R dan G tidak berubah

    def test_gambar_utuh_terbaca_tanpa_kerusakan(self):
        for id_uji in (0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, ID_UJI):
            with self.subTest(id=hex(id_uji)):
                _, _, rgb = sisipkan_lsb(120, 80, gambar_acak(120, 80, 1), id_uji)
                kecocokan, calon_id = baca_lsb(120, 80, rgb)
                self.assertEqual(kecocokan, 1)
                self.assertIn(id_uji, calon_id)

    def test_dipotong_25_persen_dari_keempat_sisi(self):
        w, h = self.lebar, self.tinggi
        sisi = {"atas": (0, h // 4, w, h - h // 4), "bawah": (0, 0, w, h - h // 4),
                "kiri": (w // 4, 0, w - w // 4, h), "kanan": (0, 0, w - w // 4, h)}
        for nama, kotak in sisi.items():
            with self.subTest(sisi=nama):
                self.assertEqual(self.cek(*potong(w, self.kartu, *kotak)), ID_UJI)

    def test_potongan_acak(self):
        acak = random.Random(11)
        for lebar, tinggi in ((428, 270), (101, 61), (30, 30)):
            for _ in range(5):
                x0, y0 = acak.randint(0, self.lebar - lebar), acak.randint(0, self.tinggi - tinggi)
                with self.subTest(kotak=(x0, y0, lebar, tinggi)):
                    self.assertEqual(self.cek(*potong(self.lebar, self.kartu, x0, y0, lebar, tinggi)), ID_UJI)

    def tertimpa(self, persen):
        """Baris atas sebanyak persen diganti gambar tanpa watermark LSB."""
        batas = self.tinggi * persen // 100 * self.lebar * 3
        return self.terlihat[:batas] + self.kartu[batas:]

    def test_tertimpa_40_persen_masih_terbaca(self):
        self.assertEqual(self.cek(self.lebar, self.tinggi, self.tertimpa(40)), ID_UJI)

    def test_tertimpa_60_persen_tidak_terbaca(self):
        self.assertIsNone(self.cek(self.lebar, self.tinggi, self.tertimpa(60)))

    def test_tanpa_watermark_tidak_terbaca(self):
        for nama, rgb in (("asli", self.asli), ("hanya watermark terlihat", self.terlihat)):
            with self.subTest(gambar=nama):
                self.assertIsNone(self.cek(self.lebar, self.tinggi, rgb))

    def test_area_polos_saling_meniadakan(self):
        kecocokan, _ = baca_lsb(160, 80, bytes([201]) * (160 * 80 * 3))
        self.assertEqual(kecocokan, 0.5)

    def test_suara_seri_dianggap_nol(self):
        # Gambar 80×1: setiap posisi punya tepat 2 suara. Bit di (0, 0) dibalik → posisi 0 seri 1 : 1.
        for id_uji, terbaca in ((0x12345678, True), (0x89ABCDEF, False)):  # bit pertama ID: 0 dan 1
            _, _, rgb = sisipkan_lsb(80, 1, bytes(80 * 3), id_uji)
            kecocokan, calon_id = baca_lsb(80, 1, rgb[:2] + bytes([rgb[2] ^ 1]) + rgb[3:])
            self.assertEqual(kecocokan, 0.5)
            self.assertEqual(id_uji in calon_id, terbaca)

    def test_gambar_terlalu_kecil_tidak_terbaca(self):
        # 5×3 = 15 pixel: tidak mungkin mengisi 40 posisi
        self.assertEqual(baca_lsb(5, 3, bytes(5 * 3 * 3)), (0, []))

    def test_hasil_bolak_balik_jpeg_tidak_terbaca(self):
        # Fixture: potongan 240×200 kartu ber-watermark (ID_UJI), disimpan sebagai JPEG kualitas 90
        # lalu dibuka lagi (encoder bawaan Windows, System.Drawing).
        lebar, tinggi, rgb = baca_fixture("ktp_watermark_jpeg90.bmp")
        self.assertEqual((lebar, tinggi), (240, 200))
        self.assertIsNone(self.cek(lebar, tinggi, rgb))
        # Pembanding: potongan yang sama sebelum JPEG terbaca, dan gambarnya memang mirip.
        sebelum = potong(self.lebar, self.kartu, 300, 100, 240, 200)
        self.assertEqual(self.cek(*sebelum), ID_UJI)
        self.assertLess(sum(abs(a - b) for a, b in zip(rgb, sebelum[2])) / len(rgb), 10)


class TesPutuskanId(unittest.TestCase):
    def test_id_tidak_terdaftar(self):
        self.assertIsNone(putuskan_id((1.0, [7]), {8, 9}))

    def test_batas_kecocokan(self):
        self.assertEqual(putuskan_id((0.75, [7]), {7}), 7)
        self.assertIsNone(putuskan_id((0.7499, [7]), {7}))

    def test_dua_calon_terdaftar_ditolak(self):
        # Cari ID yang pola LSB-nya juga lolos CRC di titik awal lain (±26% ID)
        acak = random.Random(3)
        for _ in range(200):
            id_uji = acak.getrandbits(32)
            _, _, rgb = sisipkan_lsb(80, 12, bytes(80 * 12 * 3), id_uji)
            kecocokan, calon_id = baca_lsb(80, 12, rgb)
            if len(calon_id) > 1:
                break
        self.assertGreater(len(calon_id), 1)
        self.assertEqual(kecocokan, 1)
        palsu = next(calon for calon in calon_id if calon != id_uji)
        self.assertEqual(putuskan_id((kecocokan, calon_id), {id_uji}), id_uji)
        self.assertIsNone(putuskan_id((kecocokan, calon_id), {id_uji, palsu}))

    def test_calon_yang_sama_dari_dua_titik_awal_dihitung_sekali(self):
        # CRC-8 dari EB 14 EB 14 = EB, dan 14 adalah kebalikan EB. Jadi pola 80 bit-nya berulang
        # setiap 16 bit, dan 5 titik awal memberi ID yang sama.
        self.assertEqual(crc8(bytes([0xEB, 0x14, 0xEB, 0x14])), 0xEB)
        _, _, rgb = sisipkan_lsb(80, 12, bytes(80 * 12 * 3), 0xEB14EB14)
        self.assertEqual(baca_lsb(80, 12, rgb), (1, [0xEB14EB14]))


@unittest.skipIf(shutil.which("node") is None, "node tidak ditemukan")
class TesParitasWatermarkJs(unittest.TestCase):
    """Gambar dan ID yang sama diolah watermark.js + bmp.js dan versi Python-nya.
    Semua byte keluaran harus sama persis."""

    @classmethod
    def setUpClass(cls):
        w, h, ktp = baca_fixture("ktp_lurus.bmp")
        # (nama, lebar, tinggi, rgb, penerima, waktu, id)
        cls.kasus = [
            ("ktp", w, h, ktp, "Kos Melati, Jl. Mawar 1/2", TENGAH_MALAM_WIB, 0x89ABCDEF),
            ("satu_pixel", 1, 1, gambar_acak(1, 1, 1), "A", TENGAH_MALAM_WIB - 1, 0),
            ("kecil", 5, 3, gambar_acak(5, 3, 2), "Budi", TENGAH_MALAM_WIB + 1, 0xFFFFFFFF),
            ("ganjil", 37, 23, gambar_acak(37, 23, 3), "x-y.z", 1_800_000_000, 0x80000000),
            ("lebar_287", 287, 51, gambar_acak(287, 51, 4), "Panitia: 2026", 1_798_736_399, 1),
            ("skala_2", 571, 70, gambar_acak(571, 70, 5), "abcdefghijklm", 1_798_736_400, 0x7FFFFFFF),
            ("semua_huruf", 1023, 131, gambar_acak(1023, 131, 6), SEMUA_HURUF, 0, 0xDEADBEEF),
        ]
        cls.folder = tempfile.mkdtemp(prefix="stecu_wm_")
        daftar = []
        for nama, w, h, rgb, penerima, waktu, id_uji in cls.kasus:
            with open(os.path.join(cls.folder, nama + ".rgb"), "wb") as f:
                f.write(rgb)
            daftar.append({"nama": nama, "width": w, "height": h, "penerima": penerima,
                           "waktu": waktu, "id": id_uji})
        with open(os.path.join(cls.folder, "kasus.json"), "w", encoding="utf-8") as f:
            json.dump(daftar, f)
        hasil = subprocess.run(["node", os.path.join(FOLDER_TES, "ekspor_watermark.mjs"), cls.folder],
                               capture_output=True, text=True, encoding="utf-8")
        if hasil.returncode != 0:
            raise AssertionError(hasil.stderr)
        cls.jawaban_js = json.loads(hasil.stdout)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder)

    def isi_file(self, nama):
        with open(os.path.join(self.folder, nama), "rb") as f:
            return f.read()

    def test_semua_keluaran_sama(self):
        berbeda = jumlah = 0
        for nama, w, h, rgb, penerima, waktu, id_uji in self.kasus:
            with self.subTest(kasus=nama):
                js = self.jawaban_js[nama]
                teks = teks_watermark(penerima, waktu)
                self.assertEqual(js["teks"], teks)

                _, _, terlihat = pasang_watermark_terlihat(w, h, rgb, teks)
                _, _, kartu = sisipkan_lsb(w, h, terlihat, id_uji)
                for akhiran, hasil_py in ((".terlihat.bmp", tulis_bmp(w, h, terlihat)),
                                          (".kartu.bmp", tulis_bmp(w, h, kartu))):
                    hasil_js = self.isi_file(nama + akhiran)
                    self.assertEqual(len(hasil_js), len(hasil_py))
                    jumlah += len(hasil_py)
                    berbeda += sum(a != b for a, b in zip(hasil_js, hasil_py))
                    self.assertTrue(hasil_js == hasil_py, akhiran)

                potongan = potong(w, kartu, w // 4, h // 4, w - w // 4, h - h // 4)
                for nama_baca, gambar in (("utuh", (w, h, kartu)), ("potongan", potongan), ("asli", (w, h, rgb))):
                    kecocokan, calon_id = baca_lsb(*gambar)
                    self.assertEqual(js[nama_baca], {"kecocokan": kecocokan, "calonId": calon_id}, nama_baca)
        print(f"\n  watermark + LSB + BMP: nilai berbeda {berbeda} dari {jumlah:,}", end="")


if __name__ == "__main__":
    unittest.main()
