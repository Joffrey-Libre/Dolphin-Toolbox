#!/usr/bin/env python3
"""Rapports de comptes (KMyMoney, tableur, relevés de valeur nette…) : le PROGRAMME lit les chiffres, calcule et
contrôle les sommes ; l'IA ne fait que rédiger un court commentaire à partir de ces chiffres.

Pourquoi : un modèle de langage recopie mal les tableaux et ne sait pas additionner de façon fiable. Ici les
totaux affichés sont recomptés par le programme, et tout écart est signalé (page citée, différence chiffrée).

 - parse_rows      : lignes « libellé + montants » d'un texte de pages
 - looks_like_accounts : ce texte ressemble-t-il à un tableau de comptes ?
 - check_totals    : chaque ligne « Total… » est comparée à la somme des lignes qu'elle résume
 - build_result    : résultat au même format que le résumé classique (essentiel / points / petites_lignes)
 - write_comment   : commentaire de l'IA, refusé s'il cite un chiffre absent des données
"""
import re

_SP = "   "
_AMOUNT = re.compile(r"(?<![\d,.])-?\d{1,3}(?:[" + _SP + r"]\d{3})+(?:[,.]\d+)?(?!\d)|(?<![\d,.])-?\d+(?:[,.]\d+)?(?!\d)")
TOLERANCE = 0.015           # écart toléré (arrondis d'affichage) : un centime et demi


def parse_amount(tok):
    """'93 019,11' → 93019.11 ; '1.234,5' non géré (le point est pris pour une virgule) ; None si illisible."""
    t = re.sub("[" + _SP + "]", "", tok or "").replace(",", ".")
    if t.count(".") > 1:
        return None
    try:
        return float(t)
    except ValueError:
        return None


def fmt(x):
    """12345.6 → '12 345,60' (espace fine insécable pour les milliers)."""
    s = f"{abs(x):,.2f}".replace(",", " ").replace(".", ",")
    return ("-" if x < 0 else "") + s


def parse_rows(pages):
    """[(n, texte)] → lignes {page, label, vals, total} : un libellé suivi d'au moins un montant."""
    rows = []
    for n, text in pages:
        for line in (text or "").splitlines():
            line = line.strip()
            if not line:
                continue
            found = list(_AMOUNT.finditer(line))
            if not found:
                continue
            label = line[:found[0].start()].strip(" :-–\t")
            # un « libellé » qui n'est qu'un nombre (année, numéro de page) n'est pas une ligne de comptes
            if not re.search(r"[A-Za-zÀ-ÿ]{2,}", label):
                continue
            # un montant s'écrit avec des centimes ou un séparateur de milliers : un entier nu (année, n° de page) n'en est pas un
            if not any(re.search(r"[,.]\d|\d[" + _SP + r"]\d", m.group()) for m in found):
                continue
            vals = [parse_amount(m.group()) for m in found]
            if any(v is None for v in vals):
                continue
            rows.append({"page": n, "label": label, "vals": vals,
                         "total": bool(re.match(r"(?i)\s*total\b", label))})
    return rows


def looks_like_accounts(text):
    """Vrai si le texte est surtout un tableau de montants avec des lignes « Total »."""
    lines = [ln for ln in (text or "").splitlines() if ln.strip()]
    if len(lines) < 6:
        return False
    rows = parse_rows([(1, text)])
    totals = sum(1 for r in rows if r["total"])
    return totals >= 2 and len(rows) >= 6 and len(rows) >= 0.4 * len(lines)


def check_totals(rows):
    """Contrôle chaque ligne « Total » : elle doit valoir la somme des lignes simples qui la précèdent depuis le
    dernier total, OU la somme des totaux qui la précèdent (sous-totaux), OU la différence de deux totaux
    (« Total général » = revenus − dépenses). Renvoie la liste des écarts :
    {page, label, affiche, calcule, ecart}. Seule la dernière colonne (celle des totaux) est contrôlée."""
    issues, checked = [], 0
    leaf, subs = [], []                # lignes simples / totaux depuis le dernier « reset »
    prev_totals = []
    for r in rows:
        v = r["vals"][-1]
        if not r["total"]:
            if subs:                    # un nouveau bloc commence après des totaux : les anciens sont clos
                leaf, subs = [], []
            leaf.append(v)
            continue
        cands = []
        if leaf:
            cands.append(sum(leaf))
        if subs:
            cands.append(sum(subs))
        if len(prev_totals) >= 2:
            cands.append(prev_totals[-2] - prev_totals[-1])
            cands.append(prev_totals[-1] - prev_totals[-2])
            cands.append(sum(prev_totals))
        if cands:
            checked += 1
            if not any(abs(c - v) <= TOLERANCE for c in cands):
                best = min(cands, key=lambda c: abs(c - v))
                issues.append({"page": r["page"], "label": r["label"], "affiche": v, "calcule": best,
                               "ecart": round(v - best, 2)})
        subs.append(v)
        prev_totals.append(v)
        leaf = []
    return issues, checked


def facts(rows):
    """Chiffres relevés par le programme : totaux affichés, plus gros postes."""
    out = []
    for r in rows:
        if r["total"]:
            out.append({"page": r["page"], "texte": f"{r['label']} : {fmt(r['vals'][-1])}"})
    leaves = [r for r in rows if not r["total"]]
    leaves.sort(key=lambda r: abs(r["vals"][-1]), reverse=True)
    top = [{"page": r["page"], "texte": f"Poste important : {r['label']} : {fmt(r['vals'][-1])}"} for r in leaves[:5]]
    return out, top


def _numbers_in(text):
    return {parse_amount(m.group()) for m in _AMOUNT.finditer(text or "")} - {None}


def write_comment(facts_text, client):
    """Court commentaire de l'IA sur les chiffres déjà calculés. Renvoie '' si l'IA échoue ou cite un chiffre
    qui ne figure pas dans les données (jamais de nombre inventé)."""
    if client is None or not facts_text.strip():
        return ""
    system = ("Tu commentes des chiffres de comptes personnels en français, en 2 à 3 phrases simples. On te donne des "
              "chiffres DÉJÀ CALCULÉS : tu ne calcules rien, tu n'additionnes rien, tu ne cites AUCUN nombre qui ne soit "
              "pas dans la liste. Tu dis ce qui ressort (poste dominant, équilibre entre ce qui entre et ce qui sort). "
              "Réponds UNIQUEMENT en JSON : {\"commentaire\": \"...\"}.")
    try:
        r = client.generate_json(system, facts_text)
    except Exception:                       # noqa: BLE001 - un commentaire en moins ne doit jamais bloquer le rapport
        return ""
    txt = re.sub(r"\s+", " ", str((r or {}).get("commentaire") or "")).strip() if isinstance(r, dict) else ""
    if not txt:
        return ""
    allowed = _numbers_in(facts_text)
    for x in _numbers_in(txt):
        if x not in allowed and not (float(x).is_integer() and 0 <= x <= 12):     # « 12 mois », « 3 postes » tolérés
            return ""
    return txt


def build_result(pages, client=None):
    """Résultat au format du résumé classique, sans lecture par morceaux : tout est calculé par le programme."""
    rows = parse_rows(pages)
    totals, top = facts(rows)
    issues, checked = check_totals(rows)
    facts_text = "\n".join(f["texte"] for f in totals + top)
    comment = write_comment(facts_text, client)
    if rows:
        base = (f"Rapport de comptes : {len(rows)} lignes de chiffres lues, dont {len(totals)} total(aux). "
                + (f"{len(issues)} total(aux) affiché(s) ne correspondent pas à la somme recalculée : voir « Contrôles des "
                   "totaux »." if issues else (f"Les {checked} totaux contrôlés concordent avec les sommes recalculées."
                                                if checked else "Aucun total n'a pu être recalculé.")))
    else:
        base = "Aucune ligne de chiffres n'a pu être lue dans ce document."
    essentiel = (base + (" " + comment if comment else "")).strip()
    petites = [{"page": i["page"], "texte": f"{i['label']} affiché : {fmt(i['affiche'])} ; somme recalculée : "
                                           f"{fmt(i['calcule'])} (écart {fmt(i['ecart'])}). À vérifier dans le logiciel d'origine."}
               for i in issues]
    return {"essentiel": essentiel, "points": totals[:24] + top, "petites_lignes": petites,
            "lignes_lues": [{"page": r["page"], "texte": f"{r['label']} : " + " ; ".join(fmt(v) for v in r["vals"])} for r in rows],
            "checked": checked, "rows": len(rows), "comment": bool(comment)}
