"""Messreihen der Demo: die Tabellen der Regel und die Prüfung der Regel gegen frische Instanzen.

Dieselben Funktionen rechnen die vorgerechnete Tabelle (`tools/messreihe.py` → `precomputed.json`) und die Nachrechnungen in `tests/test_claims.py`.
Mittel ± Standardfehler über feste Seeds. Die Schwellen der Urteile stehen vorab in `tools/HYPOTHESEN.md`."""

import math

import numpy as np

import qwk_algorithm as A
import qwk_constants as C
import qwk_regel as R


def mittel_se(x) -> tuple[float, float]:
    """Mittelwert und Standardfehler des Mittels (ddof = 1); bei einem einzigen Wert Standardfehler 0."""
    a = np.asarray(list(x), dtype=float)
    se = float(a.std(ddof=1) / math.sqrt(len(a))) if len(a) > 1 else 0.0
    return float(a.mean()), se


def verhaeltnis(wo: tuple[float, float], wf: tuple[float, float]) -> tuple[float, float]:
    """Wartezeit offen / Wartezeit Flotte mit Standardfehler (Fehlerfortpflanzung der relativen Fehler); wartet eines nie: (nan, nan)."""
    if wf[0] <= 0 or wo[0] <= 0:
        return float("nan"), float("nan")
    q = wo[0] / wf[0]
    return q, q * float(math.hypot(wo[1] / wo[0], wf[1] / wf[0]))


def rate_aus_durchsatz(durchsatz: float, c: int) -> float:
    """Ankunftsrate des offenen Vergleichsmodells: der Durchsatz der Flotte, höchstens 0,99 · c (sonst wäre das offene Modell instabil)."""
    return min(durchsatz, 0.99 * c)


def flotte_zelle(V: int, c: int, rho0: float, kt: int, ks: int, seeds=C.TABELLE_SEEDS, je_seed: bool = False) -> dict:
    """Flotte gegen das offene Poisson-Modell bei GLEICHEM Durchsatz (Vergleichsmaß wie in Stück 3) und bei der nominalen Last rho0 (was man ohne Wissen über den Durchsatz rechnen würde)."""
    wf, dur, wo, wn = [], [], [], []
    for s in seeds:
        w, d = A.welt_flotte(V, c, rho0, kt, ks, s, C.ZYKLEN, C.WARM_FLOTTE)
        wf.append(w)
        dur.append(d)
        wo.append(A.modell_poisson(rate_aus_durchsatz(d, c), c, ks, s, C.N_ANK, C.WARM))
        wn.append(A.modell_poisson(rho0 * c, c, ks, s, C.N_ANK, C.WARM))
    f, o, n = mittel_se(wf), mittel_se(wo), mittel_se(wn)
    roh = {"je_flotte": wf, "je_offen": wo} if je_seed else {}
    return {**roh, "V": V, "v": V / c, "c": c, "rho0": rho0, "kt": kt, "ks": ks, "wait_flotte": f, "durchsatz": mittel_se(dur), "wait_offen": o, "wait_nominal": n,
            "verhaeltnis": verhaeltnis(o, f), "verhaeltnis_nominal": verhaeltnis(n, f)}


def tabelle_flotte(seeds=C.TABELLE_SEEDS, melde=None) -> dict:
    """Tabelle über c, ρ0 und v (Tour Erlang-4, Bedienung Erlang-2). Felder je [c][ρ0][v]."""
    felder = {k: [] for k in ("verhaeltnis", "verhaeltnis_nominal", "wait_flotte", "wait_offen", "wait_nominal", "durchsatz")}
    for c in C.FLOTTE_C:
        z = {k: [] for k in felder}
        for rho0 in C.FLOTTE_RHO0:
            zeile = {k: [] for k in felder}
            for v in C.FLOTTE_V:
                r = flotte_zelle(v * c, c, rho0, C.KT_GEMESSEN, C.KS_GEMESSEN, seeds)
                for k in felder:
                    zeile[k].append(list(r[k]))
                if melde:
                    melde(f"Flotte c={c} rho0={rho0} v={v}: Verhältnis {r['verhaeltnis'][0]:.2f}")
            for k in felder:
                z[k].append(zeile[k])
        for k in felder:
            felder[k].append(z[k])
    return {"c": list(C.FLOTTE_C), "rho0": list(C.FLOTTE_RHO0), "v": list(C.FLOTTE_V), "kt": C.KT_GEMESSEN, "ks": C.KS_GEMESSEN, **felder}


def tabelle_tourstreuung(seeds=C.TABELLE_SEEDS) -> list[dict]:
    """Q2: Verhältnis offen/Flotte bei c = 2, ρ0 = 0,9, v = 8 für Erlang-2, -4 und -16 der Tour."""
    return [flotte_zelle(16, 2, 0.9, kt, C.KS_GEMESSEN, seeds) for kt in C.KT_VERGLEICH]


def gepaarter_schritt(a: dict, b: dict) -> tuple[float, float]:
    """Unterschied der Verhältnisse zweier Zellen mit DENSELBEN Seeds (Zellen mit `je_seed`) samt Jackknife-Standardfehler: beide Verhältnisse werden jeweils ohne denselben Seed neu gebildet."""
    fa, oa, fb, ob = (np.asarray(x, dtype=float) for x in (a["je_flotte"], a["je_offen"], b["je_flotte"], b["je_offen"]))
    n = len(fa)
    teil = np.array([(ob.sum() - ob[i]) / (fb.sum() - fb[i]) - (oa.sum() - oa[i]) / (fa.sum() - fa[i]) for i in range(n)])
    se = math.sqrt((n - 1) / n * float(((teil - teil.mean()) ** 2).sum()))
    return float(ob.mean() / fb.mean() - oa.mean() / fa.mean()), se


def tourstreuung_gepaart(seeds=C.TABELLE_SEEDS) -> list[dict]:
    """Die Schritte der Q2-Reihe (Erlang-2 → -4 → -16) gepaart gerechnet."""
    zellen = [flotte_zelle(16, 2, 0.9, kt, C.KS_GEMESSEN, seeds, je_seed=True) for kt in C.KT_VERGLEICH]
    out = []
    for a, b in zip(zellen, zellen[1:]):
        d, se = gepaarter_schritt(a, b)
        out.append({"von": a["kt"], "nach": b["kt"], "diff": d, "se": se})
    return out


def tabelle_fahrplan(seeds=C.TABELLE_SEEDS, melde=None) -> dict:
    """Mittlere Wartezeit der Fahrplan-Welt über ρ, m und d (c = 2, Bedienung Erlang-2) und des Poisson-Bezugs über ρ."""
    c, ks = C.C_FAHRPLAN_GEMESSEN, C.KS_GEMESSEN
    welt, poisson = [], []
    for rho in C.FAHRPLAN_RHO:
        poisson.append(list(mittel_se(A.modell_poisson(rho * c, c, ks, s, C.N_ANK, C.WARM) for s in seeds)))
        zm = []
        for m in C.FAHRPLAN_M:
            zd = [list(mittel_se(A.welt_fahrplan(m, d, rho, c, ks, s, C.N_ANK, C.WARM) for s in seeds)) for d in C.FAHRPLAN_D]
            zm.append(zd)
            if melde:
                melde(f"Fahrplan rho={rho} m={m}: " + ", ".join(f"{x[0]:.2f}" for x in zd))
        welt.append(zm)
    return {"rho": list(C.FAHRPLAN_RHO), "m": list(C.FAHRPLAN_M), "d": list(C.FAHRPLAN_D), "c": c, "ks": ks, "welt": welt, "poisson": poisson}


# --- Prüfung der Regel gegen frische Instanzen -------------------------------------------------------------------------------------------

def instanz(i: int) -> dict:
    """Prüfinstanz i (0 bis 199): die ersten 100 sind Flotte-Welten, die letzten 100 Fahrplan-Welten. Alle Zufallszahlen aus dem Strom (PRUEF_SEEDS[i], Zweck 9)."""
    u = A.gleich(C.PRUEF_SEEDS[i], 9, 8)
    c = (1, 2, 3, 4)[min(int(u[0] * 4), 3)]
    ks = (1, 2, 4)[min(int(u[4] * 3), 2)]
    if i < 100:
        rho0 = 0.60 + 0.35 * float(u[1])
        v = 2.0 * 16.0 ** float(u[2])
        V = max(int(round(v * c)), 2 * c)
        kt = (2, 4, 16)[min(int(u[3] * 3), 2)]
        raster = c in C.FLOTTE_C and kt == C.KT_GEMESSEN and ks == C.KS_GEMESSEN and 0.7 <= rho0 <= 0.9
        return {"i": i, "art": "Flotte", "c": c, "ks": ks, "rho": rho0, "V": V, "v": V / c, "kt": kt, "raster": bool(raster)}
    rho = 0.50 + 0.40 * float(u[1])
    m = 1 + min(int(u[2] * 16), 15)
    d = 0.0 if u[3] < 0.25 else 2.0 * float(u[4])
    return {"i": i, "art": "Fahrplan", "c": c, "ks": ks, "rho": rho, "m": m, "d": d, "raster": bool(c == C.C_FAHRPLAN_GEMESSEN and ks == C.KS_GEMESSEN)}


def wahrheits_seeds(i: int) -> tuple[int, ...]:
    return tuple(C.WAHRHEIT_BASIS + C.WAHRHEIT_SEEDS * i + j for j in range(C.WAHRHEIT_SEEDS))


def pruefe_instanz(tab: dict, inst: dict) -> dict:
    """Eine Prüfinstanz: die Regel (nur aus den Tabellen) gegen die Simulation der Welt und der Modelle."""
    seeds = wahrheits_seeds(inst["i"])
    c, ks = inst["c"], inst["ks"]
    if inst["art"] == "Flotte":
        e = R.empfehle(tab, "Flotte", inst["rho"], c, v=inst["v"], kt=inst["kt"], ks=ks)
        f, d, o = [], [], []
        for s in seeds:
            w, du = A.welt_flotte(inst["V"], c, inst["rho"], inst["kt"], ks, s, C.ZYKLEN, C.WARM_FLOTTE)
            f.append(w)
            d.append(du)
            o.append(A.modell_poisson(rate_aus_durchsatz(du, c), c, ks, s, C.N_ANK, C.WARM))
        welt, pois = float(np.mean(f)), float(np.mean(o))
        abst = {R.POISSON: R.abstand(pois, welt)}
        leer = {R.POISSON: False}
    else:
        e = R.empfehle(tab, "Fahrplan", inst["rho"], c, ks=ks, m=inst["m"], d=inst["d"])
        m, dd, rho = inst["m"], inst["d"], inst["rho"]
        welt = float(np.mean([A.welt_fahrplan(m, dd, rho, c, ks, s) for s in seeds]))
        modelle = {R.POISSON: float(np.mean([A.modell_poisson(rho * c, c, ks, s) for s in seeds])),
                   R.EINZEL: float(np.mean([A.welt_fahrplan(1, 0.0, rho, c, ks, s) for s in seeds])),
                   R.PULK: float(np.mean([A.welt_fahrplan(m, 0.0, rho, c, ks, s) for s in seeds])), R.PULK_VERSP: welt}
        abst = {k: R.abstand(w, welt) for k, w in modelle.items()}
        leer = {R.POISSON: False, R.EINZEL: m == 1 and dd == 0, R.PULK: dd == 0 or m == 1, R.PULK_VERSP: True}
        pois = modelle[R.POISSON]
    wahr_reicht = abst[R.POISSON] <= C.TOL
    return {**inst, "empfehlung": e.modell, "poisson_reicht_regel": e.poisson_reicht, "poisson_reicht_wahr": bool(wahr_reicht), "treffer": bool(e.poisson_reicht == wahr_reicht),
            "welt_wait": welt, "poisson_wait": pois, "abstand_poisson": abst[R.POISSON], "abstand_empfohlen": abst.get(e.modell), "empfohlen_leer": leer.get(e.modell, True),
            "schaetzung": e.schaetzung.get("verhaeltnis") if inst["art"] == "Flotte" else None}


def pruefung(tab: dict, anzahl: int = 200, melde=None) -> list[dict]:
    out = []
    for i in range(anzahl):
        out.append(pruefe_instanz(tab, instanz(i)))
        if melde and i % 20 == 19:
            melde(f"Prüfinstanz {i + 1} von {anzahl}")
    return out


def anteil(zeilen: list[dict], bedingung=lambda r: True, ziel=lambda r: r["treffer"]) -> tuple[int, int]:
    """(Zahl der Zeilen mit Ziel, Zahl der Zeilen mit Bedingung)."""
    sel = [r for r in zeilen if bedingung(r)]
    return sum(1 for r in sel if ziel(r)), len(sel)


def auswertung(zeilen: list[dict]) -> dict:
    """Zählungen der Prüfung: gesamt, je Weltart, im Raster und außerhalb, Stufe des Fahrplans, Verwurf von Poisson."""
    out = {"gesamt": anteil(zeilen), "flotte": anteil(zeilen, lambda r: r["art"] == "Flotte"), "fahrplan": anteil(zeilen, lambda r: r["art"] == "Fahrplan"),
           "im_raster": anteil(zeilen, lambda r: r["raster"]), "ausserhalb": anteil(zeilen, lambda r: not r["raster"]),
           "stufe": anteil(zeilen, lambda r: r["art"] == "Fahrplan" and r["empfehlung"] != R.PULK_VERSP and not r["empfohlen_leer"], lambda r: r["abstand_empfohlen"] <= C.TOL),
           "stufe_alle": anteil(zeilen, lambda r: r["art"] == "Fahrplan" and r["empfehlung"] != R.PULK_VERSP, lambda r: r["abstand_empfohlen"] <= C.TOL),
           "verwurf": anteil(zeilen, lambda r: not r["poisson_reicht_regel"], lambda r: r["abstand_poisson"] > C.TOL)}
    # Basisrate: wie oft träfe eine Regel, die immer „Poisson reicht nicht“ sagt
    nie = lambda r: not r["poisson_reicht_wahr"]
    out["basis"] = {"gesamt": anteil(zeilen, ziel=nie), "flotte": anteil(zeilen, lambda r: r["art"] == "Flotte", nie), "fahrplan": anteil(zeilen, lambda r: r["art"] == "Fahrplan", nie),
                    "ausserhalb": anteil(zeilen, lambda r: not r["raster"], nie)}
    mat = {}
    for r in zeilen:
        mat[(r["poisson_reicht_regel"], r["poisson_reicht_wahr"])] = mat.get((r["poisson_reicht_regel"], r["poisson_reicht_wahr"]), 0) + 1
    out["matrix"] = {"reicht/reicht": mat.get((True, True), 0), "reicht/reicht nicht": mat.get((True, False), 0),
                     "reicht nicht/reicht": mat.get((False, True), 0), "reicht nicht/reicht nicht": mat.get((False, False), 0)}
    return out


def urteile(tab: dict, kt_tab: list[dict], zeilen: list[dict]) -> list[dict]:
    """Urteil je Hypothese (Schwellen wie vorab in tools/HYPOTHESEN.md festgelegt)."""
    out = []

    def u(name, ok, text, status=None):
        out.append({"name": name, "bestaetigt": bool(ok), "status": status or ("bestätigt" if ok else "widerlegt"), "text": text})

    q = {k: tab["flotte"][k] for k in ("c", "rho0", "v")}
    vh = np.asarray(tab["flotte"]["verhaeltnis"], dtype=float)[..., 0]
    fallend = bool(np.all(np.diff(vh, axis=2) < 0))
    ref = {(1, 0.7): (4.88, 2.52, 1.81, 1.45, 1.26), (1, 0.9): (6.99, 3.41, 2.38, 1.90, 1.64), (2, 0.7): (4.19, 2.25, 1.63, 1.34, 1.20),
           (2, 0.9): (5.92, 3.10, 2.17, 1.79, 1.51), (4, 0.7): (3.90, 2.07, 1.50, 1.26, 1.15), (4, 0.9): (5.28, 2.76, 2.03, 1.63, 1.41)}
    worst = 0.0
    for (c, r), werte in ref.items():
        ci, ri = q["c"].index(c), q["rho0"].index(r)
        for j, w in enumerate(werte):
            worst = max(worst, abs(vh[ci, ri, j] / w - 1.0))
    u("Q1", fallend and worst <= 0.15, f"Verhältnis fällt in v in allen Zeilen: {'ja' if fallend else 'nein'}; größte Abweichung von der Planungsmessung {100 * worst:.1f} % (Schwelle 15 %)")
    k = {r["kt"]: r["verhaeltnis"] for r in kt_tab}
    ok2 = all(k[a][0] + 2 * math.hypot(k[a][1], k[b][1]) <= k[b][0] for a, b in ((2, 4), (4, 16)))
    paare = tab["tourstreuung_gepaart"]
    ok_gepaart = all(p["diff"] >= 2 * p["se"] for p in paare)
    u("Q2", ok2, "Verhältnis bei c = 2, ρ0 = 0,9, v = 8: " + ", ".join(f"Erlang-{x}: {k[x][0]:.2f} ± {k[x][1]:.2f}" for x in sorted(k))
      + f". Mit getrennten Standardfehlern liegen die Schritte {'über' if ok2 else 'unter'} zwei Standardfehlern, gepaart (dieselben Seeds) " +
      " und ".join(f"{p['diff'] / p['se']:.1f}" for p in paare).replace(".", ",") + " Standardfehler; die Hypothese legt die Rechenweise nicht fest.",
      "hängt an der Rechenweise" if ok2 != ok_gepaart else None)
    a = auswertung(zeilen)

    def quote(p):
        return p[0] / p[1] if p[1] else float("nan")

    u("R1", quote(a["gesamt"]) >= 0.80, f"Gesamttreffer {a['gesamt'][0]} von {a['gesamt'][1]} ({100 * quote(a['gesamt']):.1f} %), Schwelle 80 %")
    u("R2", quote(a["flotte"]) >= 0.75 and quote(a["fahrplan"]) >= 0.75,
      f"Flotte {a['flotte'][0]} von {a['flotte'][1]} ({100 * quote(a['flotte']):.1f} %), Fahrplan {a['fahrplan'][0]} von {a['fahrplan'][1]} ({100 * quote(a['fahrplan']):.1f} %), Schwelle je 75 %")
    ok_alle, ok_streng = a["stufe_alle"][1] > 0 and quote(a["stufe_alle"]) >= 0.80, a["stufe"][1] > 0 and quote(a["stufe"]) >= 0.80
    u("R3", ok_alle, f"empfohlene einfachere Stufe innerhalb von 25 %: nach dem Wortlaut der Hypothese {a['stufe_alle'][0]} von {a['stufe_alle'][1]} Fällen; ohne die Fälle, in denen diese Stufe die Welt "
      f"selbst ist (dort trivial richtig), {a['stufe'][0]} von {a['stufe'][1]}; Schwelle 80 %", "hängt an der Rechenweise" if ok_alle != ok_streng else None)
    u("R4", a["verwurf"][1] > 0 and quote(a["verwurf"]) >= 0.70, f"Poisson verworfen und tatsächlich mehr als 25 % daneben: {a['verwurf'][0]} von {a['verwurf'][1]} Fällen, Schwelle 70 %")
    u("R5", a["ausserhalb"][1] > 0 and quote(a["ausserhalb"]) >= 0.70, f"außerhalb des Rasters: {a['ausserhalb'][0]} von {a['ausserhalb'][1]} ({100 * quote(a['ausserhalb']):.1f} %), Schwelle 70 %")
    mini = R.empfehle(tab, "Flotte", 0.9, 1, v=2.0)
    u("R6", mini.modell == R.FLOTTE and not mini.poisson_reicht, "V = 2, c = 1: Empfehlung " + mini.modell)
    return out
