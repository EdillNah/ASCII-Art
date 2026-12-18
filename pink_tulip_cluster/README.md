# Pink Tulip Cluster - Animated Colored ASCII Art

Aplikasi visualisasi **Animated Colored ASCII Art** beresolusi padat untuk buket 6 bunga tulip pink menggunakan `pygame-ce`, `numpy`, dan `Pillow`. Memanfaatkan gambar blueprint [`tulip_referensi.jpeg`](tulip_referensi.jpeg) dengan teknik *per-cell top-stroke sampling* sehingga tekstur karakter ASCII tetap tajam, padat, bebas *moiré*, dan bergoyang lembut ditiup angin.

> [!NOTE]
> **AI Assistance Disclaimer**
> Proyek ini, termasuk formulasi *sampling*, algoritma pemetaan material, dan dokumentasinya, dikembangkan dengan bantuan alat kecerdasan buatan (*AI tools*).

---

## Preview

![Pink Tulip Cluster Preview](pink_tulip_cluster.png)

---

## Fitur & Arsitektur Utama

* **Blueprint Sampling Anti-Moiré (`build_blueprint_grid`)**:
  * Memuat [`tulip_referensi.jpeg`](tulip_referensi.jpeg) (`1752×2336`) dengan *smoothing* ringan (`0.8 px`), lalu melakukan *sampling* `12×16` sub-piksel per sel untuk merata-ratakan `28%` piksel *stroke* teratas di setiap sel grid **`126 kolom × 114 baris`**.
  * Mempertahankan gradasi pencahayaan dan kontras asli referensi melalui kurva *S-curve*, penguatan saturasi (`1.36×` kelopak, `1.34×` daun/batang), serta batas *highlight* proporsional `[245, 192, 210]` agar kelopak terang tidak menjadi putih polos silau.
* **Klasifikasi Material & Charset Khusus**:
  * **Kelopak Bunga (`PETAL_CHARS`)**: ` .:+=*xS539HMGQ8B%#@` — memetakan bayangan *deep wine* hingga *pastel blush* lembut.
  * **Batang & Daun (`FOLIAGE_CHARS`)**: ` .:+x35SHMXW` — mempertahankan perbedaan antara *cool sage* pada daun dan *warm olive* pada batang.
* **Tampilan Tajam 1:1 & Performa Tinggi (`GlyphCache`)**:
  * Jendela *portrait* ringkas **`646 × 814`** (*resizable*), latar `#040406`, font `7px` Bold Consolas dengan `CELL_W=5`, `CELL_H=7` dan *blitting* integer `1:1` tanpa *rescaling* teks.
  * Sistem *caching* `(char, quantized_rgb) -> pygame.Surface` (kuantisasi per `4`) dengan `Surface.blits()`.
* **Animasi Organik**:
  * **Anchored Wind Sway**: pangkal ikatan batang (`row > 85%`) terjangkar diam (`weight = 0.0`), sementara bagian atas bergoyang lembut (`SWAY_AMP = 3.6 px`).
  * **Subtle Living Shimmer**: modulasi kecerahan tipis (`±5%`) dan pergeseran indeks karakter (`-1 / 0 / +1`) di area *highlight* kelopak.

---

## Cara Menjalankan

```bash
cd pink_tulip_cluster
pip install -r requirements.txt
python pink_tulip_art.py
```

### Opsi CLI

```bash
python pink_tulip_art.py --save pink_tulip_cluster.png   # Ekspor satu frame PNG (646x814)
python pink_tulip_art.py --ref tulip_referensi.jpeg       # Gunakan gambar referensi lain
python pink_tulip_art.py --font-size 7                    # Atur ukuran font (default: 7)
```

### Tombol Kontrol Interaktif

| Tombol | Fungsi |
| :---: | :--- |
| **`[SPASI]`** | Jeda (*Pause*) atau lanjut animasi |
| **`[G]`** | Nyalakan/matikan lapisan *glow* tipis opsional (default: `OFF`) |
| **`[S]`** | Simpan tangkapan layar (*screenshot*) ke `pink_tulip_cluster.png` |
| **`[ESC]`** / **`[Q]`** | Keluar dari aplikasi |

---

## Aturan & Ketentuan Penggunaan

- Harap tidak mengunggah ulang (*repost*) kode sumber ini sebagian besar maupun seluruhnya sebagai karya milik Anda sendiri.
- Harap tidak mempublikasikan ulang karya visual (video maupun gambar) sebagai ciptaan sendiri.
- Tidak diperkenankan menjual atau menggunakannya untuk kebutuhan komersial tanpa izin tertulis dari pembuat.
- Tidak diperkenankan memanfaatkan karya ini untuk pelatihan kecerdasan buatan (AI) tanpa persetujuan.

---

## Connect & Contact

Dibuat oleh **Aidil** (`Ajetz_`).

📸 **Instagram**: [@aidildn_](https://www.instagram.com/aidildn_/)
