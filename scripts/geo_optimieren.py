#!/usr/bin/env python3
"""
Intensivstation Ratgeber – GEO (Optimierung für KI-Suchen wie Gemini, ChatGPT, Perplexity) – 12.12.2026
=======================================================================================================
Läuft automatisch nach jedem Push (.github/workflows/geo.yml). Macht zwei Dinge:

1. Jede indexierbare Seite bekommt einen Steckbrief für Maschinen (JSON-LD, Block mit data-geo="intensiv"):
   - Website „Intensivstation Ratgeber“ und der Autor mit seiner Fachkompetenz (Fachkrankenpfleger für Intensiv- und
     Anästhesiepflege, Seite „Über mich“) – KI-Suchen bevorzugen bei Gesundheitsfragen Inhalte mit erkennbarer Fachperson
   - die Seite selbst mit Titel, Beschreibung, Sprache und Datum der letzten echten Änderung (Bot-Commits zählen nicht)
   - Fragen-Seiten (/fragen/, auch übersetzt) zusätzlich als Frage mit Antwort (FAQPage): die Überschrift ist die Frage,
     die ersten Absätze sind die Antwort – genau so, wie KI-Suchen Antworten übernehmen
   Der Block wird bei jedem Lauf ersetzt, nie doppelt eingefügt. Weiterleitungen und noindex-Seiten bleiben unberührt.
2. llms.txt wird neu gebaut: Kopf aus scripts/llms_kopf.md (von Hand) + automatisch alle deutschen Seiten mit Beschreibung,
   dazu die Startseiten der Übersetzungen.
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
from datetime import date
from pathlib import Path
from urllib.parse import quote

REPO = Path(__file__).resolve().parents[1]
BASE = "https://intensivstation-ratgeber.de"
SITE_ID = BASE + "/#website"
AUTOR_ID = BASE + "/ueber-mich.html#autor"
AUS_ORDNER = {".git", ".github", "includes", "preview", "node_modules", "scripts", "bilder", "css", "js", "search"}
AUS_NAMEN = {"404.html", "sitemap.html", "index1.h"}
BOTS = {"github actions", "github-actions", "github-actions[bot]"}
NOINDEX = re.compile(r'<meta\s+name=["\']robots["\']\s+content=["\'][^"\']*noindex', re.I)
WEITERLEITUNG = re.compile(r'<meta\s+http-equiv=["\']refresh', re.I)
GEO_RE = re.compile(r'\s*<script type="application/ld\+json" data-geo="intensiv">.*?</script>', re.S)

AUTOR = {"@type": "Person", "@id": AUTOR_ID, "name": "Paul Rawe", "url": BASE + "/ueber-mich.html",
         "jobTitle": "Fachkrankenpfleger für Intensiv- und Anästhesiepflege",
         "description": "Fachkrankenpfleger für Intensiv- und Anästhesiepflege mit über 15 Jahren Berufserfahrung auf interdisziplinären "
                        "Intensivstationen in NRW, ehemalige Stationsleitung einer Intensivstation.",
         "knowsAbout": ["Intensivpflege", "Intensivstation", "Beatmung", "Delir", "Angehörige auf der Intensivstation",
                        "Aufwachphase", "Kommunikation mit Angehörigen", "Anästhesiepflege"]}
WEBSITE = {"@type": "WebSite", "@id": SITE_ID, "name": "Intensivstation Ratgeber", "url": BASE + "/", "inLanguage": ["de", "pl", "ru", "tr"],
           "description": "Verständliche Antworten für Angehörige und Patienten rund um die Intensivstation – von einem Fachkrankenpfleger "
                          "für Intensiv- und Anästhesiepflege.", "publisher": {"@id": AUTOR_ID}, "author": {"@id": AUTOR_ID}}


def git_daten() -> dict:
    try:
        out = subprocess.run(["git", "-c", "core.quotepath=off", "log", "--format=@@%an|%cs", "--name-only"], cwd=REPO,
                             capture_output=True, text=True, check=True, encoding="utf-8").stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {}
    mensch, egal, autor, tag = {}, {}, "", ""
    for z in out.splitlines():
        if z.startswith("@@"):
            autor, tag = z[2:].rsplit("|", 1)
            continue
        z = z.strip()
        if z:
            egal.setdefault(z, tag)
            if autor.strip().lower() not in BOTS:
                mensch.setdefault(z, tag)
    return {p: mensch.get(p) or egal[p] for p in egal}


def seiten() -> list[str]:
    raus = []
    for root, dirs, files in os.walk(REPO):
        dirs[:] = sorted(d for d in dirs if d not in AUS_ORDNER)
        for fn in sorted(files):
            if not fn.endswith(".html") or fn in AUS_NAMEN or fn.lower().startswith(("google", "pinterest")):
                continue
            rel = Path(root, fn).relative_to(REPO).as_posix()
            kopf = Path(root, fn).read_text(encoding="utf-8", errors="ignore")[:20000]
            if NOINDEX.search(kopf) or WEITERLEITUNG.search(kopf):
                continue
            raus.append(rel)
    return raus


def url(rel: str) -> str:
    if rel == "index.html":
        return BASE + "/"
    if rel.endswith("/index.html"):
        return f"{BASE}/{quote(rel[:-len('index.html')], safe='/:.-_~')}"
    return f"{BASE}/{quote(rel, safe='/:.-_~')}"


def text(x: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def meta(s: str, name: str, attr="name") -> str:
    m = re.search(rf'<meta\s+{attr}=["\']{re.escape(name)}["\']\s+content=["\']([^"\']*)["\']', s, re.I) or \
        re.search(rf'<meta\s+content=["\']([^"\']*)["\']\s+{attr}=["\']{re.escape(name)}["\']', s, re.I)
    return html.unescape(m.group(1)).strip() if m else ""


def titel(s: str) -> str:
    m = re.search(r"<title>(.*?)</title>", s, re.S | re.I)
    return text(m.group(1)) if m else ""


def frage_antwort(s: str) -> tuple[str, str] | None:
    """Fragen-Seite: die Inhalts-Überschrift (nicht der Seitenkopf) ist die Frage, die ersten Absätze danach die Antwort."""
    hs = [m for m in re.finditer(r"<h1(?![^>]*header-title)[^>]*>(.*?)</h1>", s, re.S | re.I)]
    if not hs:
        return None
    frage = text(hs[0].group(1))
    rest = s[hs[0].end():]
    absaetze = [text(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", rest[:20000], re.S | re.I)]
    antwort, n = [], 0
    for a in absaetze:
        if len(a) < 40:
            continue
        antwort.append(a)
        n += len(a)
        if n > 600 or len(antwort) >= 3:
            break
    return (frage, " ".join(antwort)) if frage and antwort else None


def knoten(rel: str, s: str, datum: str | None) -> dict:
    u = url(rel)
    m = re.search(r'<html[^>]*\blang=["\']([a-z-]+)', s, re.I)
    sprache = m.group(1) if m else "de"
    uebersetzt = (rel.split("/")[0] in ("pl", "ru", "tr") and not rel.endswith("index.html")   # übersetzte Fragen-Seiten
                  and not rel.endswith(("informacje-prawne.html", "pravovaya-informaciya.html", "yasal-bilgiler.html")))
    gesundheit = "/fragen/" in "/" + rel or uebersetzt or rel.startswith("bibliothek/") or "Ratgeber" in rel or rel.startswith("leseproben/")
    seite = {"@type": "MedicalWebPage" if gesundheit else "WebPage", "@id": u + "#seite", "url": u, "name": titel(s),
             "inLanguage": sprache, "isPartOf": {"@id": SITE_ID}, "author": {"@id": AUTOR_ID}, "publisher": {"@id": AUTOR_ID}}
    besch = meta(s, "description") or meta(s, "og:description", "property")
    if besch:
        seite["description"] = besch
    bild = meta(s, "og:image", "property")
    if bild:
        seite["primaryImageOfPage"] = {"@type": "ImageObject", "url": bild if bild.startswith("http") else BASE + "/" + bild.lstrip("/")}
    if datum:
        seite["dateModified"] = datum
        if gesundheit:
            seite["lastReviewed"] = datum
            seite["reviewedBy"] = {"@id": AUTOR_ID}
    if gesundheit:
        seite["audience"] = [{"@type": "MedicalAudience", "audienceType": "Patient"}, {"@type": "PeopleAudience", "audienceType": "Angehörige"}]
    graph = [WEBSITE, AUTOR, seite]
    if ("fragen/" in rel or uebersetzt) and not rel.endswith("index.html"):
        fa = frage_antwort(s)
        if fa and fa[0].rstrip().endswith(("?", "؟")):
            graph.append({"@type": "FAQPage", "@id": u + "#frage", "url": u, "inLanguage": sprache, "isPartOf": {"@id": SITE_ID},
                          "mainEntity": [{"@type": "Question", "name": fa[0],
                                          "acceptedAnswer": {"@type": "Answer", "text": fa[1], "author": {"@id": AUTOR_ID}}}]})
            seite["mainEntity"] = {"@id": u + "#frage"}
    return {"@context": "https://schema.org", "@graph": graph}


def einfuegen(s: str, block: str) -> str:
    s = GEO_RE.sub("", s)
    i = s.lower().find("</head>")
    return s if i < 0 else s[:i].rstrip() + "\n" + block + "\n" + s[i:]


def llms_bauen(liste):
    kopf_f = REPO / "scripts" / "llms_kopf.md"
    kopf = kopf_f.read_text(encoding="utf-8").rstrip() if kopf_f.exists() else "# Intensivstation Ratgeber"
    gruppen = {"Fragen von Angehörigen und Patienten": [], "Ratgeber, Bücher und Leseproben": [], "Weitere Seiten": []}
    andere = []
    for rel, t, d in liste:
        if rel.split("/")[0] in ("pl", "ru", "tr"):
            if rel.endswith("/index.html") and rel.count("/") == 1:
                andere.append(f"- [{t}]({url(rel)})")
            continue
        if rel == "index.html" or rel in ("impressum.html", "datenschutz.html", "agb.html", "widerruf.html"):
            continue
        name = re.sub(r"\s*[|–-]\s*Intensivstation Ratgeber\s*$", "", t) or rel
        zeile = f"- [{name}]({url(rel)})" + (f": {d}" if d else "")
        g = ("Fragen von Angehörigen und Patienten" if rel.startswith("fragen/") else
             "Ratgeber, Bücher und Leseproben" if ("LESEPROBE" in rel or rel.startswith(("leseproben/", "bibliothek/", "geschichten/")) or "download" in rel)
             else "Weitere Seiten")
        gruppen[g].append(zeile)
    teile = [kopf, "", f"## Alle Seiten (automatisch erstellt, Stand {date.today().isoformat()})", ""]
    for g, z in gruppen.items():
        if z:
            teile += [f"### {g}", "", *sorted(z, key=str.lower), ""]
    if andere:
        teile += ["### Andere Sprachen (Polski, Русский, Türkçe)", "", *sorted(andere), ""]
    (REPO / "llms.txt").write_text("\n".join(teile).rstrip() + "\n", encoding="utf-8")
    print(f"llms.txt: {sum(len(z) for z in gruppen.values())} deutsche Seiten, {len(andere)} Sprachen")


def main():
    daten = git_daten()
    geaendert, liste = 0, []
    for rel in seiten():
        f = REPO / rel
        s = f.read_text(encoding="utf-8", errors="ignore")
        block = ('<script type="application/ld+json" data-geo="intensiv">'
                 + json.dumps(knoten(rel, s, daten.get(rel)), ensure_ascii=False).replace("</", "<\\/") + "</script>")
        neu = einfuegen(s, block)
        if neu != s:
            f.write_text(neu, encoding="utf-8")
            geaendert += 1
        liste.append((rel, titel(s), meta(s, "description")))
    llms_bauen(liste)
    print(f"GEO-Steckbrief: {geaendert} Seiten aktualisiert, {len(liste)} Seiten geprüft")


if __name__ == "__main__":
    main()
