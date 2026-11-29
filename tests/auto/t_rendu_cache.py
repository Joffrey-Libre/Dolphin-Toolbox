import os as _o, tempfile as _t
# Le rendu haute résolution d'une page PDF est réutilisé à la réouverture (et refait si le PDF change)
import os, sys, tempfile, time
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PIL import Image
import pdf_render as R
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); Image.new("RGB",(1500,2100),(240,240,240)).save(d+"/a.pdf",resolution=200)
w=tempfile.mkdtemp()
p1=R.render_single_page_highres(d+"/a.pdf",1,w); m1=os.path.getmtime(p1); time.sleep(1.1)
p2=R.render_single_page_highres(d+"/a.pdf",1,w)
ok(p1==p2 and os.path.getmtime(p2)==m1,"deuxième ouverture : rendu réutilisé")
time.sleep(1.1); os.utime(d+"/a.pdf")
p3=R.render_single_page_highres(d+"/a.pdf",1,w)
ok(os.path.getmtime(p3)>m1,"PDF modifié : rendu refait")
