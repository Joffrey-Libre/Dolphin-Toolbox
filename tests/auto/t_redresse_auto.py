import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Redressement automatique : se coche tout seul avec le chargeur, reste au choix sur la vitre, ne touche pas une page droite.
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QTransform
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
from pdf_scanclean import detect_skew
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def page(angle):
    im=QImage(1240,1754,QImage.Format.Format_RGB32); im.fill(QColor("white")); p=QPainter(im); p.setFont(QFont("DejaVu Sans",14)); p.setPen(QColor("black"))
    for i in range(30): p.drawText(120,160+i*48,"Les cotisations d'assurance seront prélevées selon l'échéancier ci-dessus. "+str(i))
    p.end()
    if angle: im=im.transformed(QTransform().rotate(angle),Qt.TransformationMode.SmoothTransformation)
    return im
d=tempfile.mkdtemp(); page(2.5).save(d+"/a.png"); page(0).save(d+"/b.png"); page(-3).save(d+"/c.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.auto_orient_checkbox.setChecked(False); w.auto_edges_checkbox.setChecked(False)
w.import_paths([d+"/a.png",d+"/b.png",d+"/c.png"]); QTest.qWait(2500)
ids=list(w.grid_order)
for e in ids: w.page_entries[e]["dpi"]=150
ok(not w.auto_straight_checkbox.isChecked(),"case décochée au départ")
orig=[w.page_entries[e]["source_path"] for e in ids]
# vitre : rien ne se passe tant qu'elle n'est pas cochée
w.start_auto_straighten(ids,False); QTest.qWait(3000)
ok([w.page_entries[e]["source_path"] for e in ids]==orig and not w.auto_straight_checkbox.isChecked(),"vitre : case non cochée → rien n'est touché")
# chargeur : la case se coche toute seule et les pages de travers sont redressées
w.start_auto_straighten(ids,True)
ok(w.auto_straight_checkbox.isChecked(),"chargeur : la case se coche toute seule")
for _ in range(60):
    QTest.qWait(500)
    if not w._straight_timer.isActive(): break
new=[w.page_entries[e]["source_path"] for e in ids]
ok(new[0]!=orig[0] and new[2]!=orig[2],"les deux pages de travers sont redressées")
ok(new[1]==orig[1],"la page droite n'est pas touchée")
ang=[detect_skew(QImage(w.page_entries[e]["source_path"])) for e in (ids[0],ids[2])]
ok(all(a is None or abs(a)<0.6 for a in ang),f"inclinaison restante faible : {ang}")
ok(ids[0] in w.modified_entries and ids[1] not in w.modified_entries,"pages marquées modifiées (Restaurer possible)")
# restaurer
w.restore_original(ids[0]); ok(w.page_entries[ids[0]]["source_path"]==orig[0],"« Restaurer » ramène l'original")
# décochée à la main avec le chargeur : le choix est respecté tant qu'on reste au chargeur
w.auto_straight_checkbox.setChecked(False); w.start_auto_straighten(ids,True); ok(not w.auto_straight_checkbox.isChecked(),"chargeur de nouveau : décochage respecté")
# vitre cochée à la main : appliqué
w.auto_straight_checkbox.setChecked(True); w._last_scan_feeder=False; before=w.page_entries[ids[0]]["source_path"]
w.start_auto_straighten([ids[0]],False)
for _ in range(60):
    QTest.qWait(500)
    if not w._straight_timer.isActive(): break
ok(w.page_entries[ids[0]]["source_path"]!=before,"vitre cochée à la main : la page est redressée")
sys.stdout.flush(); os._exit(0)
