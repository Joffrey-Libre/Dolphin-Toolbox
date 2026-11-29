"""Tampons : la liste et le texte posé dans le PDF suivent la langue de l'éditeur (français / anglais), avec les mêmes clés."""
import os, sys, re, datetime
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import i18n, pdf_annot as A
def en(oui): i18n._lang = "en" if oui else "fr"
en(False); fr = A.stamp_items(); en(True); an = A.stamp_items()
ok([k for k, _ in fr] == [k for k, _ in an] and len(fr) == 10, "mêmes clés dans les deux langues (10 tampons)")
ok(dict(fr)["received"] == "REÇU" and dict(an)["received"] == "RECEIVED", "REÇU / RECEIVED")
ok(not any(re.search("[éèêàçù]", t) for _, t in an), "liste anglaise sans accent français")
for k, _ in an:
    en(False); f = A.stamp_text(k); en(True); e = A.stamp_text(k)
    if k not in ("custom",): ok(bool(f) and bool(e) and f != e or k == "today", f"tampon « {k} » : {f!r} / {e!r}")
d = datetime.date.today()
en(False); ok(A.stamp_text("scanned_on") == "NUMÉRISÉ le " + d.strftime("%d/%m/%Y"), "français : date jj/mm/aaaa")
en(True); ok(A.stamp_text("scanned_on").startswith("SCANNED on ") and str(d.year) in A.stamp_text("scanned_on"), "anglais : « SCANNED on 26 Nov 2026 »")
ok(A.stamp_text("paid_on", "01/02/2026") == "PAID on 01/02/2026", "date saisie conservée telle quelle")
ok(A.stamp_text("custom") is None, "texte libre : demandé à la personne")
