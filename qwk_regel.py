"""Die Regel: aus der Beschreibung des Verkehrs das einfachste Modell wählen, das die Wartezeit noch auf 25 % trifft.

Die Regel rechnet nicht, sie liest Tabellen (`precomputed.json`, gemessen mit `tools/messreihe.py`) und interpoliert sie:
* Welt Flotte: das Verhältnis „offenes Modell / Flotte“ (aus Stück 3) in log c, ρ0 und log v. Ist es höchstens 1 + TOL, reicht Poisson, sonst braucht es die Flotte.
* Welt Fahrplan: die mittlere Wartezeit der Welt (ρ, log m, d) und der einfacheren Modelle; empfohlen wird das erste Modell der Reihe Poisson, Einzelfahrplan,
  Pulk-Fahrplan (pünktlich), dessen Abstand zur Welt höchstens TOL beträgt, sonst der Pulk-Fahrplan mit Verspätung.
* Welt Zufall: Poisson.
Außerhalb des gemessenen Rasters wird auf den Rand begrenzt und das gesagt (`hinweise`)."""

import math
import re
from dataclasses import dataclass, field

import numpy as np

import qwk_constants as C

POISSON, EINZEL, PULK, PULK_VERSP, FLOTTE = "Poisson", "Einzelfahrplan", "Pulk-Fahrplan (pünktlich)", "Pulk-Fahrplan mit Verspätung", "Flotte"


@dataclass(frozen=True)
class Empfehlung:
    welt: str                    # "Flotte", "Fahrplan" oder "Zufall"
    modell: str                  # eines von POISSON, EINZEL, PULK, PULK_VERSP, FLOTTE
    poisson_reicht: bool
    begruendung: str
    schaetzung: dict = field(default_factory=dict)   # Zahlen aus der Tabelle: Verhältnis bzw. Wartezeiten und Abstände
    hinweise: tuple = ()
    im_raster: bool = True


def komma(text: str) -> str:
    """Dezimalpunkte in Zahlen durch Kommas ersetzen (deutsche Texte)."""
    return re.sub(r"(?<=\d)\.(?=\d)", ",", text)


def abstand(w_modell: float, w_welt: float) -> float:
    """Abstand eines Modells zur Welt: |W_Modell − W_Welt| / max(W_Welt, W_UNTER)."""
    return abs(w_modell - w_welt) / max(w_welt, C.W_UNTER)


def _koord(x: float, achse: list[float]) -> tuple[int, float, bool]:
    """Index i und Anteil t auf [achse[i], achse[i+1]], auf den Rand begrenzt; dazu, ob begrenzt wurde."""
    lo, hi = achse[0], achse[-1]
    begrenzt = not (lo - 1e-12 <= x <= hi + 1e-12)
    x = min(max(x, lo), hi)
    for i in range(len(achse) - 1):
        if x <= achse[i + 1] + 1e-12:
            return i, (x - achse[i]) / (achse[i + 1] - achse[i]), begrenzt
    return len(achse) - 2, 1.0, begrenzt


def interpoliere(feld, achsen: list[list[float]], punkt: list[float]) -> tuple[float, tuple[bool, ...]]:
    """Multilineare Interpolation eines Feldes (je Achse eine Dimension) an `punkt`; Punkte außerhalb werden auf den Rand begrenzt (zweites Ergebnis: je Achse begrenzt?)."""
    feld = np.asarray(feld, dtype=float)
    idx, ts, begr = [], [], []
    for a, x in zip(achsen, punkt):
        i, t, b = _koord(x, a)
        idx.append(i)
        ts.append(t)
        begr.append(b)
    wert = 0.0
    for ecke in range(1 << len(achsen)):
        gew, pos = 1.0, []
        for dim, (i, t) in enumerate(zip(idx, ts)):
            hoch = (ecke >> dim) & 1
            gew *= t if hoch else 1.0 - t
            pos.append(i + hoch)
        if gew > 0.0:
            wert += gew * feld[tuple(pos)]
    return float(wert), tuple(begr)


def _mittel(tab_feld) -> np.ndarray:
    """Aus einem Feld von [Mittel, Standardfehler]-Paaren nur die Mittel."""
    return np.asarray(tab_feld, dtype=float)[..., 0]


def verhaeltnis_flotte(tab: dict, c: float, rho0: float, v: float) -> tuple[float, tuple[bool, ...]]:
    """Verhältnis offen / Flotte (Tour Erlang-4, Bedienung Erlang-2) aus der Tabelle, interpoliert in log2 c, ρ0 und log2 v."""
    t = tab["flotte"]
    achsen = [[math.log2(x) for x in t["c"]], list(t["rho0"]), [math.log2(x) for x in t["v"]]]
    return interpoliere(_mittel(t["verhaeltnis"]), achsen, [math.log2(c), rho0, math.log2(v)])


def waits_fahrplan(tab: dict, rho: float, m: float, d: float) -> tuple[dict, tuple[bool, ...]]:
    """Mittlere Wartezeiten der Welt und der einfacheren Modelle aus der Tabelle (c = 2, Bedienung Erlang-2): interpoliert in ρ, log2 m und d."""
    t = tab["fahrplan"]
    rs, ms, ds = list(t["rho"]), [math.log2(x) for x in t["m"]], list(t["d"])
    welt, b = interpoliere(_mittel(t["welt"]), [rs, ms, ds], [rho, math.log2(m), d])
    p, _ = interpoliere(_mittel(t["poisson"]), [rs], [rho])
    e, _ = interpoliere(_mittel(t["welt"])[:, 0, 0], [rs], [rho])                       # m = 1, d = 0
    k0, _ = interpoliere(_mittel(t["welt"])[:, :, 0], [rs, ms], [rho, math.log2(m)])    # d = 0
    return {"welt": welt, POISSON: p, EINZEL: e, PULK: k0}, b


def empfehle(tab: dict, art: str, rho: float, c: int, *, v: float | None = None, kt: int = 4, ks: int = 2, m: int = 1, d: float = 0.0) -> Empfehlung:
    """Empfehlung für einen Verkehr. art: "Flotte" (v = Fahrzeuge je Bediener, rho = nominale Last ohne Warten), "Fahrplan" (m, d in Takten, rho = Last) oder "Zufall"."""
    if art == "Zufall":
        return Empfehlung("Zufall", POISSON, True, "Es gibt kein Muster, das ein anderes Modell rechtfertigt: Poisson mit der mittleren Rate.", {}, (), True)
    if art == "Flotte":
        if v is None:
            raise ValueError("Welt Flotte braucht v (Fahrzeuge je Bediener)")
        if v <= 1:
            return Empfehlung("Flotte", FLOTTE, False,
                              "So viele Fahrzeuge wie Bediener (v ≤ 1): kein Fahrzeug wartet je; ein offenes Poisson-Modell mit der Last des Fahrens wäre bei Last 1 instabil, die Wartezeit unendlich.",
                              {"verhaeltnis": float("inf")}, (), True)
        q, begr = verhaeltnis_flotte(tab, c, rho, v)
        hinweise = []
        if begr[0]:
            hinweise.append(f"c = {c} liegt außerhalb der gemessenen Werte {tab['flotte']['c'][0]} bis {tab['flotte']['c'][-1]}: es gilt der Rand.")
        elif c not in tab["flotte"]["c"]:
            lo = max(x for x in tab["flotte"]["c"] if x < c)
            hi = min(x for x in tab["flotte"]["c"] if x > c)
            hinweise.append(f"c = {c} wurde nicht gemessen, sondern zwischen den gemessenen Werten {lo} und {hi} interpoliert.")
        if begr[1]:
            hinweise.append(f"ρ0 = {rho:g} liegt außerhalb der gemessenen Last {tab['flotte']['rho0'][0]:g} bis {tab['flotte']['rho0'][-1]:g}: es gilt der Rand.")
        if begr[2]:
            hinweise.append(f"v = {v:g} liegt außerhalb der gemessenen Werte {tab['flotte']['v'][0]} bis {tab['flotte']['v'][-1]}: es gilt der Rand.")
        if kt != C.KT_GEMESSEN:
            q2 = "; ".join(f"Erlang-{r['kt']}: {r['verhaeltnis'][0]:.2f}" for r in tab.get("tourstreuung", []))
            hinweise.append(f"Die Tabelle gilt für eine Tour mit Erlang-{C.KT_GEMESSEN}-Streuung, nicht für Erlang-{kt}."
                            + (f" Nur an einer Stelle (c = 2, ρ0 = 0,9, v = 8) wurde die Streuung der Tour verglichen, Verhältnis offen / Flotte: {q2}." if q2 else ""))
        if ks != C.KS_GEMESSEN:
            hinweise.append(f"Die Tabelle gilt für Erlang-{C.KS_GEMESSEN}-Bedienung, nicht für Erlang-{ks}: nicht gemessen.")
        reicht = q <= 1.0 + C.TOL
        raster = not hinweise
        text = (f"Das offene Modell überschätzt die Wartezeit der Flotte um den Faktor {q:.2f} (interpoliert aus der Tabelle), also um {100 * (q - 1):.0f} %; "
                + ("das liegt innerhalb von 25 %: Poisson reicht, wenn die Rate der tatsächliche Durchsatz der Flotte ist." if reicht else "das liegt über 25 %: es braucht die Flotte."))
        return Empfehlung("Flotte", POISSON if reicht else FLOTTE, reicht, komma(text), {"verhaeltnis": q}, tuple(komma(h) for h in hinweise), raster)
    if art == "Fahrplan":
        w, begr = waits_fahrplan(tab, rho, m, d)
        hinweise = []
        if begr[0]:
            hinweise.append(f"ρ = {rho:g} liegt außerhalb der gemessenen Last {tab['fahrplan']['rho'][0]:g} bis {tab['fahrplan']['rho'][-1]:g}: es gilt der Rand.")
        if begr[1]:
            hinweise.append(f"m = {m} liegt außerhalb der gemessenen Pulkgrößen {tab['fahrplan']['m'][0]} bis {tab['fahrplan']['m'][-1]}: es gilt der Rand.")
        if begr[2]:
            hinweise.append(f"d = {d:g} Takte liegt außerhalb der gemessenen Verspätungen 0 bis {tab['fahrplan']['d'][-1]:g}: es gilt der Rand.")
        if c != C.C_FAHRPLAN_GEMESSEN:
            hinweise.append(f"Die Tabelle gilt für c = {C.C_FAHRPLAN_GEMESSEN} Bediener, nicht für c = {c}: nicht gemessen.")
        if ks != C.KS_GEMESSEN:
            hinweise.append(f"Die Tabelle gilt für Erlang-{C.KS_GEMESSEN}-Bedienung, nicht für Erlang-{ks}: nicht gemessen.")
        stufen = [POISSON, EINZEL] + ([PULK] if m > 1 else [])
        abst = {s: abstand(w[s], w["welt"]) for s in stufen}
        modell = next((s for s in stufen if abst[s] <= C.TOL), PULK_VERSP if d > 0 else (PULK if m > 1 else EINZEL))
        zeilen = ", ".join(f"{s}: {100 * abst[s]:.0f} %" for s in stufen)
        text = (f"Abstand der einfacheren Modelle zur Welt (aus der Tabelle, Wartezeit der Welt {w['welt']:.2f} Bedienzeiten): {zeilen}. "
                + (f"Das einfachste Modell innerhalb von 25 % ist: {modell}." if modell in stufen else f"Keines der einfacheren Modelle liegt innerhalb von 25 %: {modell}."))
        return Empfehlung("Fahrplan", modell, modell == POISSON, komma(text), {"w": w, "abstand": abst}, tuple(komma(h) for h in hinweise), not hinweise)
    raise ValueError(f"unbekannte Art: {art}")
