# Planetary Incursion — Procedural Colored ASCII Art

Animasi sinematik **Colored ASCII Art 100% prosedural** bertema tabrakan dua planet (*Planetary Incursion & Voronoi Shatter*) menggunakan **`pygame-ce`** dan **`numpy`**. Tidak membutuhkan gambar eksternal maupun *asset* tambahan—kedua bola bumi, benua, lautan, lampu kota, atmosfer biru, hingga api benturan seluruhnya dibangkitkan langsung dari kode.

> [!NOTE]
> **AI Assistance Disclaimer**
> Proyek ini, termasuk generator planet prosedural, sistem partikel *Voronoi shatter*, dan dokumentasinya, dikembangkan dengan bantuan alat kecerdasan buatan (*AI tools*).

---

## Fitur Utama

* **100% Prosedural (Tanpa Gambar Eksternal)**:
  * Dua bola **Bumi** 3D dibangkitkan langsung di `numpy` memakai poligon benua geografis (Amerika, Eropa, Afrika, Asia, Australia, Greenland, Madagaskar, Jepang, Indonesia, dan kutub es Antartika/Arktik), lautan biru kobalt, gurun Sahara/Arabia/Outback, awan tipis, dan lampu kota emas di garis senja (*terminator*).
  * Lapisan api tabrakan (`impact_fire_layer`) disintesis secara prosedural tepat di garis temu kedua planet dengan transisi **0% lompatan posisi**.
* **Timeline Animasi 4 Fase (Loop 17 Detik)**:
  1. **Phase 1 — Slow Approach (`0.0s – 5.5s`)**: Planet 1 (kiri-atas) membesar perlahan (`0.84x → 1.0x`) dan Planet 2 (kanan-bawah) mengecil perlahan (`1.16x → 1.0x`) hingga saling bersentuhan.
  2. **Phase 2 — Building Pressure (`5.5s – 9.0s`)**: Api benturan *fade-in* (`0.4s`), garis temu memanas, retakan magma merambat masuk ke permukaan kedua planet, percikan bara terlontar, dan *camera shake* menguat.
  3. **Phase 3 — Chunk Shatter (`9.0s – 13.0s`)**: Hentakan ledakan + *flash* hangat memecah kedua planet menjadi **38 kepingan Voronoi** dan **175 serpihan halus**, disertai gelombang kejut tipis (`.` dan `:`) serta *fade-out* halus halo atmosfer.
  4. **Phase 4 — Drifting Debris (`13.0s – 17.0s`)**: Kepingan dan puing melambat (*space drag*), mengalami *cooling color decay* (kuning-putih → oranye → merah bara → abu-abu gelap) dan penurunan densitas karakter (`@ → # → x → .`) sebelum kembali ke ruang angkasa sunyi.
* **Efek Cahaya Tepi Tajam (Bukan Glow Blur) & Material-Aware Charset**:
  * **Daratan (`LAND_CHARS`)**: ` .:+xshWMH8#` untuk hutan hijau, gurun ochre/tan, dan es kutub.
  * **Lautan (`OCEAN_CHARS`)**: ` .:-~=+*x%` berwarna biru kobalt khas Bumi (*Blue Marble*).
  * **Cahaya Tepi Atmosfer (`ATMO_CHARS`)**: ` .:-=ox358B#@` berupa karakter cyan-putih tajam tepat di pinggir bola (`RIM_GLOW_ENABLED = False`, `BLOOM_ENABLED = False` secara default agar tidak buram; *bloom* api opsional tetap bisa di-toggle lewat `[B]`).
  * **Api (`FIRE_CHARS`)**: ` .:+*x%$#@` dan **Lampu Kota (`CITY_CHARS`)**: `*$#`.
* **Performa Halus (`QuantizedGlyphCache`)**:
  * Jendela *landscape* **`1280 × 720`** (grid **`160 × 75`** karakter, font `10px` Bold Consolas), *caching* glyph terkuantisasi (`r/g/b // 12`), dan `Surface.blits()`.

---

## Cara Menjalankan

```bash
cd incursion
pip install -r requirements.txt
python incursion_ascii.py
```

### Opsi CLI

```bash
python incursion_ascii.py --save-times 0.4,5.4,7.5,9.5,14.0
```

### Tombol Kontrol Interaktif

| Tombol | Fungsi |
| :---: | :--- |
| **`[SPACE]`** | Jeda (*Pause*) atau lanjutkan animasi |
| **`[R]`** | Ulang animasi dari `0.0s` |
| **`[B]`** | Nyalakan / matikan efek *Bloom* |
| **`[S]`** | Simpan tangkapan layar PNG (`incursion_<waktu>s.png`) |
| **`[ESC]`** | Keluar dari aplikasi |

---

## Parameter Tuning Utama

Semua parameter mudah diubah di bagian atas [incursion_ascii.py](incursion_ascii.py):

| Parameter | Default | Fungsi |
| :--- | :---: | :--- |
| `P1_CENTER_LONLAT` / `P2_CENTER_LONLAT` | `(-32, 18)` / `(58, 8)` | Sudut pandang benua Bumi masing-masing planet |
| `ATMO_THICKNESS` / `CLOUD_AMOUNT` | `0.085` / `0.24` | Ketebalan cahaya tepi ASCII & kepekatan awan tipis |
| `LAND_BOOST` / `SHADOW_THRESHOLD` | `1.18` / `14` | Kontras daratan & ketegasan sisi malam |
| `P1_START_SCALE` / `P2_START_SCALE` | `0.84` / `1.16` | Skala awal kedua planet pada Fase 1 |
| `CHUNK_COUNT` / `FINE_DEBRIS_COUNT` | `38` / `175` | Jumlah bongkahan Voronoi & partikel serpihan |
| `BLOOM_ENABLED` / `RIM_GLOW_ENABLED` | `False` / `False` | Default tajam tanpa glow blur (tekan `[B]` untuk bloom api) |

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
