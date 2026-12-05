"""Verzeichnis aller Quellen - die einzige Stelle, an der eine Quelle steht.

Die Reihenfolge der Eintraege ist die SCRAPE-Reihenfolge. Der RANG ist eine
eigene Zahl und entscheidet, wessen Angaben beim Verschmelzen einer Doppelung
gewinnen (klein = besser, siehe ddwg/merge.py):

    Seite des Hauses selbst  <  rauze  <  kulturkalender  <  cybersax

Das ist Davids Rangfolge (2026-09-25): die Venues sind die eigentliche Quelle,
die Sammelkalender sind fuer Vollstaendigkeit und zum Entdecken da. rauze
liefert fast immer Bild, Beschreibung und Preis und steht deshalb vor dem
Kulturkalender (Bild ja, Beschreibung 2 %, Preis 0 %) und vor cybersax (kein
Bild, keine Event-Permalinks - nur die Tagesseite).

Felder je Eintrag:
    name    Beschriftung in Ausgabe und Protokoll.
    rang    Rang beim Verschmelzen. **Muss eindeutig sein** - _check_unique()
            prueft das beim Import, weil zwei gleichrangige Quellen die
            Feldwahl bei jedem Lauf kippen lassen koennten.
    ort     Optional: slug des Ortes in orte/orte.json, wenn die Quelle die
            Seite eines einzelnen Hauses ist. Damit weiss die Ausgabe, welche
            Herz-Orte schon eine eigene Quelle haben und welche nicht.
    alias   Optional: Schreibweisen des Hauses, die dedup._venue_key auf einen
            gemeinsamen Schluessel legt (Links steht, was normalize.slugify()
            aus der Schreibweise macht). Seit orte.json die Aliase aufloest,
            ist das nur noch das Sicherheitsnetz fuer Schreibweisen, die dort
            noch fehlen.

Resident Advisor ist mit v3 rausgeflogen: 12 Zeilen, jede davon auch bei rauze
oder auf der Seite des Hauses (gemessen 2026-09-25).
"""

QUELLEN = {
    "kulturkalender": {"name": "Kulturkalender", "rang": 90},
    "rauze": {"name": "Rauze", "rang": 70},
    "cybersax": {"name": "SAX Terminal", "rang": 100},
    # Linker Sammelkalender (seit 2026-09-29), behandelt wie der Kulturkalender:
    # hinter den Seiten der Orte und rauze. Nur Demos, Konzerte, Kuefa/Kneipe,
    # Film/Theater, siehe terminaldigital.py.
    "terminaldigital": {"name": "terminal.digital", "rang": 85},
    # Demos (seit 2026-09-29). Die Omas nennen Uhrzeit und Treffpunkt ihrer
    # Aufrufe, die Stadt fuehrt alle angezeigten Versammlungen - bei derselben
    # Demo gewinnen die Omas, siehe dedup.match (Demo am selben Ort).
    "omasgegenrechts": {"name": "Omas gegen Rechts", "rang": 80},
    "versammlungen": {"name": "Versammlungen", "rang": 95},
    "azconni": {
        "name": "AZ Conni", "rang": 60, "ort": "az-conni",
        # Das Haus schreibt sich selbst "AZ Conni", rauze.de listet es genauso,
        # umgangssprachlich heisst es nur "Conni".
        "venue_key": "conni", "alias": ["az-conni", "conni-club", "azc"],
    },
    "sektor": {
        "name": "Sektor Evolution", "rang": 50, "ort": "sektor-evolution",
        # Das Haus selbst schreibt sich auf seiner Seite ohne Leerzeichen.
        "venue_key": "sektor-evolution", "alias": ["sektor", "sektorevolution"],
    },
    "derlude": {"name": "Der Lude", "rang": 10, "ort": "der-lude"},
    "strassee": {"name": "Straße E", "rang": 20, "ort": "strasse-e"},
    "groovestation": {
        "name": "GrooveStation", "rang": 30, "ort": "groovestation",
        "venue_key": "groovestation", "alias": ["groove-station"],
    },
    "zentralwerk": {"name": "Zentralwerk", "rang": 40, "ort": "zentralwerk"},
    # Herz-Ort seit 2026-09-25. Rang 65: nach den bisherigen Orte-Seiten, aber
    # vor rauze - die Seite des Hauses gewinnt (Davids Regel).
    "ostpol": {"name": "Ostpol", "rang": 65, "ort": "ostpol"},
    # Herz-Ort seit 2026-09-25, ICS-Abo. Termine an anderen Orten (Kulturpalast,
    # Schauburg) behalten ihren echten Ort, siehe scheune.py.
    "scheune": {"name": "Scheune", "rang": 66, "ort": "scheune"},
    # Herz-Ort seit 2026-09-25. Holt je Termin die Detailseite (Beginn,
    # Beschreibung, Preis), siehe chemiefabrik.py.
    "chemiefabrik": {"name": "Chemiefabrik", "rang": 67, "ort": "chemiefabrik"},
    # Herz-Ort seit 2026-09-25. Detailseiten fuer Tag und Beginn, siehe holeoffame.py.
    "holeoffame": {"name": "Hole of Fame", "rang": 68, "ort": "hole-of-fame"},
    # Herz-Ort seit 2026-09-30, eigene Quelle seit 2026-10-02: Monatsseiten,
    # siehe objektkleina.py.
    "objektkleina": {
        "name": "objekt klein a", "rang": 69, "ort": "objekt-klein-a",
        "venue_key": "objekt-klein-a",
        "alias": ["oka", "objektkleina", "objekt-klein-a-oka"],
    },
    # Seit 2026-10-02 (Davids Wunsch), kein Herz-Ort. Wix-Galerie ohne
    # Beschreibungen, siehe arteum.py.
    "arteum": {"name": "Arteum", "rang": 63, "ort": "arteum"},
    # Herz-Orte, eigene Quelle seit 2026-10-02: iCal-Feeds (WordPress-Plugin
    # Events Manager), siehe tanteju.py und puschkin.py.
    "tanteju": {
        "name": "Tante JU", "rang": 61, "ort": "tante-ju",
        "venue_key": "tante-ju", "alias": ["tante-ju-dresden", "tante-ju-liveclub"],
    },
    "puschkin": {
        "name": "Puschkin", "rang": 62, "ort": "puschkin",
        "venue_key": "puschkin", "alias": ["puschkin-club", "blauer-salon-puschkin", "club-puschkin"],
    },
    # Seit 2026-12-05 (Davids Wunsch), kein Herz-Ort: Kunst-, Antik- und Trödelmarkt
    # der Halle, Termine als Text auf einer festen Seite, siehe markthalle.py.
    "markthalle": {
        "name": "Neustädter Markthalle", "rang": 64, "ort": "neustaedter-markthalle",
        "venue_key": "neustaedter-markthalle",
        "alias": ["markthalle-dresden", "neustaedter-markthalle-dresden", "markthalle-neustadt"],
    },
}

# Ortsnamen von Haeusern ohne eigene Quelle, die die Aggregatoren
# unterschiedlich schreiben. Sicherheitsnetz fuer dedup._venue_key, siehe oben.
EXTRA_VENUE_ALIASES = {
    "chemiefabrik": ["chemo", "chemiefabrik-dresden"],
    "beatpol": ["beatpol-ehemals-starclub", "starclub"],
    "kraftwerk-mitte": ["kraftwerk-mitte-dresden"],
    # CyberSAX schreibt "Kafe Zeitlos", andere Quellen "Cafe Zeitlos".
    "cafe-zeitlos": ["kafe-zeitlos"],
    "cafe-saite": ["kafe-saite"],
    "blaue-fabrik": ["blaue-fabrik-im-alten-leipziger-bahnhof"],
    "paula": ["club-paula"],
}


def _check_unique():
    seen = {}
    for slug, entry in QUELLEN.items():
        rang = entry["rang"]
        if rang in seen:
            raise ValueError(f"rang {rang} doppelt vergeben: {seen[rang]} und {slug}.")
        seen[rang] = slug


_check_unique()


def slugs():
    """Alle Quellen in Scrape-Reihenfolge."""
    return list(QUELLEN)


def name(slug):
    return QUELLEN.get(slug, {}).get("name", slug)


def rang_liste():
    """Alle Slugs, beste Quelle zuerst."""
    return sorted(QUELLEN, key=lambda slug: QUELLEN[slug]["rang"])


def rang(slug):
    """Rang als Position in rang_liste(); unbekannte Quellen landen hinten."""
    order = rang_liste()
    return order.index(slug) if slug in order else len(order)


def eigene_quelle_je_ort():
    """ort-slug -> quellen-slug fuer alle Haeuser mit eigener Quelle."""
    return {e["ort"]: slug for slug, e in QUELLEN.items() if e.get("ort")}


def venue_aliases():
    """Alias-Slug -> gemeinsamer Ortsschluessel (fuer dedup._venue_key)."""
    out = {}
    for entry in QUELLEN.values():
        key = entry.get("venue_key")
        if not key:
            continue
        for alias in entry.get("alias", ()):
            out[alias] = key
    for key, aliases in EXTRA_VENUE_ALIASES.items():
        for alias in aliases:
            out[alias] = key
    return out
