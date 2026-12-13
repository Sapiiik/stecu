"""Decode file .stecu di server (versi Python dari dekompres di web/core/kompresi.js).

Server butuh ini untuk membuka .stecu kiriman pengirim, lalu menyisipkan
watermark sebelum dikirim ke penerima sebagai BMP. Rumus dan urutan hitungan dibuat
SAMA dengan kompresi.js, supaya hasilnya cocok (selisih maksimal 1 per kanal akibat
pembulatan float yang bisa sedikit berbeda antara JS dan Python).

Format file .stecu (little-endian), sama persis dengan docs/SPEC.md:
  offset 0  : 5 byte ASCII "STECU"
  offset 5  : 1 byte versi (= 1)
  offset 6  : uint16 lebar
  offset 8  : uint16 tinggi
  offset 10 : 1 byte kualitas (1–100)
  offset 11 : uint32 panjang data Y
  offset 15 : uint32 panjang data Cb
  offset 19 : uint32 panjang data Cr
  offset 23 : data Y, lalu data Cb, lalu data Cr
Data tiap kanal = blok-blok 8×8 berurutan (kiri→kanan, atas→bawah), tiap blok:
  int16 selisih DC, lalu pasangan (uint8 jumlahNol, int16 nilai), ditutup EOB (0, 0).
"""

import math

PANJANG_HEADER = 23
VERSI = 1

# Tabel kuantisasi standar JPEG (ITU-T T.81 Annex K), urutan baris demi baris.
TABEL_LUMINANCE = [
    16, 11, 10, 16, 24, 40, 51, 61,
    12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56,
    14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77,
    24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101,
    72, 92, 95, 98, 112, 100, 103, 99,
]

TABEL_KROMINANS = [
    17, 18, 24, 47, 99, 99, 99, 99,
    18, 21, 26, 66, 99, 99, 99, 99,
    24, 26, 56, 99, 99, 99, 99, 99,
    47, 66, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
]

# Urutan zig-zag: ZIGZAG[k] = indeks (baris·8 + kolom) koefisien ke-k.
ZIGZAG = [
    0, 1, 8, 16, 9, 2, 3, 10,
    17, 24, 32, 25, 18, 11, 4, 5,
    12, 19, 26, 33, 40, 48, 41, 34,
    27, 20, 13, 6, 7, 14, 21, 28,
    35, 42, 49, 56, 57, 50, 43, 36,
    29, 22, 15, 23, 30, 37, 44, 51,
    58, 59, 52, 45, 38, 31, 39, 46,
    53, 60, 61, 54, 47, 55, 62, 63,
]

# Tabel cosinus dihitung sekali: COS[x][u] = cos((2x+1)·u·π / 16), dan C(0) = 1/√2, C(u>0) = 1.
COS = [[math.cos(((2 * x + 1) * u * math.pi) / 16) for u in range(8)] for x in range(8)]
C = [math.sqrt(0.5), 1, 1, 1, 1, 1, 1, 1]


def tabel_kuantisasi(tabel_standar, kualitas):
    """Tabel kuantisasi untuk kualitas tertentu (cara IJG / libjpeg).
    Input : tabel_standar (64 angka), kualitas 1–100.  Output: list 64 angka bulat 1–255.
    Rumus: skala = q < 50 ? 5000 // q : 200 − 2q
           T = clamp(floor((Tstd·skala + 50) / 100), 1, 255)
    """
    skala = 5000 // kualitas if kualitas < 50 else 200 - 2 * kualitas
    return [min(255, max(1, (t * skala + 50) // 100)) for t in tabel_standar]


def bagi_atas(a, b):
    """Pembagian dibulatkan ke atas, sama dengan Math.ceil(a / b) di JS.
    Contoh: bagi_atas(13, 8) = 2 → gambar selebar 13 pixel butuh 2 blok 8×8."""
    return (a + b - 1) // b


def baca_int16(isi, posisi):
    """Bilangan bulat bertanda 16-bit little-endian (komplemen dua)."""
    return int.from_bytes(isi[posisi:posisi + 2], "little", signed=True)


def baca_header_stecu(isi):
    """Membaca dan memeriksa header .stecu (dipakai juga untuk validasi unggahan).
    Input : bytes file.  Output: dict versi, width, height, kualitas, panjang_y, panjang_cb, panjang_cr.
    Melempar ValueError bila tanda "STECU" tidak ada, versi/ukuran/kualitas tidak valid,
    atau panjang file tidak sama dengan 23 + panjang ketiga data kanal.
    """
    if len(isi) < PANJANG_HEADER or isi[:5] != b"STECU":
        raise ValueError('Bukan file .stecu (tanda "STECU" tidak ada)')

    def angka(awal, n):
        return int.from_bytes(isi[awal:awal + n], "little")

    header = {
        "versi": isi[5],
        "width": angka(6, 2),
        "height": angka(8, 2),
        "kualitas": isi[10],
        "panjang_y": angka(11, 4),
        "panjang_cb": angka(15, 4),
        "panjang_cr": angka(19, 4),
    }
    if header["versi"] != VERSI:
        raise ValueError(f"Versi .stecu {header['versi']} tidak dikenal")
    if header["width"] < 1 or header["height"] < 1:
        raise ValueError("Ukuran gambar di header .stecu tidak valid")
    if not 1 <= header["kualitas"] <= 100:
        raise ValueError("Kualitas di header .stecu tidak valid")
    panjang_total = PANJANG_HEADER + header["panjang_y"] + header["panjang_cb"] + header["panjang_cr"]
    if panjang_total > len(isi):
        raise ValueError("File .stecu terpotong: data lebih pendek dari header")
    if panjang_total < len(isi):
        raise ValueError("File .stecu rusak: ada data berlebih setelah kanal Cr")
    # Setiap blok minimal 5 byte (2 byte DC + 3 byte EOB): header palsu langsung ditolak.
    lebar, tinggi = header["width"], header["height"]
    blok_y = bagi_atas(lebar, 8) * bagi_atas(tinggi, 8)
    blok_c = bagi_atas(bagi_atas(lebar, 2), 8) * bagi_atas(bagi_atas(tinggi, 2), 8)
    if (header["panjang_y"] < 5 * blok_y or header["panjang_cb"] < 5 * blok_c
            or header["panjang_cr"] < 5 * blok_c):
        raise ValueError("File .stecu rusak: data terlalu pendek untuk ukuran gambar di header")
    return header


def dekodekan_blok(isi, posisi, dc_sebelum):
    """Kebalikan kodekanBlok di JS (RLE + zig-zag).
    Input : isi = bytes data satu kanal, posisi = awal blok, dc_sebelum.
    Output: (koef = list 64 bilangan bulat, indeks baris·8 + kolom; posisi blok berikutnya).
    """
    if posisi + 2 > len(isi):
        raise ValueError("Data .stecu rusak: isi blok tidak valid")
    koef = [0] * 64
    koef[0] = dc_sebelum + baca_int16(isi, posisi)
    posisi += 2
    k = 1
    while True:
        if posisi + 3 > len(isi):
            raise ValueError("Data .stecu rusak: isi blok tidak valid")
        jumlah_nol = isi[posisi]
        nilai = baca_int16(isi, posisi + 1)
        posisi += 3
        if jumlah_nol == 0 and nilai == 0:
            break  # EOB
        if nilai == 0:
            raise ValueError("Data .stecu rusak: isi blok tidak valid")  # 0 hanya boleh sebagai EOB
        k += jumlah_nol
        if k > 63:
            raise ValueError("Data .stecu rusak: isi blok tidak valid")
        koef[ZIGZAG[k]] = nilai
        k += 1
    return koef, posisi


def idct8x8(F):
    """IDCT 2D blok 8×8.
    Input : F = 64 koefisien, indeks v·8 + u.  Output: 64 angka f(x,y), indeks y·8 + x.
    Rumus: f(x,y) = ¼·Σu Σv C(u)·C(v)·F(u,v)·cos((2x+1)uπ/16)·cos((2y+1)vπ/16)
    Dihitung dua tahap seperti di JS. Suku dengan F = 0 dilewati karena hasilnya 0
    (setelah kuantisasi kebanyakan koefisien nol, jadi ini jauh lebih cepat di Python).
    """
    # Tahap 1: H[v][x] = Σu C(u)·F(u,v)·cos((2x+1)uπ/16), hanya untuk baris v yang punya F ≠ 0
    H = {}
    for v in range(8):
        suku = [(C[u] * F[v * 8 + u], u) for u in range(8) if F[v * 8 + u] != 0]
        if suku:
            H[v] = [sum_urut(cf * COS[x][u] for cf, u in suku) for x in range(8)]
    # Tahap 2: f(x,y) = ¼·Σv C(v)·H[v][x]·cos((2y+1)vπ/16)
    f = [0.0] * 64
    for y in range(8):
        for x in range(8):
            f[y * 8 + x] = 0.25 * sum_urut(C[v] * H[v][x] * COS[y][v] for v in H)
    return f


def sum_urut(suku):
    """Jumlahkan dari kiri ke kanan mulai 0, sama persis seperti loop `jumlah += ...` di JS.
    Tidak memakai sum() bawaan: sejak Python 3.12, sum() untuk float memakai penjumlahan
    terkompensasi, jadi hasilnya bisa sedikit beda dari JS."""
    jumlah = 0
    for s in suku:
        jumlah += s
    return jumlah


def dekodekan_kanal(isi, lebar, tinggi, tabel):
    """RLE → dekuantisasi (F = Fq·T) → IDCT → +128 → buang padding.
    Input : isi = bytes data kanal, lebar, tinggi, tabel.  Output: list float lebar×tinggi.
    """
    kanal = [0.0] * (lebar * tinggi)
    posisi = 0
    dc_sebelum = 0
    for by in range(bagi_atas(tinggi, 8)):
        for bx in range(bagi_atas(lebar, 8)):
            koef, posisi = dekodekan_blok(isi, posisi, dc_sebelum)
            dc_sebelum = koef[0]
            f = idct8x8([koef[i] * tabel[i] for i in range(64)])
            for y in range(min(8, tinggi - by * 8)):
                awal = (by * 8 + y) * lebar + bx * 8
                for x in range(min(8, lebar - bx * 8)):
                    kanal[awal + x] = f[y * 8 + x] + 128
    if posisi != len(isi):
        raise ValueError("Data .stecu rusak: panjang data kanal tidak cocok")
    return kanal


def ke_byte(nilai):
    """Bulatkan ke bilangan bulat terdekat (setengah ke atas, persis Math.round di JS),
    lalu potong ke 0–255.
    Tidak memakai round() (Python membulatkan .5 ke genap) maupun floor(nilai + 0.5)
    (salah untuk 0.49999999999999994: penjumlahan float-nya menjadi 1.0).
    Rumus: b = floor(nilai); bila nilai − b ≥ 0.5 maka b + 1."""
    bulat = math.floor(nilai)
    if nilai - bulat >= 0.5:
        bulat += 1
    return min(255, max(0, bulat))


def decode_stecu(isi):
    """Membuka file .stecu menjadi gambar.
    Input : bytes file.  Output: (lebar, tinggi, rgb) dengan rgb = bytes R,G,B, baris dari atas.
    Cb dan Cr dibesarkan lagi 2× (nilai di (x>>1, y>>1) dipakai untuk blok 2×2 pixel), lalu
    YCbCr → RGB (rumus JFIF):
      R = Y + 1.402·(Cr−128)
      G = Y − 0.344136·(Cb−128) − 0.714136·(Cr−128)
      B = Y + 1.772·(Cb−128)
    """
    h = baca_header_stecu(isi)
    lebar, tinggi = h["width"], h["height"]
    lebar_c = bagi_atas(lebar, 2)
    tinggi_c = bagi_atas(tinggi, 2)
    tabel_y = tabel_kuantisasi(TABEL_LUMINANCE, h["kualitas"])
    tabel_c = tabel_kuantisasi(TABEL_KROMINANS, h["kualitas"])
    awal_cb = PANJANG_HEADER + h["panjang_y"]
    awal_cr = awal_cb + h["panjang_cb"]
    Y = dekodekan_kanal(isi[PANJANG_HEADER:awal_cb], lebar, tinggi, tabel_y)
    Cb = dekodekan_kanal(isi[awal_cb:awal_cr], lebar_c, tinggi_c, tabel_c)
    Cr = dekodekan_kanal(isi[awal_cr:awal_cr + h["panjang_cr"]], lebar_c, tinggi_c, tabel_c)

    rgb = bytearray(lebar * tinggi * 3)
    for y in range(tinggi):
        for x in range(lebar):
            i = y * lebar + x
            j = (y >> 1) * lebar_c + (x >> 1)  # posisi di kanal warna yang setengah ukuran
            yy = Y[i]
            cb = Cb[j] - 128
            cr = Cr[j] - 128
            rgb[i * 3] = ke_byte(yy + 1.402 * cr)
            rgb[i * 3 + 1] = ke_byte(yy - 0.344136 * cb - 0.714136 * cr)
            rgb[i * 3 + 2] = ke_byte(yy + 1.772 * cb)
    return lebar, tinggi, bytes(rgb)
