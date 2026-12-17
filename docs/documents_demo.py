"""Documents FICTIFS servant aux captures d'écran du mode d'emploi (aucune donnée réelle)."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas

EN = os.environ.get("DOLPHIN_LANG", "") == "en"      # captures en anglais : documents d'exemple en anglais aussi

def _entete(c, titre, y=275):
    c.setFont("Helvetica-Bold", 15); c.drawString(25 * mm, y * mm, titre)
    c.setStrokeColor(colors.HexColor("#3daee9")); c.setLineWidth(1.4); c.line(25 * mm, (y - 3) * mm, 185 * mm, (y - 3) * mm)

def courrier(chemin):
    c = canvas.Canvas(chemin, pagesize=A4)
    c.setFont("Helvetica", 10.5)
    for i, l in enumerate(["Camille Durand", "8 Lilac Street", "Exampleton EX1 2AB", "Phone: 01234 567 890"] if EN else
                          ["Camille Durand", "8 rue des Lilas", "77000 Exemple-sur-Seine", "Tél. : 01 23 45 67 89"]):
        c.drawString(25 * mm, (278 - 5.5 * i) * mm, l)
    for i, l in enumerate(["Horizon Services Ltd", "For the attention of Customer Service", "12 Republic Avenue", "London EX9 8ZZ"] if EN else
                          ["Société Horizon Services", "À l'attention du service clientèle", "12 avenue de la République", "75000 Paris"]):
        c.drawString(115 * mm, (262 - 5.5 * i) * mm, l)
    c.drawString(25 * mm, 232 * mm, "Exampleton, 12 October 2026" if EN else "Exemple-sur-Seine, le 12 octobre 2026")
    c.setFont("Helvetica-Bold", 10.5); c.drawString(25 * mm, 220 * mm, "Subject: request for an appointment to review my contract" if EN else
                                                     "Objet : demande de rendez-vous pour la révision de mon contrat")
    c.setFont("Helvetica", 10.5)
    corps = ["Madame, Monsieur,", "",
             "Je vous écris au sujet de mon contrat de maintenance, souscrit en mars 2024 sous la",
             "référence HZ-2024-0587. Il arrive à échéance le 31 décembre 2026 et je souhaiterais",
             "en discuter les conditions de renouvellement avant cette date.", "",
             "Pourriez-vous me proposer un rendez-vous, de préférence en fin de journée, à partir",
             "de 17 h 30 ? Je reste joignable par téléphone ou par courrier électronique à",
             "l'adresse camille.durand@exemple.fr.", "",
             "Dans l'attente de votre réponse, je vous prie d'agréer, Madame, Monsieur,",
             "l'expression de mes salutations distinguées.", "", "", "Camille Durand"]
    if EN:
        corps = ["Dear Sir or Madam,", "",
                 "I am writing to you about my maintenance contract, signed in March 2024 under",
                 "reference HZ-2024-0587. It expires on 31 December 2026 and I would like to",
                 "discuss the renewal terms before that date.", "",
                 "Could you offer me an appointment, preferably at the end of the day, from",
                 "5:30 p.m.? I can be reached by phone or by e-mail at",
                 "camille.durand@example.com.", "",
                 "I look forward to your reply.", "", "Yours faithfully,", "", "Camille Durand"]
    for i, l in enumerate(corps):
        c.drawString(25 * mm, (205 - 6.2 * i) * mm, l)
    c.showPage()
    _entete(c, "Appendix: contract summary" if EN else "Annexe : récapitulatif du contrat")
    c.setFont("Helvetica", 10.5)
    lignes = [("Référence", "HZ-2024-0587"), ("Date de signature", "14 mars 2024"), ("Durée", "34 mois"),
              ("Redevance mensuelle", "39,90 euros"), ("Prochaine échéance", "31 décembre 2026")]
    if EN:
        lignes = [("Reference", "HZ-2024-0587"), ("Date signed", "14 March 2024"), ("Duration", "34 months"),
                  ("Monthly fee", "39.90 euros"), ("Next renewal", "31 December 2026")]
    for i, (a, b) in enumerate(lignes):
        c.setFont("Helvetica-Bold", 10.5); c.drawString(25 * mm, (255 - 9 * i) * mm, a)
        c.setFont("Helvetica", 10.5); c.drawString(80 * mm, (255 - 9 * i) * mm, b)
    c.save()

def facture(chemin):
    c = canvas.Canvas(chemin, pagesize=A4)
    _entete(c, "INVOICE No. 2026-0412" if EN else "FACTURE n° 2026-0412")
    c.setFont("Helvetica", 10.5)
    c.drawString(25 * mm, 262 * mm, "Light Oak Workshop — 3 Workshop Lane, Exampleton EX1 3CD" if EN else
                 "Atelier du Bois Clair — 3 chemin des Ateliers, 77000 Exemple-sur-Seine")
    c.drawString(25 * mm, 252 * mm, "Customer: Camille Durand — 8 Lilac Street, Exampleton EX1 2AB" if EN else
                 "Client : Camille Durand — 8 rue des Lilas, 77000 Exemple-sur-Seine")
    y = 232
    c.setFillColor(colors.HexColor("#e8f4fb")); c.rect(25 * mm, (y - 2) * mm, 160 * mm, 8 * mm, fill=1, stroke=0); c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 10); c.drawString(28 * mm, y * mm + 1, "Item" if EN else "Désignation"); c.drawString(120 * mm, y * mm + 1, "Quantity" if EN else "Quantité"); c.drawString(160 * mm, y * mm + 1, "Amount" if EN else "Montant")
    c.setFont("Helvetica", 10)
    for i, (d, q, m) in enumerate(([("Oak wall shelf", "2", "180.00"), ("Fitting and fixings", "1", "60.00"), ("Delivery", "1", "25.00")] if EN else
                                    [("Étagère murale en chêne", "2", "180,00"), ("Pose et fixations", "1", "60,00"), ("Livraison", "1", "25,00")])):
        yy = y - 10 * (i + 1)
        c.drawString(28 * mm, yy * mm, d); c.drawString(125 * mm, yy * mm, q); c.drawRightString(182 * mm, yy * mm, ("€" + m) if EN else (m + " €"))
    c.setFont("Helvetica-Bold", 11); c.drawString(120 * mm, (y - 52) * mm, "Total incl. VAT" if EN else "Total TTC"); c.drawRightString(182 * mm, (y - 52) * mm, "€265.00" if EN else "265,00 €")
    c.setFont("Helvetica", 9); c.drawString(25 * mm, 40 * mm, "Payment by bank transfer within 30 days. Thank you for your custom." if EN else "Règlement par virement sous 30 jours. Merci de votre confiance.")
    c.save()

def formulaire(chemin):
    c = canvas.Canvas(chemin, pagesize=A4)
    _entete(c, "MEMBERSHIP APPLICATION — sample form" if EN else "DEMANDE D'INSCRIPTION — formulaire d'exemple")
    c.setFont("Helvetica", 10.5)
    f = c.acroForm
    champs = [("Nom", "nom"), ("Prénom", "prenom"), ("Adresse", "adresse"), ("Code postal", "cp"), ("Ville", "ville"), ("Téléphone", "tel")]
    if EN:
        champs = [("Last name", "nom"), ("First name", "prenom"), ("Address", "adresse"), ("Postcode", "cp"), ("Town", "ville"), ("Phone", "tel")]
    for i, (lib, nom) in enumerate(champs):
        y = 255 - 14 * i
        c.drawString(25 * mm, y * mm + 2, lib + (":" if EN else " :"))
        if nom == "cp":                 # code postal : une lettre par case
            f.textfield(name=nom, x=65 * mm, y=y * mm - 2, width=40 * mm, height=7 * mm, borderWidth=1, fontSize=10,
                        forceBorder=True, maxlen=5, fieldFlags="comb")
            continue
        f.textfield(name=nom, x=65 * mm, y=y * mm - 2, width=110 * mm, height=7 * mm, borderStyle="underlined", borderWidth=1, fontSize=10,
                    forceBorder=True, fieldFlags="required" if nom == "nom" else "")
    c.drawString(25 * mm, 160 * mm, "I accept the club rules" if EN else "J'accepte le règlement intérieur")
    f.checkbox(name="regl", x=100 * mm, y=158 * mm, size=5 * mm, buttonStyle="check", borderWidth=1, forceBorder=True, fieldFlags="")
    c.drawString(25 * mm, 148 * mm, "I would like to receive news by e-mail" if EN else "Souhaite recevoir les informations par e-mail")
    f.checkbox(name="info", x=130 * mm, y=146 * mm, size=5 * mm, buttonStyle="check", borderWidth=1, forceBorder=True, fieldFlags="")
    c.drawString(25 * mm, 120 * mm, "Signed at ____________________, on ____ / ____ / ________        Signature:" if EN else
                 "Fait à ____________________, le ____ / ____ / ________        Signature :")
    c.save()

def scan_incline(pdf_source, chemin_jpg, angle=2.4):
    """Une page « scannée » : photo légèrement penchée, fond gris et grain, pour illustrer Redresser et Nettoyer."""
    import fitz, random
    from PIL import Image, ImageFilter, ImageEnhance
    page = fitz.open(pdf_source)[0]
    pix = page.get_pixmap(dpi=105)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    img = ImageEnhance.Contrast(img).enhance(0.7).filter(ImageFilter.GaussianBlur(0.85))
    fond = Image.new("RGB", (int(img.width * 1.12), int(img.height * 1.08)), (96, 96, 100))
    rot = img.convert("RGBA").rotate(angle, expand=True, resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
    fond.paste(rot, ((fond.width - rot.width) // 2, (fond.height - rot.height) // 2), rot)
    random.seed(3); px = fond.load()
    for _ in range(fond.width * fond.height // 14):
        x, y = random.randrange(fond.width), random.randrange(fond.height); r, g, b = px[x, y]; d = random.randint(-14, 14)
        px[x, y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)))
    fond.save(chemin_jpg, quality=88)

def tout(dossier):
    os.makedirs(dossier, exist_ok=True)
    d = {k: os.path.join(dossier, k) for k in ("Courrier.pdf", "Facture.pdf", "Formulaire.pdf", "Scan-courrier.jpg")}
    courrier(d["Courrier.pdf"]); facture(d["Facture.pdf"]); formulaire(d["Formulaire.pdf"]); scan_incline(d["Courrier.pdf"], d["Scan-courrier.jpg"])
    return d
