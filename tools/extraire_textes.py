"""Liste les textes français affichés à l'écran par les scripts, avec « {} » pour les parties variables des f-strings.
Niveau 1 (défaut) : textes passés directement à une fonction d'affichage (setText, QLabel, QMessageBox…).
--tout : tous les textes ayant l'air français (plus large, à trier à la main).
Usage : python3 tools/extraire_textes.py [--tout] > textes.json"""
import ast, collections, glob, json, os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.join(ICI, "..", "scripts")
UI = set("""setText setToolTip setWindowTitle setStatusTip setPlaceholderText setTitle addItem addItems setItemText addTab
setTabText addAction addMenu addRow showMessage setLabelText information warning critical question about getText getInt
getDouble getItem getOpenFileName getSaveFileName getExistingDirectory QLabel QPushButton QCheckBox QRadioButton QGroupBox
QAction QToolButton QMessageBox setHeaderLabels setHorizontalHeaderLabels setInformativeText setDetailedText addButton
tip bouton etiquette encart ask confirm message info avertir erreur toast notify msg insertItem QProgressDialog Attente show
info_bulle set_tooltip _tb _tool_button ask_text ask_int hero stage _tool _slider Card _mode_button PasswordDialog ErreurCD drawText add_info_badge tt""".split())
FR = re.compile(r"[àâçéèêëîïôûùüœÀÉÈÊ…«»]|\b(le|la|les|des|une?|du|de|pour|avec|dans|sur|pages?|fichiers?|ouvrir|enregistrer|annuler|choisir|aucun|aucune|impossible|vous|votre|cliquez|nom|dossier|erreur)\b|^[A-ZÉ][a-zéèà]+( [a-zéèà]+)*$", re.I)

def txt(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return n.value
    if isinstance(n, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)

def chaines(n):
    t = txt(n)
    if t is not None:
        yield t
        return
    if isinstance(n, (ast.Tuple, ast.List)):
        for e in n.elts:
            yield from chaines(e)
    elif isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Mod)):
        yield from chaines(n.left)
        yield from chaines(n.right) if isinstance(n.op, ast.Add) else ()
    elif isinstance(n, ast.IfExp):
        yield from chaines(n.body)
        yield from chaines(n.orelse)

def nom(f):
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)

def valide(s):
    return len(s.strip()) > 1 and FR.search(s) and not re.fullmatch(r"[\W\d_{}]*", s)

def extraire(chemin, tout=False):
    arbre = ast.parse(open(chemin, encoding="utf-8").read())
    res = {}
    if tout:
        doc = {id(n.body[0].value) for n in ast.walk(arbre) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
               and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        morceaux = {id(v) for n in ast.walk(arbre) if isinstance(n, ast.JoinedStr) for v in n.values}
        for n in ast.walk(arbre):
            if id(n) in doc or id(n) in morceaux:
                continue
            t = txt(n)
            if t is not None and valide(t):
                res.setdefault(t, os.path.basename(chemin))
        return res
    for n in ast.walk(arbre):
        if isinstance(n, ast.Call) and nom(n.func) in UI:
            for a in list(n.args) + [k.value for k in n.keywords]:
                for s in chaines(a):
                    if valide(s):
                        res.setdefault(s, os.path.basename(chemin))
    return res

if __name__ == "__main__":
    tout = "--tout" in sys.argv
    out = {}
    for f in sorted(glob.glob(os.path.join(SCR, "*.py"))):
        if os.path.basename(f) in ("i18n.py", "i18n_en.py"):
            continue
        for t, o in extraire(f, tout).items():
            out.setdefault(t, o)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=0)
