"""Pengujian akhir STECU pada 10 foto KTP dummy miring (Tabel 5 proposal), dengan kode yang sama
seperti yang dipakai aplikasi.

Alur tiap foto: bacaBmp → luruskan → kompresStecu (JS, lewat tests/uji_akhir.mjs), lalu server
sungguhan di port acak dengan folder data sementara: POST /api/bagikan → GET /api/lihat → POST /api/cek.
Hasilnya dicetak sebagai tabel Markdown. Kode keluar 1 bila ada kriteria yang gagal.

Jalankan:  python3 tests/uji_akhir.py [folder-hasil]
Foto uji dibuat dulu bila belum ada. Bila folder-hasil diisi, file .stecu dan BMP penerima disimpan di
sana; kalau tidak, dipakai folder sementara yang dihapus di akhir.
Nama file ini sengaja tidak diawali "test", supaya tidak ikut "unittest discover" yang cepat.
"""

import contextlib
import http.client
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import quote

FOLDER_TES = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(FOLDER_TES))
import server
from core_py.bmp import baca_bmp, tulis_bmp
from core_py.stecu_codec import decode_stecu
from core_py.watermark import pasang_watermark_terlihat, teks_watermark
from tests import buat_foto_uji

# Penerima untuk setiap foto: (nama, kualitas). Tiga penerima q=50 diuji ketahanannya,
# penerima q=30 dan q=80 hanya dibuka lalu dicek utuh. Nama diberi nomor foto supaya semuanya berbeda.
PENERIMA = [("Kos Melati, Jl. Mawar 1/2", 50), ("Panitia Lomba", 50), ("Rental Mobil 24-Jam", 50),
            ("Budi", 30), ("Asrama Putra Blok C", 80)]
BATAS_UKURAN = 200 * 1024
# Batas selisih hasil luruskan() dengan kartu pembanding (skala 0–255). Dipilih setelah melihat
# data: menangkap kesalahan besar, tetapi sudut yang meleset sedikit masih bisa lolos.
BATAS_SELISIH = 6


def angka(nilai, desimal=0):
    """Angka gaya Indonesia: titik untuk ribuan, koma untuk desimal."""
    return f"{nilai:,.{desimal}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def cetak_tabel(judul, kepala, baris_tabel):
    print(f"\n### {judul}\n")
    print("| " + " | ".join(kepala) + " |")
    print("|" + "---|" * len(kepala))
    for baris in baris_tabel:
        print("| " + " | ".join(str(isi) for isi in baris) + " |")


def potong(gambar, x0, y0, lebar_baru, tinggi_baru):
    """Ambil bagian gambar mulai dari (x0, y0)."""
    lebar, _, rgb = gambar
    return lebar_baru, tinggi_baru, b"".join(
        rgb[((y0 + y) * lebar + x0) * 3:((y0 + y) * lebar + x0 + lebar_baru) * 3] for y in range(tinggi_baru))


class Klien:
    """Memanggil API server sungguhan dan mencatat lama setiap permintaan (detik)."""

    def __init__(self, httpd):
        self.alamat = httpd.server_address[:2]

    def minta(self, metode, alamat, body=None, header=None):
        mulai = time.perf_counter()
        koneksi = http.client.HTTPConnection(*self.alamat, timeout=60)
        koneksi.request(metode, alamat, body=body, headers=header or {})
        jawaban = koneksi.getresponse()
        isi = jawaban.read()
        koneksi.close()
        return jawaban.status, isi, time.perf_counter() - mulai

    def bagikan(self, stecu, penerima):
        status, isi, _ = self.minta("POST", "/api/bagikan", stecu,
                                    {"X-Penerima": quote(penerima), "X-Berlaku": "sekali"})
        if status != 200:
            raise RuntimeError(f"/api/bagikan menolak {penerima}: {isi}")
        return json.loads(isi)["link"].split("?t=")[1]

    def cek(self, gambar):
        """Output: (jawaban JSON dari /api/cek, lama dalam detik)."""
        status, isi, lama = self.minta("POST", "/api/cek", tulis_bmp(*gambar))
        if status != 200:
            raise RuntimeError(f"/api/cek menjawab {status}: {isi}")
        return json.loads(isi), lama


def kasus_kerusakan(kartu, terlihat, acak):
    """Semua perlakuan terhadap foto yang diterima penerima.
    Input : kartu = gambar dari server, terlihat = gambar yang sama tanpa LSB, acak = random.Random.
    Output: daftar (nama kasus, gambar, apakah ID harus terbaca). None = boleh tidak terbaca,
            karena kerusakannya melewati batas rancangan, tetapi tetap tidak boleh salah orang."""
    lebar, tinggi, rgb = kartu
    yield "utuh", kartu, True
    yield "potong 25% atas", potong(kartu, 0, tinggi // 4, lebar, tinggi - tinggi // 4), True
    yield "potong 25% bawah", potong(kartu, 0, 0, lebar, tinggi - tinggi // 4), True
    yield "potong 25% kiri", potong(kartu, lebar // 4, 0, lebar - lebar // 4, tinggi), True
    yield "potong 25% kanan", potong(kartu, 0, 0, lebar - lebar // 4, tinggi), True
    for a, b in ((428, 270), (100, 60), (30, 30)):
        x0, y0 = acak.randint(0, lebar - a), acak.randint(0, tinggi - b)
        yield f"potong acak, sisa {a}×{b}", potong(kartu, x0, y0, a, b), True
    for persen in (20, 40, 60):
        batas = tinggi * persen // 100 * lebar * 3  # baris atas diganti gambar tanpa LSB
        yield f"tertimpa {persen}%", (lebar, tinggi, terlihat[2][:batas] + rgb[batas:]), True if persen <= 40 else None
    yield "tanpa LSB (hanya teks merah)", terlihat, False


def uji_server(daftar_foto, folder_hasil, klien, gudang):
    """Bagikan, buka, dan cek semua foto.
    Output: dict berisi waktu, hasil tiap kasus, jumlah nilai berbeda JS–Python, dan jumlah link
    sekali-buka yang tidak ditolak pada pembukaan kedua."""
    # Semua penerima didaftarkan dulu, supaya "salah orang" bisa terjadi di setiap pengecekan
    kiriman = []
    for foto in daftar_foto:
        for nama, kualitas in PENERIMA:
            with open(os.path.join(folder_hasil, f"{foto['nama']}_q{kualitas}.stecu"), "rb") as f:
                isi = f.read()
            penerima = f"{nama} {foto['nama'][-2:]}"
            kiriman.append((foto["nama"], kualitas, penerima, isi, klien.bagikan(isi, penerima)))

    acak = random.Random(2026)
    hasil = {"lihat": {}, "cek": {}, "kasus": {}, "beda": 0, "beda_maks": 0, "nilai": 0, "lolos_kedua": 0}
    for nama_foto, kualitas, penerima, isi_stecu, token in kiriman:
        print(f"  {nama_foto} q={kualitas} {penerima}", file=sys.stderr)
        status, bmp, lama = klien.minta("GET", "/api/lihat?t=" + token)
        if status != 200:
            raise RuntimeError(f"/api/lihat menjawab {status} untuk {penerima}")
        hasil["lihat"].setdefault(nama_foto, []).append(lama)
        hasil["lolos_kedua"] += klien.minta("GET", "/api/lihat?t=" + token)[0] != 410
        kartu = baca_bmp(bmp)

        asli = decode_stecu(isi_stecu)
        if penerima.startswith(PENERIMA[0][0]) or kualitas != 50:  # sekali untuk setiap file .stecu
            with open(os.path.join(folder_hasil, f"{nama_foto}_q{kualitas}.rgb"), "rb") as f:
                selisih = [abs(a - b) for a, b in zip(asli[2], f.read(), strict=True) if a != b]
            hasil["nilai"] += len(asli[2])
            hasil["beda"] += len(selisih)
            hasil["beda_maks"] = max(hasil["beda_maks"], *selisih, 0)
        if kualitas != 50:
            kasus = [(f"utuh, q={kualitas}", kartu, True)]
        else:
            dibuat = next(c["dibuat"] for c in gudang.baca_daftar() if c["penerima"] == penerima)
            terlihat = pasang_watermark_terlihat(*asli, teks_watermark(penerima, dibuat))
            kasus = kasus_kerusakan(kartu, terlihat, acak)
            with open(os.path.join(folder_hasil, f"{nama_foto}_penerima.bmp"), "wb") as f:
                f.write(bmp)

        for nama_kasus, gambar, harus_terbaca in kasus:
            jawaban, lama = klien.cek(gambar)
            if gambar is kartu:
                hasil["cek"].setdefault(nama_foto, []).append(lama)
            arti = ("tidak" if not jawaban["ditemukan"] else
                    "benar" if jawaban["penerima"] == penerima and harus_terbaca is not False else "salah")
            hitung = hasil["kasus"].setdefault(nama_kasus, {"harus": harus_terbaca, "benar": 0, "tidak": 0, "salah": 0})
            hitung[arti] += 1
    return hasil


def tabel_js(daftar):
    """Tabel dari hasil uji_akhir.mjs. daftar = keterangan foto yang sudah digabung dengan hasilnya."""
    cetak_tabel("Koreksi perspektif",
                ["Foto", "Ukuran foto", "Variasi", "Selisih kartu", "Selisih tepi 8 px"],
                [[f["nama"], f"{f['lebar']}×{f['tinggi']}", f["variasi"], angka(f["selisih"]["kartu"], 2),
                  angka(f["selisih"]["tepi"], 2)] for f in daftar])
    print("\nSelisih = rata-rata selisih mutlak R, G, B (skala 0–255) antara hasil luruskan() dan kartu lurus "
          "pembanding dengan cahaya yang sama. Derau sensor ikut terhitung.")

    baris = []
    for f in daftar:
        for q, k in f["kualitas"].items():
            baris.append([f["nama"], q, angka(f["ukuranMentah"]), angka(k["ukuran"]), angka(k["ukuran"] / 1024, 1),
                          angka(f["ukuranMentah"] / k["ukuran"], 1) + "×", angka(k["psnr"], 2),
                          "ya" if k["ukuran"] < BATAS_UKURAN else "**tidak**"])
    cetak_tabel("Kompresi per foto (tanpa pilihan kontras/grayscale)",
                ["Foto", "q", "Mentah (byte)", ".stecu (byte)", "KB", "Rasio", "PSNR (dB)", "< 200 KB"], baris)

    baris = []
    for q in ("30", "50", "80"):
        semua = [f["kualitas"][q] for f in daftar]
        ukuran = [k["ukuran"] / 1024 for k in semua]
        rasio = [f["ukuranMentah"] / f["kualitas"][q]["ukuran"] for f in daftar]
        psnr = [k["psnr"] for k in semua]
        baris.append([q] + [f"{angka(statistics.mean(d), n)} ({angka(min(d), n)}–{angka(max(d), n)})"
                            for d, n in ((ukuran, 1), (rasio, 1), (psnr, 2))]
                     + [f"{sum(u < 200 for u in ukuran)} dari {len(ukuran)}"])
    cetak_tabel("Ringkasan kompresi: rata-rata (terkecil–terbesar)",
                ["q", "Ukuran (KB)", "Rasio", "PSNR (dB)", "Foto < 200 KB"], baris)

    jenis = list(daftar[0]["varian"])
    cetak_tabel("Pengaruh pilihan kontras dan grayscale pada q=50: ukuran KB / PSNR dB",
                ["Foto", "tanpa pilihan"] + jenis,
                [[f["nama"]] + [("**{}** / {}" if k["ukuran"] >= BATAS_UKURAN else "{} / {}").format(
                    angka(k["ukuran"] / 1024, 1), angka(k["psnr"], 2))
                    for k in [f["kualitas"]["50"]] + [f["varian"][j] for j in jenis]] for f in daftar])
    print("\nTebal = 200 KB atau lebih. PSNR dihitung terhadap gambar sesudah kontras/grayscale, sebelum dikompres.")

    cetak_tabel("Kualitas tertinggi yang ukurannya masih < 200 KB",
                ["Foto", "q maks", "Ukuran q=100 (KB)", "q maks + kontras", "Ukuran q=100 + kontras (KB)"],
                [[f["nama"], f["batas"]["kualitasMaks"], angka(f["batas"]["ukuranQ100"] / 1024),
                  f["batasKontras"]["kualitasMaks"], angka(f["batasKontras"]["ukuranQ100"] / 1024)] for f in daftar])

    tampil = (1, 2, 3, 5, 10)
    cetak_tabel("Kompres lalu dekompres 10 kali (q=50): PSNR dB terhadap kartu sebelum dikompres",
                ["Foto"] + [f"Putaran {n}" for n in tampil] + ["Ukuran .stecu putaran 1 → 10 (byte)", "Ukuran gambar dan header benar"],
                [[f["nama"]] + [angka(f["putaran"][n - 1]["psnr"], 2) for n in tampil]
                 + [f"{angka(f['putaran'][0]['ukuran'])} → {angka(f['putaran'][-1]['ukuran'])}",
                    f"{sum(p['benar'] for p in f['putaran'])} dari {len(f['putaran'])}"] for f in daftar])


def tabel_server(daftar, hasil):
    cetak_tabel("Waktu (median)",
                ["Foto", "luruskan JS (ms)", "kompres JS q=50 (ms)", "dekompres JS q=50 (ms)",
                 "buka link: decode + watermark (s)", "cek pembocor (s)"],
                [[f["nama"], angka(f["msLuruskan"]), angka(f["kualitas"]["50"]["msKompres"]),
                  angka(f["kualitas"]["50"]["msDekompres"]), angka(statistics.median(hasil["lihat"][f["nama"]]), 2),
                  angka(statistics.median(hasil["cek"][f["nama"]]), 2)] for f in daftar])
    print(f"\nJS: median 5 ulangan. Server: median {len(PENERIMA)} permintaan HTTP per foto "
          "(3 untuk q=50, 1 untuk q=30, 1 untuk q=80).")

    harapan = {True: "terbaca", False: "tidak terbaca", None: "bebas, asal tidak salah orang"}
    cetak_tabel(f"Ketahanan watermark lewat /api/cek ({len(daftar) * len(PENERIMA)} penerima terdaftar)",
                ["Perlakuan", "Percobaan", "ID benar", "Tidak terbaca", "ID salah", "Harapan"],
                [[nama, k["benar"] + k["tidak"] + k["salah"], k["benar"], k["tidak"], k["salah"], harapan[k["harus"]]]
                 for nama, k in hasil["kasus"].items()])


def periksa_kriteria(daftar, hasil):
    """Output: daftar (kriteria, lulus). Keterbacaan teks tetap harus dinilai dengan mata."""
    kasus = hasil["kasus"].values()
    return [
        (f"Tepi kartu lurus: selisih rata-rata kartu dan tepi < {BATAS_SELISIH}",
         all(max(f["selisih"].values()) < BATAS_SELISIH for f in daftar)),
        ("q=50 di bawah 200 KB pada semua foto (tanpa kontras)",
         all(f["kualitas"]["50"]["ukuran"] < BATAS_UKURAN for f in daftar)),
        ("Ukuran gambar dan header selalu benar, termasuk 10 putaran",
         all(k["headerBenar"] for f in daftar for k in f["kualitas"].values())
         and all(p["benar"] for f in daftar for p in f["putaran"])),
        (f"Decode Python = dekompres JS ({angka(hasil['beda'])} dari {angka(hasil['nilai'])} nilai berbeda, "
         f"selisih terbesar {hasil['beda_maks']})", hasil["beda_maks"] <= 1),
        ("Pembukaan kedua link sekali-buka selalu ditolak (410)", hasil["lolos_kedua"] == 0),
        ("ID terbaca pada semua perlakuan yang harus terbaca",
         all(k["tidak"] == 0 for k in kasus if k["harus"] is True)),
        ("Tidak pernah menyebut penerima yang salah", all(k["salah"] == 0 for k in kasus)),
    ]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mulai = time.perf_counter()
    if not os.path.exists(os.path.join(buat_foto_uji.FOLDER_FOTO, "sudut_foto.json")):
        with contextlib.redirect_stdout(sys.stderr):
            buat_foto_uji.main()

    with tempfile.TemporaryDirectory(prefix="stecu_uji_") as sementara:
        folder_hasil = sys.argv[1] if len(sys.argv) > 1 else sementara
        os.makedirs(folder_hasil, exist_ok=True)
        subprocess.run(["node", os.path.join(FOLDER_TES, "uji_akhir.mjs"), buat_foto_uji.FOLDER_FOTO, folder_hasil],
                       check=True)
        with open(os.path.join(folder_hasil, "hasil.json"), encoding="utf-8") as f:
            hasil_js = json.load(f)
        with open(os.path.join(buat_foto_uji.FOLDER_FOTO, "sudut_foto.json"), encoding="utf-8") as f:
            daftar = [{**keterangan, **angka_js} for keterangan, angka_js in zip(json.load(f), hasil_js["foto"], strict=True)]

        print(f"Mesin: {hasil_js['cpu']}, {platform.system()} {platform.version()}, Node {hasil_js['node']}, "
              f"Python {platform.python_version()}")
        tabel_js(daftar)

        server.PenanganStecu.log_message = lambda *isi: None  # log tiap permintaan tidak dicetak
        httpd = server.buat_server(0, os.path.join(sementara, "data"))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        hasil = uji_server(daftar, folder_hasil, Klien(httpd), httpd.gudang)
        httpd.shutdown()
        httpd.server_close()

    tabel_server(daftar, hasil)
    kriteria = periksa_kriteria(daftar, hasil)
    cetak_tabel("Kriteria", ["Kriteria", "Hasil"], [[nama, "lulus" if lulus else "**GAGAL**"] for nama, lulus in kriteria])
    print(f"\nLama pengujian: {angka((time.perf_counter() - mulai) / 60, 1)} menit")
    sys.exit(0 if all(lulus for _, lulus in kriteria) else 1)


if __name__ == "__main__":
    main()
