"""Résumé d'un long document (137 parties) : points et petites lignes répartis jusqu'à la dernière page (avant : seuls les
premiers étaient gardés), essentiel synthétisé par paquets (avant : trois premiers essentiels collés)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import pdf_ai
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
N = 137
parts = [{"essentiel": f"Résumé du bloc {i} : texte sur la section {i}.", "points": [{"page": i * 5 + 1, "texte": f"Point unique numéro {i} du manuel"}],
          "petites_lignes": [{"page": i * 5 + 2, "texte": f"Petite ligne unique numéro {i} à surveiller"}]} for i in range(N)]
class C:
    calls = []
    def generate_json(self, system, user, **k):
        n = user.count("Partie ")
        C.calls.append((n, len(user)))
        return {"essentiel": f"Synthèse de {n} parties."}
r = pdf_ai.merge_summaries(parts, C(), "normal")
last = max(p["page"] for p in r["points"]); lastp = (N - 1) * 5 + 1
ok(last >= lastp * 0.9, f"points jusqu'à la fin du document (page {last} sur {lastp})")
ok(min(p["page"] for p in r["points"]) <= 15, "et depuis le début")
ok(max(p["page"] for p in r["petites_lignes"]) >= lastp * 0.9, "petites lignes aussi jusqu'à la fin")
ok(len(r["points"]) <= 12 * 2 * 2 * 2 and len(r["points"]) > 24, f"nombre de points raisonnable ({len(r['points'])})")
ok(C.calls and max(n for n, _ in C.calls) <= 8, f"jamais plus de 8 parties dans une question à l'IA ({len(C.calls)} questions)")
ok(r["essentiel"].startswith("Synthèse de"), "essentiel = synthèse finale de l'IA")
r2 = pdf_ai.merge_summaries(parts, None, "normal")
ok("bloc 0 " in r2["essentiel"] and f"bloc {N - 1} " in r2["essentiel"], "sans IA : essentiels du début ET de la fin")
r3 = pdf_ai.merge_summaries(parts[:3], C(), "normal")
ok(len(r3["points"]) == 3 and r3["essentiel"].startswith("Synthèse de 3"), "petit document : comme avant")
sys.stdout.flush(); os._exit(0)
