#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Export des affaires TOTALEMENT inactives (ni activité ni commentaire depuis plus de 30 j),
avec les tâches en retard et les futures tâches associées.

Usage :
    python3 analyse_affaires.py activites.csv commentaires.csv opportunites.csv taches.csv

Jointures (à adapter si besoin dans le code) :
    Opportunités[Client / Prospect] = Activités[Société]
    Opportunités[ID Sellsy]        = Commentaires[ID OPPORTUNITE]
    Tâches[Liaisons]              = Opportunités[Identifiant / ID Sellsy / Client / contact]
      (Liaisons = liste séparée par des virgules, ex. "OPP-02746, CCPI, Cédric Kerebel")

Sortie : affaires_inactives.csv
"""
import csv
import sys

import zipfile
from xml.sax.saxutils import escape as _xml_escape

def _col_letter(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s

def write_xlsx(fileobj, headers, rows, prio_idx=0):
    """Écrit un vrai fichier .xlsx (pur stdlib) dans fileobj (chemin ou file-like).
    rows = liste de listes ; la colonne prio_idx (1/2/3) colore la ligne et le badge."""
    fills = ["none", "gray125", "1F3B57", "FDECEA", "FEF6E7", "F2FAF4", "D64541", "E8A13A", "2C8A4B"]
    cellxfs = ('<cellXfs count="8">'
               '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>'
               '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>'
               '<xf numFmtId="0" fontId="0" fillId="3" borderId="1" applyFill="1" applyBorder="1"/>'
               '<xf numFmtId="0" fontId="0" fillId="4" borderId="1" applyFill="1" applyBorder="1"/>'
               '<xf numFmtId="0" fontId="0" fillId="5" borderId="1" applyFill="1" applyBorder="1"/>'
               '<xf numFmtId="0" fontId="1" fillId="6" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>'
               '<xf numFmtId="0" fontId="1" fillId="7" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>'
               '<xf numFmtId="0" fontId="1" fillId="8" borderId="1" applyFont="1" applyFill="1" applyBorder="1"/>'
               '</cellXfs>')
    fills_xml = "".join(
        f'<fill><patternFill patternType="{"solid" if i >= 2 else ("none" if i == 0 else "gray125")}">'
        + (f'<fgColor rgb="FF{v}"/>' if i >= 2 else "") + '</patternFill></fill>'
        for i, v in enumerate(fills))
    styles_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                  '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                  '<fonts count="2"><font><sz val="11"/><name val="Arial"/></font>'
                  '<font><b/><sz val="11"/><color val="FFFFFF"/><name val="Arial"/></font></fonts>'
                  f'<fills count="{len(fills)}">{fills_xml}</fills>'
                  '<borders count="2"><border></border><border><left style="thin"><color val="FF999999"/></left><right style="thin"><color val="FF999999"/></right><top style="thin"><color val="FF999999"/></top><bottom style="thin"><color val="FF999999"/></bottom></border></borders>'
                  + cellxfs + '</styleSheet>')

    def cell_xml(col, row, val, style):
        v = _xml_escape(str(val))
        return f'<c r="{_col_letter(col)}{row}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{v}</t></is></c>'

    sheet_rows = ['<row r="1">' + "".join(cell_xml(c, 1, h, 1) for c, h in enumerate(headers)) + '</row>']
    for ri, row in enumerate(rows, start=2):
        try:
            prio = int(row[prio_idx])
        except (TypeError, ValueError):
            prio = 3
        row_style = {1: 2, 2: 3, 3: 4}.get(prio, 4)
        badge_style = {1: 5, 2: 6, 3: 7}.get(prio, 7)
        cells = "".join(cell_xml(ci, ri, val, badge_style if ci == prio_idx else row_style)
                        for ci, val in enumerate(row))
        sheet_rows.append(f'<row r="{ri}">{cells}</row>')
    sheet_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                 + "".join(sheet_rows) + '</sheetData></worksheet>')
    content_types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                     '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                     '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                '<sheets><sheet name="Affaires inactives" sheetId="1" r:id="rId1"/></sheets></workbook>')
    wb_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
               '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    with zipfile.ZipFile(fileobj, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        z.writestr("xl/styles.xml", styles_xml)
        z.writestr("xl/worksheets/sheet1.xml", sheet_xml)

from datetime import datetime, date

SEUIL_JOURS = 30
CREATION_MIN_JOURS = 90   # on ignore les opportunités créées depuis moins de 90 jours
OPP_CREATED = "Date de création"   # champ date de création dans les opportunités

# Champs à adapter selon vos exports :
OPP_KEY_ACT = "Client / Prospect"     # champ affaire côté opportunités, joint avec les activités
ACT_KEY = "Société"                   # champ correspondant dans les activités
OPP_KEY_COM = "ID Sellsy"             # champ affaire côté opportunités, joint avec les commentaires
COM_KEY = "ID OPPORTUNITE"           # champ correspondant dans les commentaires
ACT_DATE = "Date"                     # champ date dans les activités
COM_DATE = "DATE"                     # champ date dans les commentaires
TASK_DATE = "Date"                    # champ date dans les tâches
TASK_LINK = "Liaisons"                # champ de liaison dans les tâches
# Clés possibles d'une opportunité pour la jointure avec les tâches :
OPP_LINK_KEYS = ["Identifiant", "ID Sellsy", "Client / Prospect", "Nom contact",
                 "Civilité contact", "Prénom contact"]


def detecter_separateur(sample):
    for sep in (";", ",", "\t", "|"):
        if sample.count(sep) >= 2:
            return sep
    return ","


def lire_csv(chemin):
    with open(chemin, newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096)
        f.seek(0)
        sep = detecter_separateur(sample)
        try:
            rows = list(csv.DictReader(f, delimiter=sep))
        except csv.Error:
            f.seek(0)
            rows = list(csv.DictReader(f, delimiter=sep))
    # repli encodage Windows-1252 si beaucoup de caractères de remplacement
    if any("\ufffd" in (v or "") for r in rows for v in r.values()):
        with open(chemin, newline="", encoding="cp1252") as f:
            sample = f.read(4096)
            f.seek(0)
            rows = list(csv.DictReader(f, delimiter=detecter_separateur(sample)))
    return rows, sep


def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
                "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y",
                "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def norm(v):
    return (v or "").strip().lower()


def cles_opp(o):
    """Toutes les clés possibles d'une opportunité pour la jointure avec les tâches."""
    cles = set()
    for k in OPP_LINK_KEYS:
        v = norm(o.get(k))
        if v:
            cles.add(v)
    prenom, nomc = norm(o.get("Prénom contact")), norm(o.get("Nom contact"))
    if prenom and nomc:
        cles.add(f"{prenom} {nomc}")
    return cles


def main():
    if len(sys.argv) != 5:
        print("Usage : python3 analyse_affaires.py <activites.csv> <commentaires.csv> <opportunites.csv> <taches.csv>")
        sys.exit(1)

    activites, sep_a = lire_csv(sys.argv[1])
    commentaires, sep_c = lire_csv(sys.argv[2])
    opportunites, sep_o = lire_csv(sys.argv[3])
    taches, sep_t = lire_csv(sys.argv[4])
    print(f"Fichiers lus : {len(activites)} activités (sep '{sep_a}'), "
          f"{len(commentaires)} commentaires (sep '{sep_c}'), "
          f"{len(opportunites)} opportunités (sep '{sep_o}'), "
          f"{len(taches)} tâches (sep '{sep_t}')")

    for nom, rows, cle in (("activités", activites, ACT_KEY),
                           ("commentaires", commentaires, COM_KEY),
                           ("tâches", taches, TASK_DATE),
                           ("tâches", taches, TASK_LINK)):
        if rows and cle not in rows[0]:
            print(f"ERREUR : colonne '{cle}' introuvable dans {nom}. Colonnes : {list(rows[0].keys())}")
            sys.exit(1)
    for cle in (OPP_KEY_ACT, OPP_KEY_COM):
        if opportunites and cle not in opportunites[0]:
            print(f"ERREUR : colonne '{cle}' introuvable dans les opportunités. Colonnes : {list(opportunites[0].keys())}")
            sys.exit(1)

    # Dernière activité / dernier commentaire + nb total d'actions par affaire
    dernier_act = {}
    act_total = {}
    for a in activites:
        k = norm(a.get(ACT_KEY))
        d = parse_date(a.get(ACT_DATE))
        if k and d:
            if k not in dernier_act or d > dernier_act[k]:
                dernier_act[k] = d
            act_total[k] = act_total.get(k, 0) + 1

    dernier_com = {}
    com_total = {}
    for c in commentaires:
        k = norm(c.get(COM_KEY))
        d = parse_date(c.get(COM_DATE))
        if k and d:
            if k not in dernier_com or d > dernier_com[k]:
                dernier_com[k] = d
            com_total[k] = com_total.get(k, 0) + 1

    # Tâches par affaire : jointure sur n'importe quel token de "Liaisons"
    taches_par_opp = {}
    non_rattachees = 0
    for t in taches:
        d = parse_date(t.get(TASK_DATE))
        tokens = [norm(x) for x in (t.get(TASK_LINK) or "").split(",") if norm(x)]
        trouve = False
        for o in opportunites:
            if tokens and cles_opp(o) & set(tokens):
                trouve = True
                idx = id(o)
                taches_par_opp.setdefault(idx, []).append((d, t))
                break
        if not trouve:
            non_rattachees += 1

    aujourdhui = date.today()
    inactives = []
    for o in opportunites:
        # On ignore les opportunités créées récemment (moins de CREATION_MIN_JOURS jours)
        dc = parse_date(o.get(OPP_CREATED))
        if dc and (aujourdhui - dc).days < CREATION_MIN_JOURS:
            continue
        ka, kc = norm(o.get(OPP_KEY_ACT)), norm(o.get(OPP_KEY_COM))
        la, lc = dernier_act.get(ka), dernier_com.get(kc)
        nb_actions = act_total.get(ka, 0) + com_total.get(kc, 0)
        # Indice de priorité sur le volume total d'actions (activités + commentaires) :
        # 1 = 0 action, 2 = très peu (1 à 3), 3 = peu (4 et +) — seuils modifiables ici
        priorite = 1 if nb_actions == 0 else (2 if nb_actions <= 3 else 3)
        j_act = (aujourdhui - la).days if la else None
        j_com = (aujourdhui - lc).days if lc else None
        act_inactif = j_act is None or j_act > SEUIL_JOURS
        com_inactif = j_com is None or j_com > SEUIL_JOURS
        # On ne garde que les affaires inactives DES DEUX CÔTÉS
        if act_inactif and com_inactif:
            pb = []
            if j_act is None:
                pb.append("aucune activité")
            else:
                pb.append(f"dernière activité il y a {j_act} j")
            if j_com is None:
                pb.append("aucun commentaire")
            else:
                pb.append(f"dernier commentaire il y a {j_com} j")

            # Tâches associées à cette affaire
            liste_taches = taches_par_opp.get(id(o), [])
            en_retard = [d for d, t in liste_taches if d and d < aujourdhui]
            futures = [d for d, t in liste_taches if d and d >= aujourdhui]
            sans_date = [t for d, t in liste_taches if not d]
            prochaine = min(futures) if futures else None
            en_retard.sort()

            inactives.append({
                "id": o.get(OPP_KEY_COM, ""),
                "identifiant": o.get("Identifiant", ""),
                "client": o.get(OPP_KEY_ACT, ""),
                "nom": o.get("Nom", ""),
                "collaborateur": o.get("Collaborateur affecté", ""),
                "date_creation": dc.isoformat() if dc else "",
                "derniere_activite": la.isoformat() if la else "",
                "jours_activite": "" if j_act is None else j_act,
                "dernier_commentaire": lc.isoformat() if lc else "",
                "jours_commentaire": "" if j_com is None else j_com,
                "taches_ouvertes": len(liste_taches),
                "taches_en_retard": len(en_retard),
                "taches_futures": len(futures) + len(sans_date),
                "prochaine_tache": prochaine.isoformat() if prochaine else "",
                "actions_total": nb_actions,
                "priorite": priorite,
                "probleme": " + ".join(pb),
            })

    inactives.sort(key=lambda r: (r["priorite"], r["client"]))

    champs_xls = ["priorite", "id", "identifiant", "client", "nom", "collaborateur",
                  "date_creation", "derniere_activite", "jours_activite", "dernier_commentaire", "jours_commentaire",
                  "actions_total", "taches_ouvertes", "taches_en_retard", "taches_futures", "prochaine_tache", "probleme"]
    rows_xlsx = [[r[k] for k in champs_xls] for r in inactives]
    write_xlsx("affaires_inactives.xlsx", champs_xls, rows_xlsx, prio_idx=0)

    with open("affaires_inactives.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, delimiter=";", fieldnames=[
            "priorite", "id", "identifiant", "client", "nom", "collaborateur",
            "date_creation", "derniere_activite", "jours_activite",
            "dernier_commentaire", "jours_commentaire",
            "actions_total", "taches_ouvertes", "taches_en_retard", "taches_futures", "prochaine_tache", "probleme"])
        w.writeheader()
        w.writerows(inactives)

    total_retard = sum(r["taches_en_retard"] for r in inactives)
    total_futures = sum(r["taches_futures"] for r in inactives)
    print(f"\n{len(opportunites)} affaires analysées — {len(inactives)} affaires totalement inactives "
          f"(ni activité ni commentaire depuis plus de {SEUIL_JOURS} j).")
    print(f"Sur ces affaires inactives : {total_retard} tâche(s) en retard, {total_futures} tâche(s) à venir.")
    for p in (1, 2, 3):
        n = sum(1 for r in inactives if r["priorite"] == p)
        print(f"  Priorité {p} : {n} affaire(s)")
    if non_rattachees:
        print(f"Note : {non_rattachees} tâche(s) non rattachées à une opportunité (Liaisons sans correspondance).")
    print("Résultats exportés dans : affaires_inactives.csv et affaires_inactives.xlsx (couleurs conservées)")


if __name__ == "__main__":
    main()
