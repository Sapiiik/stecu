// app.js: logika antarmuka halaman pengirim.
// Pixel dibaca dan ditampilkan HANYA lewat canvas-io.js.
// Pengolahan gambar dilakukan oleh fungsi buatan sendiri di core/.

import { bacaPixel, tampilkanPixel } from './canvas-io.js';
import { luruskan } from './core/perspektif.js';
import { regangkanKontras } from './core/tingkatkan.js';
import { kompresStecu, dekompresStecu, hitungPSNR } from './core/kompresi.js';
import { teksWatermark, pasangWatermarkTerlihat } from './core/watermark.js';

const inputFile = document.getElementById('input-file');
const tombolKamera = document.getElementById('tombol-kamera');
const panelKamera = document.getElementById('panel-kamera');
const videoKamera = document.getElementById('video-kamera');
const tombolAmbil = document.getElementById('tombol-ambil');
const kosong = document.getElementById('kosong');
const pesan = document.getElementById('pesan');

const lembarFoto = document.getElementById('lembar-foto');
const bingkaiFoto = document.getElementById('bingkai-foto');
const kanvasPratinjau = document.getElementById('kanvas-pratinjau');
const svgSudut = bingkaiFoto.querySelector('svg');
const garisSudut = document.getElementById('garis-sudut');
const titikSudut = [...bingkaiFoto.querySelectorAll('.titik-sudut')];
const infoFoto = document.getElementById('info-foto');

const panelSudut = document.getElementById('panel-sudut');
const petunjukSudut = document.getElementById('petunjuk-sudut');
const pilihanKontras = document.getElementById('pilihan-kontras');
const tombolLuruskan = document.getElementById('tombol-luruskan');
const tombolUlangi = document.getElementById('tombol-ulangi');

const lembarHasil = document.getElementById('lembar-hasil');
const kanvasHasil = document.getElementById('kanvas-hasil');
const infoHasil = document.getElementById('info-hasil');

const panelKompres = document.getElementById('panel-kompres');
const sliderKualitas = document.getElementById('slider-kualitas');
const nilaiKualitas = document.getElementById('nilai-kualitas');
const batangStecu = document.getElementById('batang-stecu');
const ukuranMentah = document.getElementById('ukuran-mentah');
const ukuranStecu = document.getElementById('ukuran-stecu');
const rasio = document.getElementById('rasio');
const psnr = document.getElementById('psnr');
const lembarKompres = document.getElementById('lembar-kompres');
const kanvasKompres = document.getElementById('kanvas-kompres');
const infoKompres = document.getElementById('info-kompres');
const infoWatermark = document.getElementById('info-watermark');

const panelBagikan = document.getElementById('panel-bagikan');
const inputPenerima = document.getElementById('input-penerima');
const tombolBagikan = document.getElementById('tombol-bagikan');
const hasilLink = document.getElementById('hasil-link');
const labelLink = document.getElementById('label-link');
const linkAman = document.getElementById('link-aman');
const tombolSalin = document.getElementById('tombol-salin');
const keteranganLink = document.getElementById('keterangan-link');

const NAMA_SUDUT = ['kiri-atas', 'kanan-atas', 'kanan-bawah', 'kiri-bawah'];

let aliranKamera = null; // MediaStream saat kamera menyala
let pixelFoto = null;    // foto asli { width, height, data }
let sudut = [];          // titik [x, y] dalam koordinat pixel foto, maksimal 4
let pixelLurus = null;   // hasil luruskan() sebelum opsi kontras
let pixelKontras = null; // regangkanKontras(pixelLurus), dihitung sekali saat pertama dibutuhkan
let fileStecu = null;    // hasil kompres terakhir (Uint8Array), yang dikirim saat membuat link
let pixelKompres = null; // fileStecu yang sudah dibuka lagi, TANPA watermark; dasar pratinjau watermark
let tundaWatermark = 0;  // timer pratinjau watermark selama nama penerima diketik
let sedangMembuatLink = false; // true selama menunggu jawaban POST /api/bagikan

function tampilkanPesan(teks) {
  pesan.textContent = teks;
}

// Hapus hasil lurus (dipanggil saat titik digeser atau diulang, atau foto diganti).
function hapusHasil() {
  pixelLurus = null;
  pixelKontras = null;
  fileStecu = null;
  pixelKompres = null;
  clearTimeout(tundaWatermark);
  lembarHasil.hidden = true;
  lembarKompres.hidden = true;
  panelKompres.hidden = true;
  panelBagikan.hidden = true;
  hasilLink.hidden = true;
}

// Tampilkan foto baru dan mulai dari awal: titik sudut, hasil, dan pesan lama dihapus.
function tampilkanFoto(pixel) {
  if (aliranKamera) matikanKamera();
  pixelFoto = pixel;
  sudut = [];
  hapusHasil();
  tampilkanPesan('');
  tampilkanPixel(kanvasPratinjau, pixel);
  svgSudut.setAttribute('viewBox', `0 0 ${pixel.width} ${pixel.height}`);
  infoFoto.textContent = `${pixel.width} × ${pixel.height} piksel`;
  kosong.hidden = true;
  lembarFoto.hidden = false;
  panelSudut.hidden = false;
  gambarSudut();
}

// --- Titik sudut -------------------------------------------------------------

// Perbarui posisi 4 titik, garis penghubung, petunjuk, dan tombol Luruskan.
function gambarSudut() {
  titikSudut.forEach((titik, i) => {
    titik.hidden = i >= sudut.length;
    if (i < sudut.length) {
      // Posisi dalam persen supaya tetap pas walau canvas diperkecil oleh CSS
      titik.style.left = `${(sudut[i][0] / pixelFoto.width) * 100}%`;
      titik.style.top = `${(sudut[i][1] / pixelFoto.height) * 100}%`;
    }
  });
  const titikGaris = sudut.length === 4 ? [...sudut, sudut[0]] : sudut;
  garisSudut.setAttribute('points', titikGaris.map(([x, y]) => `${x},${y}`).join(' '));

  if (sudut.length === 0) {
    petunjukSudut.textContent = 'Ketuk 4 sudut kartu di foto, mulai dari kiri-atas lalu searah jarum jam.';
  } else if (sudut.length < 4) {
    petunjukSudut.textContent = `Berikutnya: sudut ${NAMA_SUDUT[sudut.length]}.`;
  } else {
    petunjukSudut.textContent = 'Geser titik bila belum tepat di sudut kartu, lalu luruskan.';
  }
  bingkaiFoto.classList.toggle('menunggu-titik', sudut.length < 4);
  tombolLuruskan.disabled = sudut.length < 4;
}

// Ubah posisi layar (clientX, clientY) menjadi koordinat pixel foto.
// Canvas bisa tampil lebih kecil dari ukuran aslinya, jadi dikalikan rasio ukuran.
function keKoordinatFoto(clientX, clientY) {
  const kotak = kanvasPratinjau.getBoundingClientRect();
  const x = ((clientX - kotak.left) / kotak.width) * pixelFoto.width;
  const y = ((clientY - kotak.top) / kotak.height) * pixelFoto.height;
  return [
    Math.min(Math.max(x, 0), pixelFoto.width),
    Math.min(Math.max(y, 0), pixelFoto.height),
  ];
}

// Pindahkan titik ke-i. Hasil yang sudah ada dibuat dari posisi lama, jadi dihapus supaya
// foto yang tampil dan yang dibagikan selalu sesuai dengan titik saat ini.
function geserSudut(i, [x, y]) {
  if (x === sudut[i][0] && y === sudut[i][1]) return; // hanya disentuh, tidak bergeser
  sudut[i] = [x, y];
  if (pixelLurus) {
    hapusHasil();
    tampilkanPesan('Titik sudut berubah. Klik Luruskan Kartu lagi.');
  }
  gambarSudut();
}

bingkaiFoto.addEventListener('click', (e) => {
  if (sudut.length >= 4 || e.target.closest('.titik-sudut')) return;
  sudut.push(keKoordinatFoto(e.clientX, e.clientY));
  gambarSudut();
});

titikSudut.forEach((titik, i) => {
  titik.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    titik.setPointerCapture(e.pointerId);
  });
  titik.addEventListener('pointermove', (e) => {
    if (!titik.hasPointerCapture(e.pointerId)) return;
    geserSudut(i, keKoordinatFoto(e.clientX, e.clientY));
  });

  // Geser titik dengan tombol panah (Shift = langkah lebih besar)
  titik.addEventListener('keydown', (e) => {
    const arah = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!arah) return;
    e.preventDefault();
    const kotak = kanvasPratinjau.getBoundingClientRect();
    const langkah = (e.shiftKey ? 10 : 1) * (pixelFoto.width / kotak.width); // 1 pixel layar
    const [x, y] = sudut[i];
    geserSudut(i, [
      Math.min(Math.max(x + arah[0] * langkah, 0), pixelFoto.width),
      Math.min(Math.max(y + arah[1] * langkah, 0), pixelFoto.height),
    ]);
  });
});

tombolUlangi.addEventListener('click', () => {
  sudut = [];
  hapusHasil();
  tampilkanPesan('');
  gambarSudut();
});

// --- Luruskan ----------------------------------------------------------------

function tampilkanHasil() {
  let pixel = pixelLurus;
  if (pilihanKontras.checked) {
    if (!pixelKontras) pixelKontras = regangkanKontras(pixelLurus);
    pixel = pixelKontras;
  }
  tampilkanPixel(kanvasHasil, pixel);
  infoHasil.textContent = `${pixel.width} × ${pixel.height} piksel`;
  lembarHasil.hidden = false;
  kompres();
}

// Batas ukuran unggahan .stecu ke server (SPEC Modul 3).
const BATAS_UKURAN_STECU = 2 * 1024 * 1024;

// --- Kompresi ----------------------------------------------------------------

const angka = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 });

function formatUkuran(byte) {
  if (byte < 1024) return `${angka.format(byte)} byte`;
  if (byte < 1024 * 1024) return `${angka.format(byte / 1024)} KB`;
  return `${angka.format(byte / (1024 * 1024))} MB`;
}

// Tombol Buat Link Aman mati selama link sedang dibuat (supaya tidak terkirim dua kali), atau bila
// file .stecu belum ada atau melebihi batas server.
function perbaruiTombolBagikan() {
  tombolBagikan.disabled = sedangMembuatLink || !fileStecu || fileStecu.length > BATAS_UKURAN_STECU;
  tombolBagikan.textContent = sedangMembuatLink ? 'Membuat link…' : 'Buat Link Aman';
}

// Kompres hasil lurus yang sedang tampil ke .stecu, buka lagi, lalu tampilkan
// gambar hasil dekompresi beserta ukuran, rasio, dan PSNR.
function kompres() {
  const asli = pilihanKontras.checked ? pixelKontras : pixelLurus;
  const kualitas = Number(sliderKualitas.value);
  nilaiKualitas.textContent = kualitas; // sinkron walau peramban memulihkan posisi slider
  try {
    fileStecu = kompresStecu(asli, kualitas);
    pixelKompres = dekompresStecu(fileStecu);
  } catch (galat) {
    fileStecu = null;
    pixelKompres = null;
    tampilkanPesan(`Kompresi gagal. ${galat.message}`);
    lembarKompres.hidden = true;
    panelBagikan.hidden = true;
    return;
  }
  tampilkanPesan(fileStecu.length > BATAS_UKURAN_STECU
    ? 'File .stecu lebih dari 2 MB, terlalu besar untuk dibagikan. Turunkan kualitas.'
    : '');
  perbaruiTombolBagikan();
  hasilLink.hidden = true; // link lama menunjuk ke file .stecu sebelumnya, bukan yang ini

  const mentah = asli.width * asli.height * 3; // 3 byte (R, G, B) per pixel
  ukuranMentah.textContent = formatUkuran(mentah);
  ukuranStecu.textContent = formatUkuran(fileStecu.length);
  rasio.textContent = `${angka.format(mentah / fileStecu.length)} : 1`;
  const nilaiPsnr = hitungPSNR(asli, pixelKompres); // sengaja tanpa watermark
  psnr.textContent = nilaiPsnr === Infinity ? 'identik' : `${angka.format(nilaiPsnr)} dB`;
  // Di kualitas tinggi .stecu bisa lebih besar dari data mentah; batang dibatasi 100%.
  batangStecu.style.width = `${Math.min(100, (fileStecu.length / mentah) * 100)}%`;

  tampilkanPratinjauPenerima();
  infoKompres.textContent = `Kualitas ${kualitas}, ${formatUkuran(fileStecu.length)}`;
  lembarKompres.hidden = false;
  panelKompres.hidden = false;
  panelBagikan.hidden = false;
}

// Saat slider digeser hanya angkanya yang berubah. Kompresi (±0,1 detik, lebih lama di HP)
// dijalankan sekali ketika slider dilepas, supaya geseran tidak tersendat.
sliderKualitas.addEventListener('input', () => {
  nilaiKualitas.textContent = sliderKualitas.value;
});
sliderKualitas.addEventListener('change', () => {
  if (pixelLurus) kompres();
});

tombolLuruskan.addEventListener('click', () => {
  try {
    pixelLurus = luruskan(pixelFoto, sudut);
    pixelKontras = null;
  } catch (galat) {
    // Pesan dari luruskan() menjelaskan masalahnya: titik bertumpuk, segaris, atau urutan salah
    tampilkanPesan(`Kartu belum bisa diluruskan. ${galat.message}`);
    return;
  }
  tampilkanPesan('');
  tampilkanHasil();
  lembarHasil.scrollIntoView({ block: 'nearest' }); // di HP hasil ada di bawah foto
});

pilihanKontras.addEventListener('change', () => {
  if (pixelLurus) tampilkanHasil();
});

// --- Bagikan -----------------------------------------------------------------

// Nama penerima digambar dengan font watermark 5×7 yang hanya punya huruf,
// angka, spasi, dan tanda : / . - ,  (aturan yang sama dicek lagi di server.py)
const HURUF_NAMA = /^[A-Za-z0-9 :/.,-]+$/;

// Tampilkan hasil dekompresi seperti yang akan dilihat penerima, yaitu dengan watermark terlihat.
// Ini hanya pratinjau: fileStecu yang dikirim tetap tanpa watermark, server yang menyisipkannya
// setiap kali link dibuka. Nama kosong atau tidak valid: gambar tampil tanpa watermark.
function tampilkanPratinjauPenerima() {
  clearTimeout(tundaWatermark);
  if (!pixelKompres) return;
  const nama = inputPenerima.value.trim();
  if (HURUF_NAMA.test(nama) && nama.length <= inputPenerima.maxLength) {
    const teks = teksWatermark(nama, Math.floor(Date.now() / 1000));
    tampilkanPixel(kanvasKompres, pasangWatermarkTerlihat(pixelKompres, teks));
    infoWatermark.textContent = `Seperti inilah foto yang akan dilihat ${nama}.`;
  } else {
    tampilkanPixel(kanvasKompres, pixelKompres);
    infoWatermark.textContent = nama
      ? 'Nama penerima hanya boleh berisi huruf, angka, spasi, dan tanda : / . - ,'
      : 'Isi nama penerima untuk melihat tulisan merah yang akan muncul di foto.';
  }
}

// Watermark dipasang setelah ketikan berhenti sebentar, supaya mengetik tidak tersendat.
// Gambarnya tidak dikompres ulang; hanya watermark yang digambar lagi di atas pixelKompres.
inputPenerima.addEventListener('input', () => {
  clearTimeout(tundaWatermark);
  tundaWatermark = setTimeout(tampilkanPratinjauPenerima, 150);
});

// Waktu dari server (detik sejak 1970) dalam jam setempat, misal "16 Nov 2026, 14.05".
function formatWaktu(detik) {
  return new Date(detik * 1000).toLocaleString('id-ID', {
    day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  });
}

// Kirim .stecu ke server (POST /api/bagikan) dan tampilkan link untuk penerima.
panelBagikan.addEventListener('submit', async (e) => {
  e.preventDefault();
  const penerima = inputPenerima.value.trim();
  const berlaku = panelBagikan.elements.berlaku.value;
  if (!penerima) {
    tampilkanPesan('Isi nama penerima dulu.');
    inputPenerima.focus();
    return;
  }
  if (!HURUF_NAMA.test(penerima)) {
    tampilkanPesan('Nama penerima hanya boleh berisi huruf, angka, spasi, dan tanda : / . - ,');
    inputPenerima.focus();
    return;
  }
  const dikirim = fileStecu;
  sedangMembuatLink = true;
  perbaruiTombolBagikan();
  try {
    const jawaban = await fetch('/api/bagikan', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/octet-stream',
        'X-Penerima': encodeURIComponent(penerima), // header HTTP hanya boleh huruf ASCII
        'X-Berlaku': berlaku,
      },
      body: dikirim,
    });
    const isi = await jawaban.json().catch(() => ({}));
    if (!jawaban.ok) throw new Error(isi.galat || `Server menjawab ${jawaban.status}.`);
    if (dikirim !== fileStecu) {
      // Titik, kualitas, kontras, atau foto diubah selama menunggu: link ini untuk versi lama,
      // jangan ditampilkan. fileStecu null berarti kartunya perlu diluruskan dulu.
      tampilkanPesan(fileStecu
        ? 'Pengaturan berubah saat link dibuat. Klik Buat Link Aman lagi.'
        : 'Titik atau foto berubah saat link dibuat. Klik Luruskan Kartu lagi, lalu buat link baru.');
      return;
    }
    linkAman.value = new URL(isi.link, location.origin).href;
    labelLink.textContent = `Link untuk ${penerima}`;
    const sampai = formatWaktu(isi.berlaku_sampai); // jam dari server, bukan jam perangkat
    keteranganLink.textContent = berlaku === 'sekali'
      ? `Hanya bisa dibuka sekali, paling lambat ${sampai}.`
      : `Berlaku sampai ${sampai}.`;
    hasilLink.hidden = false;
    tampilkanPesan('');
  } catch (galat) {
    tampilkanPesan(galat instanceof TypeError
      ? 'Server tidak bisa dihubungi. Pastikan server.py berjalan, lalu coba lagi.'
      : `Link belum bisa dibuat. ${galat.message}`);
  } finally {
    sedangMembuatLink = false;
    perbaruiTombolBagikan(); // sesuai file saat ini, yang bisa sudah berubah selama menunggu
  }
});

tombolSalin.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(linkAman.value);
    tombolSalin.textContent = 'Tersalin';
    setTimeout(() => { tombolSalin.textContent = 'Salin'; }, 2000);
  } catch {
    // Izin papan klip ditolak: pilih teksnya supaya bisa disalin manual
    linkAman.select();
    tampilkanPesan('Link sudah dipilih. Tekan Ctrl+C untuk menyalin.');
  }
});

// --- Unggah file -------------------------------------------------------------

inputFile.addEventListener('change', async () => {
  const file = inputFile.files[0];
  if (!file) return;
  const alamat = URL.createObjectURL(file);
  const img = new Image();
  img.src = alamat;
  try {
    await img.decode();
    tampilkanFoto(bacaPixel(img));
    tampilkanPesan('');
  } catch {
    tampilkanPesan('File ini tidak bisa dibaca sebagai gambar. Pilih file JPG, PNG, atau BMP.');
  } finally {
    URL.revokeObjectURL(alamat);
    inputFile.value = ''; // supaya file yang sama bisa dipilih lagi
  }
});

// --- Kamera ------------------------------------------------------------------

async function nyalakanKamera() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    tampilkanPesan('Peramban ini tidak bisa membuka kamera. Unggah foto saja.');
    return;
  }
  // Tombol dimatikan selama menunggu izin, supaya klik kedua tidak membuka kamera dua kali
  tombolKamera.disabled = true;
  try {
    aliranKamera = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'environment', width: { ideal: 1920 }, height: { ideal: 1080 } },
      audio: false,
    });
    videoKamera.srcObject = aliranKamera;
    await videoKamera.play();
  } catch (galat) {
    if (aliranKamera) matikanKamera(); // stream sudah terbuka tapi video gagal diputar
    if (galat.name === 'NotAllowedError') {
      tampilkanPesan('Izin kamera ditolak. Izinkan kamera di pengaturan peramban, atau unggah foto.');
    } else if (galat.name === 'NotFoundError') {
      tampilkanPesan('Tidak ada kamera di perangkat ini. Unggah foto saja.');
    } else {
      tampilkanPesan('Kamera tidak bisa dibuka. Tutup aplikasi lain yang memakai kamera, lalu coba lagi.');
    }
    return;
  } finally {
    tombolKamera.disabled = false;
  }
  panelKamera.hidden = false;
  tombolKamera.textContent = 'Matikan kamera';
  tampilkanPesan('');
}

function matikanKamera() {
  aliranKamera.getTracks().forEach((track) => track.stop());
  aliranKamera = null;
  videoKamera.srcObject = null;
  panelKamera.hidden = true;
  tombolKamera.textContent = 'Pakai kamera';
}

tombolKamera.addEventListener('click', () => {
  if (aliranKamera) matikanKamera();
  else nyalakanKamera();
});

tombolAmbil.addEventListener('click', () => {
  if (videoKamera.videoWidth === 0) {
    tampilkanPesan('Kamera belum siap. Tunggu sampai gambar kamera muncul, lalu ambil lagi.');
    return;
  }
  tampilkanFoto(bacaPixel(videoKamera)); // ambil satu frame video; kamera dimatikan di tampilkanFoto
});
