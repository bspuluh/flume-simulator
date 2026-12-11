# Simulator Aliran Flume

Aplikasi desktop untuk simulasi aliran saluran terbuka (flume) dengan berbagai
bangunan air: ambang lebar, ambang tajam, pintu sorong, pelimpah segiempat,
V-notch, dan Cipolletti. Versi aplikasi berjendela dari notebook Colab aslinya.

## Mengunduh versi Windows (.exe)

1. Buka tab **Actions** di repository GitHub ini.
2. Pilih run terbaru **"Build aplikasi Windows & Mac"** yang berstatus hijau (✓).
3. Di bagian **Artifacts**, unduh **SimulatorFlume-windows** (berupa .zip).
4. Ekstrak, lalu klik dua kali `SimulatorFlume.exe`.

Windows mungkin menampilkan peringatan SmartScreen karena aplikasinya belum
ditandatangani. Klik **More info → Run anyway**.

Setiap kali ada perubahan yang di-push ke branch `main`, `.exe` baru dibuat
otomatis. Build juga bisa dijalankan manual dari tab Actions → **Run workflow**.

## Unduh versi Mac (chip Apple M1 ke atas)

1. Login ke GitHub, buka tab **Actions**, lalu klik run **Build aplikasi Windows & Mac** terbaru yang hijau.
2. Di bagian **Artifacts**, unduh **SimulatorFlume-mac**. Hasilnya `SimulatorFlume-mac.zip` di folder Downloads.
3. Klik dua kali zip itu sampai muncul `SimulatorFlume-mac.zip` (zip di dalam zip), lalu klik dua kali lagi.
   Akan muncul **SimulatorFlume.app**. Seret ke folder **Applications**.
4. Aplikasi belum ditandatangani Apple, jadi jalankan perintah ini sekali di Terminal:

   ```bash
   xattr -cr /Applications/SimulatorFlume.app
   ```
5. Buka SimulatorFlume dari Launchpad atau folder Applications.

## Menjalankan dari kode (Mac/Windows/Linux)

Butuh Python 3.10+ dengan Tkinter.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
.venv/bin/python flume_app.py               # Windows: .venv\Scripts\python
```
