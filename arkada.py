#!/usr/bin/env python3
"""ArkadaOS pocetni ekran. Teme su originalne, bez zvanicnih logoa."""
import os, sys, shutil, subprocess, math, array, time
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QEvent, QPointF, QRectF, QSize, pyqtSignal
from PyQt6.QtGui import QKeyEvent, QPainter, QColor, QPainterPath, QPen, QLinearGradient, QRadialGradient, QPolygonF, QFont
from PyQt6.QtWidgets import *
try:
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "0"
    import pygame
except ImportError:
    pygame = None

HOME = Path.home()
def flat(app, *args): return ["flatpak", "run", "--filesystem=home", app, *args]

# kljuc: (naziv, boja pozadine, boja akcenta, raspored, komanda, ekstenzije)
C = {
 "ps1": ("PlayStation 1", "#4a4d57", "#c9ccd6", "list", ["/opt/arkada/duckstation.AppImage"], "cue chd pbp iso m3u"),
 "ps2": ("PlayStation 2", "#05071f", "#4f7dff", "list", flat("net.pcsx2.PCSX2"), "iso chd cso"),
 "ps3": ("PlayStation 3", "#0b1d2e", "#9fd8ff", "row",  flat("net.rpcs3.RPCS3"), "iso bin self"),
 "psp": ("PSP", "#10151c", "#7fb4e8", "row", flat("org.ppsspp.PPSSPP"), "iso cso pbp chd"),
 "wii": ("Wii", "#eef3f6", "#23a9d6", "grid", flat("org.DolphinEmu.dolphin-emu"), "iso wbfs rvz wad"),
 "gamecube": ("GameCube", "#2b1f5c", "#a48cff", "grid", flat("org.DolphinEmu.dolphin-emu"), "iso rvz gcm ciso"),
 "wiiu": ("Wii U", "#e4f4fa", "#0095c7", "grid", flat("info.cemu.Cemu"), "wua wud wux rpx"),
 "xbox": ("Xbox", "#071207", "#8be04e", "list", flat("app.xemu.xemu"), "iso"),
 "xbox360": ("Xbox 360", "#dfe5df", "#4d9e2f", "grid", ["/opt/arkada/xenia"], "iso xex zar"),
 "retro": ("Retro (NES, SNES, GBA...)", "#2a1430", "#ff7ac3", "grid", flat("org.libretro.RetroArch"), "nes sfc smc gba gb gbc md n64 z64"),
 "switch": ("Switch", "#2d2f33", "#ff5a5f", "row", None, "nsp xci nro"),
}

# kljuc: (animacija, visina tona u Hz)
FX = {"home": ("stars", 520), "ps1": ("shapes", 440), "ps2": ("towers", 330), "ps3": ("waves", 600),
      "psp": ("waves", 700), "wii": ("bubbles", 880), "gamecube": ("shapes", 392), "wiiu": ("bubbles", 784),
      "xbox": ("rings", 220), "xbox360": ("rings", 494), "retro": ("grid", 988), "switch": ("shapes", 659)}

class Page(QWidget):
    """Ekran sa animiranom pozadinom."""
    def __init__(self, key, bg, ac):
        super().__init__()
        self.key, self.bg, self.ac, self.kind = key, QColor(bg), QColor(ac), FX[key][0]
        self.setStyleSheet(style(bg, ac))

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H, t = self.width(), self.height(), time.monotonic()
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, self.bg); g.setColorAt(1, self.bg.darker(115 if self.bg.lightness() > 128 else 170))
        p.fillRect(self.rect(), g)
        def col(a):
            c = QColor(self.ac); c.setAlpha(a); return c
        p.setPen(Qt.PenStyle.NoPen)
        if self.kind == "waves":
            for n in range(3):
                path = QPainterPath(QPointF(0, H))
                for x in range(0, W + 24, 24):
                    path.lineTo(x, H * (.62 + .07 * n) + math.sin(x / 190 + t * (.5 + .2 * n) + n) * 45)
                path.lineTo(W, H); p.fillPath(path, col(35))
        elif self.kind == "towers":
            for i in range(24):
                h = H * (.12 + .25 * abs(math.sin(i * 1.7 + t * .25)))
                p.fillRect(QRectF(i * W / 24 + 6, H - h, W / 24 - 12, h), col(30 + i % 4 * 12))
        elif self.kind in ("bubbles", "stars", "shapes"):
            for i in range(46 if self.kind == "stars" else 18):
                r = 2 + i % 3 if self.kind == "stars" else 18 + (i * 13) % 40
                x = (i * 197) % max(W, 1) + math.sin(t * .4 + i) * 20
                y = H + r - ((t * (8 + i % 7 * 3) + i * 131) % (H + 2 * r))
                p.setBrush(col(110 if self.kind == "stars" else 32))
                if self.kind == "shapes":
                    p.save(); p.translate(x, y); p.rotate(t * 12 + i * 40)
                    p.drawRoundedRect(QRectF(-r / 2, -r / 2, r, r), 7, 7); p.restore()
                else:
                    p.drawEllipse(QPointF(x, y), r, r)
        elif self.kind == "rings":
            p.setBrush(Qt.BrushStyle.NoBrush)
            for i in range(7):
                r = (t * 45 + i * 130) % 910
                p.setPen(QPen(col(int(90 * (1 - r / 910))), 5)); p.drawEllipse(QPointF(W * .8, H * .35), r, r)
        elif self.kind == "grid":
            p.setPen(QPen(col(75), 2)); top = H * .55
            for i in range(14):
                f = ((i + t * .8) % 14) / 14
                y = top + (H - top) * f * f; p.drawLine(0, int(y), W, int(y))
            for i in range(-12, 13):
                p.drawLine(int(W / 2 + i * 35), int(top), int(W / 2 + i * 190), H)
        p.setPen(self.palette().windowText().color() if self.bg.lightness() > 128 else QColor("white"))
        p.drawText(QRectF(0, 20, W - 30, 40), Qt.AlignmentFlag.AlignRight, time.strftime("%H:%M"))

def beep(freq, ms=70):
    if not (pygame and pygame.mixer.get_init()): return
    rate, _, channels = pygame.mixer.get_init()
    n = rate * ms // 1000
    data = array.array("h")
    for i in range(n):
        v = int(5000 * math.sin(2 * math.pi * freq * i / rate) * (1 - i / n))
        data.extend([v] * channels)
    pygame.mixer.Sound(buffer=data.tobytes()).play()

# retro: ekstenzija -> RetroArch jezgro
CORES = {"nes": "fceumm", "sfc": "snes9x", "smc": "snes9x", "gba": "mgba", "gb": "gambatte",
         "gbc": "gambatte", "md": "genesis_plus_gx", "n64": "mupen64plus_next", "z64": "mupen64plus_next"}

def retro_args(game):
    name = CORES[Path(game).suffix.lower()[1:]] + "_libretro.so"
    src = Path("/opt/arkada/cores") / name
    if not src.exists(): return None
    dst = HOME / ".local/share/arkada/cores" / name   # Flatpak vidi home
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists(): shutil.copy(src, dst)
    return ["-f", "-L", str(dst), game]

def style(bg, ac, radius=18):
    light = int(bg[1:3], 16) > 128
    fg = "#14202b" if light else "#f4f6fb"
    card = "rgba(0,0,0,0.07)" if light else "rgba(255,255,255,0.09)"
    return (f"QWidget{{background:transparent;color:{fg};font-family:Inter,'Noto Sans';font-size:18px}}"
            f"QLabel#h{{font-size:40px;font-weight:300;padding:24px}}"
            f"QMessageBox{{background:{bg}}}"
            f"QPushButton{{background:{card};border:3px solid transparent;border-radius:{radius}px;padding:18px}}"
            f"QPushButton:focus{{border-color:{ac}}}"
            f"QListWidget{{border:none}}QListWidget::item{{background:{card};border:3px solid transparent;border-radius:14px;padding:16px;margin:6px}}"
            f"QListWidget::item:selected{{border-color:{ac};color:{fg}}}")

# Raspored po uzoru na meni svake konzole (crtez je nas, bez logoa i originalne grafike)
# stil: (kolone, redovi)
GRID = {"ps1": (5, 3), "ps2": (1, 7), "ps3": (1, 5), "psp": (1, 5), "wii": (4, 3), "wiiu": (5, 3),
        "gamecube": (1, 6), "xbox": (1, 6), "xbox360": (4, 1), "switch": (4, 1), "retro": (4, 2)}

class Shelf(QWidget):
    chosen = pyqtSignal(str)
    def __init__(self, key, games, ac):
        super().__init__()
        self.key, self.games, self.ac, self.i = key, games, QColor(ac), 0
        self.cols, self.rows = GRID[key]
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus); self.setMinimumHeight(360)

    def cells(self):
        """Vraca [(indeks, pravougaonik)] za vidljivu stranu."""
        W, H, k, n = self.width(), self.height(), self.key, len(self.games)
        out = []
        if self.cols == 1:                      # liste
            step = H / self.rows
            first = self.i - self.rows // 2
            x, w = {"ps2": (W * .25, W * .5), "ps3": (W * .22, W * .6), "psp": (W * .22, W * .6),
                    "gamecube": (W * .55, W * .4), "xbox": (W * .08, W * .45)}[k]
            for r in range(self.rows):
                j = first + r
                if 0 <= j < n: out.append((j, QRectF(x, r * step + 3, w, step - 6)))
        elif self.rows == 1:                    # vodoravne police
            side = min(W / 4.4, H * .8)
            first = max(0, self.i - 1)
            x = 30
            for j in range(first, n):
                w = side * (1.35 if k == "xbox360" and j == self.i else 1)
                h = side * 1.25 if k == "xbox360" and j == self.i else side
                out.append((j, QRectF(x, (H - h) / 2, w, h))); x += w + 16
                if x > W: break
        else:                                   # mreze po stranama
            per = self.cols * self.rows
            first = self.i // per * per
            cw, ch = (W - 60) / self.cols, (H - 20) / self.rows
            for s in range(per):
                out.append((first + s, QRectF(30 + s % self.cols * cw + 7, 10 + s // self.cols * ch + 7, cw - 14, ch - 14)))
        return out

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k, W, H, t = self.key, self.width(), self.height(), time.monotonic()
        light = k in ("wii", "wiiu", "xbox360")
        ink = QColor("#1b2530" if light else "#f4f6fb")
        def font(px, bold=False):
            f = QFont("Inter"); f.setPixelSize(px); f.setBold(bold); p.setFont(f)
        if k == "gamecube":                     # rotirajuca kocka
            cx, cy, r, a = W * .27, H * .5, min(W * .17, H * .36), t * .5
            pts = []
            for x in (-1, 1):
                for y in (-1, 1):
                    for z in (-1, 1):
                        X, Z = x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)
                        pts.append(((x, y, z), QPointF(cx + X * r * .75, cy + y * r * .65 + Z * r * .25)))
            p.setPen(QPen(self.ac, 3))
            for n1, (v1, q1) in enumerate(pts):
                for v2, q2 in pts[n1 + 1:]:
                    if sum(u != v for u, v in zip(v1, v2)) == 1: p.drawLine(q1, q2)
        if k == "xbox":                         # svetleca kugla
            c = QPointF(W * .76, H * .5); r = min(W, H) * (.32 + .01 * math.sin(t * 2))
            g = QRadialGradient(c, r)
            g.setColorAt(0, QColor("#d8ffb0")); g.setColorAt(.35, QColor("#4fb51e")); g.setColorAt(1, QColor(20, 70, 10, 0))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(g); p.drawEllipse(c, r, r)
        if k in ("ps3", "psp"):                 # ukrstena traka
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 255, 255, 22))
            p.drawRect(QRectF(0, H * .4, W, H * .2))
            font(18); p.setPen(ink); p.drawText(QRectF(20, H * .4, W * .18, H * .2), Qt.AlignmentFlag.AlignCenter, "Igre")
        if not self.games and self.cols == 1:
            font(24); p.setPen(ink); p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Nema igara")
            return
        cells = self.cells()
        if not self.games and self.rows == 1:
            cells = [(j, QRectF(30 + j * (W / 4.4 + 16), H * .2, W / 4.4, min(W / 4.4, H * .7))) for j in range(4)]
        for j, r in cells:
            game = Path(self.games[j]).stem if j < len(self.games) else ""
            sel = j == self.i and bool(game)
            if self.cols == 1:
                font(30 if sel else 20, sel)
                if sel and k in ("ps2", "xbox"):
                    p.setPen(Qt.PenStyle.NoPen); c = QColor(self.ac); c.setAlpha(60); p.setBrush(c)
                    p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
                p.setPen(self.ac if sel and k == "ps2" else ink)
                if not sel: p.setOpacity(.55)
                align = Qt.AlignmentFlag.AlignCenter if k == "ps2" else Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
                p.drawText(r.adjusted(24, 0, -10, 0), align, game); p.setOpacity(1)
                continue
            radius = {"wii": 26, "wiiu": 34, "switch": 6, "ps1": 3, "retro": 8, "xbox360": 4}[k]
            fill = QColor.fromHsv((j * 47) % 360, 130, 190) if game and k in ("switch", "xbox360", "wiiu") else QColor(255, 255, 255, 235 if k == "wii" else 70)
            if not game: fill.setAlpha(60)
            if k == "ps1": fill = QColor("#8b8e9b" if game else "#60636e")
            p.setPen(QPen(self.ac if sel else QColor(120, 130, 140, 110), 6 if sel else 2)); p.setBrush(fill)
            p.drawRoundedRect(r, radius, radius)
            if k == "retro" and game:           # kertridz
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(0, 0, 0, 90))
                for q in range(5): p.drawRect(QRectF(r.x() + 20, r.bottom() - 34 + q * 6, r.width() - 40, 3))
            font(17, sel); p.setPen(QColor("white") if k in ("switch", "xbox360", "wiiu", "ps1", "retro") else ink)
            p.drawText(r.adjusted(10, 10, -10, -10), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, game)
        if k == "switch":                       # red okruglih dugmica
            p.setPen(Qt.PenStyle.NoPen)
            for q in range(6):
                p.setBrush(QColor.fromHsv(q * 55, 150, 220)); p.drawEllipse(QPointF(W / 2 + (q - 2.5) * 62, H - 28), 20, 20)

    def keyPressEvent(self, e):
        K, n, old = Qt.Key, len(self.games), self.i
        step = {K.Key_Left: -1, K.Key_Right: 1, K.Key_Up: -self.cols, K.Key_Down: self.cols}
        if self.cols == 1: step = {K.Key_Up: -1, K.Key_Down: 1}
        if self.rows == 1: step = {K.Key_Left: -1, K.Key_Right: 1}
        if e.key() in step and 0 <= self.i + step[e.key()] < n:
            self.i += step[e.key()]
        elif e.key() == K.Key_Down:
            self.focusNextChild()
        elif e.key() in (K.Key_Return, K.Key_Enter) and n:
            self.chosen.emit(self.games[self.i])
        else:
            return super().keyPressEvent(e)
        if self.i != old: beep(FX[self.key][1], 40)
        self.update()

    def mousePressEvent(self, e):
        for j, r in self.cells():
            if j < len(self.games) and r.contains(e.position()):
                if j == self.i: self.chosen.emit(self.games[j])
                self.i = j; self.update(); break

HELP = {
 "ps1": "Potreban BIOS sa tvoje PS1 konzole.\nStavi ga u ~/.local/share/duckstation/bios\nili ga izaberi u podešavanjima emulatora (BIOS).",
 "ps2": "Potreban BIOS sa tvoje PS2 konzole.\nStavi ga u ~/BIOS/ps2, pa u PCSX2:\nSettings > BIOS > izaberi taj folder i BIOS.",
 "ps3": "Potreban sistemski softver PS3UPDAT.PUP sa zvaničnog Sony sajta.\nU RPCS3: File > Install Firmware.",
 "psp": "BIOS nije potreban.",
 "wii": "BIOS nije potreban. Podesi kontrole u Dolphin > Controllers.",
 "gamecube": "BIOS nije potreban. Podesi kontrole u Dolphin > Controllers.",
 "wiiu": "BIOS nije potreban. Šifrovane kopije traže keys.txt sa tvoje konzole\n(Cemu: File > Open Cemu folder).",
 "xbox": "Potrebni MCPX boot ROM, flash BIOS i slika hard diska za xemu,\nsa tvoje konzole. U xemu: Settings > System.",
 "xbox360": "BIOS nije potreban. Ako emulator nedostaje, vidi UPUTSTVO.md.",
 "retro": "BIOS nije potreban za podržane formate.",
 "switch": "Zavisi od emulatora koji ubacis. Fajlove koje traži\nkoristi samo sa svoje konzole.",
}

# argumenti: samo igra preko celog ekrana, bez prozora emulatora
ARGS = {"ps1": ["-batch", "-fullscreen"], "ps2": ["-batch", "-nogui", "-fullscreen"],
        "ps3": ["--no-gui", "--fullscreen"], "psp": ["--fullscreen"],
        "wii": ["-b", "-C", "Dolphin.Display.Fullscreen=True", "-e"],
        "gamecube": ["-b", "-C", "Dolphin.Display.Fullscreen=True", "-e"],
        "wiiu": ["-f", "-g"], "xbox": ["-full-screen", "-dvd_path"], "xbox360": ["--fullscreen=true"]}

def switch_cmd():
    d = HOME / "Emulatori" / "switch"
    found = sorted(p for p in d.glob("*") if p.suffix.lower() == ".appimage")
    if found:
        found[0].chmod(0o755)
        return [str(found[0])]

class Main(QStackedWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ArkadaOS")
        self.proc = None
        self.home = self.make_home()
        self.addWidget(self.home)
        self.pads = []
        self.anim = QTimer(self); self.anim.timeout.connect(self.animate); self.anim.start(40)
        QApplication.instance().focusChanged.connect(self.on_focus)
        if pygame:
            pygame.init()
            self.t = QTimer(self); self.t.timeout.connect(self.poll); self.t.start(30)

    def animate(self):
        if self.isActiveWindow() and not (self.proc and self.proc.poll() is None):
            self.currentWidget().update()

    def on_focus(self, old, new):
        if old and new: beep(FX[getattr(self.currentWidget(), "key", "home")][1], 40)

    def button(self, text, fn):
        b = QPushButton(text); b.clicked.connect(fn); b.setAutoDefault(True)
        b.setMinimumSize(200, 110)
        return b

    def make_home(self):
        w = Page("home", "#0e1020", "#8fa8ff")
        v = QVBoxLayout(w)
        h = QLabel("ArkadaOS  ·  Šta igramo?"); h.setObjectName("h"); v.addWidget(h)
        g = QGridLayout(); g.setSpacing(18); v.addLayout(g, 1)
        items = [(c[0], lambda _, k=k: self.open_console(k)) for k, c in C.items()]
        items += [("Desktop", lambda _: self.close()),
                  ("Brave", lambda _: self.run(["brave-browser"])),
                  ("Claude", lambda _: self.run(["claude-desktop"])),
                  ("Ugasi računar", lambda _: self.power())]
        self.home_buttons = []
        for i, (t, f) in enumerate(items):
            b = self.button(t, f); g.addWidget(b, i // 4, i % 4); self.home_buttons.append(b)
        v.addWidget(QLabel("Strelice / D-pad: izbor    Enter / A: potvrda    Esc / B: nazad"))
        return w

    def open_console(self, k):
        name, bg, ac, layout, cmd, exts = C[k]
        games_dir = HOME / "Igre" / k
        games_dir.mkdir(parents=True, exist_ok=True)
        w = Page(k, bg, ac); v = QVBoxLayout(w)
        radius = {"ps1": 2, "xbox": 4, "wii": 40, "wiiu": 30, "retro": 0}.get(k, 18)
        w.setStyleSheet(style(bg, ac, radius))
        (HOME / "BIOS" / k).mkdir(parents=True, exist_ok=True)
        h = QLabel(name); h.setObjectName("h"); v.addWidget(h)
        wanted = {"." + e for e in exts.split()}
        games = [str(p) for p in sorted(games_dir.rglob("*")) if p.is_file() and p.suffix.lower() in wanted]
        shelf = Shelf(k, games, ac); w.shelf = shelf
        shelf.chosen.connect(lambda g: self.start(k, g))
        v.addWidget(shelf, 1)
        if not games:
            v.addWidget(QLabel(f"Ubaci svoje igre u: {games_dir}"))
        if k == "switch" and not switch_cmd():
            v.addWidget(QLabel(f"Emulator nije ubačen. Stavi .AppImage u: {HOME/'Emulatori'/'switch'}"))
        row = QHBoxLayout()
        a = self.button("Podešavanja emulatora", lambda _: self.start(k, None))
        c = self.button("BIOS i pomoć", lambda _: QMessageBox.information(self, name, HELP[k]))
        b = self.button("Nazad", lambda _: self.back())
        for x in (a, c, b):
            x.setMinimumHeight(60); row.addWidget(x)
        v.addLayout(row)
        self.addWidget(w); self.setCurrentWidget(w); beep(FX[k][1], 160)
        shelf.setFocus()

    def start(self, k, game):
        cmd = switch_cmd() if k == "switch" else list(C[k][4])
        if not cmd:
            QMessageBox.information(self, "Switch", "Prvo ubaci emulator u ~/Emulatori/switch"); return
        if game:
            if k == "retro":
                extra = retro_args(game)
                if not extra:
                    QMessageBox.information(self, "Retro", "Jezgro nedostaje. U RetroArch-u: Online Updater > Core Downloader."); return
                cmd += extra
            else:
                cmd += ARGS.get(k, []) + [game]
        self.run(cmd)
        if game and self.proc and self.proc.poll() is None: self.loading(Path(game).stem)

    def loading(self, title):
        lab = QLabel(f"Učitavam\n{title}", self)
        lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lab.setStyleSheet("background:#000;color:#fff;font-size:34px")
        lab.setGeometry(self.rect()); lab.show(); lab.raise_()
        timer = QTimer(lab); started = time.monotonic()
        def check():
            code = self.proc.poll()
            if code is None: return
            lab.deleteLater(); self.activateWindow()
            if code and time.monotonic() - started < 20:
                QMessageBox.warning(self, "Igra se nije pokrenula", "Otvori Podešavanja emulatora i proveri BIOS i pomoć.")
        timer.timeout.connect(check); timer.start(500)

    def run(self, cmd):
        if self.proc and self.proc.poll() is None: return
        if not shutil.which(cmd[0]):
            QMessageBox.warning(self, "Nije instalirano", cmd[0]); return
        env = dict(os.environ, APPIMAGE_EXTRACT_AND_RUN="1")
        self.proc = subprocess.Popen(cmd, env=env)

    def power(self):
        if QMessageBox.question(self, "ArkadaOS", "Ugasiti računar?") == QMessageBox.StandardButton.Yes:
            subprocess.Popen(["systemctl", "poweroff"])

    def back(self):
        w = self.currentWidget()
        if w is not self.home:
            self.setCurrentWidget(self.home); self.removeWidget(w); w.deleteLater()
            self.home_buttons[0].setFocus()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape: return self.back()
        f = QApplication.focusWidget()
        shelf = getattr(self.currentWidget(), "shelf", None)
        if shelf and isinstance(f, QPushButton):
            if e.key() == Qt.Key.Key_Up: return shelf.setFocus()
            if e.key() == Qt.Key.Key_Left: return self.focusPreviousChild()
            if e.key() == Qt.Key.Key_Right: return self.focusNextChild()
        if self.currentWidget() is self.home and f in self.home_buttons:
            step = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Up: -4, Qt.Key.Key_Down: 4}.get(e.key())
            if step:
                i = (self.home_buttons.index(f) + step) % len(self.home_buttons)
                return self.home_buttons[i].setFocus()
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and isinstance(f, QPushButton):
            return f.click()
        super().keyPressEvent(e)

    def send(self, key):
        t = QApplication.focusWidget()
        if t: QApplication.sendEvent(t, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))

    def poll(self):
        for ev in pygame.event.get():
            if ev.type == pygame.JOYDEVICEADDED:
                self.pads.append(pygame.joystick.Joystick(ev.device_index))
            if not self.isActiveWindow(): continue   # ne smetaj igri
            K = Qt.Key
            if ev.type == pygame.JOYBUTTONDOWN:
                if ev.button == 0: self.send(K.Key_Return)
                elif ev.button == 1: self.back()
            elif ev.type == pygame.JOYHATMOTION:
                x, y = ev.value
                if x: self.send(K.Key_Right if x > 0 else K.Key_Left)
                if y: self.send(K.Key_Up if y > 0 else K.Key_Down)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    m = Main(); m.resize(1280, 800); m.showFullScreen(); m.home_buttons[0].setFocus()
    if "--shot" in sys.argv:
        def shot():
            m.resize(1280, 800); m.grab().save("home.png"); m.open_console("wii"); QApplication.processEvents()
            m.grab().save("wii.png"); app.quit()
        QTimer.singleShot(500, shot)
    sys.exit(app.exec())
