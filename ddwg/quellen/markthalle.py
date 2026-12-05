"""Scraper für die Neustädter Markthalle (markthalle-dresden.de).

Eigene Quelle seit 2026-12-05 (Davids Wunsch). Die Seite der Halle führt im
Winter nur den Kunst-, Antik- und Trödelmarkt; die Termine stehen als Text auf
einer festen Seite, nicht in einem Kalender-Feed:

    https://markthalle-dresden.de/markthalle/kunst-antik-troedelmarkt/

Aufbau der Seite (am 05.12.2026 gegen die echte Seite gelesen):

    <h3>Kunst-, Antik- und Trödelmarkt 2026/2027</h3>
    <p><strong>Samstage</strong><br/>Jeden Samstag in der Wintersaison 2026/2027,
       jeweils <strong>9 bis 16 Uhr</strong>.</p>
    <p><strong>Zusätzliche Sonntage</strong></p>
    <ul><li>29. November 2026</li> ...</ul>
    <p>jeweils <strong>11 bis 17 Uhr</strong>.</p>
    <p><strong>Zusätzliche Termine zwischen Weihnachten und Neujahr</strong></p>
    <ul><li>Montag, 28. Dezember 2026</li> ...</ul>
    <p>jeweils <strong>10 bis 17 Uhr</strong>.</p>

Gruppen beginnen bei einer Zeile "Zusätzliche ..."; die Uhrzeit steht in der
"jeweils ... Uhr"-Zeile NACH den Terminen. Die Samstage werden über die Saison
ausgerechnet. Das Saisonende steht nicht auf der Seite, sondern in den Beiträgen
der Halle ("Bis Ende März können Händler und Besucher hier regelmäßig sonnabends
...", 16.11.2026; die Saison 2025/2026 begann am 08. November): Darum gilt die
Wintersaison JJJJ/JJJJ+1 vom 1. November bis 31. März. Ändert die Seite ihren
Aufbau, findet der Scraper nichts, und `status` meldet 0 Termine als Fehler.

Vorher kamen die Termine nur über cybersax (mit Tagesseite als Link, 4 von 2.938
Terminen der Live-Seite am 04.12.2026). Die Seite der Halle gewinnt beim
Verschmelzen (Rang 64), cybersax hängt "(bis 16.00)" an den Titel.
"""
import re
from datetime import date, datetime, timedelta

from .. import normalize
from . import base

SOURCE = "markthalle"
URL = "https://markthalle-dresden.de/markthalle/kunst-antik-troedelmarkt/"
VENUE = "Neustädter Markthalle"

_MONATE = {
    "januar": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6,
    "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12,
}
_DATUM_RE = re.compile(r"(\d{1,2})\.\s*([A-Za-zÄÖÜäöüß]+)\s+(\d{4})")
_UHRZEIT_RE = re.compile(r"(\d{1,2})(?:[:.](\d{2}))?\s*bis\s*(\d{1,2})(?:[:.](\d{2}))?\s*Uhr")
_SAISON_RE = re.compile(r"(\d{4})\s*/\s*(\d{4})")
_TITEL_RE = re.compile(r"^(.*?markt)\s*(?:\d{4}\s*/\s*\d{4})?$", re.IGNORECASE)


def _uhr(m):
    """Treffer von _UHRZEIT_RE -> ('09:00', '9 bis 16 Uhr')."""
    von = f"{int(m.group(1)):02d}:{m.group(2) or '00'}"
    bis = f"{int(m.group(3))}{':' + m.group(4) if m.group(4) else ''}"
    anfang = f"{int(m.group(1))}{':' + m.group(2) if m.group(2) else ''}"
    return von, f"{anfang} bis {bis} Uhr"


def _datum(text):
    m = _DATUM_RE.search(text)
    monat = _MONATE.get(m.group(2).lower()) if m else None
    if not m or not monat:
        return None
    try:
        return date(int(m.group(3)), monat, int(m.group(1)))
    except ValueError:
        return None


def _parse_page(html_text, start_day, end_day):
    """Reine Parse-Funktion (ohne Netzzugriff), damit sie testbar bleibt."""
    soup = base.make_soup(html_text)
    titel = None
    saison = None
    samstag = None            # (Uhrzeit, Text)
    gruppen = []              # je Gruppe: {"daten": [...], "zeit": (Uhrzeit, Text)}
    offen = None
    for el in soup.find_all(["h3", "p", "li"]):
        text = " ".join(el.get_text(" ", strip=True).split())
        if not text:
            continue
        if el.name == "h3":
            m = _TITEL_RE.match(text)
            if m and "markt" in text.lower() and titel is None:
                titel = m.group(1).strip()
                s = _SAISON_RE.search(text)
                saison = (int(s.group(1)), int(s.group(2))) if s else None
        elif el.name == "p":
            zeit = _UHRZEIT_RE.search(text)
            if "samstag" in text.lower() and zeit:
                samstag = _uhr(zeit)
                if not saison and _SAISON_RE.search(text):
                    s = _SAISON_RE.search(text)
                    saison = (int(s.group(1)), int(s.group(2)))
            elif text.lower().startswith("zusätzlich"):
                offen = {"daten": [], "zeit": None}
                gruppen.append(offen)
            elif offen is not None and zeit and text.lower().startswith("jeweils"):
                offen["zeit"] = _uhr(zeit)
                offen = None
        elif el.name == "li" and offen is not None:
            tag = _datum(text)
            if tag:
                offen["daten"].append(tag)

    if not titel:
        return []

    # Datum -> (Uhrzeit, Text). Zusatztermine gehen vor der Samstagsregel.
    termine = {}
    if samstag and saison:
        tag = date(saison[0], 11, 1)
        ende_saison = date(saison[1], 3, 31)
        while tag <= ende_saison:
            if tag.weekday() == 5:
                termine[tag] = samstag
            tag += timedelta(days=1)
    for gruppe in gruppen:
        if gruppe["zeit"]:
            for tag in gruppe["daten"]:
                termine[tag] = gruppe["zeit"]

    events = []
    for tag in sorted(termine):
        if not (start_day <= tag <= end_day):
            continue
        zeit, zeit_text = termine[tag]
        beschreibung = f"{titel}, {tag.strftime('%d.%m.%Y')}: {zeit_text}"
        events.append({
            "uid": normalize.make_event_uid(tag.isoformat(), zeit, titel, VENUE),
            "source": SOURCE,
            "date": tag.isoformat(),
            "time": zeit,
            "title": titel,
            "venue": VENUE,
            "category": normalize.classify_category(None, titel, VENUE),
            "raw_category": None,
            "url": URL,
            "image_url": None,
            "price_text": None,
            "description": beschreibung,
            "detail_fetched_at": datetime.utcnow().isoformat(),
        })
    return events


def scrape_range(start_day, end_day):
    """Eine Seite holen, der Zeitraum wird beim Ausrechnen der Termine gefiltert."""
    return _parse_page(base.fetch_html(URL), start_day, end_day)
