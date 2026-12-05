"""Markthalle-Scraper und Flohmarkt-Einordnung ohne Netz.

Der HTML-Ausschnitt stammt aus der echten Seite (markthalle-dresden.de, 05.12.2026).
"""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ddwg import dedup, normalize, quellen, richtungen  # noqa: E402
from ddwg.quellen import markthalle  # noqa: E402

SEITE = """<html><body><main>
<div class='avia_textblock' itemprop="text" ><h3>Kunst-, Antik- und Trödelmarkt 2026/2027</h3>
<p><strong>Samstage</strong><br />
Jeden Samstag in der Wintersaison 2026/2027, jeweils <strong>9 bis 16 Uhr</strong>.</p>
<p><strong>Zusätzliche Sonntage</strong></p>
<ul>
<li>29. November 2026</li>
<li>13. Dezember 2026</li>
<li>3. Januar 2027</li>
<li>7. Februar 2027</li>
<li>7. März 2027</li>
</ul>
<p>jeweils <strong>11 bis 17 Uhr</strong>.</p>
<p><strong>Zusätzliche Termine zwischen Weihnachten und Neujahr</strong></p>
<ul>
<li>Montag, 28. Dezember 2026</li>
<li>Dienstag, 29. Dezember 2026</li>
</ul>
<p>jeweils <strong>10 bis 17 Uhr</strong>.</p>
</div>
<div class='avia_textblock'><p>Standgebühr: 3 Meter-Leihstand 35 € (inkl. 5 € Leihgebühr) &#8211; alle Details siehe PDF Anhang!</p></div>
</main></body></html>"""


def tage(events):
    return {(e["date"], e["time"]) for e in events}


def test_samstage_und_zusatztermine():
    ev = markthalle._parse_page(SEITE, date(2026, 12, 1), date(2027, 1, 10))
    t = tage(ev)
    # Samstage 9 Uhr, Sonntage 11 Uhr, Weihnachtstermine 10 Uhr
    assert ("2026-12-05", "09:00") in t
    assert ("2026-12-12", "09:00") in t
    assert ("2026-12-13", "11:00") in t
    assert ("2026-12-28", "10:00") in t and ("2026-12-29", "10:00") in t
    assert ("2027-01-03", "11:00") in t
    assert ("2027-01-09", "09:00") in t               # letzter Samstag im Zeitraum
    assert ("2027-01-16", "09:00") not in t           # außerhalb des Zeitraums
    assert all(e["date"] <= "2027-01-10" for e in ev)
    # ein Termin je Tag
    assert len(ev) == len({e["date"] for e in ev})


def test_saisonende_und_titel():
    ev = markthalle._parse_page(SEITE, date(2027, 3, 1), date(2027, 6, 30))
    daten = {e["date"] for e in ev}
    assert "2027-03-27" in daten                      # letzter Samstag im März
    assert "2027-04-03" not in daten                  # nach Ende März: keine Samstage mehr
    assert "2027-03-07" in daten                      # Zusatz-Sonntag
    e = ev[0]
    assert e["title"] == "Kunst-, Antik- und Trödelmarkt"   # ohne "2026/2027"
    assert e["venue"] == "Neustädter Markthalle"
    assert e["category"] == "outdoor"
    assert e["url"].startswith("https://markthalle-dresden.de/")
    assert "9 bis 16 Uhr" in next(x for x in ev if x["date"] == "2027-03-27")["description"]


def test_umbau_der_seite_liefert_nichts():
    assert markthalle._parse_page("<html><body><p>Neue Seite</p></body></html>",
                                  date(2026, 12, 1), date(2027, 3, 31)) == []


def test_quelle_ist_registriert():
    assert "markthalle" in quellen.slugs()
    assert quellen.QUELLEN["markthalle"]["rang"] < quellen.QUELLEN["rauze"]["rang"]
    assert quellen.rang("markthalle") < quellen.rang("cybersax")


def test_cybersax_doppelung_wird_zusammengelegt():
    """cybersax nennt dasselbe mit "(bis 16.00)" im Titel, es darf nicht doppelt stehen."""
    eigene = markthalle._parse_page(SEITE, date(2026, 12, 5), date(2026, 12, 5))[0]
    cyber = dict(eigene, source="cybersax", title="Kunst-, Antik- und Trödelmarkt (bis 16.00)",
                 url="https://www.cybersax.de/terminal/day/2026/12/5/", description=None)
    gruppen = dedup.cluster([eigene, cyber])
    assert len(gruppen) == 1


# --- Flohmärkte: Märkte & Feste ---------------------------------------------

def test_flohmaerkte_sind_maerkte():
    for titel in ("Flohmarkt", "Elbeflohmarkt", "Hofflohmarkt Neustadt", "Trödelmarkt am Haus der Presse",
                  "Kunst-, Antik- und Trödelmarkt (bis 16.00)", "Antikmarkt", "Kunstmarkt Pirna",
                  "Plattenflohmarkt & Tanztee 1312 - All Colours Are Beautiful"):
        assert normalize.classify_category(None, titel, "Lappen") == "outdoor", titel
    # Quelle sagt Musik/Party: der Titel gewinnt
    assert normalize.classify_category("Party", "Plattenflohmarkt & Tanztee", "Lappen") == "outdoor"
    assert normalize.classify_category("Musik", "Hofflohmarkt", None) == "outdoor"


def test_kinderflohmaerkte_bleiben_familie():
    assert normalize.classify_category("Familie", "Ladyfashion- / Hosenscheisser- Flohmarkt") == "familie"
    assert normalize.classify_category("Kinder", "Spielzeugflohmarkt") == "familie"
    assert normalize.classify_category(None, "Kinderflohmarkt") == "familie"


def test_flohmarkt_keine_falschen_treffer():
    # "Romantik" enthält "antik" als Teilstring, ist aber kein Markt
    assert normalize.classify_category(None, "Klänge der Romantik - Galakonzert") == "musik"
    assert normalize.classify_category(None, "Flohmarkt-Führung durch die Neustadt") == "fuehrungen"


def test_weihnachtsmaerkte_sind_maerkte():
    assert normalize.classify_category(None, "Weihnachtsmarkt zum Nikolaus") == "outdoor"
    assert normalize.classify_category(None, "Weihnachtsmarkt der Bildenden Kunst 2026") == "outdoor"
    assert normalize.classify_category(None, "Adventsmarkt im Hof") == "outdoor"
    # Konzert bleibt Konzert
    assert normalize.classify_category(None, "Adventliches Konzert und Weihnachtsmarkt (ab 14 Uhr)") == "musik"


def test_flohmarkt_richtung_ist_feste_maerkte():
    rt = richtungen.fuer("Plattenflohmarkt & Tanztee", "outdoor", ort_name="Lappen")
    assert "outdoor" in rt and "club" not in rt and "musik" not in rt
