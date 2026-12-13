# Pink Tulip Cluster - ASCII Art Short Video

Aplikasi pemutar video singkat prosedural **murni berbasis karakter ASCII (*ASCII Shader Architecture*)**.

> [!NOTE]
> **AI Assistance Disclaimer**
> Proyek ini, termasuk formulasi matematika prosedural, algoritma shader visual, dan dokumentasinya, dikembangkan dengan bantuan alat kecerdasan buatan (*AI tools*).

> [!IMPORTANT]
> **Status: Dalam Pengerjaan (*Work in Progress*)**
> Folder ini baru berisi dokumentasi konsep. Berkas engine (`tulip_cluster.py`) belum dibuat.

---

## Konsep & Alur Cerita Video Singkat

Variasi dari proyek [`pink_tulip`](../pink_tulip/). Bedanya: bukan satu tangkai tunggal, melainkan **satu rumpun (*cluster*) tulip pink dengan beberapa tangkai sekaligus** yang tumbuh dari satu titik tanah — kuncup utama di tengah, diapit tangkai-tangkai pendek di kiri dan kanan.

1. **Lapangan Malam yang Luas (`NIGHT MEADOW`, $t = 0.0\text{s} - 5.2\text{s}$)**:
   * Sudut pandang (*POV*) berdiri di tengah lapangan luas pada malam hari di bawah langit berbintang dan bulan besar.
   * Hamparan rumput bergoyang ditiup angin malam bersama ratusan bunga berbagai jenis (aster, lavender, *bellflower*, dan bunga bintang) yang tampak redup.
   * Di tengah lapangan tumbuh **satu rumpun tulip pink bertangkai banyak**, semuanya masih redup dan menyatu dengan malam.
2. **Mulai Bercahaya (`AWAKENING`, $t = 5.2\text{s} - 9.2\text{s}$)**:
   * Cahaya lembut mulai berdenyut dari kuncup utama, lalu merambat ke tangkai-tangkai lain satu per satu (*cascade*).
3. **Bercahaya Terang di Tengah Banyaknya Bunga (`PINK TULIP GLOW`, $t \ge 9.2\text{s}$)**:
   * Seluruh rumpun memancarkan cahaya terang, berdenyut bergantian (*staggered pulse*) antar tangkai sehingga terlihat hidup.
   * Gelombang cahaya lembut menerangi rumput sekitar dan menerbangkan serbuk sari bercahaya ke langit malam.

---

## Rencana Teknis (Belum Diimplementasikan)

| Aspek | Rencana |
| :--- | :--- |
| **Struktur** | Satu `tulip_obj` berisi daftar $N$ tangkai: `(x_base, tinggi, skala, fase_goyang, fase_denyut)` |
| **Denyut cahaya** | `glow_i = smoothstep(t, start_i, start_i + ramp)` — tiap tangkai punya `start_i` berbeda |
| **Kuncup** | Reuse formulasi 3-kelopak dari `pink_tulip`; ukuran kuncup utama ~1.3× kuncup samping |
| **Batang** | S-Curve per tangkai, `sway_i = A_i * sin(f_i * t + phi_i)` agar goyangan tak serempak |
| **Performa** | Semua tangkai digambar dalam satu jendela sempit yang sama; bloom tetap per 3 frame |

---

## Tampilan Pemutar Video Singkat

* **Bingkai Sinematik (*Letterbox*)** lengkap dengan **Progress Bar** berdurasi 24 detik.
* **Watermark Judul Luar & Atas**: `ASCII - Ajetz_`
* **Watermark Layar (Sudut Kiri Bawah)**: `@aidildn_ · 2026`

---

## Cara Menjalankan

```bash
cd pink_tulip_cluster
pip install -r requirements.txt
python tulip_cluster.py
```

### Tombol Kontrol Interaktif (direncanakan sama dengan `pink_tulip`)

| Tombol | Fungsi |
| :---: | :--- |
| **`[SPASI]`** | Jeda (*Pause*) atau Lanjut video |
| **`[R]`** | Mengulang video dari awal (*Restart*) |
| **`[S]`** | Mengambil tangkapan layar (*Screenshot*) ke format `.png` |
| **`[ESC]`** | Keluar dari aplikasi |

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
