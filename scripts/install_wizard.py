#!/usr/bin/env python3
"""Assistant d'installation en un seul cadre (PyQt6) : Bienvenue > Choix > Mot de passe >
Installation > Terminé. Piloté par install.sh.

  install_wizard.py CATALOGUE.tsv CMD_FIFO RES_FIFO [TEXTE_PLATEFORME] [AVERTISSEMENT]

  TEXTE_PLATEFORME : système détecté (affiché en bas de la colonne de gauche) ;
  AVERTISSEMENT : message affiché sur la page d'accueil (système non testé...).
  Variable d'environnement DOLPHIN_PW_NAME : « administrateur » ou « root » (Mageia).

  RES_FIFO (assistant -> install.sh), une ligne par message, champs séparés par des tabulations :
      ACTION<TAB>install | uninstall      CHOICE<TAB>id1,id2,...
      PASS<TAB>mot de passe en base64, ou PKEXEC (autorisation demandée par le système)      CANCEL
      PKGSEL<TAB>paquet1,paquet2,...       (désinstallation : paquets système à retirer)
  CMD_FIFO (install.sh -> assistant) :
      GOODPASS | BADPASS | NOAGENT (pas de fenêtre d'autorisation du système : l'assistant demande le mot de passe)
      PKGS<TAB>nom§description|nom§description...   (désinstallation : paquets proposés)
      valeur<TAB>k<TAB>n<TAB>étape<TAB>texte<TAB>liste     (progression, voir install_ui.py)
      DONE<TAB>fichier.html                  CLOSE
Les couleurs suivent le thème de KDE (clair/sombre).
"""
import base64
import html as htmlmod
import os
import re
import time
import traceback
import faulthandler
import sys

try:                                  # traduction (anglais) : sans effet en français
    import i18n
    i18n.installer()
except ImportError:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PyQt6.QtWidgets import (QMessageBox, QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox,
                             QFrame, QScrollArea, QWidget, QStackedWidget, QProgressBar, QLineEdit)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor
import install_choice as ic      # catalogue et pictogrammes (même dossier)
import install_ui as ui          # couleurs du thème (même dossier)

def _version():
    """Numéro de version, transmis par install.sh (sinon lu dans install.sh à côté du dossier scripts)."""
    v = os.environ.get("DOLPHIN_VERSION", "").strip()
    if not v:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "install.sh"), encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("# VERSION "):
                        v = line.split()[2]
                        break
        except (OSError, IndexError):
            pass
    return v


APP_NAME = "Boîte à outils Dolphin"
APP_TITLE = APP_NAME + (" " + _version() if _version() else "")
PKEXEC_HINT = os.environ.get("DOLPHIN_PKEXEC_HINT", "")   # commande d'installation de pkexec (page d'information)
PW_NAME = os.environ.get("DOLPHIN_PW_NAME", "administrateur")   # « root » sur Mageia (su)
# « pkexec » : le mot de passe est demandé par la fenêtre d'autorisation du système, jamais par cet assistant.
ROOT_AUTH = os.environ.get("DOLPHIN_ROOT_AUTH", "password")

_ETAPE_AUTH = "Autorisation" if ROOT_AUTH == "pkexec" else "Mot de passe"
STEPS_INSTALL = ["Bienvenue", "Choix", _ETAPE_AUTH, "Installation", "Terminé"]
STEPS_UNINSTALL = ["Bienvenue", "Choix", _ETAPE_AUTH, "Paquets", "Désinstallation", "Terminé"]
# page de la pile -> position dans la colonne de gauche
SIDE_INSTALL = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 6: 4, 7: 2}
SIDE_UNINSTALL = {0: 0, 1: 1, 2: 2, 5: 3, 3: 4, 4: 5, 6: 5, 7: 2}


def dbg(msg):
    """Trace envoyée sur stderr (récupérée par install.sh dans le journal de session)."""
    try:
        sys.stderr.write("[assistant %s] %s\n" % (time.strftime("%H:%M:%S"), msg))
        sys.stderr.flush()
    except Exception:
        pass


def _excepthook(et, ev, tb):
    # PyQt6 interrompt tout le programme sur une exception non gérée : on trace et on continue.
    dbg("EXCEPTION : " + "".join(traceback.format_exception(et, ev, tb)))


class Card(QFrame):
    """Grand bouton-carte à cocher (un seul actif à la fois)."""
    def __init__(self, icon, title, desc, t, on_click):
        super().__init__()
        self.t, self.on_click, self.active = t, on_click, False
        self.setObjectName("card")
        self.setFixedHeight(92)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        h = QHBoxLayout(self)
        h.setContentsMargins(16, 10, 16, 10)
        i = QLabel()
        i.setPixmap(ic.icon_pixmap(icon, t["accent"], 34))
        h.addWidget(i)
        v = QVBoxLayout()
        v.addWidget(QLabel("<b style='font-size:15px'>%s</b>" % title))
        d = QLabel(desc)
        d.setStyleSheet("color:%s" % t["muted"])
        d.setWordWrap(True)
        v.addWidget(d)
        h.addLayout(v, 1)
        self.set_active(False)

    def set_active(self, on):
        self.active = on
        t = self.t
        border = "2px solid %s" % t["accent"] if on else "1px solid %s" % t["line"]
        self.setStyleSheet("QFrame#card{background:%s;border:%s;border-radius:10px}QLabel{background:transparent}"
                           % (t["base"], border))

    def mousePressEvent(self, e):
        self.on_click(self)


class HeroBox(QWidget):
    """En-tête de page : garde toujours assez de hauteur pour le sous-titre,
    même sur trois lignes (sinon la liste en dessous le rogne)."""
    def _fit(self):
        sl = getattr(self, "sl", None)
        if sl is None or sl.width() <= 0:
            return
        need = sl.heightForWidth(sl.width())
        if need > 0 and sl.minimumHeight() != need:
            sl.setMinimumHeight(need)
        # Hauteur totale de l'en-tête : icône + titre + sous-titre + espaces, pour que rien ne se chevauche ni ne soit rogné
        lay = self.layout()
        if lay is not None and need > 0:
            m = lay.contentsMargins()
            hauteurs = []
            for k in range(lay.count()):
                wid = lay.itemAt(k).widget()
                if wid is None:
                    continue
                hauteurs.append(need if wid is sl else wid.sizeHint().height())
            total = m.top() + m.bottom() + sum(hauteurs) + lay.spacing() * max(0, len(hauteurs) - 1)
            if self.minimumHeight() != total:
                self.setMinimumHeight(total)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit()

    def showEvent(self, e):
        super().showEvent(e)
        self._fit()


class Wizard(QDialog):
    def __init__(self, items, cmd_path, res_path, platform_text="", platform_warn=""):
        super().__init__()
        self.platform_text = platform_text
        self.platform_warn = platform_warn
        t = self.t = ui.theme()
        self.items = items
        self.setWindowTitle("Installation — " + APP_TITLE)
        self.setStyleSheet(
            "QLabel{background:transparent}"
            "QProgressBar{border:1px solid %(line)s;border-radius:7px;background:%(base)s;height:16px;text-align:center;color:%(fg)s}"
            "QProgressBar::chunk{background:%(accent)s;border-radius:6px}"
            "QLineEdit{padding:8px;border:1px solid %(line)s;border-radius:6px;background:%(base)s;color:%(fg)s}" % t)
        self.res = os.open(res_path, os.O_RDWR | os.O_NONBLOCK)
        self.cmd = os.open(cmd_path, os.O_RDONLY | os.O_NONBLOCK)
        self.buf = b""
        self.page = 0
        self.busy = False
        self.finished = False
        self.mode = "install"
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self.build_side())
        right = QVBoxLayout()
        right.setContentsMargins(30, 26, 30, 16)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.page_welcome())
        self.stack.addWidget(self.page_choice())
        self.stack.addWidget(self.page_password())
        self.stack.addWidget(self.page_progress())
        self.stack.addWidget(self.page_done())
        self.stack.addWidget(self.page_packages())
        self.stack.addWidget(self.page_support())
        self.stack.addWidget(self.page_pkexec())
        right.addWidget(self.stack, 1)
        bar = QHBoxLayout()
        self.b_cancel = QPushButton("Annuler")
        self.b_cancel.clicked.connect(self.cancel)
        self.b_cancel.setAutoDefault(False)     # sinon Entrée « appuie » sur Annuler quand le focus lui passe
        self.b_back = QPushButton("‹ Précédent")
        self.b_back.setAutoDefault(False)
        self.b_back.clicked.connect(self.back)
        self.b_next = QPushButton("Continuer ›")
        self.b_next.setDefault(True)
        self.b_next.setStyleSheet(
            "QPushButton{background:%(accent)s;color:%(accent_fg)s;border:0;border-radius:5px;padding:7px 22px;font-weight:600}"
            "QPushButton:disabled{background:%(chip)s;color:%(muted)s}" % t)
        self.b_next.clicked.connect(self.next)
        bar.addWidget(self.b_cancel)
        bar.addStretch()
        bar.addWidget(self.b_back)
        bar.addWidget(self.b_next)
        right.addLayout(bar)
        root.addLayout(right, 1)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(860, min(640, screen.height() - 80))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(80)
        self.show_page(0)

    # ---------- cadre ----------
    def build_side(self):
        t = self.t
        f = QFrame()
        f.setFixedWidth(200)
        f.setStyleSheet("QFrame{background:%s;border-right:1px solid %s}" % (ui.mix(QColor(t["bg"]), QColor(t["fg"]), 0.04).name(), t["line"]))
        l = QVBoxLayout(f)
        l.setContentsMargins(18, 22, 12, 18)
        l.setSpacing(2)
        self.side_head = QLabel()
        self.side_head.setTextFormat(Qt.TextFormat.RichText)
        self.side_head.setWordWrap(True)          # le nom et la version tiennent dans la bande de gauche, jamais coupés
        l.addWidget(self.side_head)
        self.set_side_head("Installation")
        l.addSpacing(18)
        self.side_labels = []
        for _ in range(6):
            lab = QLabel("")
            lab.setStyleSheet("padding:6px 0;font-size:13px")
            l.addWidget(lab)
            self.side_labels.append(lab)
        l.addStretch()
        info = ""
        if self.platform_text:
            info = "<span style='color:%s;font-size:11px'>%s</span><br>" % (t["muted"], htmlmod.escape(self.platform_text, quote=False).replace(" · ", "<br>")) + "<br>"
        foot = QLabel(info + "<span style='color:%s;font-size:11px'>Tout est désinstallable.</span>" % t["muted"])
        foot.setWordWrap(True)
        l.addWidget(foot)
        return f

    def show_page(self, n):
        dbg("page %d" % n)
        self.page = n
        self.stack.setCurrentIndex(n)
        t = self.t
        steps = STEPS_UNINSTALL if self.mode == "uninstall" else STEPS_INSTALL
        pos = (SIDE_UNINSTALL if self.mode == "uninstall" else SIDE_INSTALL)[n]
        for i, lab in enumerate(self.side_labels):
            lab.setVisible(i < len(steps))
            if i >= len(steps):
                continue
            if i < pos:
                lab.setText("<span style='color:%s'>✓&nbsp;&nbsp;%s</span>" % (t["accent"], steps[i]))
            elif i == pos:
                lab.setText("<b style='color:%s'>●&nbsp;&nbsp;%s</b>" % (t["accent"], steps[i]))
            else:
                lab.setText("<span style='color:%s'>○&nbsp;&nbsp;%s</span>" % (t["muted"], steps[i]))
        self.b_back.setVisible(n in (1, 2, 7))
        self.b_cancel.setVisible(n in (0, 1, 2, 7))
        un = self.mode == "uninstall"
        self.b_next.setText({0: "Continuer ›", 1: "Désinstaller ›" if un else "Installer ›", 2: "Suivant ›",
                             3: "Patienter…", 4: "Terminer", 5: "Continuer ›", 6: "Suivant ›", 7: "Suivant ›"}[n])
        self.b_next.setEnabled(n != 3)
        if n == 1:
            self.update_count()
        if n == 2:
            self.pw.setFocus()

    def hero(self, icon, title, sub):
        w = HeroBox()
        l = QVBoxLayout(w)
        l.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        l.setSpacing(8)
        i = QLabel()
        i.setPixmap(ic.icon_pixmap(icon, self.t["accent"], 56))
        i.setFixedSize(56, 56)          # sans taille fixe, la mise en page peut écraser l'étiquette et couper l'icône
        l.addWidget(i, 0, Qt.AlignmentFlag.AlignHCenter)
        l.addSpacing(6)
        tl = QLabel("<span style='font-size:21px;font-weight:600'>%s</span>" % title)
        tl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        l.addWidget(tl)
        sl = QLabel(sub)
        sl.setTextFormat(Qt.TextFormat.PlainText)
        sl.setWordWrap(True)
        sl.setStyleSheet("color:%s" % self.t["muted"])
        sl.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        l.addWidget(sl)
        w.title, w.sub = tl, sl
        w.sl = sl
        return w

    # ---------- pages ----------
    def page_welcome(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addStretch()
        l.addWidget(self.hero("pdf", "Bienvenue", "Ajoute des outils au clic droit de Dolphin : fusion et conversion de PDF, OCR, "
                                                   "éditeur de PDF, images, vidéo, fichiers…"))
        l.addSpacing(14)
        self.c_install = Card("print", "Installer des fonctionnalités", "Choisissez ce que vous voulez ajouter (tout est optionnel).", self.t, self.pick)
        self.c_uninstall = Card("clean", "Désinstaller des fonctionnalités", "Retire ce qui a été installé, au cas par cas.", self.t, self.pick)
        l.addWidget(self.c_install)
        l.addWidget(self.c_uninstall)
        if self.platform_warn:
            warn = QLabel("⚠ " + htmlmod.escape(self.platform_warn, quote=False))
            warn.setWordWrap(True)
            warn.setStyleSheet("color:#8a5a00;background:#fff3d6;border:1px solid #e8c36a;border-radius:8px;padding:8px 10px")
            l.addSpacing(6)
            l.addWidget(warn)
        l.addStretch()
        self.c_install.set_active(True)
        return w

    def set_side_head(self, sub):
        ver = _version()
        self.side_head.setText("<b style='font-size:14px'>%s</b><br><span style='color:%s;font-size:11px'>%s%s</span>"
                               % (APP_NAME, self.t["muted"], ("Version %s<br>" % ver) if ver else "", sub))

    def set_choice_head(self):
        t = self.t
        if self.mode == "uninstall":
            self.choice_head.setText("<span style='font-size:19px;font-weight:600'>Que voulez-vous désinstaller ?</span><br>"
                                     "<span style='color:%s'>Seuls les menus, scripts et réglages ajoutés sont retirés. Les paquets système ne sont jamais supprimés sans vous le demander.</span>" % t["muted"])
        else:
            self.choice_head.setText("<span style='font-size:19px;font-weight:600'>Que voulez-vous installer ?</span><br>"
                                     "<span style='color:%s'>Tout est optionnel. « Qt » = demande Python/Qt (téléchargement plus gros).</span>" % t["muted"])

    def apply_mode(self, mode):
        """Passe de l'installation à la désinstallation (textes, cases cochées, page mot de passe, progression)."""
        if mode == self.mode:
            return
        self.mode = mode
        self.set_side_head("Désinstallation" if mode == "uninstall" else "Installation")
        self.setWindowTitle(("Désinstallation" if mode == "uninstall" else "Installation") + " — " + APP_TITLE)
        self.set_choice_head()
        for cb, row, it in zip(self.boxes, self.rows, self.items, strict=False):
            cb.setChecked(False if mode == "uninstall" else (it["on"] and not it.get("blocked")))
            row.setVisible(mode == "uninstall" or not it.get("only_uninstall"))
        self.update_count()
        if mode == "uninstall":
            self.hero_pw.sub.setText(self.texte_autorisation("retirer l'imprimante virtuelle et vérifier les paquets système"))
            self.hero_prog.title.setText("<span style='font-size:21px;font-weight:600'>Désinstallation en cours…</span>")
            self.hero_done.title.setText("<span style='font-size:21px;font-weight:600'>Désinstallation terminée</span>")
            self.hero_done.sub.setText("Voici ce qui a été retiré.")
        else:
            self.hero_pw.sub.setText(self.texte_autorisation("installer les paquets système"))
            self.hero_prog.title.setText("<span style='font-size:21px;font-weight:600'>Installation en cours…</span>")
            self.hero_done.title.setText("<span style='font-size:21px;font-weight:600'>Installation terminée</span>")
            self.hero_done.sub.setText("Les nouvelles fonctions sont disponibles dans le clic droit de Dolphin.")

    def pick(self, card):
        self.c_install.set_active(card is self.c_install)
        self.c_uninstall.set_active(card is self.c_uninstall)

    def page_choice(self):
        t = self.t
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(6)
        self.choice_head = QLabel()
        self.choice_head.setTextFormat(Qt.TextFormat.RichText)
        l.addWidget(self.choice_head)
        self.set_choice_head()
        bar = QHBoxLayout()
        a, n = QPushButton("☑  Tout sélectionner"), QPushButton("☐  Tout désélectionner")
        a.clicked.connect(lambda: self.set_all(True))
        n.clicked.connect(lambda: self.set_all(False))
        bar.addWidget(a)
        bar.addWidget(n)
        bar.addStretch()
        self.count = QLabel()
        bar.addWidget(self.count)
        l.addLayout(bar)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(0, 0, 6, 0)
        lay.setSpacing(5)
        self.boxes = []
        self.rows = []          # une ligne (cadre) par case, dans le même ordre que self.boxes
        last = None
        for it in self.items:
            if it["group"] != last:
                last = it["group"]
                lay.addSpacing(4)
                lay.addWidget(QLabel("<b style='color:%s;font-size:11px'>%s</b>" % (t["accent"], last.upper())))
            row = QFrame()
            row.setObjectName("row")
            row.setStyleSheet("QFrame#row{background:%s;border:1px solid %s;border-radius:8px}QLabel{background:transparent}" % (t["base"], t["line"]))
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 5, 10, 5)
            cb = QCheckBox()
            cb.setChecked(it["on"] and not it.get("blocked"))
            cb.setProperty("fid", it["id"])
            if it.get("blocked"):
                cb.setEnabled(False)        # matériel insuffisant : case grisée, raison écrite dessous
            cb.toggled.connect(self.update_count)
            self.boxes.append(cb)
            h.addWidget(cb)
            icl = QLabel()
            icl.setPixmap(ic.icon_pixmap(it["icon"], t["accent"]))
            h.addWidget(icl)
            v = QVBoxLayout()
            v.setSpacing(0)
            v.addWidget(QLabel("<b>%s</b>" % it["title"]))
            d = QLabel(it["desc"])
            d.setWordWrap(True)
            d.setStyleSheet("color:%s;font-size:11px" % t["muted"])
            v.addWidget(d)
            if it.get("blocked"):
                why = QLabel(("Option grisée : " if it.get("force") else "Indisponible sur cet ordinateur : ") + it.get("reason", ""))
                why.setWordWrap(True)
                why.setStyleSheet("color:#c0392b;font-size:11px")
                v.addWidget(why)
                ic.ajouter_forcage(v, cb, it)
            h.addLayout(v, 1)
            if it["tag"]:
                c = QLabel(" %s " % it["tag"])
                c.setStyleSheet("background:%s;border-radius:8px;padding:2px 6px;color:%s;font-size:11px" % (t["chip"], t["muted"]))
                h.addWidget(c)
            row.mousePressEvent = (lambda e, box=cb: box.toggle() if box.isEnabled() else None)
            cb.setProperty("only_uninstall", bool(it.get("only_uninstall")))
            row.setVisible(not it.get("only_uninstall"))       # lignes « désinstallation seulement » : cachées à l'installation
            self.rows.append(row)
            lay.addWidget(row)
        lay.addStretch()
        scroll.setWidget(inner)
        l.addWidget(scroll, 1)
        return w

    def active_boxes(self):
        """Cases proposées dans le mode actuel (les lignes réservées à la désinstallation sont absentes à l'installation)."""
        return [cb for cb in self.boxes if self.mode == "uninstall" or not cb.property("only_uninstall")]

    def set_all(self, state):
        for cb in self.active_boxes():
            if cb.isEnabled():
                cb.setChecked(state)

    def update_count(self):
        act = self.active_boxes()
        n = sum(cb.isChecked() for cb in act)
        self.count.setText("<span style='color:%s'>%d sur %d sélectionnée(s)</span>" % (self.t["muted"], n, len(act)))
        if self.page == 1:
            self.b_next.setEnabled(n > 0)

    def selected(self):
        return [cb.property("fid") for cb in self.active_boxes() if cb.isChecked()]

    def texte_autorisation(self, action):
        if ROOT_AUTH == "pkexec" and not getattr(self, "mdp_secours", False):
            if action.startswith("retirer"):
                return ("Pour retirer l'imprimante virtuelle et vérifier les paquets système, une fenêtre du système va vous demander "
                        "votre mot de passe d'administrateur. Cet assistant ne le voit jamais et ne l'enregistre pas.")
            return ("Pour installer les paquets système, une fenêtre du système va vous demander votre mot de passe d'administrateur. "
                    "Cet assistant ne le voit jamais et ne l'enregistre pas.")
        return "Le mot de passe " + PW_NAME + " est nécessaire pour " + action + ". Il n'est jamais enregistré."

    def page_password(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addStretch()
        self.hero_pw = self.hero("shield", "Autorisation", self.texte_autorisation("installer les paquets système"))
        l.addWidget(self.hero_pw)
        self.pw = QLineEdit()
        self.pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw.setMaximumWidth(340)
        self.pw.setPlaceholderText("Mot de passe " + PW_NAME)
        self.pw.returnPressed.connect(self.next)
        self.pw_msg = QLabel("")
        self.pw_msg.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        if ROOT_AUTH == "pkexec":
            self.pw.setVisible(False)
            self.pw_msg.setText("Cliquez sur « Suivant » : la fenêtre d'autorisation du système s'ouvre.")
            self.pw_msg.setStyleSheet("color:%s" % self.t["muted"])
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(self.pw)
        row.addStretch()
        l.addSpacing(10)
        l.addLayout(row)
        l.addWidget(self.pw_msg)
        # Aide affichée si la fenêtre d'autorisation du système tarde (ou n'apparaît pas)
        self.auth_help = QWidget()
        ah = QVBoxLayout(self.auth_help)
        ah.setContentsMargins(0, 6, 0, 0)
        ah_lab = QLabel("La fenêtre du système n'apparaît pas ?")
        ah_lab.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        ah.addWidget(ah_lab)
        ah_row = QHBoxLayout()
        ah_row.addStretch()
        self.b_retry = QPushButton("Réessayer")
        self.b_retry.setToolTip("Relance la demande d'autorisation du système")
        self.b_retry.clicked.connect(self.auth_retry)
        self.b_pwd = QPushButton("Saisir le mot de passe ici")
        self.b_pwd.setToolTip("Abandonne la fenêtre du système et demande le mot de passe dans cet assistant")
        self.b_pwd.clicked.connect(self.auth_password)
        ah_row.addWidget(self.b_retry)
        ah_row.addWidget(self.b_pwd)
        ah_row.addStretch()
        ah.addLayout(ah_row)
        self.auth_help.setVisible(False)
        l.addWidget(self.auth_help)
        l.addStretch()
        return w

    def auth_help_arm(self):
        """Arme l'affichage de l'aide : si l'attente dure encore dans 10 secondes, les boutons apparaissent."""
        self.auth_token = getattr(self, "auth_token", 0) + 1
        jeton = self.auth_token
        QTimer.singleShot(10000, lambda: self.auth_help_show(jeton))

    def auth_help_show(self, jeton):
        if jeton == getattr(self, "auth_token", 0) and self.busy and getattr(self, "waiting_system", False):
            self.auth_help.setVisible(True)
            self.b_retry.setEnabled(True)
            self.b_pwd.setEnabled(True)

    def auth_help_hide(self):
        self.waiting_system = False
        self.auth_token = getattr(self, "auth_token", 0) + 1
        if hasattr(self, "auth_help"):
            self.auth_help.setVisible(False)

    def auth_retry(self):
        self.b_retry.setEnabled(False)
        self.auth_help.setVisible(False)
        self.pw_msg.setText("En attente de l'autorisation du système…")
        self.send("AUTHRETRY")
        self.auth_help_arm()

    def auth_password(self):
        self.b_retry.setEnabled(False)
        self.b_pwd.setEnabled(False)
        self.waiting_system = False
        self.send("AUTHPASS")

    def page_pkexec(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addStretch()
        cadre = QFrame()
        cadre.setObjectName("cadrepk")
        cadre.setStyleSheet("QFrame#cadrepk{background:#fff4b8;border:2px solid #d9a400;border-radius:10px}"
                            "QFrame#cadrepk QLabel{background:transparent;color:#000000}")
        cl = QVBoxLayout(cadre)
        cl.setContentsMargins(18, 14, 18, 14)
        cl.setSpacing(8)
        head = QHBoxLayout()
        tri = QLabel("\u26a0")
        tri.setStyleSheet("font-size:40px;color:#b37f00")
        head.addWidget(tri)
        titre = QLabel("<b style='font-size:17px'>Composant d'autorisation absent</b>")
        titre.setWordWrap(True)
        head.addWidget(titre, 1)
        cl.addLayout(head)
        txt = QLabel("Sur ce système, le composant « pkexec » n'est pas installé. C'est lui qui permet d'ouvrir la fenêtre d'autorisation "
                     "du système, sans que cet assistant ne voie votre mot de passe. Sous Debian, il s'installe en ligne de commande. "
                     "Ouvrez un terminal, tapez la commande ci-dessous, puis relancez l'installation :")
        txt.setWordWrap(True)
        cl.addWidget(txt)
        ligne = QHBoxLayout()
        code = QLineEdit(PKEXEC_HINT)
        code.setReadOnly(True)
        code.setStyleSheet("QLineEdit{background:#ffffff;color:#000000;border:1px solid #888;border-radius:6px;padding:8px;font-family:monospace;font-size:14px}")
        ligne.addWidget(code, 1)
        bc = QPushButton("Copier")
        bc.setToolTip("Copie la commande dans le presse-papiers")
        bc.setStyleSheet("QPushButton{padding:8px 14px}")
        bc.clicked.connect(lambda: (QApplication.clipboard().setText(PKEXEC_HINT), bc.setText("Copié ✓")))
        ligne.addWidget(bc)
        cl.addLayout(ligne)
        gras = QLabel("<b>Vous pouvez aussi continuer sans l'installer : cliquez sur « Suivant ».</b>")
        gras.setWordWrap(True)
        cl.addWidget(gras)
        risque = QLabel("Dans ce cas, l'assistant vous demandera votre mot de passe dans sa propre fenêtre. Il n'est ni enregistré ni envoyé "
                        "ailleurs : il reste en mémoire le temps de l'installation, puis il est effacé. La seule différence est que c'est cet "
                        "assistant, et non la fenêtre du système, qui le reçoit. Le risque est donc faible, mais la fenêtre du système reste "
                        "la solution la plus propre.")
        risque.setWordWrap(True)
        cl.addWidget(risque)
        l.addWidget(cadre)
        l.addStretch()
        return w

    def page_progress(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addStretch()
        self.hero_prog = self.hero("sync", "Installation en cours…", "Démarrage…")
        l.addWidget(self.hero_prog)
        l.addSpacing(8)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        l.addWidget(self.bar)
        self.steps_lab = QLabel()
        self.steps_lab.setWordWrap(True)
        self.steps_lab.setTextFormat(Qt.TextFormat.RichText)
        l.addWidget(self.steps_lab)
        l.addStretch()
        return w

    def page_packages(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.addWidget(self.hero("shield", "Paquets système",
                              "Seuls sont proposés les paquets que l'installeur avait ajoutés lui-même, que plus rien n'utilise "
                              "et que le système peut retirer sans rien casser. Rien n'est coché : ne cochez que ce dont vous n'avez plus besoin."))
        bar = QHBoxLayout()
        pa, pn = QPushButton("☑  Tout sélectionner"), QPushButton("☐  Tout désélectionner")
        pa.clicked.connect(lambda: [cb.setChecked(True) for cb in self.pk_boxes])
        pn.clicked.connect(lambda: [cb.setChecked(False) for cb in self.pk_boxes])
        bar.addWidget(pa)
        bar.addWidget(pn)
        bar.addStretch()
        l.addLayout(bar)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        self.pk_layout = QVBoxLayout(inner)
        self.pk_layout.setContentsMargins(0, 8, 6, 0)
        self.pk_layout.setSpacing(5)
        self.pk_layout.addStretch()
        scroll.setWidget(inner)
        l.addWidget(scroll, 1)
        self.pk_boxes = []
        return w

    def fill_packages(self, spec):
        t = self.t
        for cb in self.pk_boxes:
            cb.parentWidget().deleteLater()
        self.pk_boxes = []
        for item in filter(None, spec.split("|")):
            name, _, desc = item.partition("§")
            row = QFrame()
            row.setObjectName("row")
            row.setStyleSheet("QFrame#row{background:%s;border:1px solid %s;border-radius:8px}QLabel{background:transparent}" % (t["base"], t["line"]))
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 6, 10, 6)
            cb = QCheckBox()
            cb.setProperty("pkg", name)
            h.addWidget(cb)
            lab = QLabel("<b>%s</b><br><span style='color:%s'>%s</span>" % (htmlmod.escape(name, quote=False), t["muted"], htmlmod.escape(desc, quote=False)))
            h.addWidget(lab, 1)
            self.pk_layout.insertWidget(self.pk_layout.count() - 1, row)
            self.pk_boxes.append(cb)

    def page_done(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        self.hero_done = self.hero("shield", "Installation terminée", "Les nouvelles fonctions sont disponibles dans le clic droit de Dolphin.")
        l.addWidget(self.hero_done)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.done_lab = QLabel()
        self.done_lab.setTextFormat(Qt.TextFormat.RichText)
        self.done_lab.setWordWrap(True)
        self.done_lab.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.done_lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        inner = QWidget()
        il = QVBoxLayout(inner)
        il.setContentsMargins(0, 8, 6, 0)
        il.addWidget(self.done_lab)
        il.addStretch()
        scroll.setWidget(inner)
        l.addWidget(scroll, 1)
        return w

    def page_support(self):
        """Page facultative avant le résumé : présente la possibilité de soutenir le projet, sans insister."""
        import projet
        from PyQt6.QtGui import QDesktopServices
        from PyQt6.QtCore import QUrl
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        l.addWidget(self.hero("heart", "Soutenir le projet (facultatif)",
                              "Cette boîte à outils est libre et gratuite, et toutes ses fonctions le restent."))
        txt = QLabel("Ce projet représente de nombreuses heures de travail, réalisées sur mon temps libre. Si la boîte à outils vous est utile et que vous le souhaitez, vous pouvez soutenir son auteur. "
                     "C'est entièrement facultatif : un simple merci, un signalement de problème ou une suggestion aident tout autant.<br><br>"
                     "Vous pouvez aussi le faire plus tard, depuis le bouton « À propos » de l'éditeur de PDF.")
        txt.setWordWrap(True)
        txt.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        l.addWidget(txt)
        for nom, url in projet.liens_dons():
            b = QPushButton(nom)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _c=False, u=url: QDesktopServices.openUrl(QUrl(u)))
            l.addWidget(b)
        l.addStretch()
        return w

    def support_possible(self):
        if self.mode == "uninstall":
            return False
        try:
            import projet
            return projet.dons_actifs()
        except ImportError:
            return False

    # ---------- navigation ----------
    def send(self, *parts):
        try:
            os.write(self.res, ("\t".join(parts) + "\n").encode("utf-8"))
        except OSError:
            pass

    def keyPressEvent(self, e):
        # Entrée : on gère nous-mêmes (le champ mot de passe valide déjà par returnPressed).
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.focusWidget() is not getattr(self, "pw", None):
                self.next()
            e.accept()
            return
        super().keyPressEvent(e)

    def stop_running(self):
        """Fermer pendant l'installation : demande confirmation, puis arrête install.sh et ses commandes en cours."""
        uninstall = self.mode == "uninstall"
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Arrêter la désinstallation ?" if uninstall else "Arrêter l'installation ?")
        box.setText(("La désinstallation est en cours. Si vous l'arrêtez maintenant, ce qui est déjà retiré le reste ; "
                     "vous pourrez relancer l'installeur ensuite.\n\nArrêter maintenant ?") if uninstall else
                    ("L'installation est en cours. Si vous l'arrêtez maintenant, ce qui est déjà installé reste en place ; "
                     "vous pourrez relancer l'installeur ensuite.\n\nArrêter maintenant ?"))
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec() != QMessageBox.StandardButton.Yes:
            return
        dbg("arrêt demandé par l'utilisateur pendant l'opération")
        self.send("CANCEL")
        pp = os.getppid()
        try:
            with open("/proc/%d/cmdline" % pp, "rb") as fh:
                cmd = fh.read().decode("utf-8", "replace")
        except OSError:
            cmd = ""
        if "install" in cmd:                                  # on ne vise que l'installeur qui nous a lancés
            import signal, subprocess
            r = subprocess.run(["pgrep", "-P", str(pp)], capture_output=True, text=True)
            for pid in r.stdout.split():
                if pid.isdigit() and int(pid) != os.getpid():
                    try:
                        os.kill(int(pid), signal.SIGTERM)
                    except OSError:
                        pass
            try:
                os.kill(pp, signal.SIGTERM)
            except OSError:
                pass
        self.finish()

    def cancel(self):
        if self.busy and self.page == 2 and getattr(self, "waiting_system", False):
            self.send("CANCEL")            # attente de la fenêtre du système : on abandonne
            self.finish()
            return
        if self.busy:          # pendant la vérification du mot de passe : on attend ; pendant l'opération : confirmation
            if self.page == 3 and not getattr(self, "verifying", False):
                self.stop_running()
                return
            dbg("annulation ignorée (occupé)")
            return
        self.send("CANCEL")
        self.finish()

    def back(self):
        if self.page == 2 and PKEXEC_HINT:
            self.show_page(7)
        elif self.page in (1, 2):
            self.show_page(self.page - 1)
        elif self.page == 7:
            self.show_page(1)

    def next(self):
        if self.busy:
            return
        if self.page == 0:
            self.apply_mode("uninstall" if self.c_uninstall.active else "install")
            self.show_page(1)
        elif self.page == 1:
            if self.selected():
                self.show_page(7 if PKEXEC_HINT else 2)
        elif self.page == 7:
            self.show_page(2)
        elif self.page == 2:
            systeme = ROOT_AUTH == "pkexec" and not getattr(self, "mdp_secours", False)
            if not systeme and not self.pw.text():
                self.pw_msg.setText("<span style='color:#d33'>Saisissez le mot de passe.</span>")
                return
            self.busy = True
            self.b_next.setEnabled(False)
            self.b_back.setEnabled(False)
            self.pw.setReadOnly(True)
            self.pw_msg.setText("En attente de l'autorisation du système…" if systeme else "Vérification…")
            self.pw_msg.setStyleSheet("color:%s" % self.t["muted"])
            self.waiting_system = systeme
            if systeme:
                self.auth_help_arm()
            self.send("ACTION", self.mode)
            self.send("CHOICE", ",".join(self.selected()))
            self.send("PASS", "PKEXEC" if systeme else base64.b64encode(self.pw.text().encode("utf-8")).decode("ascii"))
        elif self.page == 5:
            self.busy = True
            self.send("PKGSEL", ",".join(cb.property("pkg") for cb in self.pk_boxes if cb.isChecked()))
            self.show_page(3)
        elif self.page == 6:
            self.show_page(4)
        elif self.page == 4:
            self.finish()

    def reject(self):
        if self.page == 2 and self.busy and getattr(self, "waiting_system", False):
            self.cancel()
        elif self.page in (0, 1, 2, 7) and not self.busy:
            self.cancel()      # Échap / fermer = annuler
        elif self.page == 3 and self.busy:
            self.stop_running()  # pendant l'opération : confirmation, puis arrêt propre

    def finish(self):
        if self.finished:
            return
        self.finished = True
        dbg("fermeture de l'assistant (finish)")
        self.timer.stop()
        for fd in (self.cmd, self.res):
            try:
                os.close(fd)
            except OSError:
                pass
        QDialog.done(self, 0)

    # ---------- messages de install.sh ----------
    def poll(self):
        try:
            self._poll()
        except Exception:
            dbg("EXCEPTION dans poll : " + traceback.format_exc())

    def _poll(self):
        try:
            data = os.read(self.cmd, 65536)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if not data:
            return
        self.buf += data
        while b"\n" in self.buf:
            line, self.buf = self.buf.split(b"\n", 1)
            self.handle(line.decode("utf-8", "replace"))

    def handle(self, line):
        try:
            self._handle(line)
        except Exception:
            dbg("EXCEPTION dans handle(%r) : %s" % (line[:80], traceback.format_exc()))

    def _handle(self, line):
        t = self.t
        key = line.split("\t", 1)[0].strip()
        if key in ("BADPASS", "NOAGENT", "GOODPASS", "CLOSE", "DONE", "PKGS"):
            dbg("reçu : " + key)
        if key in ("NOAGENT", "BADPASS", "GOODPASS"):
            self.auth_help_hide()
        if key == "NOAGENT":                             # pas de fenêtre d'autorisation du système : on saisit le mot de passe ici
            self.mdp_secours = True
            self.busy = False
            self.pw.setVisible(True)
            self.pw.setReadOnly(False)
            self.pw.clear()
            self.pw.setFocus()
            self.b_next.setEnabled(True)
            self.b_back.setEnabled(True)
            self.hero_pw.sub.setText(self.texte_autorisation("installer les paquets système"
                                                             if self.mode != "uninstall" else "retirer l'imprimante virtuelle et vérifier les paquets système"))
            self.pw_msg.setText("Le système ne peut pas afficher sa fenêtre d'autorisation : saisissez le mot de passe ici.")
            self.pw_msg.setStyleSheet("color:#d33")
            return
        if key == "BADPASS":
            self.busy = False
            self.b_next.setEnabled(True)
            self.b_back.setEnabled(True)
            if ROOT_AUTH == "pkexec" and not getattr(self, "mdp_secours", False):
                self.pw_msg.setText("Autorisation refusée ou fermée. Cliquez sur « Suivant » pour réessayer.")
                self.pw_msg.setStyleSheet("color:#d33")
                return
            self.pw.setReadOnly(False)
            self.pw.clear()
            self.pw.setFocus()
            self.pw_msg.setText("<span style='color:#d33'>Mot de passe incorrect. Réessayez.</span>")
            return
        if key == "GOODPASS":
            if self.mode == "uninstall":
                self.hero_prog.sub.setText("Vérification des paquets…")
            self.show_page(3)
            return
        if key == "PKGS":
            spec = line.split("\t", 1)[1] if "\t" in line else ""
            if spec.strip():
                self.fill_packages(spec)
                self.busy = False
                self.show_page(5)
            else:
                self.send("PKGSEL", "")
            return
        if key == "CLOSE":
            self.finish()
            return
        if key == "ASK":                                  # question posée par install.sh : fenêtre modale PAR-DESSUS l'assistant
            parts = line.split("\t")
            try:
                titre = base64.b64decode(parts[1]).decode("utf-8", "replace")
                texte = base64.b64decode(parts[2]).decode("utf-8", "replace").replace("\\n", "\n")
            except Exception:
                self.send("ANSWER", "no")
                return
            try:
                texte = i18n.tr_msg(texte)
                titre = i18n.tr(titre)
            except Exception:
                pass
            self.timer.stop()
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle(titre)
            box.setText(texte)
            box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            box.setDefaultButton(QMessageBox.StandardButton.Yes)
            box.setWindowModality(Qt.WindowModality.WindowModal)
            box.raise_()
            r = box.exec()
            self.timer.start(80)
            self.send("ANSWER", "yes" if r == QMessageBox.StandardButton.Yes else "no")
            return
        if key == "DONE":
            path = line.split("\t", 1)[1] if "\t" in line else ""
            try:
                with open(path, encoding="utf-8") as f:
                    html = f.read()
            except OSError:
                html = ""
            html = re.sub(r"^<table[^>]*>.*?</table><br>", "", html, count=1, flags=re.S)   # bandeau remplacé par l'en-tête
            repl = {"#ffffff": t["base"], "#f1f3f6": ui.mix(QColor(t["bg"]), QColor(t["fg"]), 0.07).name(),
                    "#555555": t["muted"], "#333333": t["fg"]}
            for a, b in repl.items():
                html = html.replace(a, b)
            html = html.replace("width='640'", "width='100%'")
            self.done_lab.setText(html)
            self.busy = False
            self.show_page(6 if self.support_possible() else 4)
            self.b_next.setEnabled(True)
            return
        # progression
        p = (line.split("\t") + [""] * 6)[:6]
        try:
            self.bar.setValue(int(float(p[0])))
        except ValueError:
            return
        k, n, name, text, lst = p[1], p[2], p[3], p[4], p[5]
        if k and n:
            self.hero_prog.title.setText("<span style='font-size:21px;font-weight:600'>Étape %s sur %s</span>" % (k, n))
            self.hero_prog.sub.setText("%s — %s" % (name, text))
        else:
            self.hero_prog.sub.setText(text)
        self.hero_prog._fit()                       # sous-titre plus long (anglais) : la hauteur suit, rien ne se chevauche
        chips = []
        for item in filter(None, lst.split("|")):
            state, _, label = item.partition(":")
            try:
                label = i18n.tr(label)
            except Exception:
                pass
            label = htmlmod.escape(label, quote=False).replace(" ", "&nbsp;")
            if state == "d":
                chips.append("<span style='color:%s'>✓&nbsp;%s</span>" % (t["ok"], label))
            elif state == "c":
                chips.append("<b style='color:%s'>⏳&nbsp;%s</b>" % (t["accent"], label))
            else:
                chips.append("<span style='color:%s'>·&nbsp;%s</span>" % (t["muted"], label))
        self.steps_lab.setText(" &nbsp; ".join(chips))


def main():
    if len(sys.argv) not in (4, 5, 6):
        return 2
    items = ic.load_catalog(sys.argv[1])
    if not items:
        return 3
    faulthandler.enable()
    sys.excepthook = _excepthook
    dbg("démarrage")
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("dolphin-scripts-installer")
    _ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "installer-icon.png")
    if os.path.isfile(_ico):
        from PyQt6.QtGui import QIcon as _QIcon
        app.setWindowIcon(_QIcon(_ico))
    w = Wizard(items, sys.argv[2], sys.argv[3],
               sys.argv[4] if len(sys.argv) > 4 else "", sys.argv[5] if len(sys.argv) > 5 else "")
    w.show()
    rc = app.exec()
    dbg("fin de la boucle Qt (code %s)" % rc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
