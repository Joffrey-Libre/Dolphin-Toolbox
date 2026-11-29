#!/usr/bin/env python3
"""Banc d'essai des modèles Ollama pour l'assistant IA de l'éditeur PDF.

À lancer sur l'ordinateur qui fait tourner Ollama (aucun droit administrateur) :

    python3 tests/essai-modeles-ia.py mon-document.pdf  gemma4:12b  qwen3.5:9b

Sans nom de modèle, il essaie tous ceux que « ollama list » affiche.
Il lit le texte du PDF (pdftotext), demande à chaque modèle de repérer les noms et adresses,
et affiche pour chacun : le temps pris et les noms/adresses trouvés (les passages inventés, absents
du texte, sont écartés d'office). Les motifs fixes (IBAN, téléphone...) sont listés en tête, sans IA.
Un rapport est aussi écrit dans rapport-essai-ia.txt (à me renvoyer).
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import pdf_ai as ai  # noqa: E402


def pdf_text(path):
    try:
        t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.TimeoutExpired):
        t = ""
    return t


def ocr_text(path):
    """Scan sans texte : pdftoppm + tesseract (premier page seulement)."""
    tmp = "/tmp/essai-ia-page"
    try:
        subprocess.run(["pdftoppm", "-r", "200", "-f", "1", "-l", "1", "-png", path, tmp], check=True, timeout=120)
        png = [f for f in os.listdir("/tmp") if f.startswith("essai-ia-page") and f.endswith(".png")][0]
        return subprocess.run(["tesseract", "/tmp/" + png, "stdout", "-l", "fra"], capture_output=True,
                              text=True, timeout=240).stdout
    except Exception:                       # noqa: BLE001
        return ""


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    path, models = sys.argv[1], sys.argv[2:]
    text = pdf_text(path)
    if len(text.strip()) < 40:
        print("Peu de texte direct : lecture par OCR de la première page...")
        text = ocr_text(path)
    if not text.strip():
        print("Aucun texte lisible dans ce document.")
        return 1
    if not models:
        out = subprocess.run(["ollama", "list"], capture_output=True, text=True).stdout.splitlines()[1:]
        models = [l.split()[0] for l in out if l.strip()]
    pats = ai.find_patterns(text)
    lines = [f"Document : {path}  ({len(text)} caractères)",
             "Motifs fixes trouvés (sans IA) : " + (", ".join(f"{k}:{text[s:e].strip()}" for s, e, k in pats) or "aucun"), ""]
    for m in models:
        c = ai.OllamaClient(model=m)
        t0 = time.time()
        try:
            c.check()
            res = ai.ai_find_personal(text, c)
            raw_err = ""
        except ai.OllamaError as e:
            res, raw_err = [], str(e)
        dt = time.time() - t0
        lines.append(f"=== {m}  -  {dt:.1f} s" + (f"  -  ERREUR : {raw_err}" if raw_err else ""))
        for s, e, k in res:
            lines.append(f"   {k:8s} {text[s:e].strip()!r}")
        if not res and not raw_err:
            lines.append("   (rien trouvé)")
        lines.append("")
    rep = "\n".join(lines)
    print(rep)
    with open("rapport-essai-ia.txt", "w", encoding="utf-8") as fh:
        fh.write(rep)
    print("Rapport écrit dans rapport-essai-ia.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
