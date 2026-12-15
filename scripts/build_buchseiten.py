#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Buchseiten (15.12.2026): eine eigene Seite je deutschem Buch unter /buecher/<id>/ plus Übersicht /buecher/.
Daten: bibliothek/produkte.json (Titel, Kurztext, Cover, Amazon, Ausgaben, Zuordnung zu Frageseiten unter "artikel").
Zusätzliche Texte je Buch (Suchtitel, Beschreibung, Abschnitt "Worum es geht") stehen unten in BUCH.
Läuft in der Action "Bibliothek-Produkte" mit. Seiten nie von Hand bearbeiten – hier ändern.
"""
import html, json, os, re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://intensivstation-ratgeber.de"
D = json.load(open(os.path.join(REPO, "bibliothek", "produkte.json"), encoding="utf-8"))
P = {p["id"]: p for p in D["produkte"]}
e = lambda s: html.escape(s or "", quote=True)

ZG = {"angehoerige": "Angehörige, deren Partner, Eltern oder Kinder auf der Intensivstation liegen",
      "patienten": "Patientinnen und Patienten vor oder nach einer Intensivbehandlung",
      "institutionen": "Kliniken, Pflegeheime, Pflegedienste und Beratungsstellen, die Material weitergeben möchten",
      "mitarbeiter": "Pflegekräfte, die neu auf der Intensivstation anfangen oder dort arbeiten"}

# Suchtitel (≤ 62), Beschreibung (70–160), Einleitung (eigene Worte, nur Fakten aus produkte.json)
BUCH = {
 "angehoerige-ratgeber": ("Ratgeber Intensivstation für Angehörige – das Buch",
   "Was Angehörige auf der Intensivstation wissen müssen: was auf Sie zukommt, was die Geräte bedeuten und welche Fragen Sie stellen dürfen. Buch von Paul Rawe.",
   "Wenn ein Mensch, den man liebt, auf die Intensivstation kommt, steht man plötzlich in einer fremden Welt: Alarme, Schläuche, Fachbegriffe. Dieses Buch erklärt diese Welt aus der Sicht der Station – damit Sie wissen, was auf Sie zukommt, was die Geräte bedeuten und welche Fragen Sie stellen dürfen."),
 "intensivtagebuch": ("Intensivtagebuch zum Ausfüllen – 50 Tage für Angehörige",
   "Das Intensivtagebuch: 50 Tage zum Ausfüllen. Halten Sie fest, was auf der Intensivstation passiert – für die Zeit danach, in der Erinnerungen fehlen.",
   "Viele Patientinnen und Patienten erinnern sich später kaum an ihre Zeit auf der Intensivstation. Diese Lücke kann belasten. Ein Tagebuch, das Angehörige währenddessen führen, hilft später beim Verstehen, was passiert ist. Dieses Buch gibt Ihnen dafür 50 vorbereitete Tage zum Ausfüllen."),
 "klinikmappe": ("Klinikmappe: 24 Kopiervorlagen für Krankenhaus und Vorsorge",
   "Die Klinikmappe: 24 Kopiervorlagen im A4-Format – vorbereitet, bevor es ernst wird: Vorsorge, Aufnahme ins Krankenhaus und die ersten Tage danach.",
   "Im Notfall fehlt die Zeit, Unterlagen zusammenzusuchen. Die Klinikmappe sammelt alles Wichtige vorher an einem Ort: 24 Kopiervorlagen im A4-Format, von der Vorsorge über die Aufnahme bis zu den ersten Tagen danach."),
 "nach-dem-krankenhaus": ("Nach der Intensivstation: Trachealkanüle und PEG zu Hause",
   "Was kommt nach dem Krankenhaus? Trachealkanüle, PEG, Katheter, Stoma und Beatmung zu Hause verständlich erklärt – für die Zeit nach der Intensivstation.",
   "Nach der Intensivstation geht es oft nicht einfach nach Hause wie vorher. Manche Menschen kommen mit Trachealkanüle, PEG, Katheter, Stoma oder sogar mit Beatmung zurück. Dieses Buch erklärt diese Dinge so, dass Angehörige sie verstehen."),
 "pflegeordner": ("Pflegeordner zum Kopieren: 47 Vorlagen für die Pflege zu Hause",
   "Nachschlagen statt suchen: 47 Kopiervorlagen für die Pflege zu Hause – Organisation, Dokumentation, Notfall und Ablage an einem Ort. Buch von Paul Rawe.",
   "Wer einen Menschen zu Hause pflegt, hat schnell Zettel überall: Medikamente, Termine, Telefonnummern, Arztbriefe. Der Pflegeordner bringt das an einen Ort – mit 47 Kopiervorlagen für Organisation, Dokumentation, Notfall und Ablage."),
 "kommunikationsbuch": ("Kommunikationstafeln für beatmete Patienten – Zeigetafel-Buch",
   "Auch ohne Stimme verstanden werden: große Zeigetafeln für Menschen, die nicht sprechen können – bei Beatmung, Trachealkanüle, Schlaganfall oder Sprachbarriere.",
   "Wer beatmet ist, eine Trachealkanüle hat, nach einem Schlaganfall nicht sprechen kann oder die Sprache nicht versteht, will trotzdem sagen können: Ich habe Schmerzen. Mir ist kalt. Ich habe Angst. Dieses Buch enthält große Zeigetafeln dafür – für Klinik, Pflegeheim und Zuhause."),
 "patienten-ratgeber": ("Intensivstation: Was Patienten erwartet – Ratgeber zum Buch",
   "Für alle, die eine Intensivbehandlung vor sich oder hinter sich haben: was auf der Intensivstation passiert ist und warum – verständlich erklärt.",
   "Vor einer geplanten Operation oder nach einer Zeit auf der Intensivstation bleiben oft Fragen: Was passiert dort? Was ist mit mir passiert – und warum? Dieser Ratgeber richtet sich direkt an Patientinnen und Patienten."),
 "wie-ueberlebe-ich-1": ("Wie überlebe ich die Intensivstation? Buch für Pflegekräfte",
   "Der ehrliche Praxisleitfaden für neue Pflegekräfte auf der Intensivstation – das, was im Lehrbuch nicht steht. Von einem Fachkrankenpfleger aus der Praxis.",
   "Der Einstieg auf der Intensivstation ist für viele Pflegekräfte ein Sprung ins kalte Wasser. Dieses Buch ist der ehrliche Praxisleitfaden dafür – mit dem, was im Lehrbuch nicht steht."),
 "wie-ueberlebe-ich-2": ("Krankheitsbilder Intensivstation einfach erklärt – Band 2",
   "Wie überlebe ich die Intensivstation? Band 2: über 30 Krankheitsbilder und Notfälle, bewusst einfach erklärt für die ersten 12 Monate auf Station.",
   "Band 2 der Reihe für neue Intensivpflegekräfte: über 30 Krankheitsbilder und Notfälle, bewusst einfach erklärt – für die ersten 12 Monate auf der Station."),
}

EXTRA = {"patienten-ratgeber": ["fragen/was-passiert-beim-aufwachen.html", "fragen/aufwachphase-dauer.html", "fragen/was-ist-delir.html", "fragen/was-ist-kuenstliches-koma.html"],
         "wie-ueberlebe-ich-1": ["fuer-mitarbeiter.html"], "wie-ueberlebe-ich-2": ["fuer-mitarbeiter.html"]}

# Inhalt (aus dem echten Inhaltsverzeichnis) und Umfang; Leseprobe-Bilder: bilder/buecher/innen/<id>-1..4.webp
INHALT = {
 "angehoerige-ratgeber": (50, ["Die ersten 24 Stunden: Sofort-Checkliste, was Sie fragen dürfen, was Sie mitbringen", "Verhalten auf der Station: was hilft, was schadet, Selbstschutz für Angehörige", "Arztgespräche führen: Vorbereitung, die wichtigsten Fragen, Gesprächsprotokoll-Vorlage", "Medizinische Abläufe verstehen: Monitor, Beatmung, Sedierung, Zugänge und Schläuche", "Fachbegriffe erklärt – mit Schnellreferenz häufiger Aussagen", "Delir auf der Intensivstation: Anzeichen, Formen, Dauer und konkrete Hilfen"]),
 "patienten-ratgeber": (46, ["Vorbereitung und Ankunft: was Sie vorbereiten und mitbringen können", "Was Sie sehen werden: Zimmer, Geräte, Monitor-Zahlen, Schläuche, Tagesablauf", "Beatmung und künstlicher Schlaf: Koma, Aufwachen, Weaning", "Schmerzen, Kommunikation ohne Stimme, Körperpflege, Essen und Trinken", "Fachbegriffe für Patienten", "Delir: wenn der Kopf verrücktspielt"]),
 "wie-ueberlebe-ich-1": (108, ["Willkommen auf der Intensivstation – was dich erwartet und was du schon kannst", "Der Zimmercheck zu Schichtbeginn und die Übergabe, die wirklich zählt", "Wer ist wer – und ISBAR: den Arzt richtig ansprechen", "Monitor, Prioritäten und ABCDE im Notfall", "Team, Fehler und Selbstschutz – und wie du wirklich vorankommst", "Die Klassiker-Fail-Liste: 21 Fehler, die immer wieder passieren"]),
 "wie-ueberlebe-ich-2": (115, ["Sepsis und septischer Schock", "Pneumonie, respiratorische Insuffizienz mit NIV-Grundlagen, ARDS und Beatmungspneumonie", "Akutes Nierenversagen, Lungenembolie, Blutung und hämorrhagischer Schock", "Der Neuro-Patient: Schlaganfall, SAB/ICB und Hirndruck", "Elektrolytstörungen, Blutzuckerentgleisungen, Delir und Entzug", "Reanimation und ROSC – jedes Kapitel mit Quellen aus aktuellen Leitlinien"]),
 "nach-dem-krankenhaus": (186, ["Der Mensch, den Sie mitnehmen: Delir, Erschöpfung, PICS", "Tracheostoma, Trachealkanüle und Absaugen", "Sauerstoff und Beatmung zu Hause, Weaning und Dekanülierung", "PEG und Ernährung über die Sonde, Schlucken und Sprechen", "Blasenkatheter, Stoma, Drainagen, Port, Wunden und Dekubitus", "Das Zuhause, die Entlassung, Pflegegrad, Vollmacht – und Ihre eigene Kraft"]),
 "intensivtagebuch": (139, ["„Sie müssen hier nichts richtig machen“ – ein ruhiger Einstieg", "Warum Fachleute zu Intensivtagebüchern raten – und was ein Tagebuch leisten kann", "50 Doppelseiten, eine pro Tag: links ankreuzen, rechts schreiben", "Nach jeweils sieben Tagen eine Wochenseite", "Satzanfänge für Tage, an denen Ihnen nichts einfällt", "Fünf Regeln, die das Schreiben leichter machen"]),
 "klinikmappe": (70, ["A – Vor der Aufnahme: Patientenblatt, Medikamente, Kliniktasche, Vorsorgedokumente", "B – Während des Aufenthalts: Ansprechpartner, Tagesnotizen, Befunde, Wörterbuch Krankenhaus", "B-06 – Wenn es auf die Intensivstation geht", "C – Gespräche: Fragen fürs Arztgespräch, Protokoll, Zweitmeinung, Sozialdienst", "D – Entlassung und danach: Checklisten, Medikamente vorher und nachher, die ersten Tage", "Alle 24 Vorlagen dürfen Sie für sich und Ihre Familie beliebig oft kopieren"]),
 "pflegeordner": (116, ["A – Organisation: Stammdaten, Medikamentenplan, Ansprechpartner, Anträge, Budgets", "B – Dokumentation: Vitalzeichen, Blutzucker, Absaugen, Wunden, Stoma & PEG, Schmerz", "C – Notfall: Notfallbogen, Atemnot, Beatmungsalarm, Trachealkanüle, Sturz, Fieber", "D – Ablage: Trennblätter für Kassen, Bescheide, Rechnungen, Arztbriefe, Wiedervorlage", "Begriffe von A bis Z", "Alle 47 Vorlagen dürfen Sie für Ihren Haushalt beliebig oft kopieren"]),
 "kommunikationsbuch": (24, ["Grundsignale: Ja, Nein, Weiß nicht, Hilfe – vorne und hinten im Buch", "Schmerz: wie stark und wo", "Atmung und Beatmung, Grundbedürfnisse, Orientierung", "Symptome, Gefühle und Kommunikation mit dem Team", "Alphabet und Zahlen zum Buchstabieren", "Farbige Reiter: jede Tafel ohne Blättern finden"]),
}

def seitentitel(pfad):
    try:
        t = open(os.path.join(REPO, pfad), encoding="utf-8").read()
        m = re.search(r"<title>(.*?)</title>", t, re.S)
        return html.unescape(m.group(1)).split(" | ")[0].strip() if m else pfad
    except OSError:
        return None

def gerüst(titel, desc, kanon, inhalt, jsonld):
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
  <link rel="icon" type="image/x-icon" href="/favicon.ico">
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="canonical" href="{BASE}{kanon}">
    <title>{e(titel)}</title>
    <meta name="description" content="{e(desc)}">
    <link rel="stylesheet" href="/css/style.css">
    <style>
      .buch-kopf{{display:flex;gap:28px;flex-wrap:wrap;align-items:flex-start;margin:10px 0 24px}}
      .buch-kopf img{{width:220px;max-width:60%;height:auto;border-radius:6px;box-shadow:0 8px 24px rgba(0,0,0,.18)}}
      .buch-kopf .k{{flex:1 1 300px}}
      .kauf{{display:inline-block;background:#d63031;color:#fff!important;font-weight:700;padding:12px 26px;border-radius:8px;text-decoration:none;margin:8px 10px 8px 0}}
      .kauf2{{display:inline-block;border:2px solid #d63031;color:#d63031!important;font-weight:700;padding:10px 22px;border-radius:8px;text-decoration:none;margin:8px 0}}
      .klein{{font-size:.9em;color:#555}}
      .buecher-raster{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:18px;margin:18px 0}}
      .buecher-raster a{{display:block;text-decoration:none;color:inherit;background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:14px;text-align:center}}
      .buecher-raster a:hover{{box-shadow:0 6px 18px rgba(0,0,0,.1)}}
      .buecher-raster img{{width:140px;height:auto;border-radius:4px;margin-bottom:10px}}
      .buecher-raster b{{display:block;margin-bottom:6px}}
      .probe{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px;margin:10px 0}}
      .probe img{{width:100%;height:auto;border:1px solid #ddd;border-radius:4px;box-shadow:0 2px 8px rgba(0,0,0,.08)}}
    </style>
{jsonld}
</head>
<body>
<header>
    <div class="container">
        <div class="header-content">
            <div class="header-photo-real"><img src="/head.png" alt="Paul Rawe – Fachkrankenpfleger für Intensiv- und Anästhesiepflege" class="profile-img"></div>
            <p class="header-title">Intensivstation Ratgeber</p>
            <p class="subtitle">von Paul Rawe</p>
            <p class="credentials">Fachkrankenpfleger für Intensiv- und Anästhesiepflege<br>Über 15 Jahre Berufserfahrung · Ehemalige Stationsleitung</p>
        </div>
        <nav>
            <ul>
                <li><a href="/">Startseite</a></li>
                <li><a href="/buecher/">Bücher</a></li>
                <li><a href="/bibliothek/">Bibliothek</a></li>
                <li><a href="/ueber-mich.html">Über mich</a></li>
                <li><a href="/index.html#kontakt">Kontakt</a></li>
            </ul>
        </nav>
    </div>
</header>
<div class="container">
    <div class="content-wrapper">
        <main>
            <article class="article-content">
{inhalt}
            </article>
        </main>
    </div>
</div>
<footer>
    <div class="footer-content">
        <div class="footer-about"><p>Diese Webseite wurde von Paul Rawe erstellt – Fachkrankenpfleger für Intensiv- und Anästhesiepflege mit über 15 Jahren Berufserfahrung auf der Intensivstation.</p></div>
        <div class="footer-legal">
            <p><a href="/impressum.html">Impressum</a> | <a href="/datenschutz.html">Datenschutz</a></p>
            <p class="footer-year">© 2026 Paul Rawe – Intensivstation Ratgeber</p>
        </div>
    </div>
</footer>
</body>
</html>
'''

def buchseite(bid):
    p = P[bid]; titel, desc, einleitung = BUCH[bid]
    assert len(titel) <= 62 and 70 <= len(desc) <= 160, (bid, len(titel), len(desc))
    url = f"/buecher/{bid}/"
    fragen = [a for a, ids in D.get("artikel", {}).items() if bid in ids and a.startswith("fragen/")]
    fragen += [a for a in EXTRA.get(bid, []) if a not in fragen and os.path.exists(os.path.join(REPO, a))]
    links = [(a, seitentitel(a)) for a in fragen]
    links = [(a, t) for a, t in links if t]
    seiten_n, punkte = INHALT.get(bid, (None, []))
    inhalt_html = ""
    if punkte:
        inhalt_html = "<h2>Was im Buch steht</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in punkte) + "</ul>" + (f"<p class=\"klein\">Umfang: {seiten_n} Seiten.</p>" if seiten_n else "")
    bilder = [f"/bilder/buecher/innen/{bid}-{i}.webp" for i in range(1, 5) if os.path.exists(os.path.join(REPO, "bilder", "buecher", "innen", f"{bid}-{i}.webp"))]
    probe_html = ""
    if bilder:
        probe_html = "<h2>Blick ins Buch</h2><div class=\"probe\">" + "".join(f'<a href="{b}" target="_blank"><img src="{b}" alt="Leseprobe: Seite aus „{e(p["titel"])}“" loading="lazy" width="700" height="990"></a>' for b in bilder) + "</div><p class=\"klein\">Originalseiten aus dem Buch, verkleinert. Zum Vergrößern antippen.</p>"
    zg = "".join(f"<li>{e(ZG[z])}</li>" for z in p.get("zg", []) if z in ZG)
    ausg = p.get("ausgaben") or []
    ausg_html = ""
    if ausg:
        ausg_html = "<h2>Auch in anderen Sprachen</h2><p>" + " · ".join(
            f'<a href="{e(a["amazon"])}" target="_blank" rel="noopener sponsored">{e(a["sprache"])}</a>' for a in ausg) + "</p>"
    fr_html = ""
    if links:
        fr_html = "<h2>Kostenlose Antworten zum Thema</h2><p>Vieles aus dem Buch finden Sie auch hier auf der Seite – kostenlos und ohne Anmeldung:</p><ul>" + \
            "".join(f'<li><a href="/{a}">{e(t)}</a></li>' for a, t in links[:8]) + "</ul>"
    faq = [("Wo kann ich das Buch kaufen?", f"„{p['titel']}“ ist bei Amazon erhältlich."),
           ("Wer hat das Buch geschrieben?", "Paul Rawe, Fachkrankenpfleger für Intensiv- und Anästhesiepflege mit über 15 Jahren Berufserfahrung auf der Intensivstation und ehemalige Stationsleitung."),
           ("Ersetzt das Buch ein Gespräch mit dem Behandlungsteam?", "Nein. Das Buch hilft beim Verstehen und Vorbereiten. Für Fragen zu einem konkreten Menschen ist immer das behandelnde Team zuständig.")]
    if ausg:
        faq.insert(1, ("Gibt es das Buch auch in anderen Sprachen?", "Ja: " + ", ".join(a["sprache"] for a in ausg) + "."))
    faq_html = "<h2>Häufige Fragen</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq)
    inhalt = f'''                <p class="klein"><a href="/buecher/">← Alle Bücher</a></p>
                <h1>{e(p["titel"])}</h1>
                <div class="buch-kopf">
                    <img src="{e(p["cover"])}" alt="Cover: {e(p["titel"])}" width="440" height="622">
                    <div class="k">
                        <p><strong>{e(p["kurz"])}</strong></p>
                        <a class="kauf" href="{e(p["amazon"])}" target="_blank" rel="noopener sponsored">Bei Amazon ansehen</a>
                        <p class="klein">Anzeige: eigenes Buch des Autors. Beim Kauf erhalte ich eine Vergütung; für Sie ändert sich der Preis nicht.</p>
                    </div>
                </div>
                <h2>Worum es geht</h2>
                <p>{e(einleitung)}</p>
                {inhalt_html}
                {probe_html}
                <h2>Für wen das Buch gedacht ist</h2>
                <ul>{zg}</ul>
                {fr_html}
                {ausg_html}
                <h2>Über den Autor</h2>
                <p>Ich bin Paul Rawe, Fachkrankenpfleger für Intensiv- und Anästhesiepflege. Seit über 15 Jahren arbeite ich auf Intensivstationen, war Stationsleitung und habe unzählige Gespräche mit Angehörigen geführt. Meine Bücher schreibe ich aus dieser Praxis. <a href="/ueber-mich.html">Mehr über mich</a></p>
                {faq_html}
                <p><a class="kauf" href="{e(p["amazon"])}" target="_blank" rel="noopener sponsored">Zum Buch bei Amazon</a> <a class="kauf2" href="/buecher/">Alle Bücher ansehen</a></p>'''
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Book", "name": p["titel"], "author": {"@type": "Person", "name": "Paul Rawe", "url": BASE + "/ueber-mich.html"},
         "description": p["kurz"], "image": BASE + p["cover"], "inLanguage": "de", "url": BASE + url, "sameAs": p["amazon"]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]}
    jsonld = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
    os.makedirs(os.path.join(REPO, "buecher", bid), exist_ok=True)
    open(os.path.join(REPO, "buecher", bid, "index.html"), "w", encoding="utf-8").write(gerüst(titel, desc, url, inhalt, jsonld))

def uebersicht():
    gruppen = [("Für Angehörige", ["angehoerige-ratgeber", "intensivtagebuch", "kommunikationsbuch", "nach-dem-krankenhaus"]),
               ("Für Patientinnen und Patienten", ["patienten-ratgeber"]),
               ("Vorbereiten und Pflege zu Hause", ["klinikmappe", "pflegeordner"]),
               ("Für Pflegekräfte", ["wie-ueberlebe-ich-1", "wie-ueberlebe-ich-2"])]
    teile = ['<h1>Bücher von Paul Rawe</h1>',
             '<p>Alle Antworten auf dieser Seite bleiben kostenlos. Wer etwas zum Festhalten, Ausfüllen oder Weitergeben braucht, findet hier meine Bücher – geschrieben aus über 15 Jahren auf der Intensivstation.</p>']
    for name, ids in gruppen:
        karten = "".join(f'<a href="/buecher/{b}/"><img src="{e(P[b]["cover"])}" alt="Cover: {e(P[b]["titel"])}" width="280" height="396" loading="lazy"><b>{e(P[b]["titel"])}</b><span class="klein">{e(P[b]["kurz"])}</span></a>' for b in ids if b in P)
        teile.append(f"<h2>{e(name)}</h2><div class=\"buecher-raster\">{karten}</div>")
    teile.append('<p class="klein">Anzeige: eigene Bücher des Autors. Die Links auf den Buchseiten führen zu Amazon; beim Kauf erhalte ich eine Vergütung, für Sie ändert sich der Preis nicht.</p>')
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Bücher von Paul Rawe zur Intensivstation", "url": BASE + "/buecher/",
          "hasPart": [{"@type": "Book", "name": P[b]["titel"], "url": BASE + f"/buecher/{b}/"} for b in BUCH]}
    open(os.path.join(REPO, "buecher", "index.html"), "w", encoding="utf-8").write(
        gerüst("Bücher zur Intensivstation – für Angehörige, Patienten, Pflege",
               "Bücher von Fachkrankenpfleger Paul Rawe: Ratgeber für Angehörige, Intensivtagebuch, Kommunikationstafeln, Klinikmappe, Pflegeordner und Bücher für Pflegekräfte.",
               "/buecher/", "\n".join(teile), '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"))

if __name__ == "__main__":
    for b in BUCH:
        buchseite(b)
    uebersicht()
    print("Buchseiten gebaut:", len(BUCH) + 1)
