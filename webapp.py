#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web app locale : affaires TOTALEMENT inactives (ni activité ni commentaire depuis plus de 30 j),
avec tâches en retard/futures et indice de priorité (1 = 0 action, 2 = très peu, 3 = peu).

Lancement :
    python3 webapp.py
Puis ouvrir http://localhost:8000 dans le navigateur. Arrêt : Ctrl+C.

Jointures :
    Opportunités[Client / Prospect] = Activités[Société]
    Opportunités[ID Sellsy]        = Commentaires[ID OPPORTUNITE]
    Tâches[Liaisons]               = Opportunités[Identifiant / ID Sellsy / Client / contact]
"""
import csv
import io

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
from http.server import BaseHTTPRequestHandler, HTTPServer

SEUIL_JOURS = 30
CREATION_MIN_JOURS = 90   # on ignore les opportunités créées depuis moins de 90 jours
OPP_CREATED = "Date de création"

OPP_KEY_ACT = "Client / Prospect"
ACT_KEY = "Société"
OPP_KEY_COM = "ID Sellsy"
COM_KEY = "ID OPPORTUNITE"
ACT_DATE = "Date"
COM_DATE = "DATE"
TASK_DATE = "Date"
TASK_LINK = "Liaisons"
OPP_LINK_KEYS = ["Identifiant", "ID Sellsy", "Client / Prospect", "Nom contact",
                 "Civilité contact", "Prénom contact"]

dernier_export = {"csv": "", "xlsx": b""}

PAGE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8">
<title>Affaires inactives &gt; 30 jours</title>
<style>
body { font-family: -apple-system, "Segoe UI", Arial, sans-serif; background:#f4f6f8; margin:0; color:#222; }
header { background:#1f3b57; color:#fff; padding:16px 24px; }
h1 { margin:0; font-size:20px; }
main { max-width:1100px; margin:0 auto; padding:20px; }
section { background:#fff; border:1px solid #dde3e8; border-radius:8px; padding:16px 20px; margin-bottom:20px; }
.file-box { border:1px dashed #b9c4cd; border-radius:6px; padding:12px; margin-bottom:10px; }
.file-box label { font-weight:600; display:block; margin-bottom:6px; }
button { background:#1f6fb2; border:none; color:#fff; padding:10px 18px; border-radius:6px; font-size:15px; cursor:pointer; font-weight:600; }
table { border-collapse:collapse; width:100%; font-size:12px; background:#fff; }
th, td { border:1px solid #dde3e8; padding:6px 8px; text-align:left; }
th { background:#eef2f5; position:sticky; top:0; }
tr.p1 { background:#fdecea; } tr.p2 { background:#fef6e7; } tr.p3 { background:#f2faf4; }
.badge { display:inline-block; width:22px; text-align:center; border-radius:50%; color:#fff; font-weight:700; }
.b1 { background:#d64541; } .b2 { background:#e8a13a; } .b3 { background:#2c8a4b; }
.stats { font-size:15px; margin-bottom:12px; }
.stats b { font-size:18px; }
a.dl { display:inline-block; background:#2c8a4b; color:#fff; padding:10px 18px; border-radius:6px; text-decoration:none; font-weight:600; }
#results { max-height:520px; overflow:auto; }
</style></head><body>
<header><h1>🔍 Affaires inactives — ni activité ni commentaire depuis plus de 30 jours</h1></header>
<main>
<section>
  <h2>1. Envoyer les 4 fichiers CSV</h2>
  <form method="post" action="/analyser" enctype="multipart/form-data">
    <div class="file-box"><label>📋 Activités</label><input type="file" name="activites" required></div>
    <div class="file-box"><label>💬 Commentaires</label><input type="file" name="commentaires" required></div>
    <div class="file-box"><label>💼 Opportunités</label><input type="file" name="opportunites" required></div>
    <div class="file-box"><label>✅ Tâches (task.csv)</label><input type="file" name="taches" required></div>
    <button type="submit">Analyser</button>
  </form>
</section>
__RESULTS__
</main></body></html>"""


def detecter_separateur(sample):
    for sep in (";", ",", "\t", "|"):
        if sample.count(sep) >= 2:
            return sep
    return ","


def lire_fichier(data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    if "\ufffd" in text:
        text = data.decode("cp1252", errors="replace")
    sep = detecter_separateur(text[:4096])
    return list(csv.DictReader(io.StringIO(text), delimiter=sep))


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
    cles = set()
    for k in OPP_LINK_KEYS:
        v = norm(o.get(k))
        if v:
            cles.add(v)
    prenom, nomc = norm(o.get("Prénom contact")), norm(o.get("Nom contact"))
    if prenom and nomc:
        cles.add(f"{prenom} {nomc}")
    return cles


def analyser(activites, commentaires, opportunites, taches):
    aujourdhui = date.today()

    dernier_act, act_total = {}, {}
    for a in activites:
        k = norm(a.get(ACT_KEY))
        d = parse_date(a.get(ACT_DATE))
        if k and d:
            if k not in dernier_act or d > dernier_act[k]:
                dernier_act[k] = d
            act_total[k] = act_total.get(k, 0) + 1

    dernier_com, com_total = {}, {}
    for c in commentaires:
        k = norm(c.get(COM_KEY))
        d = parse_date(c.get(COM_DATE))
        if k and d:
            if k not in dernier_com or d > dernier_com[k]:
                dernier_com[k] = d
            com_total[k] = com_total.get(k, 0) + 1

    taches_par_opp = {}
    non_rattachees = 0
    for t in taches:
        d = parse_date(t.get(TASK_DATE))
        tokens = [norm(x) for x in (t.get(TASK_LINK) or "").split(",") if norm(x)]
        trouve = False
        for o in opportunites:
            if tokens and cles_opp(o) & set(tokens):
                taches_par_opp.setdefault(id(o), []).append(d)
                trouve = True
                break
        if not trouve:
            non_rattachees += 1

    inactives = []
    for o in opportunites:
        dc = parse_date(o.get(OPP_CREATED))
        if dc and (aujourdhui - dc).days < CREATION_MIN_JOURS:
            continue
        ka, kc = norm(o.get(OPP_KEY_ACT)), norm(o.get(OPP_KEY_COM))
        la, lc = dernier_act.get(ka), dernier_com.get(kc)
        j_act = (aujourdhui - la).days if la else None
        j_com = (aujourdhui - lc).days if lc else None
        if (j_act is None or j_act > SEUIL_JOURS) and (j_com is None or j_com > SEUIL_JOURS):
            nb_actions = act_total.get(ka, 0) + com_total.get(kc, 0)
            priorite = 1 if nb_actions == 0 else (2 if nb_actions <= 3 else 3)
            pb = []
            pb.append("aucune activité" if j_act is None else f"dernière activité il y a {j_act} j")
            pb.append("aucun commentaire" if j_com is None else f"dernier commentaire il y a {j_com} j")
            dates_taches = taches_par_opp.get(id(o), [])
            en_retard = [d for d in dates_taches if d and d < aujourdhui]
            futures = [d for d in dates_taches if d and d >= aujourdhui]
            sans_date = [d for d in dates_taches if not d]
            ouvertes = len(dates_taches)
            prochaine = min(futures) if futures else None
            inactives.append({
                "priorite": priorite,
                "id": o.get(OPP_KEY_COM, ""),
                "identifiant": o.get("Identifiant", ""),
                "client": o.get(OPP_KEY_ACT, ""),
                "nom": o.get("Nom", ""),
                "collaborateur": o.get("Collaborateur affecté", ""),
                "date_creation": dc.isoformat() if dc else "—",
                "derniere_activite": la.isoformat() if la else "—",
                "jours_activite": "—" if j_act is None else j_act,
                "dernier_commentaire": lc.isoformat() if lc else "—",
                "jours_commentaire": "—" if j_com is None else j_com,
                "actions_total": nb_actions,
                "taches_ouvertes": ouvertes,
                "taches_en_retard": len(en_retard),
                "taches_futures": len(futures) + len(sans_date),
                "prochaine_tache": prochaine.isoformat() if prochaine else "—",
                "probleme": " + ".join(pb),
            })
    inactives.sort(key=lambda r: (r["priorite"], r["client"]))
    return inactives, len(opportunites), non_rattachees


def parse_multipart(body, boundary):
    fichiers = {}
    for part in body.split(b"--" + boundary):
        part = part.strip(b"\r\n")
        if not part or part == b"--" or b"\r\n\r\n" not in part:
            continue
        headers, _, contenu = part.partition(b"\r\n\r\n")
        contenu = contenu.rstrip(b"\r\n")
        for ligne in headers.split(b"\r\n"):
            if b'name="' in ligne:
                nom = ligne.split(b'name="')[1].split(b'"')[0].decode()
                fichiers[nom] = contenu
    return fichiers


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/export.xlsx":
            data = dernier_export["xlsx"]
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            self.send_header("Content-Disposition", 'attachment; filename="affaires_inactives.xlsx"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path == "/export.csv":
            data = dernier_export["csv"].encode("utf-8-sig")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="affaires_inactives.csv"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE.replace("__RESULTS__", "").encode("utf-8"))

    def do_POST(self):
        if self.path != "/analyser":
            self.send_response(404)
            self.end_headers()
            return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        boundary = self.headers.get("Content-Type", "").split("boundary=")[-1].encode()
        fichiers = parse_multipart(body, boundary)
        try:
            activites = lire_fichier(fichiers["activites"])
            commentaires = lire_fichier(fichiers["commentaires"])
            opportunites = lire_fichier(fichiers["opportunites"])
            taches = lire_fichier(fichiers["taches"])
            inactives, total, non_rattachees = analyser(activites, commentaires, opportunites, taches)
        except Exception as e:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            msg = f"<section><h2>Erreur</h2><p>{esc(e)}</p></section>"
            self.wfile.write(PAGE.replace("__RESULTS__", msg).encode("utf-8"))
            return

        champs = ["priorite", "id", "identifiant", "client", "nom", "collaborateur",
                  "date_creation", "derniere_activite", "jours_activite", "dernier_commentaire", "jours_commentaire",
                  "actions_total", "taches_ouvertes", "taches_en_retard", "taches_futures", "prochaine_tache", "probleme"]
        buf = io.StringIO()
        w = csv.DictWriter(buf, delimiter=";", fieldnames=champs)
        w.writeheader()
        w.writerows(inactives)
        dernier_export["csv"] = buf.getvalue()
        buf_x = io.BytesIO()
        write_xlsx(buf_x, champs, [[r[k] for k in champs] for r in inactives], prio_idx=0)
        dernier_export["xlsx"] = buf_x.getvalue()

        lignes = "".join(
            f'<tr class="p{r["priorite"]}"><td><span class="badge b{r["priorite"]}">{r["priorite"]}</span></td>'
            f'<td>{esc(r["id"])}</td><td>{esc(r["identifiant"])}</td><td>{esc(r["client"])}</td>'
            f'<td>{esc(r["nom"])}</td><td>{esc(r["collaborateur"])}</td>'
            f'<td>{esc(r["derniere_activite"])}</td><td>{esc(r["jours_activite"])}</td>'
            f'<td>{esc(r["dernier_commentaire"])}</td><td>{esc(r["jours_commentaire"])}</td>'
            f'<td>{esc(r["actions_total"])}</td><td>{esc(r["taches_ouvertes"])}</td><td>{esc(r["taches_en_retard"])}</td>'
            f'<td>{esc(r["taches_futures"])}</td><td>{esc(r["prochaine_tache"])}</td>'
            f'<td>{esc(r["probleme"])}</td></tr>'
            for r in inactives)
        prios = "".join(f" Priorité {p} : <b>{sum(1 for r in inactives if r["priorite"] == p)}</b> &nbsp;"
                        for p in (1, 2, 3))
        results = f"""
<section>
  <h2>2. Résultat</h2>
  <div class="stats">{total} affaires analysées — <b style="color:#d64541">{len(inactives)}</b> totalement inactives
  (ni activité ni commentaire depuis plus de {SEUIL_JOURS} j) &nbsp;|&nbsp;{prios}
  {"<br>Note : " + str(non_rattachees) + " tâche(s) non rattachée(s)." if non_rattachees else ""}</div>
  <p><a class="dl" href="/export.csv">⬇ Télécharger affaires_inactives.csv</a>
  <a class="dl" style="background:#1f6fb2;margin-left:8px" href="/export.xlsx">⬇ Télécharger affaires_inactives.xlsx (Excel, couleurs conservées)</a></p>
  <div id="results"><table>
  <tr><th>Prio</th><th>ID</th><th>Identifiant</th><th>Client</th><th>Nom</th><th>Collaborateur</th><th>Créée le</th>
  <th>Dernière activité</th><th>Jours</th><th>Dernier commentaire</th><th>Jours</th>
  <th>Actions</th><th>Tâches ouvertes</th><th>En retard</th><th>Futures</th><th>Prochaine tâche</th><th>Problème</th></tr>
  {lignes}</table></div>
</section>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(PAGE.replace("__RESULTS__", results).encode("utf-8"))


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), Handler)
    print("Web app lancée → ouvrir http://localhost:8000 dans le navigateur")
    print("Arrêt : Ctrl+C")
    server.serve_forever()
