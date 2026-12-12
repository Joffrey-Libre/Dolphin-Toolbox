"""Recto-verso semi-automatique : deux passes, versos remis à l'endroit, intercalage, écart, versos blancs."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QColor, QPainter, QFont
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
def page(path, text=None):
    im=QImage(800,1100,QImage.Format.Format_RGB32); im.fill(QColor("white"))
    if text:
        p=QPainter(im); p.setFont(QFont("DejaVu Sans",40)); p.drawText(80,200,text); p.drawText(80,500,text*3); p.end()
    im.save(path)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()

def make_scan(batches):
    """Fausse perform_scan : ajoute des pages (entrées + cartes) et mémorise leurs identifiants."""
    def fake(*a,**k):
        ids=[]
        for n,t in batches.pop(0):
            pth=f"{d}/{n}.png"; page(pth,t)
            eid=w.next_entry_id; w.next_entry_id+=1
            w.page_entries[eid]={"thumb_path":pth,"source_path":pth,"source_page":None,"is_image":True,"rotation":0,"dpi":300}
            w.add_card_to_grid(eid,pth); ids.append(eid)
        w._last_scan_ids=ids; return True
    return fake
def names(ids): return [_o.path.basename(w.page_entries[e]["source_path"])[:-4] for e in w.grid_order]
def answer(text_btn):
    """Fait répondre les boîtes QMessageBox construites à la main en cliquant le bouton nommé."""
    def ex(self):
        for b in self.buttons():
            if b.text()==text_btn: self.setProperty("clicked",b); self._c=b; return 0
        self._c=None; return 0
    QMessageBox.exec=ex
    QMessageBox.clickedButton=lambda self:getattr(self,"_c",None)
ARGS=("dev","Color",300,"X")
KW=dict(source="chargeur")
# --- cas normal : 3 feuilles, versos sortis à l'envers (V3,V2,V1)
w.perform_scan=make_scan([[("R1","a"),("R2","b"),("R3","c")],[("V3","x"),("V2","y"),("V1","z")]])
answer("Numériser les versos")
w.scan_semi_duplex(*ARGS,**KW)
ok(names(None)==["R1","V1","R2","V2","R3","V3"],f"intercalage recto/verso dans l'ordre : {names(None)}")
ok(len(w.cards)==6,"6 cartes dans la grille")
# --- annulation entre les deux passes
w2=m.PdfPagePickerWindow(None,[]); w2.pdf_path=d+"/y.pdf"; w2.work_dir_obj=tempfile.TemporaryDirectory(); w2.build_ui()
w_save=w; w=w2
w.perform_scan=make_scan([[("S1","a"),("S2","b")],[("W2","x"),("W1","y")]]); answer("Annuler")
w.scan_semi_duplex(*ARGS,**KW)
ok(names(None)==["S1","S2"],"annuler : les rectos restent seuls")
# --- écart de nombre : on refuse d'abord
w3=m.PdfPagePickerWindow(None,[]); w3.pdf_path=d+"/z.pdf"; w3.work_dir_obj=tempfile.TemporaryDirectory(); w3.build_ui(); w=w3
w.perform_scan=make_scan([[("A1","a"),("A2","b"),("A3","c")],[("B2","x"),("B1","y")]]); answer("Numériser les versos")
asked=[]; infos=[]
QMessageBox.information=staticmethod(lambda *a,**k:infos.append(a[2]))
QMessageBox.question=staticmethod(lambda *a,**k:(asked.append(a[2]),QMessageBox.StandardButton.Yes)[1])
w.scan_semi_duplex(*ARGS,**KW)
ok(infos and "3 recto" in infos[0] and "2 verso" in infos[0],"écart : les deux nombres sont affichés")
ok(names(None)==["A1","B1","A2","B2","A3"],f"écart accepté : intercalage puis reste à la fin : {names(None)}")
ok(not asked and infos and "il manque un verso" in infos[0] and "dernière feuille" in infos[0] and names(None)==["A1","B1","A2","B2","A3"],"un seul verso de moins : simple avertissement, sans question, intercalage fait")
# --- deux versos de moins : l'avertissement habituel (feuille mal prise)
w4=m.PdfPagePickerWindow(None,[]); w4.pdf_path=d+"/z4.pdf"; w4.work_dir_obj=tempfile.TemporaryDirectory(); w4.build_ui(); w=w4
w.perform_scan=make_scan([[("E1","a"),("E2","b"),("E3","c"),("E4","d")],[("F2","x"),("F1","y")]]); answer("Numériser les versos")
asked.clear()
QMessageBox.question=staticmethod(lambda *a,**k:(asked.append(a[2]),QMessageBox.StandardButton.Yes)[1])
w.scan_semi_duplex(*ARGS,**KW)
ok(asked and "4 recto" in asked[0] and "2 verso" in asked[0] and "mal prise ou prise deux fois" in asked[0] and "un verso de moins" not in asked[0],"deux versos de moins : avertissement habituel")
# --- versos blancs : signalés, gardés par défaut, retirés sur demande ; texte seul / numéro seul gardés
def run(choice):
    global w
    w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/q.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui()
    w.perform_scan=make_scan([[("C1","a"),("C2","b"),("C3","c")],[("D3",None),("D2","12"),("D1",None)]])
    seq=[]
    def ex(self):
        seq.append(self.windowTitle())
        for b in self.buttons():
            if b.text() in (choice,"Numériser les versos"):
                if self.windowTitle()=="Versos blancs" and b.text()!=choice: continue
                self._c=b; return 0
        self._c=None; return 0
    QMessageBox.exec=ex; QMessageBox.clickedButton=lambda self:getattr(self,"_c",None)
    w.scan_semi_duplex(*ARGS,**KW); return seq
seq=run("Tout garder")
ok("Versos blancs" in seq and len(w.grid_order)==6,"versos blancs signalés ; « Tout garder » ne retire rien")
seq=run("Retirer ces pages")
ok(names(None)==["C1","C2","D2","C3"],f"retrait confirmé : seuls D1 et D3 (blancs) partent, D2 (numéro) reste : {names(None)}")
ok(all(n.startswith("C") or n=="D2" for n in names(None)),"aucun recto retiré")
# --- dialogue : case visible seulement avec chargeur sans recto-verso
w._scan_pass=1; ok("Passe 1 sur 2" in w._scan_mode_line(True),"progression : passe 1 sur 2")
w._scan_pass=2; ok("Passe 2 sur 2" in w._scan_mode_line(True),"progression : passe 2 sur 2")
w._scan_pass=None; ok("vitre" in w._scan_mode_line(False) and "chargeur" in w._scan_mode_line(True),"progression : source indiquée")
print("fin")
import os as _x; _x._exit(0)
