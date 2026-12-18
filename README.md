# 🌌 ASCII Art - Generative & Procedural Terminal Visualizers

[![Python Version](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/)
[![Graphics Engine](https://img.shields.io/badge/engine-pygame--ce-green.svg)](https://pyga.me/)
[![Math Compute](https://img.shields.io/badge/compute-numpy-orange.svg)](https://numpy.org/)
[![Status](https://img.shields.io/badge/status-active%20development-brightgreen.svg)](#coming-soon--roadmap)

Repositori ini merupakan laboratorium kreatif untuk eksplorasi **seni komputasional prosedural dan visualizer berbasis karakter tipografi ASCII murni (*ASCII Shader Architecture*)**. 

Setiap piksel di layar tidak dibentuk oleh gambar tekstur pra-render, melainkan dihitung secara matematis secara *real-time* menjadi karakter-karakter monospaced dengan dinamika pencahayaan, simulasi fluida, serta pendaran (*bloom glow*) khas terminal retro.

> [!NOTE]
> **AI Assistance Disclaimer**
> Proyek-proyek dalam repositori ini, termasuk formulasi matematika prosedural, algoritma shader visual, dan dokumentasinya, dikembangkan dengan bantuan alat kecerdasan buatan (*AI tools*).

---

## 💡 Konsep Inti & Filosofi Desain

Proyek-proyek dalam repositori ini dibangun di atas pilar-pilar konseptual berikut:

1. **Tipografi sebagai Satuan Piksel (*Typography as Pixels*)**:
   Mengubah karakter teks ASCII standar (`.`, `:`, `*`, `#`, `@`, glif geometri) menjadi representasi densitas energi, tingkat suhu, orientasi tangen medan vektor, dan kedalaman 3D.
2. **Procedural Software Shader**:
   Seluruh kalkulasi dilakukan pada jaring koordinat bidang 2D ternormalisasi menggunakan vektorisasi NumPy, mengevaluasi medan skalar (*scalar heat & density fields*) frame demi frame tanpa aset eksternal.
3. **Simulasi Fisika & Medan Energi**:
   Menerapkan pendekatan fisik pada dinamika cahaya, konveksi panas, gerak turbulensi fluida, hingga perambatan gelombang kejut (*shockwave propagation*).
4. **Pendaran Terminal Retro (*Multi-Pass Phosphor Bloom*)**:
   Efek visual terminal CRT dicapai melalui teknik *downsampling* dan *additive Gaussian blur*, memberikan aura cahaya organik pada karakter ASCII yang menyala.

---

## 📂 Galeri Proyek

### 1. 🔥 [Candle Flame & Flying Fire](candle_flame/)
> **Status: Selesai & Aktif**

Simulasi prosedural atmosferik yang menceritakan perjalanan sebutir roh api melayang di dalam kegelapan pekat (*pitch black*), mendekati lilin mati, menyulut sumbu lilin (*ignition contact*), dan melepaskan gelombang kejut cahaya lingkaran (*circular shockwave*) yang seketika menyapu serta menerangi seluruh ruangan.

* **Fitur Utama**:
  * *Darkness Masking*: Sistem pencahayaan dinamis di mana seluruh ruang gelap total sebelum api dinyalakan.
  * *Radial Shockwave*: Gelombang cahaya berbentuk lingkaran ekspansif dengan kontur tangen ASCII dinamis (`/`, `-`, `\`, `|`).
  * *Sustained Burn*: Nyala api lilin konvektif dengan dasar biru hidrokarbon, inti emas leleh, dan asap organik yang meliuk.
  * *Interactive Controls*: Kontrol keyboard interaktif untuk jeda (*pause*), mulai ulang (*restart*), dan tangkapan layar instan (*screenshot capture*).
* **Direktori Proyek**: [`candle_flame/`](candle_flame/)
* **Dokumentasi Lengkap**: Baca panduan mendalam di [`candle_flame/README.md`](candle_flame/README.md).

![Candle Flame Preview](candle_flame/images/ajetz_candle_1795201156.png)

---

### 2. 🌷 [Pink Tulip in the Night Meadow](pink_tulip/)
> **Status: Selesai & Aktif**

Aplikasi pemutar video singkat prosedural berdurasi 24 detik dengan latar padang rumput malam berbintang, bulan sabit, serta ratusan bunga redup yang mengiringi satu bunga tulip pink utama saat mulai bercahaya dan melepas pendaran serbuk sari.

* **Fitur Utama**:
  * *3-Phase Narrative Animation*: `NIGHT MEADOW` ($0.0\text{s} - 5.2\text{s}$), `AWAKENING` ($5.2\text{s} - 9.2\text{s}$), dan `PINK TULIP GLOW` ($t \ge 9.2\text{s}$).
  * *Cinematic Player*: Bingkai *letterbox* lengkap dengan *progress bar*, watermark, serta kontrol interaktif (`[SPASI]`, `[R]`, `[S]`, `[ESC]`).
* **Direktori Proyek**: [`pink_tulip/`](pink_tulip/)
* **Dokumentasi Lengkap**: Baca panduan di [`pink_tulip/README.md`](pink_tulip/README.md).

---

### 3. 💐 [Pink Tulip Cluster](pink_tulip_cluster/)
> **Status: Selesai & Aktif**

Aplikasi **Animated Colored ASCII Art** beresolusi padat (`126×114` grid pada jendela *portrait* `646×814`) yang menampilkan buket 6 bunga tulip pink dengan warna botanis tajam (*deep wine*, *dusty rose*, *soft blush*, *cool sage*, dan *warm olive*) serta animasi angin lembut *real-time*.

* **Fitur Utama**:
  * *Anti-Moiré Top-Stroke Sampling*: Memetakan blueprint [`tulip_referensi.jpeg`](pink_tulip_cluster/tulip_referensi.jpeg) per sel (`12×16` sub-piksel) untuk menjaga pencahayaan dan kontras asli tanpa celah kosong.
  * *Material-Specific Charsets*: Memisahkan ramp karakter kelopak (`PETAL_CHARS`) dan batang/daun (`FOLIAGE_CHARS`).
  * *Quantized Glyph Cache*: Sistem cache `(char, quantized_rgb) -> pygame.Surface` dengan *blitting* `1:1` integer tajam di `30–60+ FPS`.
  * *Anchored Wind & Living Shimmer*: Goyangan angin terjangkar di ikatan batang bawah dan kilau hidup tipis pada *highlight* kelopak.
* **Direktori Proyek**: [`pink_tulip_cluster/`](pink_tulip_cluster/)
* **Dokumentasi Lengkap**: Baca panduan lengkap di [`pink_tulip_cluster/README.md`](pink_tulip_cluster/README.md).

![Pink Tulip Cluster Preview](pink_tulip_cluster/pink_tulip_cluster.png)

---

## 🚀 Konsep Mendatang (*Coming Soon & Roadmap*)

Repositori ini akan terus berkembang dengan berbagai eksplorasi konsep seni ASCII lainnya:

* 🪐 **Gravitational Celestial Body / Orbital Singularity** *(Coming Soon)*:
  Simulasi distorsi ruang-waktu relativistik, cakram akresi (*accretion disk*) berputar dengan pergeseran Doppler, dan pelensaan gravitasi (*gravitational lensing*) berbasis partikel ASCII.
* 🌊 **Fluid Dynamics & Ripple Propagation** *(Coming Soon)*:
  Simulasi mekanika fluida 2D interaktif (Navier-Stokes ter-diskritisasi) yang menampilkan riak gelombang air dan interaksi partikel terapung.
* ⚡ **Cyberpunk Neon Matrix & Digital Rain** *(Coming Soon)*:
  Visualizer aliran data kaskade vertikal dengan efek dispersi spektrum warna neon dan modulasi glitch audio-reaktif.
* 🌀 **Harmonic Lissajous & Morphing Fractals** *(Coming Soon)*:
  Eksplorasi matematika murni melalui kurva parametrik kinetik, himpunan fraktal Mandelbrot/Julia, serta pola interferensi gelombang berulang.

---

## 🛠️ Struktur Direktori

```text
ASCII/
├── README.md                  # Dokumentasi utama repositori ASCII Art
├── .gitignore                 # Konfigurasi filter berkas Git
├── candle_flame/              # Proyek 1: Candle Flame & Flying Fire
│   ├── candle.py              # Engine visualizer prosedural
│   ├── requirements.txt       # Dependensi pustaka Python
│   ├── README.md              # Dokumentasi teknis proyek & alur fase visual
│   ├── README.txt             # Panduan ringkas offline
│   └── images/                # Dokumentasi visual & penyimpanan screenshot
├── pink_tulip/                # Proyek 2: Pink Tulip in the Night Meadow
│   ├── tulip.py               # Engine video singkat 24 detik
│   ├── requirements.txt       # Dependensi pustaka Python
│   └── README.md              # Dokumentasi konsep & kontrol pemutar
└── pink_tulip_cluster/        # Proyek 3: Pink Tulip Cluster (Colored ASCII)
    ├── pink_tulip_art.py      # Engine 1:1 Colored ASCII Art (pygame-ce + numpy + PIL)
    ├── tulip_referensi.jpeg   # Gambar blueprint referensi utama
    ├── pink_tulip_cluster.png # Hasil render / screenshot resolusi 646x814
    ├── requirements.txt       # Dependensi (numpy, pygame-ce, pillow)
    └── README.md              # Dokumentasi teknis & panduan penggunaan
```

---

## 💻 Panduan Menjalankan Proyek

Setiap konsep proyek ditempatkan pada foldernya masing-masing secara modular. Untuk menjalankan salah satu proyek (contoh: `candle_flame`):

```bash
# Masuk ke direktori proyek yang diinginkan
cd candle_flame

# Pasang dependensi pustaka
pip install -r requirements.txt

# Jalankan simulasi visualizer
python candle.py
```

---

## ⚖️ Aturan & Ketentuan Penggunaan (Rules & Policy)

Seluruh karya dalam repositori ini dibagikan dengan semangat berbagi ilmu, riset, dan apresiasi seni komputasional. Dengan mengakses atau menggunakan repositori ini, Anda menyetujui ketentuan berikut:

> [!WARNING]
> **Ketentuan Hak Cipta & Orisinalitas:**
> - **Tidak Mengklaim Kepemilikan**: Dilarang mempublikasikan ulang (*repost*) kode sumber ini, baik sebagian maupun seluruhnya, sebagai karya pribadi Anda.
> - **Perlindungan Karya Seni**: Dilarang mengunggah ulang karya visual, video render, atau tangkapan layar dari repositori ini dengan mengklaimnya sebagai ciptaan sendiri.
> - **Penggunaan Non-Komersial**: Dilarang memperjualbelikan kode, aset, atau visual visualizer ini untuk kebutuhan komersial tanpa persetujuan tertulis dari pemilik karya.
> - **Batasan Kecerdasan Buatan**: Dilarang menggunakan materi atau kode dalam repositori ini untuk keperluan pelatihan (*training dataset*) model kecerdasan buatan tanpa izin.

---

## 📬 Kontak & Kolaborasi

Dikonsep dan dikembangkan oleh **Aidil** (`Ajetz_`).

Tertarik dengan visualisasi prosedural, ingin berdiskusi seputar matematika shader ASCII, atau berminat menjalin kolaborasi proyek seni komputasional? Silakan terhubung melalui media sosial:

📸 **Instagram**: [@aidildn_](https://www.instagram.com/aidildn_/)
