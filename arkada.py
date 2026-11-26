#!/usr/bin/env python3
"""ArkadaOS pocetni ekran. Teme su originalne, bez zvanicnih logoa."""
import os, sys, shutil, subprocess, math, array, time
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QEvent, QPointF, QRectF, QSize
from PyQt6.QtGui import QKeyEvent, QPainter, QColor, QPainterPath, QPen, QLinearGradient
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
        h = QLabel(name); h.setObjectName("h"); v.addWidget(h)
        lst = QListWidget()
        if layout != "list":
            lst.setViewMode(QListView.ViewMode.IconMode)
            lst.setResizeMode(QListView.ResizeMode.Adjust)
            lst.setMovement(QListView.Movement.Static)
            lst.setWrapping(layout == "grid")
            lst.setWordWrap(True)
            lst.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            lst.setGridSize(QSize(260, 190) if layout == "grid" else QSize(280, 340))
        wanted = {"." + e for e in exts.split()}
        for p in sorted(games_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() in wanted:
                it = QListWidgetItem(p.stem)
                if layout != "list":
                    it.setSizeHint(QSize(240, 170) if layout == "grid" else QSize(260, 320))
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                it.setData(Qt.ItemDataRole.UserRole, str(p)); lst.addItem(it)
        lst.itemActivated.connect(lambda it: self.start(k, it.data(Qt.ItemDataRole.UserRole)))
        v.addWidget(lst, 1)
        if not lst.count():
            v.addWidget(QLabel(f"Nema igara. Ubaci svoje u: {games_dir}"))
        if k == "switch" and not switch_cmd():
            v.addWidget(QLabel(f"Emulator nije ubačen. Stavi .AppImage u: {HOME/'Emulatori'/'switch'}"))
        row = QHBoxLayout()
        a = self.button("Otvori emulator / podešavanja", lambda _: self.start(k, None))
        b = self.button("Nazad", lambda _: self.back())
        row.addWidget(a); row.addWidget(b); v.addLayout(row)
        self.addWidget(w); self.setCurrentWidget(w); beep(FX[k][1], 160)
        (lst if lst.count() else a).setFocus()
        if lst.count(): lst.setCurrentRow(0)

    def start(self, k, game):
        cmd = switch_cmd() if k == "switch" else list(C[k][4])
        if not cmd:
            QMessageBox.information(self, "Switch", "Prvo ubaci emulator u ~/Emulatori/switch"); return
        if game:
            if k == "retro":
                extra = retro_args(game)
                if extra: cmd += extra
                else: QMessageBox.information(self, "Retro", "Jezgro nedostaje. U RetroArch-u: Online Updater > Core Downloader.")
            elif k == "wiiu": cmd += ["-g", game]
            elif k == "xbox": cmd += ["-dvd_path", game]
            else: cmd += [game]
        self.run(cmd)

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
