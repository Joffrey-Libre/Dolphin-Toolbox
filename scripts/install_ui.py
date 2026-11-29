#!/usr/bin/env python3
"""Fenêtres Qt de l'installeur : progression et message final (PyQt6).

  install_ui.py progress FIFO [TITRE]   fenêtre de progression, pilotée par install.sh
        lignes lues dans FIFO :  valeur<TAB>k<TAB>n<TAB>étape<TAB>texte<TAB>liste
        liste = éléments séparés par « | », chacun « d:Titre » (fait), « c:Titre » (en cours)
        ou « t:Titre » (à venir) ; la ligne « CLOSE » ferme la fenêtre.
  install_ui.py message TITRE FICHIER.html   message final (HTML), bouton OK

Les couleurs suivent le thème de KDE (clair/sombre). Code retour ≠ 0 si Qt est
inutilisable : install.sh retombe alors sur kdialog.
"""
import os
import sys
import html as htmlmod

try:                                  # traduction (anglais) : sans effet en français
    import i18n
    i18n.installer()
except ImportError:
    pass

from PyQt6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
                             QPushButton, QScrollArea, QWidget, QFrame)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPalette, QColor


def mix(a, b, t):
    return QColor(round(a.red() * (1 - t) + b.red() * t), round(a.green() * (1 - t) + b.green() * t),
                  round(a.blue() * (1 - t) + b.blue() * t))


def theme():
    pal = QApplication.instance().palette()
    bg, base = pal.color(QPalette.ColorRole.Window), pal.color(QPalette.ColorRole.Base)
    fg, accent = pal.color(QPalette.ColorRole.WindowText), pal.color(QPalette.ColorRole.Highlight)
    dark = bg.lightness() < 128
    if dark and accent.lightness() < 110:
        accent = accent.lighter(140)
    return dict(bg=bg.name(), base=base.name(), fg=fg.name(), accent=accent.name(), dark=dark,
                muted=mix(fg, bg, 0.42).name(), line=mix(bg, fg, 0.17).name(),
                chip=mix(bg, fg, 0.10).name(), ok="#5fd38a" if dark else "#1e8a45",
                accent_fg=pal.color(QPalette.ColorRole.HighlightedText).name())


class ProgressWindow(QDialog):
    def __init__(self, fifo, title):
        super().__init__()
        t = theme()
        self.t = t
        self.setWindowTitle(title)
        self.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
        self.setStyleSheet(
            "QProgressBar{border:1px solid %(line)s;border-radius:7px;background:%(base)s;height:16px;"
            "text-align:center;color:%(fg)s}"
            "QProgressBar::chunk{background:%(accent)s;border-radius:6px}"
            "QLabel{background:transparent}" % t)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 18)
        lay.setSpacing(8)
        self.step = QLabel("<span style='font-size:17px;font-weight:600'>Installation en cours…</span>")
        self.text = QLabel("Démarrage…")
        self.text.setStyleSheet("color:%s" % t["muted"])
        self.text.setWordWrap(True)
        self.steps = QLabel()
        self.steps.setWordWrap(True)
        self.steps.setTextFormat(Qt.TextFormat.RichText)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.note = QLabel("<span style='color:%s'>Ne fermez pas cette fenêtre.</span>" % t["muted"])
        for w in (self.step, self.text, self.steps):
            lay.addWidget(w)
        lay.addSpacing(6)
        lay.addWidget(self.bar)
        lay.addWidget(self.note)
        self.setFixedWidth(600)
        self.resize(600, 260)
        self.fd = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
        self.buf = b""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(80)

    def reject(self):          # Échap ne ferme pas la fenêtre : c'est install.sh qui décide
        pass

    def poll(self):
        try:
            data = os.read(self.fd, 65536)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if not data:
            # plus d'écrivain : on laisse un court instant puis on ferme
            self.idle = getattr(self, "idle", 0) + 1
            if self.idle > 25:
                self.finish()
            return
        self.idle = 0
        self.buf += data
        while b"\n" in self.buf:
            line, self.buf = self.buf.split(b"\n", 1)
            self.handle(line.decode("utf-8", "replace"))

    def handle(self, line):
        if line.strip() == "CLOSE":
            self.finish()
            return
        p = (line.split("\t") + [""] * 6)[:6]
        try:
            self.bar.setValue(int(float(p[0])))
        except ValueError:
            pass
        t = self.t
        k, n, name, text, lst = p[1], p[2], p[3], p[4], p[5]
        if k and n:
            self.step.setText("<span style='font-size:17px;font-weight:600'>Étape %s sur %s — %s</span>"
                              % (k, n, htmlmod.escape(name)))
        elif text:
            self.step.setText("<span style='font-size:17px;font-weight:600'>Installation en cours…</span>")
        self.text.setText(text)
        chips = []
        for item in filter(None, lst.split("|")):
            state, _, label = item.partition(":")
            label = htmlmod.escape(label).replace(" ", "&nbsp;")
            if state == "d":
                chips.append("<span style='color:%s'>✓&nbsp;%s</span>" % (t["ok"], label))
            elif state == "c":
                chips.append("<b style='color:%s'>⏳&nbsp;%s</b>" % (t["accent"], label))
            else:
                chips.append("<span style='color:%s'>·&nbsp;%s</span>" % (t["muted"], label))
        self.steps.setText(" &nbsp; ".join(chips))
        self.adjustSize()

    def finish(self):
        self.timer.stop()
        try:
            os.close(self.fd)
        except OSError:
            pass
        QDialog.done(self, 0)


class MessageWindow(QDialog):
    def __init__(self, title, html):
        super().__init__()
        t = theme()
        self.setWindowTitle(title)
        # le HTML de install.sh est écrit pour un fond clair : on l'adapte au thème
        repl = {"#ffffff": t["base"], "#f1f3f6": mix(QColor(t["bg"]), QColor(t["fg"]), 0.07).name(),
                "#e6f4ea": mix(QColor(t["bg"]), QColor(t["ok"]), 0.22).name(), "#1e6b34": t["ok"],
                "#333333": t["fg"], "#555555": t["muted"]}
        for a, b in repl.items():
            html = html.replace(a, b)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 14)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        lab = QLabel(html)
        lab.setTextFormat(Qt.TextFormat.RichText)
        lab.setWordWrap(True)
        lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lab.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        inner = QWidget()
        il = QVBoxLayout(inner)
        il.setContentsMargins(0, 0, 6, 0)
        il.addWidget(lab)
        il.addStretch()
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)
        row = QHBoxLayout()
        row.addStretch()
        ok = QPushButton("Terminer")
        ok.setDefault(True)
        ok.setStyleSheet("QPushButton{background:%s;color:%s;border:0;border-radius:5px;padding:6px 22px;font-weight:600}"
                         % (t["accent"], t["accent_fg"]))
        ok.clicked.connect(self.accept)
        row.addWidget(ok)
        lay.addLayout(row)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(720, min(760, screen.height() - 80))


def main():
    if len(sys.argv) < 3:
        return 2
    mode = sys.argv[1]
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("dolphin-scripts-installer")
    _ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "installer-icon.png")
    if os.path.isfile(_ico):
        from PyQt6.QtGui import QIcon as _QIcon
        app.setWindowIcon(_QIcon(_ico))
    if mode == "progress":
        w = ProgressWindow(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "Installation en cours")
        w.show()
        return app.exec()
    if mode == "message" and len(sys.argv) >= 4:
        with open(sys.argv[3], encoding="utf-8") as f:
            w = MessageWindow(sys.argv[2], f.read())
        w.exec()
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
