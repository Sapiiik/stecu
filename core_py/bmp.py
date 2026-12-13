"""Tulis dan baca BMP 24-bit tanpa kompresi (versi Python dari web/core/bmp.js).

Struktur BMP: header file 14 byte + header DIB (BITMAPINFOHEADER) 40 byte + data pixel.
Data pixel urutan B,G,R; baris disimpan dari bawah ke atas (bila tinggi positif);
panjang tiap baris dipadding sampai kelipatan 4 byte.
Gambar di Python = (lebar, tinggi, rgb) dengan rgb = bytes R,G,B per pixel, baris dari atas.
"""

PANJANG_HEADER = 14 + 40


def lebar_baris(lebar):
    """Panjang satu baris di file: lebar·3 byte dibulatkan ke atas ke kelipatan 4.
    Rumus: ceil(lebar·3 / 4)·4 = (lebar·3 + 3) // 4 · 4
    """
    return (lebar * 3 + 3) // 4 * 4


def tulis_bmp(lebar, tinggi, rgb):
    """Input : lebar, tinggi, rgb (lebar·tinggi·3 byte, R,G,B, baris dari atas).
    Output: bytes isi file .bmp (tinggi positif = baris dari bawah ke atas).
    """
    if len(rgb) != lebar * tinggi * 3:
        raise ValueError("Panjang data RGB tidak sama dengan lebar × tinggi × 3")
    panjang_baris = lebar_baris(lebar)
    ukuran_pixel = panjang_baris * tinggi
    ukuran_file = PANJANG_HEADER + ukuran_pixel

    def le(nilai, n):  # bilangan bulat → n byte little-endian
        return nilai.to_bytes(n, "little")

    header = (
        b"BM" + le(ukuran_file, 4) + le(0, 4) + le(PANJANG_HEADER, 4)  # header file
        + le(40, 4) + le(lebar, 4) + le(tinggi, 4)                       # DIB: ukuran, lebar, tinggi
        + le(1, 2) + le(24, 2) + le(0, 4)                                # 1 plane, 24 bit, tanpa kompresi
        + le(ukuran_pixel, 4) + le(2835, 4) + le(2835, 4)                # 2835 pixel/m ≈ 72 dpi
        + le(0, 4) + le(0, 4)                                            # tanpa palet warna
    )
    isi = bytearray(ukuran_file)
    isi[:PANJANG_HEADER] = header
    for y in range(tinggi):
        baris = rgb[y * lebar * 3:(y + 1) * lebar * 3]
        awal = PANJANG_HEADER + (tinggi - 1 - y) * panjang_baris  # baris atas gambar = baris terakhir file
        # R,G,B → B,G,R: tukar byte ke-0 dan ke-2 setiap pixel
        isi[awal:awal + lebar * 3:3] = baris[2::3]
        isi[awal + 1:awal + lebar * 3:3] = baris[1::3]
        isi[awal + 2:awal + lebar * 3:3] = baris[0::3]
    return bytes(isi)


def baca_bmp(isi):
    """Input : bytes isi file .bmp (24-bit, tanpa kompresi).
    Output: (lebar, tinggi, rgb) dengan rgb = bytes R,G,B per pixel, baris dari atas.
    """
    if len(isi) < PANJANG_HEADER or isi[:2] != b"BM":
        raise ValueError('Bukan file BMP (tanda "BM" tidak ada atau header terlalu pendek)')

    def angka(awal, n, bertanda=False):
        return int.from_bytes(isi[awal:awal + n], "little", signed=bertanda)

    offset_pixel = angka(10, 4)
    ukuran_dib = angka(14, 4)
    lebar = angka(18, 4, bertanda=True)
    tinggi_tertulis = angka(22, 4, bertanda=True)  # negatif = baris dari atas ke bawah
    if ukuran_dib < 40 or angka(28, 2) != 24 or angka(30, 4) != 0:
        raise ValueError("Hanya BMP 24-bit tanpa kompresi yang didukung")
    if lebar <= 0 or tinggi_tertulis == 0:
        raise ValueError("Ukuran gambar di header BMP tidak valid")

    tinggi = abs(tinggi_tertulis)
    panjang_baris = lebar_baris(lebar)
    if offset_pixel + panjang_baris * tinggi > len(isi):
        raise ValueError("File BMP terpotong: data pixel lebih pendek dari ukuran di header")
    rgb = bytearray(lebar * tinggi * 3)
    for y in range(tinggi):
        baris_file = tinggi - 1 - y if tinggi_tertulis > 0 else y
        awal = offset_pixel + baris_file * panjang_baris
        bgr = isi[awal:awal + lebar * 3]
        rgb[y * lebar * 3:(y + 1) * lebar * 3:3] = bgr[2::3]      # R
        rgb[y * lebar * 3 + 1:(y + 1) * lebar * 3:3] = bgr[1::3]  # G
        rgb[y * lebar * 3 + 2:(y + 1) * lebar * 3:3] = bgr[0::3]  # B
    return lebar, tinggi, bytes(rgb)
