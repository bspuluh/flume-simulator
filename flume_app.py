"""
Simulator Aliran Flume - aplikasi desktop.

Versi aplikasi berjendela dari notebook Colab "Untitled3.ipynb".
Rumus hidraulika dipertahankan sama dengan notebook; perbedaannya:
  - kedalaman normal dicari dengan metode biseksi (tanpa scipy),
  - animasi berjalan langsung (real-time), tidak di-render dulu ke HTML.
"""

import time
import tkinter as tk
from tkinter import ttk

import numpy as np
import matplotlib

matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Polygon, Rectangle

FRAME_MS = 33      # target ~30 frame per detik
G = 9.81
L = 10.0           # Panjang flume (m)
X_BANGUNAN = 5.0   # Posisi bangunan (m)
N = 300

JENIS_BANGUNAN = [
    "Tanpa Bangunan",
    "Ambang Lebar (Broad-Crested)",
    "Ambang Tajam (Sharp-Crested)",
    "Pintu Sorong (Sluice Gate)",
    "Pelimpah Segiempat (Contracted)",
    "Pelimpah Segitiga (V-Notch)",
    "Pelimpah Trapesium (Cipolletti)",
]
PELIMPAH_TIPIS = [
    "Ambang Tajam (Sharp-Crested)",
    "Pelimpah Segiempat (Contracted)",
    "Pelimpah Segitiga (V-Notch)",
    "Pelimpah Trapesium (Cipolletti)",
]


# ----------------------------------------------------------------------------
# HIDRAULIKA
# ----------------------------------------------------------------------------
def hitung_kedalaman_normal(Q, b, S0, n):
    """Kedalaman normal dari persamaan Manning (saluran persegi), metode biseksi."""
    def debit_manning(y):
        A = b * y
        R = A / (b + 2 * y)
        return (1.0 / n) * A * R ** (2 / 3) * np.sqrt(S0)

    lo, hi = 1e-6, 1.0
    while debit_manning(hi) < Q and hi < 1e4:
        hi *= 2
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if debit_manning(mid) < Q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def profil_gvf(x_arr, y_start, Q, b, S0, n, arah="hulu"):
    y_arr = np.zeros_like(x_arr)
    y_arr[0] = y_start
    dx = abs(x_arr[1] - x_arr[0])

    for i in range(len(x_arr) - 1):
        y = max(y_arr[i], 0.005)
        A = b * y
        R = A / (b + 2 * y)
        V = Q / A
        Sf = (n * V / R ** (2 / 3)) ** 2
        Fr2 = V ** 2 / (G * y)

        denom = 1.0 - Fr2
        if abs(denom) < 0.05:
            denom = 0.05 * np.sign(denom) if denom != 0 else 0.05

        dydx = (S0 - Sf) / denom
        y_next = y - dydx * dx if arah == "hulu" else y + dydx * dx
        y_arr[i + 1] = max(y_next, 0.005)
    return y_arr


def hitung_aliran(p):
    """Menghitung seluruh profil aliran dari parameter p (dict)."""
    jenis = p["jenis"]
    Q, b, S0, n = p["Q"], p["b"], p["S0"], p["n"]
    P, a, sudut = p["P"], p["a"], p["sudut"]
    bw = min(p["bw"], b)

    x_hulu = np.linspace(X_BANGUNAN, 0, N // 2)
    x_hilir = np.linspace(X_BANGUNAN, L, N // 2)

    yn = hitung_kedalaman_normal(Q, b, S0, n)
    yc = ((Q / b) ** 2 / G) ** (1 / 3)

    if jenis == "Tanpa Bangunan":
        y1, y2 = yn, yn
        info = "Aliran Seragam (Uniform Flow)"
    elif jenis == "Ambang Lebar (Broad-Crested)":
        Cd = 0.85
        H = (Q / (Cd * b * (2 / 3) * np.sqrt((2 / 3) * G))) ** (2 / 3)
        y1 = max(P + H, yn)
        y2 = 0.4 * yc
        info = f"H = {H:.3f} m"
    elif jenis == "Ambang Tajam (Sharp-Crested)":
        Cd = 0.62
        H = (Q / ((2 / 3) * Cd * np.sqrt(2 * G) * b)) ** (2 / 3)
        y1 = max(P + H, yn)
        y2 = 0.35 * yc
        info = f"H = {H:.3f} m"
    elif jenis == "Pintu Sorong (Sluice Gate)":
        Cc = 0.61
        a = min(a, 0.5)
        y2 = Cc * a
        y1_calc = (Q / (Cc * a * b)) ** 2 / (2 * G)
        y1 = max(y1_calc, y2 + 0.05)
        info = f"Bukaan a = {a:.2f} m | y2 = {y2:.3f} m"
    elif jenis == "Pelimpah Segiempat (Contracted)":
        Cd = 0.62
        H = (Q / ((2 / 3) * Cd * np.sqrt(2 * G) * bw)) ** (2 / 3)
        y1 = max(P + H, yn)
        y2 = 0.35 * yc
        info = f"bw = {bw:.2f} m | H = {H:.3f} m"
    elif jenis == "Pelimpah Segitiga (V-Notch)":
        Cd = 0.58
        theta = np.radians(sudut)
        H = (Q / ((8 / 15) * Cd * np.sqrt(2 * G) * np.tan(theta / 2))) ** (2 / 5)
        y1 = max(P + H, yn)
        y2 = 0.3 * yc
        info = f"Sudut = {sudut}° | H = {H:.3f} m"
    else:  # Cipolletti
        H = (Q / (1.859 * bw)) ** (2 / 3)
        y1 = max(P + H, yn)
        y2 = 0.35 * yc
        info = f"bw = {bw:.2f} m | H = {H:.3f} m"

    jump_x = None
    if jenis == "Tanpa Bangunan":
        y_hulu = np.full_like(x_hulu, yn)
        y_hilir = np.full_like(x_hilir, yn)
    else:
        y_hulu = profil_gvf(x_hulu, y1, Q, b, S0, n, arah="hulu")
        y_hilir = profil_gvf(x_hilir, y2, Q, b, S0, n, arah="hilir")

        for i in range(len(y_hilir)):
            y_sup = y_hilir[i]
            if y_sup < yc:
                Fr_sup = (Q / (b * y_sup)) / np.sqrt(G * y_sup)
                y_seq = 0.5 * y_sup * (-1 + np.sqrt(1 + 8 * Fr_sup ** 2))
                if y_seq >= yn:
                    y_hilir[i:] = yn
                    jump_x = x_hilir[i]
                    info += f" | Hydraulic Jump di x={jump_x:.2f} m"
                    break

    x_full = np.concatenate([x_hulu[::-1], x_hilir])
    y_full = np.concatenate([y_hulu[::-1], y_hilir])
    z_dasar = (L - x_full) * S0

    return {
        "x": x_full,
        "y": y_full,
        "z_dasar": z_dasar,
        "z_air": z_dasar + y_full,
        "z_bangunan": (L - X_BANGUNAN) * S0,
        "V": Q / (b * y_full),
        "yn": yn,
        "yc": yc,
        "y1": y1,
        "bw": bw,
        "jump_x": jump_x,
        "info": info,
    }


# ----------------------------------------------------------------------------
# APLIKASI
# ----------------------------------------------------------------------------
class SliderBaris:
    """Satu baris kontrol: label, slider, dan nilai."""

    def __init__(self, parent, row, teks, dari, ke, step, nilai, fmt, on_change):
        self.step, self.fmt, self.on_change = step, fmt, on_change
        self.var = tk.DoubleVar(value=nilai)
        self._terakhir = nilai
        self.label = ttk.Label(parent, text=teks)
        self.scale = ttk.Scale(parent, from_=dari, to=ke, variable=self.var,
                               command=self._geser, length=210)
        self.nilai = ttk.Label(parent, width=7, anchor="e")
        self.widgets = (self.label, self.scale, self.nilai)
        self.label.grid(row=row, column=0, sticky="w", pady=3)
        self.scale.grid(row=row, column=1, sticky="ew", padx=6)
        self.nilai.grid(row=row, column=2, sticky="e")
        self._tampilkan()

    def _geser(self, _=None):
        lo = float(self.scale.cget("from"))
        v = round(lo + round((self.var.get() - lo) / self.step) * self.step, 6)
        self.var.set(v)
        # hitung ulang hanya bila nilainya benar-benar pindah ke langkah berikutnya
        if v != getattr(self, "_terakhir", None):
            self._terakhir = v
            self._tampilkan()
            self.on_change()

    def _tampilkan(self):
        self.nilai.config(text=format(self.get(), self.fmt))

    def get(self):
        return self.var.get()

    def set_max(self, ke):
        self.scale.config(to=ke)
        if self.get() > ke:
            self.var.set(ke)
            self._tampilkan()

    def tampil(self, ya):
        for w in self.widgets:
            if ya:
                w.grid()
            else:
                w.grid_remove()


class FlumeApp:
    def __init__(self, root):
        self.root = root
        root.title("Simulator Aliran Flume")
        root.geometry("1400x640")
        root.minsize(1000, 520)

        self._after_id = None
        self.frame_no = 0
        self.berjalan = True

        # --- Panel kontrol ---
        panel = ttk.Frame(root, padding=12)
        panel.pack(side="left", fill="y")
        panel.columnconfigure(1, weight=1)

        ttk.Label(panel, text="Parameter Simulasi",
                  font=("TkDefaultFont", 13, "bold")).grid(row=0, column=0, columnspan=3,
                                                           sticky="w", pady=(0, 8))
        ttk.Label(panel, text="Jenis Bangunan").grid(row=1, column=0, sticky="w")
        self.jenis = tk.StringVar(value="Pelimpah Segiempat (Contracted)")
        cb = ttk.Combobox(panel, textvariable=self.jenis, values=JENIS_BANGUNAN,
                          state="readonly", width=30)
        cb.grid(row=1, column=1, columnspan=2, sticky="ew", padx=6, pady=3)
        cb.bind("<<ComboboxSelected>>", lambda e: self.parameter_berubah())

        ch = self.parameter_berubah
        self.s_Q = SliderBaris(panel, 2, "Debit Q (m³/s)", 0.005, 0.25, 0.005, 0.045, ".3f", ch)
        self.s_b = SliderBaris(panel, 3, "Lebar Flume (m)", 0.20, 1.50, 0.05, 0.50, ".2f", ch)
        self.s_S0 = SliderBaris(panel, 4, "Kemiringan Dasar S0", 0.0005, 0.015, 0.0005, 0.002, ".4f", ch)
        self.s_n = SliderBaris(panel, 5, "Kekasaran Manning n", 0.009, 0.030, 0.001, 0.012, ".3f", ch)
        self.s_P = SliderBaris(panel, 6, "Tinggi Ambang P (m)", 0.05, 0.40, 0.01, 0.15, ".2f", ch)
        self.s_a = SliderBaris(panel, 7, "Bukaan Pintu a (m)", 0.02, 0.25, 0.01, 0.06, ".2f", ch)
        self.s_bw = SliderBaris(panel, 8, "Lebar Pelimpah bw (m)", 0.10, 1.00, 0.02, 0.30, ".2f", ch)
        self.s_sudut = SliderBaris(panel, 9, "Sudut V-Notch (°)", 30, 120, 15, 90, ".0f", ch)

        ttk.Separator(panel).grid(row=10, column=0, columnspan=3, sticky="ew", pady=10)
        self.tombol = ttk.Button(panel, text="⏸  Jeda", command=self.toggle_jalan)
        self.tombol.grid(row=11, column=0, columnspan=3, sticky="ew")

        ttk.Label(panel, text="Hasil Perhitungan",
                  font=("TkDefaultFont", 11, "bold")).grid(row=12, column=0, columnspan=3,
                                                           sticky="w", pady=(14, 4))
        self.hasil = ttk.Label(panel, justify="left", wraplength=380)
        self.hasil.grid(row=13, column=0, columnspan=3, sticky="w")

        # --- Area grafik ---
        self.fig = Figure(figsize=(13, 4.8), dpi=100, layout="constrained")
        gs = self.fig.add_gridspec(1, 2, width_ratios=[3.2, 1])
        self.ax1 = self.fig.add_subplot(gs[0])
        self.ax2 = self.fig.add_subplot(gs[1])
        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(side="right", fill="both", expand=True)

        # Blitting: bagian statis grafik disimpan sebagai gambar latar setiap kali
        # grafik digambar penuh; tiap frame animasi hanya air dan partikel yang
        # digambar ulang di atas latar itu.
        self.latar = None
        self.canvas.mpl_connect("draw_event", self._simpan_latar)

        self.atur_visibilitas()
        self.bangun_ulang()
        self.root.after(FRAME_MS, self._tick)

    # --- Interaksi ---
    def parameter_berubah(self):
        self.atur_visibilitas()
        # gabungkan gerakan slider yang sangat rapat menjadi satu perhitungan ulang
        if self._after_id:
            self.root.after_cancel(self._after_id)
        self._after_id = self.root.after(30, self.bangun_ulang)

    def atur_visibilitas(self):
        jenis = self.jenis.get()
        self.s_bw.set_max(self.s_b.get())
        self.s_P.tampil(jenis in PELIMPAH_TIPIS or jenis == "Ambang Lebar (Broad-Crested)")
        self.s_a.tampil(jenis == "Pintu Sorong (Sluice Gate)")
        self.s_bw.tampil(jenis in ["Pelimpah Segiempat (Contracted)",
                                   "Pelimpah Trapesium (Cipolletti)"])
        self.s_sudut.tampil(jenis == "Pelimpah Segitiga (V-Notch)")

    def toggle_jalan(self):
        self.berjalan = not self.berjalan
        self.tombol.config(text="⏸  Jeda" if self.berjalan else "▶  Jalankan")

    def parameter(self):
        return {
            "jenis": self.jenis.get(),
            "Q": self.s_Q.get(), "b": self.s_b.get(), "S0": self.s_S0.get(),
            "n": self.s_n.get(), "P": self.s_P.get(), "a": self.s_a.get(),
            "bw": self.s_bw.get(), "sudut": int(round(self.s_sudut.get())),
        }

    # --- Gambar ---
    def bangun_ulang(self):
        self._after_id = None
        p = self.parameter()
        self.p = p
        s = self.s = hitung_aliran(p)
        jenis = p["jenis"]
        x, zd = s["x"], s["z_dasar"]
        zb = s["z_bangunan"]

        # Plot 1: tampak samping
        ax = self.ax1
        ax.clear()
        ax.plot(x, zd, "k-", linewidth=3, label="Dasar Flume")
        ax.plot(x, zd + s["yn"], "g--", linewidth=1.1, label=f"Normal (yn={s['yn']:.2f} m)")
        ax.plot(x, zd + s["yc"], "r:", linewidth=1.3, label=f"Kritis (yc={s['yc']:.2f} m)")

        # Bangunan ikut "animated" agar digambar ulang di atas air pada tiap frame
        self.bangunan = []
        if jenis == "Ambang Lebar (Broad-Crested)":
            self.bangunan.append(ax.add_patch(Rectangle(
                (X_BANGUNAN - 0.25, zb), 0.5, p["P"], color="dimgray", zorder=5, animated=True)))
        elif jenis in PELIMPAH_TIPIS:
            self.bangunan += ax.plot([X_BANGUNAN, X_BANGUNAN], [zb, zb + p["P"]], color="dimgray",
                                     linewidth=5, zorder=5, animated=True)
        elif jenis == "Pintu Sorong (Sluice Gate)":
            self.bangunan += ax.plot([X_BANGUNAN, X_BANGUNAN], [zb + p["a"], max(s["z_air"]) + 0.15],
                                     color="darkred", linewidth=6, zorder=5, animated=True)

        ax.set_title(f"{jenis}\n{s['info']}", fontsize=10, fontweight="bold")
        ax.set_xlabel("Panjang Flume (m)")
        ax.set_ylabel("Elevasi (m)")
        ax.set_xlim(0, L)
        ax.set_ylim(0, max(max(s["z_air"]), zb + p["P"]) + 0.15)
        ax.legend(loc="upper right", fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)

        self.poly_air = Polygon(np.zeros((2, 2)), closed=True, color="deepskyblue",
                                alpha=0.5, zorder=2, animated=True)
        ax.add_patch(self.poly_air)
        self.line_air, = ax.plot([], [], "b-", linewidth=2, zorder=3, animated=True)

        rng = np.random.default_rng(42)
        self.px = rng.uniform(0, L, 80)
        self.py_ratio = rng.uniform(0.15, 0.88, 80)
        self.rng = rng
        self.scat = ax.scatter([], [], color="white", edgecolors="navy", s=22,
                               alpha=0.85, zorder=4, animated=True)

        self.gambar_penampang()

        teks = (f"Kedalaman normal yn = {s['yn']:.3f} m\n"
                f"Kedalaman kritis yc = {s['yc']:.3f} m\n"
                f"Kedalaman hulu y1 = {s['y1']:.3f} m\n"
                f"{s['info']}")
        self.hasil.config(text=teks)

        self.langkah()
        self.canvas.draw_idle()

    def gambar_penampang(self):
        p, s = self.p, self.s
        jenis, b, P, bw = p["jenis"], p["b"], p["P"], s["bw"]
        ax = self.ax2
        ax.clear()
        y_max = max(s["y1"], P + 0.2, 0.5)
        ax.set_xlim(0, b)
        ax.set_ylim(0, y_max)
        ax.set_title("Penampang Hulu", fontsize=10, fontweight="bold")
        ax.set_xlabel("Lebar (m)")
        ax.set_ylabel("Tinggi (m)")
        ax.fill_between([0, b], 0, s["y1"], color="deepskyblue", alpha=0.4)

        if jenis in ["Ambang Lebar (Broad-Crested)", "Ambang Tajam (Sharp-Crested)"]:
            ax.add_patch(Rectangle((0, 0), b, P, color="dimgray"))
        elif jenis == "Pintu Sorong (Sluice Gate)":
            ax.add_patch(Rectangle((0, p["a"]), b, y_max - p["a"], color="darkred"))
        elif jenis == "Pelimpah Segiempat (Contracted)":
            sisi = (b - bw) / 2
            ax.add_patch(Rectangle((0, 0), b, P, color="dimgray"))
            ax.add_patch(Rectangle((0, P), sisi, y_max, color="dimgray"))
            ax.add_patch(Rectangle((b - sisi, P), sisi, y_max, color="dimgray"))
        elif jenis == "Pelimpah Segitiga (V-Notch)":
            ax.add_patch(Rectangle((0, 0), b, P, color="dimgray"))
            tengah = b / 2
            atas = (y_max - P) * np.tan(np.radians(p["sudut"] / 2))
            ax.fill([0, tengah, tengah - atas, 0], [P, P, y_max, y_max], color="dimgray")
            ax.fill([b, tengah, tengah + atas, b], [P, P, y_max, y_max], color="dimgray")
        elif jenis == "Pelimpah Trapesium (Cipolletti)":
            ax.add_patch(Rectangle((0, 0), b, P, color="dimgray"))
            bawah = (b - bw) / 2
            atas = max(0, bawah - 0.25 * (y_max - P))
            ax.fill([0, bawah, atas, 0], [P, P, y_max, y_max], color="dimgray")
            ax.fill([b, b - bawah, b - atas, b], [P, P, y_max, y_max], color="dimgray")
        ax.grid(True, linestyle=":", alpha=0.5)

    # --- Animasi ---
    def _simpan_latar(self, _event):
        self.latar = self.canvas.copy_from_bbox(self.fig.bbox)
        self._gambar_bergerak()

    def _gambar_bergerak(self):
        for artist in (self.poly_air, self.line_air, self.scat, *self.bangunan):
            self.ax1.draw_artist(artist)

    def _tick(self):
        mulai = time.perf_counter()
        if self.berjalan and self.latar is not None:
            self.langkah()
            self.canvas.restore_region(self.latar)
            self._gambar_bergerak()
            self.canvas.blit(self.fig.bbox)
        lama_ms = (time.perf_counter() - mulai) * 1000
        self.root.after(max(1, int(FRAME_MS - lama_ms)), self._tick)

    def langkah(self):
        """Maju satu frame: geser riak permukaan dan partikel."""
        s, p = self.s, self.p
        self.frame_no += 1
        x, zd = s["x"], s["z_dasar"]

        # 1. Riak permukaan bergerak ke hilir
        fase = self.frame_no * 0.35
        riak = 0.004 * np.sin(8.0 * x - fase) + 0.002 * np.cos(15.0 * x - 1.5 * fase)
        if s["jump_x"] is not None:
            riak = riak + 0.018 * np.exp(-((x - s["jump_x"]) / 0.25) ** 2) * np.sin(25 * x - 3 * fase)
        z_air = s["z_air"] + riak

        self.line_air.set_data(x, z_air)
        self.poly_air.set_xy(np.column_stack([np.concatenate([x, x[::-1]]),
                                              np.concatenate([z_air, zd[::-1]])]))

        # 2. Partikel mengikuti kecepatan lokal V(x)
        dt = 0.06
        self.px = self.px + np.interp(self.px, x, s["V"]) * dt
        keluar = self.px > L
        self.px[keluar] = self.rng.uniform(0, 0.2, keluar.sum())

        zd_p = np.interp(self.px, x, zd)
        y_p = np.interp(self.px, x, s["y"])
        pz = zd_p + self.py_ratio * y_p

        dekat = np.abs(self.px - X_BANGUNAN) < 0.35
        if p["jenis"] == "Pintu Sorong (Sluice Gate)":
            pz = np.where(dekat, np.minimum(pz, zd_p + p["a"] * 0.9), pz)
        elif p["jenis"] != "Tanpa Bangunan":
            pz = np.where(dekat, np.maximum(pz, zd_p + p["P"] + 0.015), pz)

        self.scat.set_offsets(np.c_[self.px, pz])


def main():
    root = tk.Tk()
    FlumeApp(root)
    root.protocol("WM_DELETE_WINDOW", root.quit)
    root.mainloop()
    root.destroy()


if __name__ == "__main__":
    main()
