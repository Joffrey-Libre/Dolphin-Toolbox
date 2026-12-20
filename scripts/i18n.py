"""Traduction de la Boîte à outils Dolphin (français → anglais) sans toucher au code des fenêtres.

Principe : le français reste la langue du code. En anglais, tous les textes que Qt affiche (étiquettes, boutons,
info-bulles, menus, boîtes de dialogue…) passent par un filtre qui les remplace d'après le catalogue i18n_en.py.
Un texte absent du catalogue reste en français : rien ne peut casser.

La langue vient, dans l'ordre : de la variable DOLPHIN_LANG, du fichier ~/.config/dolphin-scripts/langue.txt
(« fr » ou « en », écrit par l'installeur ou le réglage de l'application), puis de la langue du système.

Les textes à parties variables (« 3 pages sélectionnées ») sont décrits par des modèles : « {} pages sélectionnées »
→ « {} pages selected »."""
import os
import re

LANG_FILE = os.path.expanduser("~/.config/dolphin-scripts/langue.txt")
LANGUES = (("fr", "Français"), ("en", "English"))

_lang = None
_exact = {}
_regex = []          # [(motif compilé, modèle anglais avec \1, \2…)]
_cache = {}
_installed = False
_manques = set() if os.environ.get("DOLPHIN_I18N_MANQUES") else None   # mise au point : textes sans traduction
if _manques is not None and os.environ["DOLPHIN_I18N_MANQUES"] not in ("", "1"):
    import atexit      # DOLPHIN_I18N_MANQUES=/chemin/fichier : la liste des textes sans traduction y est ajoutée à la sortie

    def _ecrire_manques():
        try:
            with open(os.environ["DOLPHIN_I18N_MANQUES"], "a", encoding="utf-8") as f:
                f.write("".join(t.replace("\n", "\\n") + "\n" for t in sorted(_manques)))
        except OSError:
            pass
    atexit.register(_ecrire_manques)


def langue():
    """« fr » ou « en »."""
    global _lang
    if _lang is None:
        v = os.environ.get("DOLPHIN_LANG", "").strip().lower()
        if v not in ("fr", "en"):
            try:
                with open(LANG_FILE, encoding="utf-8") as fh:
                    v = fh.read().strip().lower()
            except OSError:
                v = ""
        if v not in ("fr", "en"):
            sys_lang = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "fr").lower()
            v = "fr" if sys_lang.startswith("fr") or sys_lang in ("c", "posix") else "en"
        _lang = v
    return _lang


def set_langue(code):
    """Mémorise la langue choisie (prise en compte au prochain lancement)."""
    if code not in ("fr", "en"):
        return False
    try:
        os.makedirs(os.path.dirname(LANG_FILE), exist_ok=True)
        with open(LANG_FILE, "w", encoding="utf-8") as fh:
            fh.write(code + "\n")
        return True
    except OSError:
        return False


_PH = re.compile(r"\{\}|%[sd]")
_frag = []           # [(fragment français, anglais)] pour les textes assemblés morceau par morceau (HTML…)


def _charger():
    if _exact or _regex or _frag:
        return
    try:
        import i18n_en
    except ImportError:
        return
    for fr, en in i18n_en.CATALOGUE.items():
        if not en or en == fr:
            continue
        if _PH.search(fr):
            morceaux = _PH.split(fr)
            motif = "^" + "(.*?)".join(re.escape(m) for m in morceaux) + "$"
            n = [0]

            def rempl(_m):
                n[0] += 1
                return "\\g<%d>" % n[0]
            modele = _PH.sub(rempl, en.replace("\\", "\\\\"))
            try:
                _regex.append((re.compile(motif, re.S), modele))
            except re.error:
                pass
        else:
            _exact[fr] = en
            if len(fr) >= 10:
                _frag.append((fr, en))
    _frag.sort(key=lambda x: -len(x[0]))


def tr(texte):
    """Texte traduit dans la langue choisie (le français est renvoyé tel quel)."""
    if not isinstance(texte, str) or not texte or langue() == "fr":
        return texte
    r = _cache.get(texte)
    if r is not None:
        return r
    _charger()
    r = _exact.get(texte)
    if r is None:
        s = texte.strip()
        if s != texte and s in _exact:                       # espaces autour du texte conservés
            r = texte.replace(s, _exact[s], 1)
    if r is None:
        for motif, modele in _regex:
            m = motif.match(texte)
            if m:
                try:
                    r = m.expand(modele)
                except (re.error, IndexError):
                    r = None
                break
    if r is None:                                            # « Luminosité : » (deux-points à la française), « ↺ Texte » (pictogramme devant)
        m = re.match(r"^(\W*?)([^\W\d_].*?)(\s*:|\s*…|\s*\.\.\.)?$", texte, re.S)
        if m and m.group(2) in _exact and (m.group(1) or m.group(3)):
            fin = (m.group(3) or "").strip()
            r = m.group(1) + _exact[m.group(2)] + fin
    if r is None and "<" in texte and ">" in texte:          # HTML : morceaux de texte entre les balises
        protege = []
        base0 = texte
        if len(texte) > 12:                                  # 0) morceaux connus qui contiennent eux-mêmes des balises
            for fr, en in _frag:
                if "<" in fr and fr in base0:
                    base0 = base0.replace(fr, en)
        morceaux = re.split(r"(<[^>]*>)", base0)
        for i, m in enumerate(morceaux):                     # 1) textes connus tels quels (ou à parties variables) : mis à l'abri
            if m and not m.startswith("<") and m.strip():
                pre = re.match(r"^((?:[^\w&]|&nbsp;|&[a-z]+;)*)(.*?)((?:&nbsp;)*)$", m, re.S)
                cible = pre.group(2) if pre and pre.group(2) else m
                t = _complet(cible)
                if t is not None:
                    protege.append((pre.group(1) if cible is not m else "") + t + (pre.group(3) if cible is not m else ""))
                    morceaux[i] = "\x00%d\x00" % (len(protege) - 1)
        base = "".join(morceaux)
        if len(base) > 12:                                   # 2) morceaux longs connus, même s'ils enjambent des balises
            for fr, en in _frag:
                if fr in base:
                    base = base.replace(fr, en)
        morceaux = re.split(r"(<[^>]*>)", base)
        for i, m in enumerate(morceaux):                     # 3) le reste, morceau par morceau
            if m and not m.startswith("<") and m.strip() and "\x00" not in m:
                morceaux[i] = tr(m)
        base = "".join(morceaux)
        for k, v in enumerate(protege):
            base = base.replace("\x00%d\x00" % k, v)
        if base != texte:
            r = base
    if r is None and len(texte) > 12:                        # texte assemblé : on remplace les morceaux connus
        t = texte
        for fr, en in _frag:
            if fr in t:
                t = t.replace(fr, en)
        if t != texte:
            r = t
    if r is None:
        r = texte
        if _manques is not None:
            _manques.add(texte)
    if len(_cache) < 20000:
        _cache[texte] = r
    return r


def _complet(t):
    """Traduction exacte (texte connu ou modèle à parties variables), sans remplacement partiel."""
    _charger()
    if t in _exact:
        return _exact[t]
    for motif, modele in _regex:
        m = motif.match(t)
        if m:
            return re.sub(r"\\g<(\d+)>", lambda x: tr_msg(m.group(int(x.group(1)))), modele)
    return None


def tr_msg(texte):
    """Message d'installeur (kdialog) : le texte entier, puis paragraphe par paragraphe, puis ligne par ligne."""
    if not isinstance(texte, str) or not texte or langue() == "fr":
        return texte
    r = _complet(texte)
    if r is not None:
        return r

    def ligne(x):
        r = _complet(x)
        return r if r is not None else tr(x)

    def bloc(b):
        r = _complet(b)
        if r is not None:
            return r
        return "".join(ligne(x) if i % 2 == 0 else x for i, x in enumerate(re.split(r"(\\n|\n)", b)))
    return "".join(bloc(x) if i % 2 == 0 else x for i, x in enumerate(re.split(r"(\\n\\n|\n\n)", texte)))



# ── Filtre Qt ────────────────────────────────────────────────────────────────
def _envelopper(classe, nom, positions):
    """Remplace classe.nom par une version qui traduit les arguments texte aux positions données."""
    orig = getattr(classe, nom, None)
    if orig is None or getattr(orig, "_i18n", False):
        return

    def f(self, *a, **k):
        a = list(a)
        for p in positions:
            if p < len(a) and isinstance(a[p], str):
                a[p] = tr(a[p])
        return orig(self, *a, **k)
    f._i18n = True
    try:
        setattr(classe, nom, f)
    except (TypeError, AttributeError):
        pass


def _envelopper_statique(classe, nom, positions):
    orig = classe.__dict__.get(nom)
    if orig is None:
        return
    fonction = getattr(classe, nom)
    if getattr(fonction, "_i18n", False):
        return

    def f(*a, **k):
        a = list(a)
        for p in positions:
            if p < len(a) and isinstance(a[p], str):
                a[p] = tr(a[p])
        return fonction(*a, **k)
    f._i18n = True
    try:
        setattr(classe, nom, staticmethod(f))
    except (TypeError, AttributeError):
        pass


def _constructeur(classe, positions):
    """Traduit les textes passés au constructeur (QLabel("texte"), QPushButton("texte", parent)…)."""
    orig = classe.__init__
    if getattr(orig, "_i18n", False):
        return

    def f(self, *a, **k):
        a = list(a)
        for p in positions:
            if p < len(a) and isinstance(a[p], str):
                a[p] = tr(a[p])
        orig(self, *a, **k)
    f._i18n = True
    try:
        classe.__init__ = f
    except (TypeError, AttributeError):
        pass


def _listes_deroulantes(QComboBox):
    """Listes déroulantes : le texte affiché est traduit, mais currentText()/itemText() rendent le texte d'origine
    (français), car le code compare ces textes ou s'en sert comme clés."""
    def orig_de(self):
        d = self.__dict__.get("_i18n_orig")
        if d is None:
            d = self._i18n_orig = {}
        return d

    def noter(self, fr, en):
        if isinstance(fr, str) and en != fr:
            orig_de(self).setdefault(en, fr)

    o_add, o_ins, o_set = QComboBox.addItem, QComboBox.insertItem, QComboBox.setItemText
    o_cur, o_item, o_find, o_setcur = QComboBox.currentText, QComboBox.itemText, QComboBox.findText, QComboBox.setCurrentText

    def addItem(self, *a, **k):
        a = list(a)
        for p in (0, 1):
            if p < len(a) and isinstance(a[p], str):
                fr, a[p] = a[p], tr(a[p])
                noter(self, fr, a[p])
                break
        return o_add(self, *a, **k)

    def insertItem(self, i, *a, **k):
        a = list(a)
        for p in (0, 1):
            if p < len(a) and isinstance(a[p], str):
                fr, a[p] = a[p], tr(a[p])
                noter(self, fr, a[p])
                break
        return o_ins(self, i, *a, **k)

    def setItemText(self, i, t):
        fr, t = t, tr(t)
        noter(self, fr, t)
        return o_set(self, i, t)

    def addItems(self, libelles):
        for t in list(libelles):
            addItem(self, t)

    def currentText(self):
        t = o_cur(self)
        return orig_de(self).get(t, t)

    def itemText(self, i):
        t = o_item(self, i)
        return orig_de(self).get(t, t)

    def findText(self, t, *a, **k):
        return o_find(self, tr(t) if isinstance(t, str) else t, *a, **k)

    def setCurrentText(self, t):
        return o_setcur(self, tr(t) if isinstance(t, str) else t)
    for nom, f in (("addItem", addItem), ("insertItem", insertItem), ("setItemText", setItemText), ("addItems", addItems),
                   ("currentText", currentText), ("itemText", itemText), ("findText", findText),
                   ("setCurrentText", setCurrentText)):
        try:
            setattr(QComboBox, nom, f)
        except (TypeError, AttributeError):
            pass


_BOUTONS_EN = {"Ok": "OK", "Cancel": "Cancel", "Yes": "Yes", "No": "No", "Close": "Close", "Save": "Save", "Discard": "Discard",
               "Apply": "Apply", "Reset": "Reset", "Open": "Open", "Help": "Help", "Abort": "Abort", "Retry": "Retry",
               "Ignore": "Ignore", "RestoreDefaults": "Restore Defaults", "YesToAll": "Yes to All", "NoToAll": "No to All",
               "SaveAll": "Save All", "SaveAs": "Save As"}
_garde_filtre = []


def _boutons_standard_en(W, C):
    """Boutons standard (OK, Annuler, Oui, Non…) des boîtes Qt : le thème KDE les écrit dans la langue du système ;
    on les remet en anglais à l'affichage, quelle que soit la langue du système."""
    defauts = {}

    def defaut(sb):
        """Texte que le thème donne d'office à ce bouton standard (dans la langue du système)."""
        if sb.name not in defauts:
            essai = W.QDialogButtonBox()
            defauts[sb.name] = essai.addButton(sb).text()
            essai.deleteLater()
        return defauts[sb.name]

    def corriger(boite):
        for b in boite.buttons():
            sb = boite.standardButton(b)
            # seulement le texte d'office : un texte choisi par le programme (« Uninstall »…) reste tel quel
            if sb.name in _BOUTONS_EN and b.text() == defaut(sb) and b.text().replace("&", "") != _BOUTONS_EN[sb.name]:
                b.setText(_BOUTONS_EN[sb.name])

    class Filtre(C.QObject):
        def eventFilter(self, obj, ev):
            try:
                if ev.type() == C.QEvent.Type.Show and isinstance(obj, W.QDialogButtonBox):
                    corriger(obj)
            except Exception:
                pass
            return False

    orig = W.QApplication.__init__

    def init(self, *a, **k):
        orig(self, *a, **k)
        f = Filtre(self)
        _garde_filtre.append(f)
        self.installEventFilter(f)
    init._i18n = True
    if not getattr(orig, "_i18n", False):
        W.QApplication.__init__ = init


def installer():
    """Active la traduction dans Qt (sans effet en français). À appeler avant de créer les fenêtres."""
    global _installed
    if _installed or langue() == "fr":
        return
    _installed = True
    os.environ["LANGUAGE"] = "en"                            # textes standard de KDE/Qt (Annuler, Oui…) en anglais aussi
    try:
        from PyQt6 import QtWidgets, QtGui, QtCore
    except ImportError:
        return
    W = QtWidgets
    try:
        QtCore.QLocale.setDefault(QtCore.QLocale(QtCore.QLocale.Language.English))
    except Exception:
        pass
    _boutons_standard_en(QtWidgets, QtCore)
    for cls, noms in (
        (W.QWidget, ("setToolTip", "setWindowTitle", "setStatusTip", "setWhatsThis")),
        (W.QLabel, ("setText",)),
        (W.QAbstractButton, ("setText",)),
        (W.QGroupBox, ("setTitle",)),
        (W.QLineEdit, ("setPlaceholderText",)),
        (W.QTextEdit, ("setPlaceholderText",)),
        (W.QPlainTextEdit, ("setPlaceholderText",)),
        (W.QMenu, ("setTitle",)),
        (W.QProgressDialog, ("setLabelText",)),
        (W.QStatusBar, ("showMessage",)),
        (QtGui.QAction, ("setText", "setToolTip", "setStatusTip", "setIconText")),
    ):
        for nom in noms:
            _envelopper(cls, nom, (0,))
    _envelopper(W.QTabWidget, "addTab", (1, 2))
    _envelopper(W.QTabWidget, "setTabText", (1,))
    _envelopper(W.QTabWidget, "setTabToolTip", (1,))
    _envelopper(W.QTreeWidgetItem, "setText", (1,))
    _envelopper(W.QTreeWidgetItem, "setToolTip", (1,))
    _envelopper(W.QListWidgetItem, "setText", (0,))
    _envelopper(W.QListWidgetItem, "setToolTip", (0,))
    _envelopper(W.QTableWidgetItem, "setText", (0,))
    _envelopper(W.QTableWidgetItem, "setToolTip", (0,))
    _envelopper(W.QMenu, "addAction", (0, 1))
    _envelopper(W.QMenu, "addMenu", (0, 1))
    _envelopper(W.QToolBar, "addAction", (0, 1))
    _envelopper(W.QMenuBar, "addMenu", (0, 1))
    _envelopper(W.QFormLayout, "addRow", (0,))
    _envelopper(W.QDialogButtonBox, "addButton", (0,))
    _envelopper(W.QMessageBox, "addButton", (0,))          # addButton("texte", rôle)
    for nom in ("setLabelText", "setOkButtonText", "setCancelButtonText"):
        _envelopper(W.QInputDialog, nom, (0,))
    _envelopper(W.QFileDialog, "setLabelText", (1,))
    _envelopper(W.QFileDialog, "setNameFilter", (0,))
    for cls in (W.QSpinBox, W.QDoubleSpinBox):
        for nom in ("setSuffix", "setPrefix", "setSpecialValueText"):
            _envelopper(cls, nom, (0,))
    _envelopper(W.QMessageBox, "setWindowTitle", (0,))      # le titre d'une boîte de message n'est pas pris par l'enveloppe de QWidget
    _envelopper(W.QDialog, "setWindowTitle", (0,))
    _envelopper(W.QMessageBox, "setText", (0,))
    _envelopper(W.QMessageBox, "setInformativeText", (0,))
    _envelopper(W.QMessageBox, "setDetailedText", (0,))
    _envelopper(W.QTreeWidget, "setHeaderLabels", ())      # listes : traité à part ci-dessous
    for nom in ("information", "warning", "critical", "question"):
        _envelopper_statique(W.QMessageBox, nom, (1, 2))
    _envelopper_statique(W.QMessageBox, "about", (1, 2))
    for nom in ("getText", "getInt", "getDouble", "getItem", "getMultiLineText"):
        _envelopper_statique(W.QInputDialog, nom, (1, 2))
    for nom in ("getOpenFileName", "getOpenFileNames", "getSaveFileName", "getExistingDirectory"):
        _envelopper_statique(W.QFileDialog, nom, (1,))
    _listes_deroulantes(W.QComboBox)
    # Listes de libellés (en-têtes de tableaux…)
    for cls, nom in ((W.QTreeWidget, "setHeaderLabels"), (W.QTableWidget, "setHorizontalHeaderLabels"),
                     (W.QTableWidget, "setVerticalHeaderLabels")):
        orig = getattr(cls, nom, None)
        if orig is None:
            continue

        def f(self, libelles, _o=orig):
            return _o(self, [tr(x) if isinstance(x, str) else x for x in libelles])
        try:
            setattr(cls, nom, f)
        except (TypeError, AttributeError):
            pass
    # Constructeurs à texte : QLabel("…"), QPushButton("…"), QCheckBox("…"), QGroupBox("…"), QAction("…")
    for modu, nom, pos in ((W, "QLabel", (0,)), (W, "QPushButton", (0, 1)), (W, "QCheckBox", (0,)),
                           (W, "QRadioButton", (0,)), (W, "QGroupBox", (0,)), (W, "QToolButton", ()),
                           (QtGui, "QAction", (0, 1))):
        if pos:
            _constructeur(getattr(modu, nom), pos)


def _appimage():
    try:
        import projet
        return bool(projet.APPIMAGE)
    except Exception:                                         # noqa: BLE001
        return False


def drapeau(code, largeur=36, hauteur=24):
    """Petite image du drapeau (« fr » ou « en »), dessinée ici : identique sur toutes les distributions, sans police ni fichier."""
    from PyQt6.QtGui import QPixmap, QPainter, QColor, QPen
    pix = QPixmap(largeur, hauteur)
    pix.fill(QColor("#ffffff"))
    p = QPainter(pix)
    if code == "fr":
        p.fillRect(0, 0, largeur // 3, hauteur, QColor("#0055a4"))
        p.fillRect(largeur - largeur // 3, 0, largeur // 3, hauteur, QColor("#ef4135"))
    else:
        bleu, rouge, blanc = QColor("#012169"), QColor("#c8102e"), QColor("#ffffff")
        p.fillRect(0, 0, largeur, hauteur, bleu)
        for couleur, epaisseur in ((blanc, hauteur * 0.2), (rouge, hauteur * 0.09)):
            p.setPen(QPen(couleur, epaisseur))
            p.drawLine(0, 0, largeur, hauteur)
            p.drawLine(0, hauteur, largeur, 0)
        p.fillRect(0, int(hauteur * 0.5 - hauteur * 0.17), largeur, int(hauteur * 0.34), blanc)
        p.fillRect(int(largeur * 0.5 - largeur * 0.085), 0, int(largeur * 0.17), hauteur, blanc)
        p.fillRect(0, int(hauteur * 0.5 - hauteur * 0.1), largeur, int(hauteur * 0.2), rouge)
        p.fillRect(int(largeur * 0.5 - largeur * 0.05), 0, int(largeur * 0.1), hauteur, rouge)
    p.setPen(QPen(QColor("#00000055"), 1))
    p.drawRect(0, 0, largeur - 1, hauteur - 1)
    p.end()
    return pix


def selecteur_langue(parent=None):
    """Liste « Français / English » avec drapeaux : mémorise le choix ; il s'applique au prochain lancement de l'outil."""
    from PyQt6.QtWidgets import QComboBox, QMessageBox
    from PyQt6.QtGui import QIcon
    liste = QComboBox(parent)
    for code, nom in LANGUES:
        if _appimage():
            liste.addItem(QIcon(drapeau(code)), nom, code)
        else:
            liste.addItem(nom, code)
    liste.setCurrentIndex([c for c, _ in LANGUES].index(langue()))
    liste.setToolTip(tr("Langue des fenêtres. Le changement s'applique à la prochaine ouverture de l'outil."))

    def change(_):
        code = liste.currentData()
        if code != langue() and set_langue(code):
            # message dans la NOUVELLE langue (c'est elle que la personne vient de choisir)
            if code == "en":
                QMessageBox.information(liste, "Language", "The language will change the next time you open the tool.")
            else:
                QMessageBox.information(liste, "Langue", "La langue changera à la prochaine ouverture de l'outil.")
    liste.currentIndexChanged.connect(change)
    return liste


if __name__ == "__main__":                                   # python3 i18n.py --kd arg1 arg2… : arguments traduits, séparés par un octet nul
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--lang":
        sys.stdout.write(langue())
    elif len(sys.argv) > 1 and sys.argv[1] == "--desktop":      # récrit Name=/Comment=/GenericName= de fichiers .desktop
        for chemin in sys.argv[2:]:
            try:
                with open(chemin, encoding="utf-8") as fh:
                    lignes = fh.read().split("\n")
                neuf = []
                for l in lignes:
                    m = re.match(r"^(Name|Comment|GenericName)=(.*)$", l)
                    neuf.append("%s=%s" % (m.group(1), tr_msg(m.group(2))) if m else l)
                if neuf != lignes:
                    with open(chemin, "w", encoding="utf-8") as fh:
                        fh.write("\n".join(neuf))
            except OSError:
                pass
    elif len(sys.argv) > 1 and sys.argv[1] == "--kd":
        sys.stdout.write("".join(tr_msg(a) + "\0" for a in sys.argv[2:]))
