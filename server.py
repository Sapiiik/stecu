"""Server HTTP STECU, hanya memakai standard library Python.

- File statis dari folder web/.
- POST /api/bagikan : terima file .stecu, simpan, buat link rahasia untuk satu penerima.
- GET  /api/lihat   : cek token link, decode .stecu, sisipkan watermark terlihat dan watermark LSB
  (ID penerima), lalu kirim gambar BMP ke penerima.
- POST /api/cek     : baca ID dari foto BMP yang ditemukan, lalu sebutkan penerima asalnya.
- GET  /api/riwayat : daftar pembagian terakhir beserta status link-nya.

Jalankan:  python3 server.py   lalu buka http://localhost:8000
"""

import hashlib
import http.server
import json
import os
import secrets
import threading
import time
from urllib.parse import parse_qs, unquote, urlsplit

from core_py.bmp import baca_bmp, tulis_bmp
from core_py.stecu_codec import baca_header_stecu, decode_stecu
from core_py.watermark import (
    baca_lsb,
    pasang_watermark_terlihat,
    putuskan_id,
    sisipkan_lsb,
    teks_watermark,
)

FOLDER_PROYEK = os.path.dirname(os.path.abspath(__file__))
FOLDER_WEB = os.path.join(FOLDER_PROYEK, "web")
FOLDER_DATA = os.path.join(FOLDER_PROYEK, "data")
PORT = 8000

BATAS_UNGGAHAN = 2 * 1024 * 1024  # 2 MB
BATAS_FOTO_CEK = 8 * 1024 * 1024  # 8 MB: cukup untuk BMP tangkapan layar 1920×1080 (6,2 MB)
# Batas lebar × tinggi gambar. Kartu lurus 856×540 (±0,46 juta pixel); decode Python
# makan ±2 detik per 0,5 juta pixel, jadi gambar raksasa ditolak supaya server tidak macet.
PIXEL_MAKS = 1024 * 1024
PANJANG_NAMA_MAKS = 40
JUMLAH_RIWAYAT = 20  # banyaknya pembagian terakhir yang ditampilkan di riwayat
# Nama penerima digambar dengan font watermark 5×7 yang hanya punya
# huruf A–Z (huruf kecil diubah ke kapital), angka, spasi, dan tanda : / . - ,
HURUF_NAMA = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 :/.-,")
ALASAN_TIDAK_TERBACA = (
    "Watermark tidak terbaca. Foto ini mungkin sudah dikompres ulang (JPEG), diubah ukurannya, atau diputar. "
    "Kalau kartunya terlihat kecil di dalam gambar, potong dulu sampai tersisa kartunya saja lalu coba lagi."
)
SATU_JAM = 3600
# Lama link berlaku (detik) untuk setiap pilihan X-Berlaku. Link sekali-buka juga
# dibatasi 7 hari, supaya link yang tidak pernah dibuka tidak berlaku selamanya.
MASA_BERLAKU = {"sekali": 7 * 24 * SATU_JAM, "24j": 24 * SATU_JAM, "7h": 7 * 24 * SATU_JAM}


def sekarang():
    """Waktu saat ini dalam detik sejak 1970. Dipisah jadi fungsi supaya tes bisa
    menggantinya (mensimulasikan waktu yang sudah lewat 24 jam / 7 hari)."""
    return int(time.time())


def hash_token(token):
    """Server hanya menyimpan sha256(token). Kalau shares.json bocor, link tetap aman."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class LinkDitolak(Exception):
    """Link tidak bisa dibuka. status = kode HTTP, alasan = pesan untuk penerima."""

    def __init__(self, status, alasan):
        super().__init__(alasan)
        self.status = status
        self.alasan = alasan


class GudangBagikan:
    """Menyimpan file .stecu dan daftar link di folder data (data/shares.json).

    Server melayani beberapa permintaan sekaligus (thread), jadi baca-ubah-tulis
    shares.json dikunci. Ini juga mencegah link sekali-buka terbuka dua kali
    bila dua permintaan datang bersamaan.
    """

    def __init__(self, folder):
        self.folder = folder
        self.file_daftar = os.path.join(folder, "shares.json")
        self.kunci = threading.Lock()
        os.makedirs(folder, exist_ok=True)

    def baca_daftar(self):
        if not os.path.exists(self.file_daftar):
            return []
        with open(self.file_daftar, encoding="utf-8") as f:
            return json.load(f)

    def tulis_daftar(self, daftar):
        # Tulis ke file sementara dulu lalu ganti, supaya shares.json tidak pernah setengah jadi.
        sementara = self.file_daftar + ".tmp"
        with open(sementara, "w", encoding="utf-8") as f:
            json.dump(daftar, f, indent=2)
        os.replace(sementara, self.file_daftar)

    def simpan(self, isi_stecu, penerima, berlaku, waktu):
        """Simpan .stecu untuk satu penerima.
        Input : isi_stecu (sudah divalidasi), penerima, berlaku ("sekali"/"24j"/"7h"), waktu.
        Output: (token, catatan baru). id = 32 bit acak unik (disisipkan lewat LSB saat link dibuka),
        token = secrets.token_urlsafe(24) (32 karakter acak), hanya hash-nya yang disimpan.
        """
        token = secrets.token_urlsafe(24)
        with self.kunci:
            daftar = self.baca_daftar()
            id_terpakai = {catatan["id"] for catatan in daftar}
            id_baru = secrets.randbits(32)
            while id_baru in id_terpakai:
                id_baru = secrets.randbits(32)
            nama_file = f"{id_baru:08x}.stecu"
            with open(os.path.join(self.folder, nama_file), "wb") as f:
                f.write(isi_stecu)
            catatan = {
                "id": id_baru,
                "file": nama_file,
                "penerima": penerima,
                "dibuat": waktu,
                "berlaku_sampai": waktu + MASA_BERLAKU[berlaku],
                "sekali": berlaku == "sekali",
                "dipakai": False,
                "token_hash": hash_token(token),
            }
            daftar.append(catatan)
            self.tulis_daftar(daftar)
        return token, catatan

    @staticmethod
    def status_link(catatan, waktu):
        """Status satu link pada saat waktu (detik sejak 1970).
        Output: "terpakai" (link sekali-buka yang sudah dibuka), "kedaluwarsa", atau "aktif".
        "terpakai" diperiksa lebih dulu, jadi tetap dipakai walau link-nya juga sudah lewat waktu."""
        if catatan["sekali"] and catatan["dipakai"]:
            return "terpakai"
        if waktu > catatan["berlaku_sampai"]:
            return "kedaluwarsa"
        return "aktif"

    @staticmethod
    def cari_yang_berlaku(daftar, token, waktu):
        """Cari catatan milik token. Melempar LinkDitolak bila token tidak dikenal,
        sudah kedaluwarsa, atau link sekali-buka yang sudah dibuka."""
        dicari = hash_token(token)
        catatan = next((c for c in daftar if c["token_hash"] == dicari), None)
        if catatan is None:
            raise LinkDitolak(404, "Link tidak dikenal. Periksa lagi alamatnya, atau minta link baru ke pengirim.")
        status = GudangBagikan.status_link(catatan, waktu)
        if status == "terpakai":
            raise LinkDitolak(410, "Link ini hanya bisa dibuka sekali dan sudah dibuka. Minta link baru ke pengirim.")
        if status == "kedaluwarsa":
            raise LinkDitolak(410, "Link ini sudah kedaluwarsa. Minta link baru ke pengirim.")
        return catatan

    def periksa(self, token, waktu):
        """Langkah 1 membuka link: cek token tanpa mengubah apa pun.
        Output: catatan link (berisi nama file .stecu, penerima, tanggal dibuat, dan id)."""
        with self.kunci:
            return self.cari_yang_berlaku(self.baca_daftar(), token, waktu)

    def pakai(self, token, waktu):
        """Langkah 2, setelah gambar berhasil dibuat: cek ulang lalu tandai link sekali-buka
        sebagai dipakai. Dicek ulang di dalam kunci, jadi bila dua permintaan datang
        bersamaan hanya satu yang lolos; yang lain mendapat 410."""
        with self.kunci:
            daftar = self.baca_daftar()
            catatan = self.cari_yang_berlaku(daftar, token, waktu)
            if catatan["sekali"]:
                catatan["dipakai"] = True
                self.tulis_daftar(daftar)

    def cari_pembocor(self, hasil_baca):
        """Cocokkan hasil baca LSB dengan shares.json. Link yang sudah kedaluwarsa atau sudah
        dipakai tetap dicocokkan, karena fotonya sudah telanjur ada di tangan penerima.
        Input : hasil_baca = keluaran baca_lsb(). Output: catatan penerima, atau None."""
        with self.kunci:
            daftar = self.baca_daftar()
        catatan_per_id = {catatan["id"]: catatan for catatan in daftar}
        return catatan_per_id.get(putuskan_id(hasil_baca, catatan_per_id))

    def riwayat(self, waktu):
        """Daftar 20 pembagian terakhir, yang terbaru lebih dulu.
        Hanya 5 kunci di bawah ini yang disalin. ID watermark, nama file, dan hash token
        tidak pernah keluar dari server."""
        with self.kunci:
            daftar = self.baca_daftar()
        # shares.json selalu ditambah di belakang, jadi 20 yang terbaru = 20 terakhir, lalu dibalik
        return [{"penerima": catatan["penerima"], "dibuat": catatan["dibuat"],
                 "berlaku_sampai": catatan["berlaku_sampai"], "sekali": catatan["sekali"],
                 "status": self.status_link(catatan, waktu)}
                for catatan in reversed(daftar[-JUMLAH_RIWAYAT:])]


class PenanganStecu(http.server.SimpleHTTPRequestHandler):
    """Penangan permintaan: /api/... ditangani di sini, selain itu file statis dari web/."""

    # Batas menunggu kiriman (detik). Tanpa ini, klien yang berhenti mengirim di tengah jalan
    # menahan satu thread selamanya.
    timeout = 30

    # Tipe file ditetapkan sendiri. Di Windows, tebakan bawaan bisa membuat .js
    # dikirim sebagai text/plain, dan browser menolak memuat ES module seperti itu.
    extensions_map = {
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".json": "application/json",
        ".bmp": "image/bmp",
        ".png": "image/png",
        ".ico": "image/x-icon",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FOLDER_WEB, **kwargs)

    def log_request(self, code="-", size="-"):
        # Catat alamat TANPA query, supaya token link tidak tertulis di log server.
        self.log_message('"%s %s" %s', self.command, urlsplit(self.path).path, code)

    def kirim_json(self, status, objek):
        isi = json.dumps(objek).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(isi)

    def do_GET(self):
        alamat = urlsplit(self.path)
        if alamat.path == "/api/lihat":
            self.api_lihat(parse_qs(alamat.query))
        elif alamat.path == "/api/riwayat":
            # Balas JSON [{penerima, dibuat, berlaku_sampai, sekali, status}]
            self.kirim_json(200, self.server.gudang.riwayat(sekarang()))
        elif alamat.path.startswith("/api/"):
            self.kirim_json(404, {"galat": "Alamat API tidak dikenal"})
        else:
            super().do_GET()

    def do_POST(self):
        alamat = urlsplit(self.path).path
        if alamat == "/api/bagikan":
            self.api_bagikan()
        elif alamat == "/api/cek":
            self.api_cek()
        else:
            self.kirim_json(404, {"galat": "Alamat API tidak dikenal"})

    def baca_body(self, batas, pesan_terlalu_besar):
        """Baca isi permintaan POST.
        Input : batas = ukuran maksimal (byte), pesan_terlalu_besar = kalimat untuk jawaban 413.
        Output: bytes, atau None bila ditolak (jawaban 400, 408, atau 413 sudah dikirim di sini)."""
        teks_panjang = self.headers.get("Content-Length", "")
        # Kosong, negatif, atau bukan angka 0–9 (isascii: "²".isdigit() pun bernilai True).
        # Lebih dari 20 digit juga ditolak: int() gagal bila angkanya ribuan digit.
        if not (teks_panjang.isascii() and teks_panjang.isdigit() and len(teks_panjang) <= 20):
            self.close_connection = True
            self.kirim_json(400, {"galat": "Header Content-Length tidak valid."})
            return None
        panjang = int(teks_panjang)
        try:
            if panjang <= batas:
                return self.rfile.read(panjang)
            # Body dibaca lalu dibuang (paling banyak 8 × batas), karena bila koneksi ditutup
            # saat body belum terbaca, browser tidak sempat menerima jawaban 413 ini.
            sisa = min(panjang, 8 * batas)
            while sisa > 0:
                potongan = self.rfile.read(min(sisa, 65536))
                if not potongan:
                    break
                sisa -= len(potongan)
        except TimeoutError:
            self.close_connection = True
            self.kirim_json(408, {"galat": "Kiriman terputus di tengah jalan. Coba lagi."})
            return None
        self.close_connection = True
        self.kirim_json(413, {"galat": pesan_terlalu_besar})
        return None

    def api_bagikan(self):
        """POST /api/bagikan. Body: biner .stecu. Header: X-Penerima (URL-encoded),
        X-Berlaku (sekali/24j/7h). Balas JSON {link, id, berlaku_sampai}."""
        isi = self.baca_body(BATAS_UNGGAHAN, "File .stecu lebih dari 2 MB. Turunkan kualitas lalu coba lagi.")
        if isi is None:
            return

        penerima = unquote(self.headers.get("X-Penerima", "")).strip()
        berlaku = self.headers.get("X-Berlaku", "")
        if not penerima or len(penerima) > PANJANG_NAMA_MAKS:
            self.kirim_json(400, {"galat": f"Nama penerima wajib diisi, maksimal {PANJANG_NAMA_MAKS} huruf."})
            return
        if not set(penerima) <= HURUF_NAMA:
            self.kirim_json(400, {"galat": "Nama penerima hanya boleh berisi huruf, angka, spasi, dan tanda : / . - ,"})
            return
        if berlaku not in MASA_BERLAKU:
            self.kirim_json(400, {"galat": "Masa berlaku harus sekali, 24j, atau 7h."})
            return
        # Validasi sebelum disimpan: header dulu (cepat), lalu ukuran, lalu decode penuh
        # supaya file dengan isi blok rusak ditolak sekarang, bukan saat penerima membuka.
        try:
            header = baca_header_stecu(isi)
            if header["width"] * header["height"] > PIXEL_MAKS:
                raise ValueError("Gambar terlalu besar: maksimal 1024 × 1024 pixel.")
            decode_stecu(isi)
        except ValueError as galat:
            self.kirim_json(400, {"galat": str(galat)})
            return

        token, catatan = self.server.gudang.simpan(isi, penerima, berlaku, sekarang())
        self.kirim_json(200, {"link": f"/lihat.html?t={token}", "id": catatan["id"],
                              "berlaku_sampai": catatan["berlaku_sampai"]})

    def api_lihat(self, query):
        """GET /api/lihat?t=<token>. Balas gambar BMP 24-bit yang sudah diberi watermark terlihat
        dan watermark LSB, atau JSON {galat} bila ditolak."""
        token = query.get("t", [""])[0]
        if not token:
            self.kirim_json(400, {"galat": "Link tidak lengkap: token tidak ada."})
            return
        gudang = self.server.gudang
        try:
            catatan = gudang.periksa(token, sekarang())
        except LinkDitolak as tolak:
            self.kirim_json(tolak.status, {"galat": tolak.alasan})
            return
        try:
            with open(os.path.join(gudang.folder, catatan["file"]), "rb") as f:
                lebar, tinggi, rgb = decode_stecu(f.read())
            teks = teks_watermark(catatan["penerima"], catatan["dibuat"])
            _, _, rgb = pasang_watermark_terlihat(lebar, tinggi, rgb, teks)
            # LSB disisipkan terakhir, karena watermark terlihat mengubah nilai biru
            _, _, rgb = sisipkan_lsb(lebar, tinggi, rgb, catatan["id"])
        except (OSError, ValueError):
            # Link sekali-buka tidak ditandai dipakai: penerima belum melihat apa pun
            self.kirim_json(500, {"galat": "File foto di server rusak dan tidak bisa dibuka."})
            return
        bmp = tulis_bmp(lebar, tinggi, rgb)
        try:
            gudang.pakai(token, sekarang())  # baru sekarang link sekali-buka dihanguskan
        except LinkDitolak as tolak:  # permintaan lain lebih dulu memakainya selama decode
            self.kirim_json(tolak.status, {"galat": tolak.alasan})
            return

        self.send_response(200)
        self.send_header("Content-Type", "image/bmp")
        self.send_header("Content-Length", str(len(bmp)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(bmp)

    def api_cek(self):
        """POST /api/cek. Body: foto BMP 24-bit. Balas JSON {ditemukan: true, penerima, dibuat}
        atau {ditemukan: false, alasan}. File yang bukan BMP dijawab 400 {galat}."""
        isi = self.baca_body(BATAS_FOTO_CEK, "Foto lebih dari 8 MB. Potong sampai tersisa kartunya saja lalu coba lagi.")
        if isi is None:
            return
        try:
            lebar, tinggi, rgb = baca_bmp(isi)
        except ValueError as galat:
            self.kirim_json(400, {"galat": str(galat)})
            return
        catatan = self.server.gudang.cari_pembocor(baca_lsb(lebar, tinggi, rgb))
        if catatan is None:
            self.kirim_json(200, {"ditemukan": False, "alasan": ALASAN_TIDAK_TERBACA})
            return
        self.kirim_json(200, {"ditemukan": True, "penerima": catatan["penerima"], "dibuat": catatan["dibuat"]})


def buat_server(port, folder_data):
    """Server yang siap dijalankan (serve_forever). Port 0 = pilih port kosong (untuk tes)."""
    httpd = http.server.ThreadingHTTPServer(("localhost", port), PenanganStecu)
    httpd.gudang = GudangBagikan(folder_data)
    return httpd


def main():
    server = buat_server(PORT, FOLDER_DATA)
    print(f"STECU berjalan di http://localhost:{PORT}  (Ctrl+C untuk berhenti)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")


if __name__ == "__main__":
    main()
