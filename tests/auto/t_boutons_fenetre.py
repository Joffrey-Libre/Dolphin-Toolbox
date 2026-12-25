"""Les grandes fenêtres sont de vraies fenêtres, pas des « boîtes de dialogue » : Cinnamon et GNOME n'y mettent sinon que la croix."""
import os
ICI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(ICI, "..", "..", "scripts")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
for f, classes in (("pdf_page_picker.py", ["PdfPagePickerWindow"]), ("pdf_viewer.py", ["PageViewer"]), ("pdf_forms_ui.py", ["FormDialog"]),
                   ("advanced_rename.py", ["RenameWindow"]), ("find_duplicates.py", ["ResultsWindow"]), ("sync_folders.py", ["SyncWindow"]),
                   ("pdf_ai_review.py", ["ReviewDialog", "TranslateDialog", "SummaryDialog"])):
    src = open(os.path.join(S, f), encoding="utf-8").read()
    for c in classes:
        corps = src[src.index("class %s(" % c):]
        corps = corps[:corps.index("\n    def ", corps.index("super().__init__(")) if "\n    def " in corps[corps.index("super().__init__("):] else len(corps)]
        ok("self.setWindowFlags(Qt.WindowType.Window)" in corps, "%s : boutons Réduire / Agrandir" % c)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import sys, tempfile; sys.path.insert(0, S); os.environ["HOME"] = tempfile.mkdtemp()
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
app = QApplication([]); import pdf_page_picker as m
w = m.PdfPagePickerWindow(None, [])
ok(w.windowType() == Qt.WindowType.Window and bool(w.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint)
   and bool(w.windowFlags() & Qt.WindowType.WindowMinimizeButtonHint), "fenêtre de l'éditeur : vraie fenêtre, trois boutons")
os._exit(0)
