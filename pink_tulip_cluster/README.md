# Pink Tulip Cluster - ASCII Art Short Video

Karya seni **colored ASCII art prosedural**, dirender *real-time* dengan NumPy + pygame-ce. Tidak ada gambar atau tekstur input eksternal: seluruh kelopak, batang, dan daun dihitung secara matematis sebagai medan 3D, lalu dipetakan ke karakter ASCII berpalet.

> [!NOTE]
> **AI Assistance Disclaimer**
> Proyek ini, termasuk formulasi matematika prosedural, algoritma shader visual, dan dokumentasinya, dikembangkan dengan bantuan alat kecerdasan buatan (*AI tools*).

---

## Konsep Visual

Satu rumpun (*cluster*) **5 tangkai tulip pink** dengan tinggi dan sudut kemiringan berbeda, tumbuh dari dasar frame, diapit 8 daun pita yang melengkung.

* **Kuncup**: cangkir (*goblet*) 6 kelopak cekung yang terbuka, dilihat dari sudut 32° sehingga rongga dalam (*throat*) ikut terlihat. Kelopak depan lebih tinggi dan membungkus mangkuk, kelopak belakang lebih rendah agar rongga plum gelap tetap terbaca, dengan rim lavender-pink pucat di tepinya dan pusat kuning-hijau di dasarnya.
* **Gradasi pink**: rongga plum gelap (`#3E142A`), magenta tua di bayangan (`#782A4C`), dusty mauve sebagai warna utama (`#B06482`), lalu lavender-pink pucat (`#D69EB8`) hingga rim paling terang (`#EECEDC`).
* **Batang**: ramping, memeluk kurva Bezier lembut; hijau zaitun gelap dengan tepi lumut yang terkena cahaya.
* **Daun**: panjang, meruncing, beriak lembut; hijau sage dingin (emerald/teal tua) agar kontras dengan batang.
* **Latar**: gelap pekat `#050507` dengan satu kolam cahaya lembut di belakang buket, ditambah *bloom* halus agar pink dan hijau tampak menyala.
* **Rekat dan rapi**: karakter dipilih dari ramp densitas `.-=+*#%@`, warnanya tetap per sel (TrueColor), bukan warna global.

### Model Pencahayaan

Satu *key light* arah atas-depan-kiri untuk seluruh frame:

| Komponen | Peran |
| :--- | :--- |
| `wrap_diffuse` | Difusi terbungkus: batas terang/gelap lembut, tanpa pita keras |
| `AMBIENT` 0.14 | Lantai bayangan konsisten di semua material |
| Spesular sempit | Satu kilau kecil, tidak menyebar jadi bercak putih |
| Rim (Fresnel) | Hanya di tepi atas kelopak, mengunci siluet |
| Ambient occlusion | Rongga dalam cangkir dan celah antar kelopak menggelap halus |
| `soft_clip` | Highlight melandai di atas 0.72, jadi tidak menumpuk jadi satu bidang `@` |

---

## Cara Menjalankan

```bash
cd pink_tulip_cluster
pip install -r requirements.txt
python pink_tulip_art.py
```

### Mode lain

```bash
python pink_tulip_art.py --save hasil.png      # Simpan satu frame resolusi tinggi (PNG)
python pink_tulip_art.py --terminal            # Cetak satu frame ANSI TrueColor 24-bit ke terminal
python pink_tulip_art.py --charset block       # Ramp karakter blok: ░▒▓█
python pink_tulip_art.py --cols 160 --rows 170 --font-size 10
```

### Tombol Kontrol Interaktif

| Tombol | Fungsi |
| :---: | :--- |
| **`[SPASI]`** | Jeda (*Pause*) atau lanjut animasi |
| **`[G]`** | Nyalakan/matikan lapisan *bloom glow* |
| **`[C]`** | Ganti ramp karakter (`classic` / `shader` / `block`) |
| **`[S]`** | Simpan tangkapan layar (*screenshot*) `.png` |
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
