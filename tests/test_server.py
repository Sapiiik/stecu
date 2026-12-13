"""Tes endpoint server.py: POST /api/bagikan, GET /api/lihat, POST /api/cek, dan GET /api/riwayat.

Server sungguhan dijalankan di port acak dengan folder data sementara.
Waktu disimulasikan dengan mengganti server.sekarang() (unittest.mock).
Jalankan dari folder proyek:  python3 -m unittest discover tests
"""

import hashlib
import http.client
import json
import os
import shutil
import tempfile
import threading
import unittest
from unittest import mock

import server
from core_py.bmp import baca_bmp, tulis_bmp
from core_py.stecu_codec import decode_stecu
from core_py.watermark import pasang_watermark_terlihat, sisipkan_lsb
from tests.test_stecu_codec import stecu_polos

SATU_JAM = 3600
WAKTU_AWAL = 1_800_000_000  # waktu palsu (detik sejak 1970) saat link dibuat


class TesServer(unittest.TestCase):
    def setUp(self):
        senyap = mock.patch.object(server.PenanganStecu, "log_message")  # log tiap permintaan tidak dicetak
        senyap.start()
        self.addCleanup(senyap.stop)
        self.folder_data = tempfile.mkdtemp(prefix="stecu_data_")
        self.httpd = server.buat_server(0, self.folder_data)  # port 0 = pilih port kosong
        self.port = self.httpd.server_address[1]
        self.utas = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.utas.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        shutil.rmtree(self.folder_data)

    # --- pembantu -----------------------------------------------------------

    def minta(self, metode, alamat, body=None, header=None):
        # Pakai alamat IP yang dipakai server: "localhost" di Windows mencoba IPv6 dulu (lambat).
        koneksi = http.client.HTTPConnection(self.httpd.server_address[0], self.port, timeout=10)
        koneksi.request(metode, alamat, body=body, headers=header or {})
        jawaban = koneksi.getresponse()
        isi = jawaban.read()
        koneksi.close()
        return jawaban, isi

    def bagikan(self, stecu=None, penerima="Budi%20Santoso", berlaku="24j"):
        header = {"X-Penerima": penerima, "X-Berlaku": berlaku,
                  "Content-Type": "application/octet-stream"}
        return self.minta("POST", "/api/bagikan", stecu or stecu_polos(16, 8, dc_y=10), header)

    def bagikan_dan_ambil_token(self, berlaku="24j"):
        jawaban, isi = self.bagikan(berlaku=berlaku)
        self.assertEqual(jawaban.status, 200, isi)
        return json.loads(isi)["link"].split("?t=")[1]

    def lihat(self, token):
        return self.minta("GET", "/api/lihat?t=" + token)

    def baca_shares(self):
        with open(os.path.join(self.folder_data, "shares.json"), encoding="utf-8") as f:
            return json.load(f)

    # --- POST /api/bagikan --------------------------------------------------

    def test_bagikan_menyimpan_file_dan_hanya_hash_token(self):
        stecu = stecu_polos(16, 8, dc_y=10)
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL):
            jawaban, isi = self.bagikan(stecu)
        self.assertEqual(jawaban.status, 200, isi)
        balasan = json.loads(isi)
        self.assertTrue(balasan["link"].startswith("/lihat.html?t="))
        token = balasan["link"].split("?t=")[1]
        self.assertGreaterEqual(len(token), 32)  # token_urlsafe(24) = 32 karakter

        shares = self.baca_shares()
        self.assertEqual(len(shares), 1)
        catatan = shares[0]
        self.assertEqual(set(catatan), {"id", "file", "penerima", "dibuat", "berlaku_sampai",
                                        "sekali", "dipakai", "token_hash"})
        self.assertEqual(catatan["id"], balasan["id"])
        self.assertEqual(balasan["berlaku_sampai"], WAKTU_AWAL + 24 * SATU_JAM)  # dipakai UI
        self.assertTrue(0 <= catatan["id"] < 2 ** 32)
        self.assertEqual(catatan["penerima"], "Budi Santoso")  # X-Penerima di-URL-decode
        self.assertEqual(catatan["dibuat"], WAKTU_AWAL)
        self.assertEqual(catatan["berlaku_sampai"], WAKTU_AWAL + 24 * SATU_JAM)
        self.assertEqual((catatan["sekali"], catatan["dipakai"]), (False, False))
        self.assertEqual(catatan["token_hash"], hashlib.sha256(token.encode()).hexdigest())
        with open(os.path.join(self.folder_data, "shares.json"), encoding="utf-8") as f:
            self.assertNotIn(token, f.read())  # token asli tidak pernah disimpan
        with open(os.path.join(self.folder_data, catatan["file"]), "rb") as f:
            self.assertEqual(f.read(), stecu)

    def test_bagikan_dua_kali_memberi_id_dan_token_berbeda(self):
        _, isi1 = self.bagikan()
        _, isi2 = self.bagikan()
        a, b = json.loads(isi1), json.loads(isi2)
        self.assertNotEqual(a["id"], b["id"])
        self.assertNotEqual(a["link"], b["link"])

    def test_bagikan_menolak_stecu_rusak_tanpa_menyimpan(self):
        jawaban, isi = self.bagikan(b"STECU" + bytes(40))
        self.assertEqual(jawaban.status, 400)
        self.assertIn("galat", json.loads(isi))
        self.assertEqual([f for f in os.listdir(self.folder_data) if f.endswith(".stecu")], [])

    def test_bagikan_menolak_unggahan_lebih_dari_2_mb(self):
        jawaban, isi = self.bagikan(bytes(2 * 1024 * 1024 + 1))
        self.assertEqual(jawaban.status, 413)
        self.assertIn("2 MB", json.loads(isi)["galat"])

    def test_bagikan_menolak_data_blok_rusak_walau_header_benar(self):
        isi = bytearray(stecu_polos(8, 8))
        isi[23 + 2] = 5  # pasangan (5, 0) di blok Y: header sah, isi blok rusak
        jawaban, _ = self.bagikan(bytes(isi))
        self.assertEqual(jawaban.status, 400)
        self.assertFalse(os.path.exists(os.path.join(self.folder_data, "shares.json")))

    def test_bagikan_menolak_gambar_terlalu_besar(self):
        # 2000×1000 = 2 juta pixel > batas 1024×1024; file-nya sendiri kecil (hanya DC)
        jawaban, isi = self.bagikan(stecu_polos(2000, 1000))
        self.assertEqual(jawaban.status, 400)
        self.assertIn("terlalu besar", json.loads(isi)["galat"])

    def test_bagikan_menolak_content_length_tidak_valid(self):
        for nilai in ("-1", "abc"):
            with self.subTest(content_length=nilai):
                jawaban, _ = self.minta("POST", "/api/bagikan", b"", {
                    "Content-Length": nilai, "X-Penerima": "Budi", "X-Berlaku": "24j"})
                self.assertEqual(jawaban.status, 400)

    def test_bagikan_menolak_huruf_di_luar_font_watermark(self):
        # Font watermark 5×7 hanya punya A–Z, 0–9, spasi, : / . - ,
        for nama in ("Budi%0ASantoso", "Kos%20%C3%9C", "Budi's"):
            with self.subTest(penerima=nama):
                self.assertEqual(self.bagikan(penerima=nama)[0].status, 400)
        self.assertEqual(self.bagikan(penerima="Kos%20Melati%2C%20Jl.%20Mawar%201%2F2")[0].status, 200)

    def test_bagikan_menolak_masa_berlaku_tidak_dikenal(self):
        jawaban, _ = self.bagikan(berlaku="selamanya")
        self.assertEqual(jawaban.status, 400)

    def test_bagikan_menolak_penerima_kosong(self):
        jawaban, _ = self.bagikan(penerima="%20%20")
        self.assertEqual(jawaban.status, 400)

    # --- GET /api/lihat -----------------------------------------------------

    def test_lihat_mengirim_bmp_dengan_watermark_terlihat_dan_lsb(self):
        stecu = stecu_polos(300, 100, dc_y=10)
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL):  # 15/01/2027 15:00 WIB
            _, isi = self.bagikan(stecu)
        balasan = json.loads(isi)
        token = balasan["link"].split("?t=")[1]
        # Dibuka dua hari kemudian: tanggal di watermark tetap tanggal link DIBUAT
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL + 2 * 24 * SATU_JAM - 25 * SATU_JAM):
            jawaban, bmp = self.lihat(token)
        self.assertEqual(jawaban.status, 200)
        self.assertEqual(jawaban.getheader("Content-Type"), "image/bmp")
        self.assertEqual(jawaban.getheader("Cache-Control"), "no-store")
        terlihat = pasang_watermark_terlihat(*decode_stecu(stecu), "HANYA UNTUK: BUDI SANTOSO 15/01/27")
        # assertTrue, bukan assertEqual: menampilkan beda dua gambar sebagai teks sangat lambat
        self.assertTrue(baca_bmp(bmp) == sisipkan_lsb(*terlihat, balasan["id"]), "gambar berbeda")

    def test_sekali_buka_tidak_terpakai_bila_watermark_gagal(self):
        token = self.bagikan_dan_ambil_token("sekali")
        with mock.patch("server.sisipkan_lsb", side_effect=ValueError("gagal")):
            self.assertEqual(self.lihat(token)[0].status, 500)
        self.assertFalse(self.baca_shares()[0]["dipakai"])

    def test_sekali_buka_ditolak_pada_pembukaan_kedua(self):
        token = self.bagikan_dan_ambil_token("sekali")
        pertama, _ = self.lihat(token)
        self.assertEqual(pertama.status, 200)
        self.assertTrue(self.baca_shares()[0]["dipakai"])
        kedua, isi = self.lihat(token)
        self.assertEqual(kedua.status, 410)
        self.assertIn("sudah dibuka", json.loads(isi)["galat"])

    def test_link_24_jam_kedaluwarsa(self):
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL):
            token = self.bagikan_dan_ambil_token("24j")
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL + 24 * SATU_JAM - 1):
            jawaban, _ = self.lihat(token)
            self.assertEqual(jawaban.status, 200)  # masih berlaku 1 detik sebelum batas
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL + 24 * SATU_JAM + 1):
            jawaban, isi = self.lihat(token)
        self.assertEqual(jawaban.status, 410)
        self.assertIn("kedaluwarsa", json.loads(isi)["galat"])

    def test_link_7_hari_kedaluwarsa(self):
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL):
            token = self.bagikan_dan_ambil_token("7h")
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL + 7 * 24 * SATU_JAM - 1):
            self.assertEqual(self.lihat(token)[0].status, 200)
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL + 7 * 24 * SATU_JAM + 1):
            self.assertEqual(self.lihat(token)[0].status, 410)

    def test_link_24_jam_boleh_dibuka_berulang_sebelum_kedaluwarsa(self):
        token = self.bagikan_dan_ambil_token("24j")
        self.assertEqual(self.lihat(token)[0].status, 200)
        self.assertEqual(self.lihat(token)[0].status, 200)

    def test_sekali_buka_tidak_terpakai_bila_file_di_server_rusak(self):
        token = self.bagikan_dan_ambil_token("sekali")
        catatan = self.baca_shares()[0]
        with open(os.path.join(self.folder_data, catatan["file"]), "wb") as f:
            f.write(b"rusak")
        self.assertEqual(self.lihat(token)[0].status, 500)
        self.assertFalse(self.baca_shares()[0]["dipakai"])  # penerima belum melihat apa pun

    def test_lihat_menolak_token_tidak_dikenal(self):
        self.bagikan()
        jawaban, isi = self.lihat("tokenpalsu")
        self.assertEqual(jawaban.status, 404)
        self.assertIn("galat", json.loads(isi))

    def test_lihat_menolak_tanpa_token(self):
        self.assertEqual(self.minta("GET", "/api/lihat")[0].status, 400)

    # --- POST /api/cek ------------------------------------------------------

    def cek(self, bmp, header=None):
        return self.minta("POST", "/api/cek", bmp, header)

    def pastikan_tidak_terbaca(self, bmp):
        jawaban, isi = self.cek(bmp)
        self.assertEqual(jawaban.status, 200, isi)
        balasan = json.loads(isi)
        self.assertEqual(set(balasan), {"ditemukan", "alasan"})
        self.assertIs(balasan["ditemukan"], False)
        self.assertTrue(balasan["alasan"].startswith("Watermark tidak terbaca"), balasan["alasan"])

    def test_alur_bagikan_lihat_cek_menemukan_penerima_yang_benar(self):
        foto = {}
        for i, nama in enumerate(("Kos Melati", "Panitia Lomba", "Rental Mobil")):
            with mock.patch("server.sekarang", return_value=WAKTU_AWAL + i):
                _, isi = self.bagikan(stecu_polos(320, 200, dc_y=10), nama.replace(" ", "%20"), "sekali")
                foto[nama] = self.lihat(json.loads(isi)["link"].split("?t=")[1])[1]
        self.assertEqual(len(set(foto.values())), 3)  # setiap penerima mendapat gambar berbeda
        # Link sekali-buka di atas sudah dipakai dan sekarang juga kedaluwarsa, tapi tetap dicocokkan
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL + 30 * 24 * SATU_JAM):
            for i, (nama, bmp) in enumerate(foto.items()):
                with self.subTest(penerima=nama):
                    harapan = {"ditemukan": True, "penerima": nama, "dibuat": WAKTU_AWAL + i}
                    jawaban, isi = self.cek(bmp)
                    self.assertEqual((jawaban.status, json.loads(isi)), (200, harapan))
                    # Foto yang dipotong 25% dari kiri juga harus menunjuk penerima yang sama
                    lebar, tinggi, rgb = baca_bmp(bmp)
                    potongan = b"".join(rgb[(y * lebar + 80) * 3:(y + 1) * lebar * 3] for y in range(tinggi))
                    _, isi = self.cek(tulis_bmp(lebar - 80, tinggi, potongan))
                    self.assertEqual(json.loads(isi), harapan)

    def test_cek_gambar_tanpa_watermark(self):
        self.pastikan_tidak_terbaca(tulis_bmp(100, 50, bytes(100 * 50 * 3)))  # belum ada shares.json
        self.bagikan()
        self.pastikan_tidak_terbaca(tulis_bmp(100, 50, bytes(100 * 50 * 3)))

    def test_cek_id_tidak_terdaftar(self):
        self.bagikan()
        id_asing = self.baca_shares()[0]["id"] ^ 1
        self.pastikan_tidak_terbaca(tulis_bmp(*sisipkan_lsb(100, 50, bytes(100 * 50 * 3), id_asing)))

    def test_cek_menolak_file_rusak(self):
        utuh = tulis_bmp(20, 10, bytes(20 * 10 * 3))
        for nama, isi_file in (("kosong", b""), ("bukan BMP", b"\x89PNG" + bytes(100)), ("terpotong", utuh[:-1])):
            with self.subTest(file=nama):
                jawaban, isi = self.cek(isi_file)
                self.assertEqual(jawaban.status, 400)
                self.assertIn("galat", json.loads(isi))

    def test_cek_batas_ukuran_8_mb(self):
        jawaban, isi = self.cek(bytes(8 * 1024 * 1024 + 1))
        self.assertEqual(jawaban.status, 413)
        self.assertIn("8 MB", json.loads(isi)["galat"])
        # Tangkapan layar 1920×1080 (6,2 MB) masih diterima
        self.pastikan_tidak_terbaca(tulis_bmp(1920, 1080, bytes(1920 * 1080 * 3)))

    def test_cek_menolak_content_length_tidak_valid(self):
        for nilai in ("-1", "abc", ""):
            with self.subTest(content_length=nilai):
                self.assertEqual(self.cek(b"", {"Content-Length": nilai})[0].status, 400)

    # --- GET /api/riwayat ---------------------------------------------------

    def riwayat(self, waktu):
        with mock.patch("server.sekarang", return_value=waktu):
            jawaban, isi = self.minta("GET", "/api/riwayat")
        self.assertEqual(jawaban.status, 200, isi)
        return jawaban, json.loads(isi)

    def test_riwayat_kosong(self):
        jawaban, daftar = self.riwayat(WAKTU_AWAL)
        self.assertEqual(daftar, [])
        self.assertEqual(jawaban.getheader("Cache-Control"), "no-store")
        self.assertTrue(jawaban.getheader("Content-Type").startswith("application/json"))

    def test_riwayat_terbaru_dulu_dan_hanya_lima_kunci(self):
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL):
            self.bagikan(penerima="Kos%20Melati", berlaku="24j")
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL + 60):
            self.bagikan(penerima="Panitia", berlaku="sekali")
        _, daftar = self.riwayat(WAKTU_AWAL + 120)
        # assertEqual pada seluruh isi: id, file, token_hash, dan link tidak boleh ikut terkirim
        self.assertEqual(daftar, [
            {"penerima": "Panitia", "dibuat": WAKTU_AWAL + 60,
             "berlaku_sampai": WAKTU_AWAL + 60 + 7 * 24 * SATU_JAM, "sekali": True, "status": "aktif"},
            {"penerima": "Kos Melati", "dibuat": WAKTU_AWAL,
             "berlaku_sampai": WAKTU_AWAL + 24 * SATU_JAM, "sekali": False, "status": "aktif"},
        ])

    def test_riwayat_maksimal_20_yang_terbaru(self):
        for i in range(22):
            with mock.patch("server.sekarang", return_value=WAKTU_AWAL + i):
                self.bagikan(penerima=f"Penerima%20{i}")
        _, daftar = self.riwayat(WAKTU_AWAL + 30)
        self.assertEqual([baris["penerima"] for baris in daftar], [f"Penerima {i}" for i in range(21, 1, -1)])

    def test_riwayat_status_sejalan_dengan_lihat_di_batas_kedaluwarsa(self):
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL):
            token = self.bagikan_dan_ambil_token("24j")
        batas = WAKTU_AWAL + 24 * SATU_JAM
        for waktu, status, kode in ((batas, "aktif", 200), (batas + 1, "kedaluwarsa", 410)):
            with self.subTest(status=status):
                self.assertEqual(self.riwayat(waktu)[1][0]["status"], status)
                with mock.patch("server.sekarang", return_value=waktu):
                    self.assertEqual(self.lihat(token)[0].status, kode)

    def test_riwayat_link_sekali_buka(self):
        with mock.patch("server.sekarang", return_value=WAKTU_AWAL):
            dibuka = self.bagikan_dan_ambil_token("sekali")
            self.bagikan_dan_ambil_token("sekali")  # tidak pernah dibuka
            self.assertEqual(self.lihat(dibuka)[0].status, 200)
        _, daftar = self.riwayat(WAKTU_AWAL + 1)
        self.assertEqual([baris["status"] for baris in daftar], ["aktif", "terpakai"])
        # Lewat 7 hari: yang sudah dibuka tetap "terpakai", yang belum menjadi "kedaluwarsa"
        _, daftar = self.riwayat(WAKTU_AWAL + 8 * 24 * SATU_JAM)
        self.assertEqual([baris["status"] for baris in daftar], ["kedaluwarsa", "terpakai"])

    def test_riwayat_link_24_jam_yang_sudah_dibuka_tetap_aktif(self):
        token = self.bagikan_dan_ambil_token("24j")
        self.assertEqual(self.lihat(token)[0].status, 200)
        jawaban, isi = self.minta("GET", "/api/riwayat")
        self.assertEqual([baris["status"] for baris in json.loads(isi)], ["aktif"])

    # --- baca body: berlaku untuk /api/bagikan dan /api/cek ------------------

    def test_content_length_ribuan_digit_dijawab_400(self):
        # int() Python menolak teks di atas 4.300 digit, jadi panjangnya harus dicek lebih dulu
        for alamat in ("/api/bagikan", "/api/cek"):
            with self.subTest(alamat=alamat):
                jawaban, isi = self.minta("POST", alamat, b"", {"Content-Length": "9" * 5000})
                self.assertEqual(jawaban.status, 400)
                self.assertIn("Content-Length", json.loads(isi)["galat"])

    def test_body_tidak_lengkap_dijawab_408_setelah_batas_waktu(self):
        self.assertEqual(server.PenanganStecu.timeout, 30)
        with mock.patch.object(server.PenanganStecu, "timeout", 0.3):
            # 100 = body biasa, 9 MB = body yang melebihi batas dan sedang dibuang
            for panjang in ("100", str(9 * 1024 * 1024)):
                with self.subTest(content_length=panjang):
                    jawaban, isi = self.minta("POST", "/api/cek", b"BM", {"Content-Length": panjang})
                    self.assertEqual(jawaban.status, 408)
                    self.assertIn("galat", json.loads(isi))

    # --- file statis --------------------------------------------------------

    def test_file_statis_tetap_tersaji(self):
        jawaban, _ = self.minta("GET", "/lihat.html")
        self.assertEqual(jawaban.status, 200)
        self.assertTrue(jawaban.getheader("Content-Type").startswith("text/html"))


if __name__ == "__main__":
    unittest.main()
