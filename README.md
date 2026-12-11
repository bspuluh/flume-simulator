# Simulator Aliran Flume

Aplikasi desktop untuk simulasi aliran saluran terbuka (flume) dengan berbagai
bangunan air: ambang lebar, ambang tajam, pintu sorong, pelimpah segiempat,
V-notch, dan Cipolletti. Versi aplikasi berjendela dari notebook Colab aslinya.

## Mengunduh versi Windows (.exe)

1. Buka tab **Actions** di repository GitHub ini.
2. Pilih run terbaru **"Build aplikasi Windows"** yang berstatus hijau (✓).
3. Di bagian **Artifacts**, unduh **SimulatorFlume-windows** (berupa .zip).
4. Ekstrak, lalu klik dua kali `SimulatorFlume.exe`.

Windows mungkin menampilkan peringatan SmartScreen karena aplikasinya belum
ditandatangani. Klik **More info → Run anyway**.

Setiap kali ada perubahan yang di-push ke branch `main`, `.exe` baru dibuat
otomatis. Build juga bisa dijalankan manual dari tab Actions → **Run workflow**.

## Menjalankan dari kode (Mac/Windows/Linux)

Butuh Python 3.10+ dengan Tkinter.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
.venv/bin/python flume_app.py               # Windows: .venv\Scripts\python
```
