"""Conversion en PDF du menu Dolphin (convert_to_pdf.sh) : voir conversion_pdf_outils.sh."""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
r = subprocess.run(["bash", os.path.join(here, "conversion_pdf_outils.sh")], capture_output=True, text=True, timeout=200)
print(r.stdout, end="")
if r.returncode != 0 and "ÉCHEC" not in r.stdout:
    print("ÉCHEC le script de test a échoué :", r.stderr[-300:])
sys.stdout.flush(); os._exit(0)
