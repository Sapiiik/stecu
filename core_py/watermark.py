"""Watermark terlihat (teks merah diagonal) dan watermark tersembunyi (LSB).

Versi JS dengan isi setara: web/core/watermark.js. Keduanya harus menghasilkan byte yang sama,
jadi kalau salah satu diubah, ubah keduanya lalu jalankan tes paritas.
Gambar di Python = (lebar, tinggi, rgb) dengan rgb = bytes R,G,B per pixel, baris dari atas.
"""

import time

# Font bitmap 5×7 buatan sendiri. Setiap huruf = 7 baris dari atas ke bawah, setiap baris 5 kolom.
# "1" = titik diwarnai, "0" = kosong.
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01110",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    "/": "00001 00001 00010 00100 01000 10000 10000",
    ".": "00000 00000 00000 00000 00000 01100 01100",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    ",": "00000 00000 00000 00000 01100 00100 01000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}

MERAH_STEMPEL = (180, 42, 34)  # R, G, B
BARIS_TEKS = 16                # 7 baris huruf + 9 baris kosong
GESER_BARIS = 24               # geseran teks (kolom font) di setiap baris teks, supaya tampak diagonal
WIB = 7 * 3600                 # selisih WIB dengan UTC, dalam detik
BATAS_KECOCOKAN = 0.75         # di bawah ini ID tidak dipercaya


def teks_watermark(penerima, waktu_detik):
    """Isi teks watermark terlihat.
    Input : penerima = nama, waktu_detik = saat link dibuat (detik sejak 1970).
    Output: "HANYA UNTUK: <PENERIMA> <DD/MM/YY>" dengan huruf kapital dan tanggal WIB.
    Rumus : jam WIB = UTC + 7 jam. Waktunya ditambah 7 jam, lalu dibaca sebagai UTC (gmtime)
            supaya hasilnya tidak tergantung zona waktu komputer.
    """
    tanggal = time.strftime("%d/%m/%y", time.gmtime(waktu_detik + WIB))
    return f"HANYA UNTUK: {penerima.upper()} {tanggal}"


def susun_titik(teks):
    """Susun satu baris teks menjadi 7 baris titik.
    Input : teks (huruf kapital).
    Output: titik[baris][kolom] = True bila diwarnai. Satu huruf = 5 kolom font + 1 kolom kosong,
            jadi jumlah kolom = 6 · panjang teks.
    """
    titik = []
    for baris in range(7):
        satu_baris = []
        for huruf in teks:
            if huruf not in FONT:
                raise ValueError(f'Huruf "{huruf}" tidak ada di font watermark')
            baris_font = FONT[huruf].split()[baris] + "0"
            satu_baris += [angka == "1" for angka in baris_font]
        titik.append(satu_baris)
    return titik


def pasang_watermark_terlihat(lebar, tinggi, rgb, teks):
    """Tempelkan teks merah berulang secara diagonal di seluruh gambar.
    Input : lebar, tinggi, rgb, dan teks hasil teks_watermark().
    Output: (lebar, tinggi, rgb baru).

    Rumus untuk pixel (x, y):
      skala = max(1, floor(lebar / 285))         → satu titik font = skala × skala pixel
      fx = floor(x / skala), fy = floor(y / skala)
      baris teks = floor(fy / 16)
      kolom = (fx + 24·baris) mod (6 · panjang teks)   → teks berulang dan bergeser tiap baris
      Bila titik font di (kolom, fy mod 16) menyala, warnanya dicampur dengan alpha 0,35:
      hasil = floor((35·warna + 65·asli + 50) / 100)   → bilangan bulat, +50 supaya membulatkan
    """
    hasil = bytearray(rgb)
    titik = susun_titik(teks + "   ")  # 3 spasi sebagai jarak antarulangan
    panjang_baris = len(titik[0])
    skala = max(1, lebar // 285)

    for y in range(tinggi):
        fy = y // skala
        baris_huruf = fy % BARIS_TEKS
        if baris_huruf >= 7:
            continue  # jarak kosong antarbaris teks
        geser = GESER_BARIS * (fy // BARIS_TEKS)
        for x in range(lebar):
            kolom = (x // skala + geser) % panjang_baris
            if titik[baris_huruf][kolom]:
                i = (y * lebar + x) * 3
                for k in range(3):
                    hasil[i + k] = (35 * MERAH_STEMPEL[k] + 65 * hasil[i + k] + 50) // 100
    return lebar, tinggi, bytes(hasil)


def crc8(isi):
    """CRC-8 varian SAE-J1850: angka pemeriksa 8 bit, berubah bila isi byte berubah.
    Input : isi = bytes. Output: angka 0–255.
    Cara  : mulai dari 0xFF. Setiap byte di-XOR ke crc, lalu 8 kali: geser kiri 1 bit, dan bila bit
            yang keluar bernilai 1, XOR dengan polinom 0x1D. Terakhir, hasilnya di-XOR 0xFF.
    """
    crc = 0xFF
    for b in isi:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1D) & 0xFF if crc & 0x80 else crc << 1
    return crc ^ 0xFF


def buat_pola(id_penerima):
    """Pola LSB untuk satu ID.
    Input : id_penerima = bilangan bulat 0 sampai 2^32 − 1.
    Output: 80 bit = payload 40 bit (ID 32 bit + CRC-8), lalu payload yang dibalik (0 ↔ 1).
    """
    byte_id = id_penerima.to_bytes(4, "big")
    payload = []
    for b in byte_id + bytes([crc8(byte_id)]):
        payload += [(b >> i) & 1 for i in range(7, -1, -1)]  # bit paling berarti lebih dulu
    return payload + [1 - bit for bit in payload]


def sisipkan_lsb(lebar, tinggi, rgb, id_penerima):
    """Sisipkan ID ke bit terakhir (LSB) kanal biru setiap pixel.
    Input : lebar, tinggi, rgb, id_penerima = bilangan bulat 0 sampai 2^32 − 1.
    Output: (lebar, tinggi, rgb baru). Nilai biru berubah paling banyak 1.
    Rumus : bit = pola[(x + 7·y) mod 80],  biru = (biru & 254) | bit.
    """
    hasil = bytearray(rgb)
    pola = buat_pola(id_penerima)
    for y in range(tinggi):
        for x in range(lebar):
            i = (y * lebar + x) * 3 + 2
            hasil[i] = (hasil[i] & 254) | pola[(x + 7 * y) % 80]
    return lebar, tinggi, bytes(hasil)


def baca_lsb(lebar, tinggi, rgb):
    """Baca watermark LSB, termasuk dari gambar yang dipotong.
    Input : lebar, tinggi, rgb.
    Output: (kecocokan, calon_id)
      kecocokan = 0–1, seberapa sepakat suara di posisi bit yang paling lemah,
      calon_id  = daftar ID yang CRC-nya benar (bisa kosong atau lebih dari satu). Keputusan akhirnya
                  di putuskan_id().

    Langkah:
    1. k = (x + 7·y) mod 80. Bila k ≥ 40, bit-nya dibalik. Bit itu menjadi suara untuk posisi k mod 40.
    2. Voting: bit = 1 bila suara 1 lebih banyak. kecocokan = min(suara mayoritas / jumlah suara).
    3. Gambar yang dipotong menggeser awal pola, jadi pola 80 bit disusun lagi dan semua 80 titik awal
       dicoba. Titik awal yang benar ditandai CRC yang cocok.
    """
    suara_satu = [0] * 40
    jumlah_suara = [0] * 40
    for y in range(tinggi):
        biru_satu_baris = rgb[y * lebar * 3 + 2:(y + 1) * lebar * 3:3]
        for x, biru in enumerate(biru_satu_baris):
            k = (x + 7 * y) % 80
            bit = biru & 1
            suara_satu[k % 40] += bit if k < 40 else 1 - bit
            jumlah_suara[k % 40] += 1
    if 0 in jumlah_suara:
        return 0, []  # gambar terlalu kecil

    payload = []
    kecocokan = 1
    for satu, jumlah in zip(suara_satu, jumlah_suara):
        nol = jumlah - satu
        payload.append(1 if satu > nol else 0)
        kecocokan = min(kecocokan, max(satu, nol) / jumlah)

    pola = payload + [1 - bit for bit in payload]
    calon_id = []
    for awal in range(80):
        isi = [0, 0, 0, 0, 0]
        for i in range(40):
            isi[i // 8] = isi[i // 8] * 2 + pola[(awal + i) % 80]
        byte_id = bytes(isi[:4])
        id_penerima = int.from_bytes(byte_id, "big")
        if crc8(byte_id) == isi[4] and id_penerima not in calon_id:
            calon_id.append(id_penerima)
    return kecocokan, calon_id


def putuskan_id(hasil_baca, id_terdaftar):
    """Tentukan ID penerima, atau None bila watermark dianggap tidak terbaca.
    Input : hasil_baca = keluaran baca_lsb(), id_terdaftar = himpunan ID di shares.json.
    Output: ID bila kecocokan ≥ 0,75 DAN tepat satu calon ID terdaftar, selain itu None.
    Aturannya ketat karena salah menuduh penerima lebih buruk daripada "tidak terbaca".
    """
    kecocokan, calon_id = hasil_baca
    cocok = [calon for calon in calon_id if calon in id_terdaftar]
    if kecocokan >= BATAS_KECOCOKAN and len(cocok) == 1:
        return cocok[0]
    return None
