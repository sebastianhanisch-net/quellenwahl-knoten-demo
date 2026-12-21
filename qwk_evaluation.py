"""Kennzahlen und Verdikte der App: Einstellungen, Live-Vergleich der Modelle mit der Welt, Texte der Empfehlung (als reine Funktionen, an handgesetzten Werten getestet)."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import qwk_algorithm as A
import qwk_constants as C
import qwk_messung as M
import qwk_regel as R

TABELLE = Path(__file__).resolve().parent / "precomputed.json"


@dataclass(frozen=True)
class Settings:
    art: str = C.DEFAULT_ART
    c: int = C.DEFAULT_C
    rho: float = C.DEFAULT_RHO
    v: int = C.DEFAULT_V          # Fahrzeuge je Bediener (nur Flotte)
    kt: int = C.DEFAULT_KT
    ks: int = C.DEFAULT_KS
    m: int = C.DEFAULT_M
    d: float = C.DEFAULT_D
    minuten: int = C.DEFAULT_MIN
    seed: int = C.DEFAULT_SEED

    @property
    def V(self) -> int:
        return self.v * self.c


def tabelle() -> dict:
    return json.loads(TABELLE.read_text(encoding="utf-8"))


def seeds_von(seed: int, n: int = C.LIVE_ANZAHL) -> tuple[int, ...]:
    return tuple(seed + j for j in range(n))


def empfehlung(s: Settings, tab: dict | None = None) -> R.Empfehlung:
    tab = tab or tabelle()
    if s.art == "Flotte":
        return R.empfehle(tab, "Flotte", s.rho, s.c, v=float(s.v), kt=s.kt, ks=s.ks)
    if s.art == "Fahrplan":
        return R.empfehle(tab, "Fahrplan", s.rho, s.c, ks=s.ks, m=s.m, d=s.d)
    return R.empfehle(tab, "Zufall", s.rho, s.c)


def live(s: Settings) -> dict:
    """Live-Lauf über `LIVE_ANZAHL` Seeds ab dem eingestellten: mittlere Wartezeit der Welt und der Modelle, je Mittel ± Standardfehler und Abstand zur Welt."""
    seeds = seeds_von(s.seed)
    modelle: dict[str, list[float]] = {}
    if s.art == "Flotte":
        welt, pois, nom = [], [], []
        for sd in seeds:
            w, d = A.welt_flotte(s.V, s.c, s.rho, s.kt, s.ks, sd, C.ZYKLEN, C.WARM_FLOTTE)
            welt.append(w)
            pois.append(A.modell_poisson(M.rate_aus_durchsatz(d, s.c), s.c, s.ks, sd, C.N_ANK, C.WARM))
            nom.append(A.modell_poisson(s.rho * s.c, s.c, s.ks, sd, C.N_ANK, C.WARM))
        modelle = {R.POISSON: pois, "Poisson mit nomineller Last": nom}
    elif s.art == "Fahrplan":
        welt = [A.welt_fahrplan(s.m, s.d, s.rho, s.c, s.ks, sd) for sd in seeds]
        modelle = {R.POISSON: [A.modell_poisson(s.rho * s.c, s.c, s.ks, sd) for sd in seeds], R.EINZEL: [A.welt_fahrplan(1, 0.0, s.rho, s.c, s.ks, sd) for sd in seeds]}
        if s.m > 1:
            modelle[R.PULK] = [A.welt_fahrplan(s.m, 0.0, s.rho, s.c, s.ks, sd) for sd in seeds]
    else:
        welt = [A.modell_poisson(s.rho * s.c, s.c, s.ks, sd) for sd in seeds]
        modelle = {R.POISSON: welt}
    w = M.mittel_se(welt)
    out = {"welt": w, "modelle": {}}
    for name, werte in modelle.items():
        mw = M.mittel_se(werte)
        out["modelle"][name] = {"mittel": mw[0], "se": mw[1], "abstand": R.abstand(mw[0], w[0]), "reicht": R.abstand(mw[0], w[0]) <= C.TOL}
    return out


def verdict_empfehlung(e: R.Empfehlung) -> tuple[str, str]:
    """Verdikt der Kernfrage als (Art, Text); die App ruft st.<Art>(Text)."""
    if e.welt == "Zufall":
        return "info", "**Empfohlen: Poisson.** " + e.begruendung
    if e.poisson_reicht:
        return "success", f"**Empfohlen: Poisson (offenes Modell).** {e.begruendung}"
    return "warning", f"**Empfohlen: {e.modell}.** Poisson reicht hier nicht. {e.begruendung}"


def verdict_nachprobe(e: R.Empfehlung, lv: dict) -> tuple[str, str]:
    """Verdikt der Nachprobe: stimmt die Aussage der Regel „Poisson reicht“ beziehungsweise „reicht nicht“ mit dem Live-Lauf überein?"""
    p = lv["modelle"][R.POISSON]
    zahl = f"Poisson liegt im Live-Lauf {100 * p['abstand']:.0f} % neben der Welt"
    if e.welt == "Zufall":
        return "info", "Die Welt ist hier selbst Poisson: nichts zu vergleichen."
    stufe = lv["modelle"].get(e.modell) if e.welt == "Fahrplan" and e.modell != R.POISSON else None
    if p["reicht"] == e.poisson_reicht and stufe is not None and not stufe["reicht"]:
        return "error", (f"Bei „Poisson reicht nicht“ stimmt die Regel mit dem Live-Lauf überein ({zahl}), aber das empfohlene Modell „{e.modell}“ liegt im Live-Lauf "
                         f"{100 * stufe['abstand']:.0f} % neben der Welt (außerhalb von 25 %). Die Regel liest Tabellen und der Live-Lauf rechnet nur {C.LIVE_ANZAHL} Seeds: Nahe der Grenze kann beides schwanken.")
    if p["reicht"] == e.poisson_reicht:
        return "success", f"Die Regel stimmt mit dem Live-Lauf überein: {zahl} ({'innerhalb' if p['reicht'] else 'außerhalb'} von 25 %)."
    return "error", (f"Die Regel und der Live-Lauf widersprechen sich: {zahl} ({'innerhalb' if p['reicht'] else 'außerhalb'} von 25 %), die Regel sagt "
                     f"„Poisson {'reicht' if e.poisson_reicht else 'reicht nicht'}“. Die Regel liest Tabellen und der Live-Lauf rechnet nur {C.LIVE_ANZAHL} Seeds: Nahe der Grenze kann beides schwanken.")


def stufen_karte(tab: dict, rho: float) -> dict:
    """Empfohlene Stufe des Fahrplans über das Gitter (m, d) bei Last rho: Zahl 0 = Poisson, 1 = Einzelfahrplan, 2 = Pulk pünktlich, 3 = Pulk mit Verspätung."""
    rang = {R.POISSON: 0, R.EINZEL: 1, R.PULK: 2, R.PULK_VERSP: 3}
    ms = list(range(1, 17))
    ds = [x * 0.25 for x in range(0, 9)]
    z = [[rang[R.empfehle(tab, "Fahrplan", rho, C.C_FAHRPLAN_GEMESSEN, ks=C.KS_GEMESSEN, m=m, d=d).modell] for m in ms] for d in ds]
    return {"m": ms, "d": ds, "stufe": np.array(z)}
