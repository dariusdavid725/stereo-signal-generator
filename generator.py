import math
import time
import tkinter as tk
from tkinter import messagebox, ttk

import numpy as np
import sounddevice as sd

BG = "#0b111c"
PANEL = "#151f2f"
INK = "#edf4ff"
DIM = "#a6b8cf"
EDGE = "#293b51"
ACC = "#62ebbc"
COLORS = ["#ffce57", "#54d9ff"]
WAVES = ["Sine", "Square", "Triangle", "Sawtooth"]
PRESETS = {
    "Oscilloscope": (1000, 500, 0),
    "XY Circle": (1000, 1000, 90),
    "In Phase": (1000, 1000, 0),
    "Opposite Phase": (1000, 1000, 180),
    "Figure Eight": (500, 1000, 0),
    "2:3 Ratio": (600, 900, 0),
}


def wave(x, w):
    if w == 0:
        return np.sin(2 * np.pi * x)
    t = x % 1
    if w == 1:
        return np.where(t < 0.5, 1.0, -1.0)
    if w == 2:
        return 1 - 4 * np.abs((t + 0.25) % 1 - 0.5)
    return 2 * t - 1


class Engine:
    def __init__(self):
        self.rate = 48000
        self.config = None
        self.pos = [0.0, 0.0]
        self.previous = None
        self.mute = False
        self.xruns = 0
        self.frames = 0
        self.block_key = None

    def callback(self, out, n, clock, status):
        # Read controls once per block so the two channels change together.
        if status:
            self.xruns += 1
        config = self.config
        muted = self.mute
        if self.block_key != (self.rate, n):
            self.block_time = np.arange(n) / self.rate
            self.fade = np.linspace(0, 1, min(n, int(0.005 * self.rate)))
            self.block_key = self.rate, n
        k = self.block_time
        for i, (f, a, p, w) in enumerate(config):
            start = self.pos[i]
            # Retune on a common sample clock. Editing A must not reset B.
            if self.previous and f != self.previous[i][0]:
                start = (self.frames * f / self.rate) % 1
            y = wave(start + k * f + p / 360, w) * a
            if muted:
                y *= 0
            # Crossfade edits and ramp the output on start and stop.
            if muted or self.previous is None or config[i] != self.previous[i]:
                m = len(self.fade)
                if self.previous:
                    of, oa, op, ow = self.previous[i]
                    old = wave(self.pos[i] + k[:m] * of + op / 360, ow) * oa
                else:
                    old = 0
                y[:m] = old + (y[:m] - old) * self.fade
            out[:, i] = y
            self.pos[i] = (start + n * f / self.rate) % 1
        self.frames += n
        self.previous = config
        if muted:
            raise sd.CallbackStop


def label(parent, text, size=10, color=INK, bold=False, **kw):
    return tk.Label(
        parent,
        text=text,
        font=("Segoe UI", size, "bold" if bold else "normal"),
        fg=color,
        bg=parent["bg"],
        **kw,
    )


def bar(parent, bg=None):
    return tk.Frame(parent, bg=bg or parent["bg"])


def button(parent, title, cmd, bg=EDGE, fg=INK):
    return tk.Button(
        parent,
        text=title,
        command=cmd,
        bg=bg,
        fg=fg,
        activebackground="#425772",
        activeforeground="white",
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        bd=0,
        padx=12,
        pady=7,
        cursor="hand2",
        highlightthickness=0,
    )


class Channel:
    def __init__(self, parent, i, app):
        self.app = app
        self.color = c = COLORS[i]
        panel = bar(parent, PANEL)
        panel.grid(row=0, column=i, sticky="nsew", padx=(0, 6) if i == 0 else (6, 0))
        tk.Frame(panel, bg=c, height=3).pack(fill="x")
        body = bar(panel)
        body.pack(fill="both", expand=True, padx=16, pady=12)
        top = bar(body)
        top.pack(fill="x")
        label(top, ["A   /   LEFT  ·  X", "B   /   RIGHT  ·  Y"][i], 11, c, True).pack(
            side="left"
        )
        self.enabled = True
        self.on = button(top, "ON", self.toggle, c, BG)
        self.on.pack(side="right")
        self.shape = ttk.Combobox(
            body, values=WAVES, state="readonly", font=("Segoe UI", 11)
        )
        self.shape.current(0)
        self.shape.pack(fill="x", pady=(10, 6))
        self.shape.bind("<<ComboboxSelected>>", lambda e: app.update())
        self.rows = []
        for j, (name, lo, hi, unit, default) in enumerate(
            [
                ("Frequency", 20, 10000, "Hz", 1000 if not i else 500),
                ("Amplitude", 0, 100, "%", 10),
                ("Phase", -180, 180, "°", 0),
            ]
        ):
            line = bar(body)
            line.pack(fill="x", pady=(5, 0))
            label(line, name, 10, DIM).pack(side="left")
            label(line, unit, 10, c, True, width=3).pack(side="right")
            entry = tk.Entry(
                line,
                bg=BG,
                fg=c,
                insertbackground=c,
                font=("Consolas", 12, "bold"),
                justify="right",
                width=10,
                bd=0,
                highlightthickness=1,
                highlightbackground=EDGE,
                highlightcolor=c,
            )
            entry.pack(side="right", ipady=3)
            slider = tk.Scale(
                body,
                orient="horizontal",
                from_=math.log10(lo) if j == 0 else lo,
                to=math.log10(hi) if j == 0 else hi,
                resolution=0.0001 if j == 0 else 0.1 if j == 1 else 1,
                showvalue=False,
                bg=PANEL,
                troughcolor=EDGE,
                activebackground=c,
                sliderrelief="flat",
                sliderlength=16,
                width=11,
                highlightthickness=0,
                bd=0,
            )
            slider.pack(fill="x", pady=(4, 2))
            self.rows.append([entry, slider, lo, hi, default])
            self.set(j, default)
            slider.config(command=lambda val, j=j: self.slide(j, float(val)))
            entry.bind("<Return>", lambda e, j=j: self.commit(j))
            entry.bind("<FocusOut>", lambda e, j=j: self.commit(j))

    def set(self, j, value):
        e, s, lo, hi, _ = self.rows[j]
        v = round(max(lo, min(hi, value)), 2)
        self.rows[j][-1] = v
        e.delete(0, "end")
        e.insert(0, f"{v:g}")
        s.set(math.log10(v) if not j else v)

    def slide(self, j, v):
        if abs(v - self.rows[j][1].get()) > 1e-6:
            return
        old = self.rows[j][-1]
        if abs(v - (math.log10(old) if not j else old)) < 0.00006:
            return
        self.set(j, round(10**v) if j == 0 else v)
        self.app.update()

    def commit(self, j):
        e, _, lo, hi, old = self.rows[j]
        try:
            v = float(e.get().replace(",", "."))
            if not lo <= v <= hi:
                raise ValueError
        except ValueError:
            v = old
            self.app.note.config(text=f"Allowed range {lo} … {hi}", fg=COLORS[0])
        self.set(j, v)
        self.app.update()

    def toggle(self):
        self.enabled = not self.enabled
        self.on.config(
            text="ON" if self.enabled else "MUTED",
            bg=self.color if self.enabled else EDGE,
            fg=BG if self.enabled else DIM,
        )
        self.app.update()

    def read(self):
        f, a, p = [r[-1] for r in self.rows]
        return f, a / 100 if self.enabled else 0, p, self.shape.current()


class App:
    def __init__(self, r):
        self.r = r
        self.engine = Engine()
        self.stream = None
        self.devices = []
        r.title("Stereo Signal Generator")
        r.configure(bg=BG)
        r.minsize(820, 680)
        r.geometry("960x740")
        from pathlib import Path

        r.iconbitmap(str(Path(__file__).with_name("signal.ico")))
        r.protocol("WM_DELETE_WINDOW", self.close)
        r.bind("<Escape>", lambda e: self.stop())
        st = ttk.Style()
        st.theme_use("clam")
        st.configure(
            "TCombobox", padding=5, arrowsize=14, arrowcolor=INK, bordercolor=EDGE
        )
        st.map(
            "TCombobox",
            fieldbackground=[("readonly", BG)],
            foreground=[("readonly", INK)],
            background=[("readonly", EDGE)],
            selectbackground=[("readonly", BG)],
            selectforeground=[("readonly", INK)],
        )
        root = bar(r)
        root.pack(fill="both", expand=True, padx=22, pady=14)
        top = bar(root)
        top.pack(fill="x")
        label(top, "Stereo Signal Generator", 20, INK, True).pack(side="left")
        label(top, "DUAL CHANNEL", 9, ACC, True).pack(side="left", padx=20)
        self.status = label(top, "●  STOPPED", 11, DIM, True)
        self.status.pack(side="right")
        bottom = bar(root)
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        self.startbtn = button(bottom, "▶   START", self.start, ACC, BG)
        self.startbtn.pack(side="left")
        button(bottom, "■   STOP   Esc", self.stop, "#693444").pack(
            side="left", padx=(8, 14)
        )
        self.device = ttk.Combobox(bottom, state="readonly", font=("Segoe UI", 10))
        button(bottom, "Refresh", self.refresh).pack(side="right", padx=(6, 0))
        self.device.pack(side="right", fill="x", expand=True)
        self.note = label(
            root,
            "Digital level (% of full scale)   •   20 Hz – 10 kHz   •   Press Enter to apply   •   Start at low volume",
            10,
            DIM,
        )
        self.note.pack(side="bottom", anchor="w", pady=(9, 0))
        cards = bar(root)
        cards.pack(side="bottom", fill="x")
        cards.columnconfigure((0, 1), weight=1, uniform="ch")
        self.channels = [Channel(cards, i, self) for i in range(2)]
        strip = bar(root)
        strip.pack(side="bottom", fill="x", pady=10)
        for i, k in enumerate(PRESETS):
            strip.columnconfigure(i, weight=1)
            button(strip, k, lambda k=k: self.preset(k)).grid(
                row=0, column=i, sticky="ew", padx=(0, 5 if i < 5 else 0)
            )
        self.canvas = tk.Canvas(
            root, bg="#080e17", bd=0, highlightthickness=1, highlightbackground=EDGE
        )
        self.canvas.pack(fill="both", expand=True, pady=(10, 0))
        self.draw_pending = False
        self.canvas.bind("<Configure>", lambda e: self.schedule_draw())
        self.refresh()
        self.update()
        r.after(400, self.watch)

    def refresh(self):
        if self.stream:
            return
        try:
            if hasattr(self, "scanned"):
                sd._terminate()
                sd._initialize()
            self.scanned = True
            self.devices = [
                (i, d)
                for i, d in enumerate(sd.query_devices())
                if d["max_output_channels"] >= 2
                and sd.query_hostapis(d["hostapi"])["name"] == "Windows WASAPI"
            ]
            self.device["values"] = [
                f"{d['name']}   ·   {d['default_samplerate'] / 1000:g} kHz"
                for i, d in self.devices
            ]
            self.device.set("")
            for j, (_, d) in enumerate(self.devices):
                if "Headphones" in d["name"] and "Realtek" in d["name"]:
                    self.device.current(j)
                    break
            if self.device.current() < 0:
                self.device.set("Select an audio output")
        except (sd.PortAudioError, ValueError, OSError, RuntimeError) as e:
            messagebox.showerror("Audio outputs", str(e))

    def update(self):
        self.engine.config = tuple(c.read() for c in self.channels)
        self.schedule_draw()

    def schedule_draw(self):
        # Coalesce slider and resize events without delaying audio updates.
        if not self.draw_pending:
            self.draw_pending = True
            self.r.after(16, self.draw)

    def preset(self, k):
        f, g, p = PRESETS[k]
        for i, c in enumerate(self.channels):
            c.set(0, [f, g][i])
            c.set(2, p if i else 0)
            c.shape.current(0)
        self.update()

    def draw(self):
        self.draw_pending = False
        cv = self.canvas
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w < 100 or h < 65:
            return
        cv.delete("all")
        mid = w - min(h + 36, int(w * 0.35))

        def title(x, t):
            cv.create_text(
                x, 14, text=t, font=("Segoe UI", 9, "bold"), fill=DIM, anchor="w"
            )

        title(13, "TIME DOMAIN")
        title(mid + 12, "X–Y")
        cv.create_line(mid, 0, mid, h, fill=EDGE)
        cfg = self.engine.config
        span = 2 / min(f for f, a, p, s in cfg)
        cv.create_text(
            mid - 12,
            14,
            text=f"{span * 1000:.2f} ms",
            anchor="e",
            fill=ACC,
            font=("Consolas", 10),
        )
        for i in range(11):
            x = 14 + (mid - 28) * i / 10
            cv.create_line(x, 30, x, h - 10, fill=EDGE)
        for i in range(5):
            y = 30 + (h - 40) * i / 4
            cv.create_line(14, y, mid - 14, y, fill="#41536c" if i == 2 else EDGE)
        t = np.linspace(0, span, 1600)
        vals = []
        scale = max(0.01, max(a for f, a, p, s in cfg))
        for i, (f, a, p, s) in enumerate(cfg):
            v = wave(t * f + p / 360, s) * a / scale
            vals.append(v)
            if a:
                cv.create_line(
                    *np.column_stack(
                        (
                            np.linspace(14, mid - 14, len(t)),
                            (h + 20) / 2 - v * (h - 48) * 0.5,
                        )
                    )
                    .ravel()
                    .tolist(),
                    fill=COLORS[i],
                    width=2,
                )
        cx = (mid + w) / 2
        cy = (h + 20) / 2
        rad = min((w - mid - 18) / 2, (h - 46) / 2)
        cv.create_line(cx - rad, cy, cx + rad, cy, fill=EDGE)
        cv.create_line(cx, cy - rad, cx, cy + rad, fill=EDGE)
        cv.create_line(
            *np.column_stack((cx + vals[0] * rad, cy - vals[1] * rad)).ravel().tolist(),
            fill=ACC,
            width=2,
        )

    def start(self):
        if self.stream:
            return
        j = self.device.current()
        if j < 0:
            messagebox.showinfo("Output", "Select a stereo output.")
            return
        for c in self.channels:
            for i in range(3):
                c.commit(i)
        idx, d = self.devices[j]
        self.engine = Engine()
        self.engine.rate = int(d["default_samplerate"])
        self.update()
        try:
            self.stream = sd.OutputStream(
                device=idx,
                channels=2,
                samplerate=self.engine.rate,
                dtype="float32",
                blocksize=512,
                latency=0.05,
                callback=self.engine.callback,
            )
            self.stream.start()
            self.device.config(state="disabled")
            self.startbtn.config(state="disabled")
            self.status.config(text="●  RUNNING", fg=ACC)
        except (sd.PortAudioError, ValueError, OSError, RuntimeError) as e:
            self.stop()
            messagebox.showerror("Output unavailable", str(e))

    def stop(self):
        if self.stream:
            self.engine.mute = True
            try:
                time.sleep(0.04)
                self.stream.stop()
            except sd.PortAudioError:
                pass
            finally:
                self.stream.close(ignore_errors=True)
                self.stream = None
        self.device.config(state="readonly")
        self.startbtn.config(state="normal")
        self.status.config(text="●  STOPPED", fg=DIM)

    def watch(self):
        if self.stream and not self.stream.active:
            self.stop()
        self.r.after(400, self.watch)

    def close(self):
        self.stop()
        self.r.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
