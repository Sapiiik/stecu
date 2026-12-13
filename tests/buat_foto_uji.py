"""Membuat 10 foto KTP DUMMY yang miring untuk pengujian akhir (data palsu, bukan KTP asli).

Hasil di tests/fixtures/foto_uji/ (tidak masuk repo karena besar, buat ulang dengan skrip ini):
  foto_01.bmp .. foto_10.bmp    kartu dummy difoto miring, dengan ukuran dan cahaya berbeda-beda
  lurus_01.bmp .. lurus_10.bmp  pembanding: kartu 856x540 dengan cahaya yang sama, tanpa miring dan
                                tanpa derau. Hasil luruskan() seharusnya mendekati gambar ini.
  sudut_foto.json               keterangan tiap foto dan posisi 4 sudut kartunya
                                (urutan: kiri-atas, kanan-atas, kanan-bawah, kiri-bawah)

Urutan pembuatan: kartu lurus, beri cahaya, miringkan, tempel di meja, beri derau sensor.
Derau memakai random.Random(nomor foto), jadi hasilnya selalu sama.
Jalankan:  python3 tests/buat_foto_uji.py
"""

import json
import math
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.buat_ktp_dummy import FOLDER_FIXTURE, Gambar, buat_foto_miring, buat_kartu, tulis_bmp

FOLDER_FOTO = os.path.join(FOLDER_FIXTURE, "foto_uji")

# Cahaya = (kali R, kali G, kali B), tambah, bayangan. Rumusnya di terapkan_cahaya().
NORMAL = ((1, 1, 1), 0, 0)
REDUP = ((0.45, 0.45, 0.45), 0, 0)
SANGAT_REDUP = ((0.25, 0.25, 0.25), 0, 0)
TERLALU_TERANG = ((1.25, 1.25, 1.25), 40, 0)
KONTRAS_RENDAH = ((0.35, 0.35, 0.35), 95, 0)
BAYANGAN = ((1, 1, 1), 0, 0.7)
RONA_HANGAT = ((1.08, 0.92, 0.6), 0, 0)
HANGAT_BERBAYANG = ((1.0, 0.82, 0.55), 10, 0.5)

# kamera = (menoleh, menunduk, putar) dalam derajat, lihat sudut_dari_kamera().
DAFTAR_FOTO = [
    {"nama": "foto_01", "lebar": 1000, "tinggi": 750, "kamera": (30, 0, 3), "cahaya": NORMAL, "derau": 2,
     "variasi": "sisi kanan menjauh 30°, cahaya normal"},
    {"nama": "foto_02", "lebar": 1280, "tinggi": 960, "kamera": (-30, 0, -4), "cahaya": REDUP, "derau": 4,
     "variasi": "sisi kiri menjauh 30°, redup"},
    {"nama": "foto_03", "lebar": 1600, "tinggi": 1200, "kamera": (0, -35, 2), "cahaya": TERLALU_TERANG, "derau": 2,
     "variasi": "sisi atas menjauh 35°, terlalu terang"},
    {"nama": "foto_04", "lebar": 800, "tinggi": 600, "kamera": (5, 35, 0), "cahaya": KONTRAS_RENDAH, "derau": 3,
     "variasi": "sisi bawah menjauh 35°, kontras rendah"},
    {"nama": "foto_05", "lebar": 1200, "tinggi": 900, "kamera": (10, 10, 12), "cahaya": BAYANGAN, "derau": 3,
     "variasi": "diputar +12°, gradasi bayangan"},
    {"nama": "foto_06", "lebar": 1024, "tinggi": 768, "kamera": (-12, 8, -20), "cahaya": RONA_HANGAT, "derau": 3,
     "variasi": "diputar −20°, rona hangat"},
    {"nama": "foto_07", "lebar": 900, "tinggi": 1200, "kamera": (20, -20, 8), "cahaya": NORMAL, "derau": 2,
     "variasi": "foto potret, sisi kanan dan atas menjauh 20°, diputar +8°"},
    {"nama": "foto_08", "lebar": 640, "tinggi": 480, "kamera": (-15, -15, 5), "cahaya": SANGAT_REDUP, "derau": 4,
     "variasi": "foto kecil, sisi kiri dan atas menjauh 15°, sangat redup"},
    {"nama": "foto_09", "lebar": 1600, "tinggi": 1200, "kamera": (48, 25, 15), "cahaya": NORMAL, "derau": 2,
     "variasi": "ekstrem: sisi kanan menjauh 48°, bawah 25°, diputar +15°"},
    {"nama": "foto_10", "lebar": 1280, "tinggi": 720, "kamera": (-25, 20, -9), "cahaya": HANGAT_BERBAYANG, "derau": 5,
     "variasi": "sisi kiri menjauh 25°, bawah 20°, diputar −9°, hangat dan berbayang"},
]


def sudut_dari_kamera(lebar, tinggi, menoleh, menunduk, putar):
    """Posisi 4 sudut kartu di foto, dihitung seperti kamera sungguhan.
    Input : ukuran foto dan tiga sudut dalam derajat. menoleh > 0 = sisi kanan kartu menjauh dari kamera,
            menunduk > 0 = sisi bawah menjauh, putar > 0 = kartu diputar searah jarum jam.
    Output: 4 titik (x, y) bilangan bulat, urutan kiri-atas, kanan-atas, kanan-bawah, kiri-bawah.
    Rumus : kartu (lebar 1) diputar di ruang 3D, lalu diproyeksikan dari kamera berjarak 1,6:
            x' = x·1,6 / (1,6 + z), y' = y·1,6 / (1,6 + z). Titik yang lebih jauh (z besar) mengecil.
            Hasilnya diperbesar sampai mengisi 86% foto dan diletakkan di tengah."""
    a, b, c = math.radians(menoleh), math.radians(menunduk), math.radians(putar)
    setengah = 0.5 * 540 / 856
    titik = []
    for x, y in ((-0.5, -setengah), (0.5, -setengah), (0.5, setengah), (-0.5, setengah)):
        x, z = x * math.cos(a), x * math.sin(a)
        y, z = y * math.cos(b) - z * math.sin(b), y * math.sin(b) + z * math.cos(b)
        x, y = x * 1.6 / (1.6 + z), y * 1.6 / (1.6 + z)
        titik.append((x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)))
    x_min, x_maks = min(t[0] for t in titik), max(t[0] for t in titik)
    y_min, y_maks = min(t[1] for t in titik), max(t[1] for t in titik)
    skala = 0.86 * min(lebar / (x_maks - x_min), tinggi / (y_maks - y_min))
    return [(round(lebar / 2 + (x - (x_min + x_maks) / 2) * skala),
             round(tinggi / 2 + (y - (y_min + y_maks) / 2) * skala)) for x, y in titik]


def terapkan_cahaya(kartu, kali, tambah, bayangan):
    """Ubah pencahayaan kartu lurus.
    Input : kartu, kali = pengali untuk R, G, B, tambah = angka yang ditambahkan, bayangan = 0 (tidak ada)
            sampai 1 (pojok kanan-bawah hitam).
    Output: Gambar baru.
    Rumus : baru = lama · kali · (1 − bayangan·(0,7·x/lebar + 0,3·y/tinggi)) + tambah, dipotong ke 0–255."""
    hasil = Gambar(kartu.lebar, kartu.tinggi, (0, 0, 0))
    i = 0
    for y in range(kartu.tinggi):
        for x in range(kartu.lebar):
            terang = 1 - bayangan * (0.7 * x / kartu.lebar + 0.3 * y / kartu.tinggi)
            for k in range(3):
                nilai = kartu.data[i] * kali[k] * terang + tambah
                hasil.data[i] = int(min(255, max(0, nilai)) + 0.5)
                i += 1
    return hasil


def beri_derau(foto, simpangan, acak):
    """Derau sensor: setiap kanal setiap pixel ditambah angka acak berdistribusi normal.
    Input : foto (diubah langsung), simpangan = simpangan baku, acak = random.Random(seed).
    Angkanya diambil dari 4096 angka yang dibuat di awal supaya cepat."""
    angka = [round(acak.gauss(0, simpangan)) for _ in range(4096)]
    derau = acak.choices(angka, k=len(foto.data))
    foto.data = bytearray(min(255, max(0, nilai + d)) for nilai, d in zip(foto.data, derau))


def buat_satu_foto(nomor):
    """Buat foto_NN.bmp dan lurus_NN.bmp. Output: keterangan foto untuk sudut_foto.json."""
    foto = DAFTAR_FOTO[nomor - 1]
    lebar, tinggi = foto["lebar"], foto["tinggi"]
    sudut = sudut_dari_kamera(lebar, tinggi, *foto["kamera"])
    kartu = terapkan_cahaya(buat_kartu(), *foto["cahaya"])
    tulis_bmp(os.path.join(FOLDER_FOTO, f"lurus_{nomor:02d}.bmp"), kartu)
    gambar = buat_foto_miring(kartu, sudut, lebar, tinggi)
    beri_derau(gambar, foto["derau"], random.Random(nomor))
    tulis_bmp(os.path.join(FOLDER_FOTO, f"foto_{nomor:02d}.bmp"), gambar)
    return {"nama": foto["nama"], "lebar": lebar, "tinggi": tinggi, "variasi": foto["variasi"], "sudut": sudut}


def main():
    os.makedirs(FOLDER_FOTO, exist_ok=True)
    with ProcessPoolExecutor() as pekerja:  # satu foto per proses, supaya semua inti CPU terpakai
        keterangan = list(pekerja.map(buat_satu_foto, range(1, len(DAFTAR_FOTO) + 1)))
    # JSON ditulis terakhir: kalau file ini ada, berarti semua foto selesai dibuat
    with open(os.path.join(FOLDER_FOTO, "sudut_foto.json"), "w", encoding="utf-8") as f:
        json.dump(keterangan, f, indent=2, ensure_ascii=False)
    print(f"Selesai: {len(DAFTAR_FOTO)} foto di {FOLDER_FOTO}")


if __name__ == "__main__":
    main()
