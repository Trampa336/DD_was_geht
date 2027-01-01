"""Scraper für den Ostpol (ost-pol.de).

Der Laden pflegt alle kommenden Termine auf der Startseite (gemessen
01.01.2027: 18 Termine bis 30.01.). Ein Request reicht, gefiltert wird lokal
wie bei den anderen Orte-Seiten.

Die Seite wurde im November 2026 neu gebaut. Der alte Scraper (td.terminbox)
fand darum seit Ende November nichts mehr. Markup je Termin (gegen die echte
Seite geprüft, 01.01.2027, im Browser, weil ost-pol.de aus Cowork heraus
gesperrt ist):

    <li class="rounded-xl ...">
      <div class="..."><span class="font-medium">Pop Solution</span>
        <time datetime="2027-01-09" class="...">09.01.2027</time></div>
      <p class="text-sm"><p>Beschreibung ...</p></p>
      <div class="..."><span>Schoisaal Dresden</span> <span></span></div>
    </li>

Gesucht wird über <li> und <time datetime>, nicht über die Gestaltungs-Klassen,
die ändern sich leichter. Eigenheiten:

1. **Keine eigene Uhrzeit.** Sie steht, wenn überhaupt, im Beschreibungstext
   ("Start: 20.00 Uhr", "Einlass 20 Uhr / Beginn 21 Uhr"). Genommen wird
   Beginn/Start, sonst Einlass, sonst keine Zeit. Nichts wird geraten.
2. **Fußzeile:** Bei zwei <span> ist der erste der Veranstalter. Der letzte war
   bei allen 18 Terminen leer, seine Bedeutung ist unbekannt, er bleibt außen vor.
3. **Keine Event-Seiten, keine Bilder, kein Preisfeld.** Link ist die Startseite.
"""
import re
from datetime import date, datetime

from .. import normalize
from . import base

SOURCE = "ostpol"
URL = "https://www.ost-pol.de/"
VENUE = "Ostpol"

# "Start: 20.00 Uhr", "Beginn 21 Uhr", "Einlass: 19:00 Uhr". Die Ziffern müssen
# direkt folgen - "Beginn der 90er Jahre" ist keine Uhrzeit.
_ZEIT_RE = r"\s*:?\s*(\d{1,2})(?:[:.](\d{2}))?\s*Uhr"
_BEGINN = re.compile(r"(?:Beginn|Start)" + _ZEIT_RE, re.IGNORECASE)
_EINLASS = re.compile(r"Einlass" + _ZEIT_RE, re.IGNORECASE)


def _zeit(text):
    """Beginn/Start vor Einlass; None, wenn nichts Eindeutiges dasteht."""
    for muster in (_BEGINN, _EINLASS):
        m = muster.search(text or "")
        if m and int(m.group(1)) <= 23:
            return f"{int(m.group(1)):02d}:{m.group(2) or '00'}"
    return None


def _text(tags):
    """Text mit Zeilenumbrüchen an Absätzen und <br>; Links bleiben in der Zeile."""
    teile = []
    for tag in tags:
        for umbruch in tag.find_all(["br", "p"]):
            umbruch.insert_before("\n")
        teile.append(tag.get_text())
    zeilen = (" ".join(z.replace("\u200b", "").split()) for z in "\n".join(teile).split("\n"))
    return "\n".join(z for z in zeilen if z)


def _parse(html):
    """Reine Parse-Funktion (ohne Netzzugriff), damit sie testbar bleibt."""
    soup = base.make_soup(html)
    events = []
    for eintrag in soup.find_all("li"):
        zeitpunkt = eintrag.find("time", datetime=True)
        if zeitpunkt is None:
            continue
        kopf = zeitpunkt.parent
        titel_tag = kopf.find("span")
        titel = " ".join(titel_tag.get_text(" ").split()) if titel_tag else ""
        try:
            tag = date.fromisoformat(zeitpunkt["datetime"][:10])
        except ValueError:
            continue
        if not titel:
            continue

        rest = [t for t in eintrag.find_all(True, recursive=False) if t is not kopf]
        veranstalter = ""
        if rest and rest[-1].name == "div":
            fuss = rest.pop().find_all("span")
            if len(fuss) >= 2:
                veranstalter = " ".join(fuss[0].get_text().split())
        text = _text(rest)
        praesentiert = f"{veranstalter} präsentiert:" if veranstalter else ""
        beschreibung = "\n".join(t for t in (praesentiert, text) if t) or None
        zeit = _zeit(text)

        events.append({
            "uid": normalize.make_event_uid(tag.isoformat(), zeit, titel, VENUE),
            "source": SOURCE,
            "date": tag.isoformat(),
            "time": zeit,
            "title": titel,
            "venue": VENUE,
            # Die Seite nennt keine Kategorie. Keine erfinden: Titel-Stichwort,
            # dann Art des Ortes, sonst "sonstiges" (siehe CLAUDE.md).
            "category": normalize.classify_category(None, titel, VENUE),
            "raw_category": None,
            "url": URL,
            "image_url": None,
            "price_text": None,
            "description": beschreibung,
            # Alles steht schon auf der Startseite, es gibt nichts nachzuladen.
            "detail_fetched_at": datetime.utcnow().isoformat(),
        })
    return events


def scrape_range(start_day, end_day):
    """Holt die Startseite einmal und filtert auf [start_day, end_day]."""
    events = _parse(base.fetch_html(URL))
    start, end = start_day.isoformat(), end_day.isoformat()
    return [e for e in events if start <= e["date"] <= end]
