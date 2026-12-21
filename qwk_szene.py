"""Szene der Draufsicht: bildet das Protokoll eines Laufs (Ankunft, Start, Ende je Fahrzeug) als JSON-Struktur ab, die `qwk_draufsicht.html` abspielt.

Die Szene rechnet nichts Neues. Sie liest nur die Zeitstempel des Laufs (Ankunft a, Wartezeit w, Bedienzeit s) und rundet sie auf Ticks zu je einer Zehntel Bedienzeit
(`tick = floor(10 t + 0.5)`; nur Multiplikation, Addition und Abrunden, kein pow, exp oder log, daher auf jeder Plattform dieselbe Szene). Daraus leitet sie ab, was sich folgern
lässt: den Bediener, an dem ein Fahrzeug bedient wird (der niedrigste freie, aus Start und Ende), die Länge der Schlange und die Zahl belegter Bediener am Ende jedes Ticks.
Der Kern (`qwk_algorithm.py`) bleibt unverändert.

Der Ausschnitt ist [von, bis) in Ticks mit bis = von + dauer; gezeigt werden die Stände am Ende der Ticks von − 1 (Anfangsstand, alle Zähler 0) bis bis − 1. Ereignisse ab `bis`
stehen nicht in der Szene (None), damit sie nicht von der Länge des Laufs abhängt: eine Szene aus einem kurzen Lauf ist dieselbe wie die aus dem langen Lauf. Das Format steht in
ANIMATION.md. Modellannahmen, keine Branchendaten."""

import hashlib
import json
import math
from pathlib import Path

import qwk_algorithm as A
import qwk_constants as C
import qwk_messung as M

VORLAGE = Path(__file__).resolve().parent / "qwk_draufsicht.html"
FORMAT = 1
TICKS_JE_ZEIT = 10           # Ticks je Bedienzeit
SZENE_DAUER = 300            # Ticks des Ausschnitts der App (30 Bedienzeiten, wie ZEITFENSTER)
UNENDLICH = 1000000000       # Tick "nie" für die Zuordnung der Bediener


def tick(t: float) -> int:
    """Tick einer Zeit in Bedienzeiten: auf Zehntel gerundet (Halbes nach oben)."""
    return int(math.floor(t * TICKS_JE_ZEIT + 0.5))


def _bis(x: int, bis: int):
    return x if x < bis else None


def szene(c: int, a, w, s, von: int, dauer: int, kopf: dict | None = None) -> dict:
    """Szene für den Ausschnitt [von, von + dauer) aus den Feldern eines Laufs: Ankunftszeiten `a` (aufsteigend), Wartezeiten `w`, Bedienzeiten `s` (alle in Bedienzeiten).
    Die Felder dürfen länger sein als der Ausschnitt. Wirft ValueError, wenn das Protokoll sich widerspricht (mehr als c Fahrzeuge zugleich in Bedienung)."""
    bis = von + dauer
    fahrzeuge = []
    for nr in range(len(a)):
        an = tick(float(a[nr]))
        if an >= bis:
            break
        st = tick(float(a[nr]) + float(w[nr]))
        en = tick(float(a[nr]) + float(w[nr]) + float(s[nr]))
        st_, en_ = _bis(st, bis), _bis(en, bis)
        if en_ is not None and en_ < von:
            continue                      # schon vor dem Ausschnitt abgefertigt
        fahrzeuge.append({"nr": nr, "an": an, "st": st_, "en": en_, "bed": None})
    # Bediener: je Fahrzeug in der Reihenfolge von (Start, Nummer) der niedrigste Bediener, der zum Start frei ist
    belegt_bis = [-UNENDLICH] * c            # Endtick der laufenden Bedienung je Bediener (UNENDLICH: belegt über den Ausschnitt hinaus)
    for f in sorted((f for f in fahrzeuge if f["st"] is not None), key=lambda f: (f["st"], f["nr"])):
        for j in range(c):
            if belegt_bis[j] <= f["st"]:
                f["bed"] = j
                belegt_bis[j] = f["en"] if f["en"] is not None else UNENDLICH
                break
        else:
            raise ValueError("mehr als %d Fahrzeuge zugleich in Bedienung bei Tick %d" % (c, f["st"]))
    lang = dauer + 1
    schlange, belegt = [], []
    for j in range(lang):
        t = von - 1 + j
        schlange.append(sum(1 for f in fahrzeuge if f["an"] <= t and (f["st"] is None or f["st"] > t)))
        belegt.append(sum(1 for f in fahrzeuge if f["st"] is not None and f["st"] <= t and (f["en"] is None or f["en"] > t)))
    gestartet = [f for f in fahrzeuge if f["st"] is not None and f["st"] >= von]
    summe = {"angekommen": sum(1 for f in fahrzeuge if f["an"] >= von), "gestartet": len(gestartet), "abgefertigt": sum(1 for f in fahrzeuge if f["en"] is not None and f["en"] >= von),
             "warte_ticks": sum(f["st"] - f["an"] for f in gestartet), "schlange_max": max(schlange[1:]) if dauer > 0 else 0}
    kopf_aus = {"c": c, "ticks_je_zeit": TICKS_JE_ZEIT}
    kopf_aus.update(kopf or {})
    return {"format": FORMAT, "kopf": kopf_aus, "von": von, "bis": bis, "fahrzeuge": fahrzeuge, "schlange": schlange, "belegt": belegt, "summe": summe,
            "ende": {"schlange": schlange[-1], "belegt": belegt[-1]}}


KURZ = {"Welt": "Welt", "Poisson": "Poisson", "Einzelfahrplan": "Einzelfahrplan", "Pulk-Fahrplan (pünktlich)": "Pulk pünktlich",
        "Pulk-Fahrplan mit Verspätung": "Pulk + Verspätung", "Flotte": "Flotte"}
RATE_ZYKLEN = 120            # Länge des festen Laufs, dessen Durchsatz die Rate des Poisson-Bezugs der Flotte ist
SZENE_WARM = 10              # Einschwingzyklen der Flotte im Ausschnitt


def _flotte_lauf(V, c, rho0, kt, ks, seed, bis_tick, zyklen=None):
    """Flottenlauf, so lang, dass das Zeitfenster (alle Fahrzeuge fahren noch) den Ausschnitt bis `bis_tick` überdeckt; (a, w, s, von_tick, Durchsatz)."""
    zyklen = zyklen or SZENE_WARM + 40
    tm = A.tour_mittel_aus_last(V, c, rho0)
    while True:
        lauf = A.simuliere(A.ziehe_flotte(V, tm, kt, ks, zyklen, seed), c)
        a, w, s, t_lo = A.fenster_protokoll(lauf, SZENE_WARM)
        if zyklen >= 4096 or (len(a) and tick(float(a[-1])) >= bis_tick):
            break
        zyklen *= 2
    return a, w, s, tick(t_lo), A.fenster_auswertung(lauf, SZENE_WARM)[1]


def szene_feld(feld: str, art: str, rho: float, c: int, ks: int, seed: int, *, V: int | None = None, kt: int = C.KT_GEMESSEN, m: int = 1, d: float = 0.0,
               dauer: int = SZENE_DAUER, zyklen: int | None = None, n: int | None = None) -> dict:
    """Szene eines Feldes. `feld` ist "Welt" oder ein Modell (Poisson, Einzelfahrplan, Pulk-Fahrplan (pünktlich), Pulk-Fahrplan mit Verspätung).
    Die Welt der Art "Flotte" hat V Fahrzeuge und die nominale Last rho; ihr Poisson-Bezug hat die Rate des Durchsatzes der Flotte in diesem Lauf. Die Welt "Fahrplan" hat Pulk m und
    Verspätung d (Takte), die Welt "Zufall" ist Poisson mit der Rate rho · c. Beide Felder einer Szene beginnen zum selben Tick. `zyklen` (Flotte) und `n` (Ankünfte der anderen Quellen)
    erzwingen die Länge des Laufs, nur für Tests: jeder ausreichend lange Lauf liefert dieselbe Szene."""
    kopf = {"rho": rho, "ks": ks, "seed": seed, "quelle": KURZ.get(feld, feld), "art": art, "m": None}
    if art == "Flotte":
        if V is None:
            raise ValueError("Welt Flotte braucht V")
        # den Beginn legt der Flottenlauf fest (Zeitpunkt, an dem das letzte Fahrzeug seinen Zyklus SZENE_WARM erreicht); er hängt nicht von der Länge des Laufs ab
        von = _flotte_lauf(V, c, rho, kt, ks, seed, 0, SZENE_WARM + 2)[3]
        bis = von + dauer
        a, w, s, von, durchsatz = _flotte_lauf(V, c, rho, kt, ks, seed, bis, zyklen)
        if feld == "Welt" or feld == "Flotte":
            kopf["V"] = V
            return szene(c, a, w, s, von, dauer, kopf)
        if feld != "Poisson":
            raise ValueError(f"Für die Welt Flotte gibt es nur die Felder Welt und Poisson, nicht {feld}")
        rate = M.rate_aus_durchsatz(A.welt_flotte(V, c, rho, kt, ks, seed, RATE_ZYKLEN, SZENE_WARM)[1], c)   # Durchsatz eines festen Laufs: unabhängig von der Länge des gezeigten
        return _szene_quelle(lambda anz: A.quelle_poisson(rate, anz, seed), c, ks, seed, von, bis, dauer, kopf, n)
    von = tick(C.WARM / (rho * c))
    bis = von + dauer
    if art == "Zufall" or feld == "Poisson":
        quelle = lambda anz: A.quelle_poisson(rho * c, anz, seed)
    elif feld == "Welt":
        quelle = lambda anz: A.quelle_fahrplan(m, d, rho, c, anz, seed)
        kopf["m"] = m
    elif feld == "Einzelfahrplan":
        quelle = lambda anz: A.quelle_fahrplan(1, 0.0, rho, c, anz, seed)
        kopf["m"] = 1
    elif feld.startswith("Pulk-Fahrplan (pünktlich)"):
        quelle = lambda anz: A.quelle_fahrplan(m, 0.0, rho, c, anz, seed)
        kopf["m"] = m
    elif feld == "Pulk-Fahrplan mit Verspätung":
        quelle = lambda anz: A.quelle_fahrplan(m, d, rho, c, anz, seed)
        kopf["m"] = m
    else:
        raise ValueError(feld)
    return _szene_quelle(quelle, c, ks, seed, von, bis, dauer, kopf, n)


def _szene_quelle(quelle, c, ks, seed, von, bis, dauer, kopf, n):
    anzahl = n if n is not None else 64
    while True:
        a = quelle(anzahl)
        if n is not None or tick(float(a[-1])) >= bis:
            break
        anzahl *= 2
    sv = A.bedienzeiten(seed, anzahl, ks)
    w = A.knoten(a, sv, c)
    return szene(c, a, w, sv, von, dauer, kopf)


def szene_text(sz: dict) -> str:
    """Kanonische Textform der Szene (für Hash und Einbettung): Schlüssel sortiert, keine Leerzeichen."""
    return json.dumps(sz, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def szene_hash(sz: dict) -> str:
    return hashlib.sha256(szene_text(sz).encode("utf-8")).hexdigest()


def felder(art: str, empfohlen: str, m: int = 1, d: float = 0.0) -> tuple[str, str]:
    """Die zwei Felder nebeneinander: links die Welt, rechts ein Vergleichsmodell. Beim Fahrplan ist das das empfohlene Modell, wenn es einfacher ist als die Welt, sonst Poisson;
    bei Flotte und Zufall immer Poisson (bei Zufall ist das die Welt selbst)."""
    if art == "Flotte" or art == "Zufall":
        return ("Welt", "Poisson")
    # ist das empfohlene Modell die Welt selbst (pünktlicher Fahrplan bei d = 0), wären beide Felder gleich: dann steht rechts Poisson
    welt_selbst = (empfohlen == "Pulk-Fahrplan (pünktlich)" and d == 0) or (empfohlen == "Einzelfahrplan" and m == 1 and d == 0)
    return ("Welt", "Poisson" if welt_selbst or empfohlen == "Pulk-Fahrplan mit Verspätung" else empfohlen)


def seite(felder: list, dunkel: bool = False) -> str:
    """HTML der Draufsicht. `felder`: Liste von (Titel, Szene), ein oder zwei Felder. Nur selbst erzeugte Daten übergeben. `<` steht im Datenblock als JSON-Escape,
    damit kein Text den Block beenden kann."""
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": sz} for titel, sz in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    return VORLAGE.read_text(encoding="utf-8").replace("__DATEN__", text)
