"""Ostpol-Scraper ohne Netz, mit einem gekürzten Ausschnitt der neuen Seite (01.01.2027)."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ddwg.quellen import ostpol  # noqa: E402

BEISPIEL = """
<ul class="flex flex-col gap-4">
<li class="rounded-xl bg-white/80 p-4 shadow-sm flex flex-col gap-1">
  <div class="flex items-baseline justify-between gap-4">
    <span class="font-medium">CHEAP STUFF,THE CUNNINGHAMS,DAMAGED LIFE</span>
    <time datetime="2027-01-02" class="text-sm text-[#706f6c]">
      02.01.2027
    </time>
  </div>

  <p class="text-sm"><p>CHEAP STUFF • THE CUNNINGHAMS • DAMAGED LIFE</p><p> Zeiten: Einlass: 20:00 Uhr | Start: 21:00 Uhr <br> Tickets: TixForGigs oder SaxTicket</p></p>

  <div class="flex gap-4 text-sm text-[#706f6c]">
    <span>Schoisaal Dresden</span>
    <span></span>
  </div>
</li>
<li class="rounded-xl bg-white/80 p-4 shadow-sm flex flex-col gap-1">
  <div class="flex items-baseline justify-between gap-4">
    <span class="font-medium">Pop Solution</span>
    <time datetime="2027-01-09" class="text-sm text-[#706f6c]">
      09.01.2027
    </time>
  </div>

  <p class="text-sm"><p>Alljährlich wird  im Ostpol Anfang Januar dem Brit Pop gehuldigt.</p><p>Die Glückliche Tanzgesellschaft &amp; Dee Cee von Upon my Soul kredenzen ihre Vinyl-Schätzchen.</p></p>

  <div class="flex gap-4 text-sm text-[#706f6c]">
    <span></span>
  </div>
</li>
<li class="rounded-xl bg-white/80 p-4 shadow-sm flex flex-col gap-1">
  <div class="flex items-baseline justify-between gap-4">
    <span class="font-medium">Freundeskreis freies Musizieren im Ostpol // Jam-Session // Freischau</span>
    <time datetime="2027-01-13" class="text-sm text-[#706f6c]">
      13.01.2027
    </time>
  </div>

  <p class="text-sm"><p>Jamsession im Ostpol<br>Einlass: 20 Uhr<br>Beginn: 21 Uhr<br>FREISCHAU! SPENDEN ERWÜNSCHT.</p></p>

  <div class="flex gap-4 text-sm text-[#706f6c]">
    <span></span>
  </div>
</li>
<li class="rounded-xl bg-white/80 p-4 shadow-sm flex flex-col gap-1">
  <div class="flex items-baseline justify-between gap-4">
    <span class="font-medium">Julio Lovetrain und Red Elvis beenden den Ost-West Konflikt</span>
    <time datetime="2027-01-22" class="text-sm text-[#706f6c]">
      22.01.2027
    </time>
  </div>

  <p class="text-sm"><p>&nbsp;</p><p>Doors: 20:00 / Beginn: 20:30Uhr /</p><p>Tickets: <a target="_blank" href="https://tixforgigs.shop/de/events/78957">https://tixforgigs.shop/de/events/78957</a></p></p>

  <div class="flex gap-4 text-sm text-[#706f6c]">
    <span></span>
  </div>
</li>
</ul>
"""

CHEAP = "CHEAP STUFF,THE CUNNINGHAMS,DAMAGED LIFE"
JAM = "Freundeskreis freies Musizieren im Ostpol // Jam-Session // Freischau"
JULIO = "Julio Lovetrain und Red Elvis beenden den Ost-West Konflikt"


def _events():
    return {e["title"]: e for e in ostpol._parse(BEISPIEL)}


def test_alle_termine_mit_datum():
    ev = _events()
    assert {t: e["date"] for t, e in ev.items()} == {
        CHEAP: "2027-01-02", "Pop Solution": "2027-01-09", JAM: "2027-01-13", JULIO: "2027-01-22"}
    assert all(e["venue"] == "Ostpol" and e["source"] == "ostpol" for e in ev.values())


def test_zeit_beginn_vor_einlass_und_keine_geratene():
    ev = _events()
    assert ev[CHEAP]["time"] == "21:00"
    assert ev[JAM]["time"] == "21:00"
    assert ev[JULIO]["time"] == "20:30"
    assert ev["Pop Solution"]["time"] is None
    assert ostpol._zeit("Einlass 20 Uhr / Beginn 21 Uhr") == "21:00"
    assert ostpol._zeit("Einlass 19 Uhr") == "19:00"
    assert ostpol._zeit("seit Beginn der 90er Jahre aktiv") is None


def test_beschreibung_mit_veranstalter_und_absaetzen():
    ev = _events()
    assert ev[CHEAP]["description"].startswith("Schoisaal Dresden präsentiert:\nCHEAP STUFF •")
    assert ev["Pop Solution"]["description"] == (
        "Alljährlich wird im Ostpol Anfang Januar dem Brit Pop gehuldigt.\n"
        "Die Glückliche Tanzgesellschaft & Dee Cee von Upon my Soul kredenzen ihre Vinyl-Schätzchen.")
    assert "Tickets: https://tixforgigs.shop/de/events/78957" in ev[JULIO]["description"]


def test_zeitraum(monkeypatch):
    monkeypatch.setattr(ostpol.base, "fetch_html", lambda url: BEISPIEL)
    ev = ostpol.scrape_range(date(2027, 1, 9), date(2027, 1, 13))
    assert [e["date"] for e in ev] == ["2027-01-09", "2027-01-13"]


def test_eintraege_ohne_datum_werden_uebergangen():
    assert ostpol._parse("<ul><li><span>Impressum</span></li></ul>") == []


def test_konzerttour_ist_keine_fuehrung():
    html = BEISPIEL.replace("Pop Solution", "Heckspoiler – „Bock auf Stress“ Tour")
    ev = {e["title"]: e for e in ostpol._parse(html)}
    assert ev["Heckspoiler – „Bock auf Stress“ Tour"]["category"] != "fuehrungen"
