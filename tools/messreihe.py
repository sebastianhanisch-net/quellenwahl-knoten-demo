"""Rechnet die vorgerechneten Tabellen und die Prüfung der Regel: schreibt `precomputed.json` und `tools/ERGEBNIS.md`.

    python tools/messreihe.py tabellen     # Phase 1: Tabellen der Regel (Seeds 14400 bis 14439), schreibt precomputed.json
    python tools/messreihe.py pruefung     # Phase 2: 200 Prüfinstanzen (Seeds 14500 bis 14699) gegen die Tabellen, ergänzt precomputed.json
    python tools/messreihe.py urteile      # Urteile und Zählungen aus den gespeicherten Prüfinstanzen neu bilden
    python tools/messreihe.py bericht      # schreibt tools/ERGEBNIS.md aus precomputed.json

Die Schwellen der Urteile stehen in tools/HYPOTHESEN.md und wurden vor dem ersten Lauf festgelegt."""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import qwk_constants as C  # noqa: E402
import qwk_messung as M  # noqa: E402
import qwk_regel as R  # noqa: E402

PRE = ROOT / "precomputed.json"
T0 = time.time()
sys.stdout.reconfigure(encoding="utf-8")


def melde(text: str):
    print(f"[{time.time() - T0:6.0f} s] {text}", flush=True)


def lade() -> dict:
    return json.loads(PRE.read_text(encoding="utf-8")) if PRE.exists() else {}


def speichere(d: dict):
    PRE.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def tabellen():
    d = lade()
    d["kopf"] = {"seeds": [C.TABELLE_SEEDS[0], C.TABELLE_SEEDS[-1]], "anzahl_seeds": len(C.TABELLE_SEEDS), "n_ankuenfte": C.N_ANK, "warm": C.WARM, "zyklen": C.ZYKLEN, "warm_flotte": C.WARM_FLOTTE,
                 "tol": C.TOL, "w_unter": C.W_UNTER, "pruef_seeds": [C.PRUEF_SEEDS[0], C.PRUEF_SEEDS[-1]], "wahrheit_seeds": C.WAHRHEIT_SEEDS}
    d["fahrplan"] = M.tabelle_fahrplan(melde=melde)
    speichere(d)
    d["flotte"] = M.tabelle_flotte(melde=melde)
    speichere(d)
    d["tourstreuung"] = M.tabelle_tourstreuung()
    d["tourstreuung_gepaart"] = M.tourstreuung_gepaart()
    speichere(d)
    melde("Tabellen fertig")


def pruefung():
    d = lade()
    zeilen = M.pruefung(d, 200, melde)
    d["pruefung"] = zeilen
    d["auswertung"] = M.auswertung(zeilen)
    d["urteile"] = M.urteile(d, d["tourstreuung"], zeilen)
    speichere(d)
    for u in d["urteile"]:
        melde(f"{u['name']}: {u['status']} – {u['text']}")


def urteile():
    """Urteile und Zählungen aus den gespeicherten Prüfinstanzen neu bilden (ohne neu zu messen); die gepaarten Schritte der Tourstreuung werden mit denselben Seeds nachgerechnet."""
    d = lade()
    d["tourstreuung_gepaart"] = M.tourstreuung_gepaart()
    d["auswertung"] = M.auswertung(d["pruefung"])
    d["urteile"] = M.urteile(d, d["tourstreuung"], d["pruefung"])
    speichere(d)
    for u in d["urteile"]:
        melde(f"{u['name']}: {u['status']} – {u['text']}")


def bericht():
    d = lade()
    f = d["flotte"]
    L = ["# Ergebnis der Messreihe (Stück 8: Quellenwahl)", "",
         f"Tabellen: Seeds {d['kopf']['seeds'][0]} bis {d['kopf']['seeds'][1]} ({d['kopf']['anzahl_seeds']} Seeds), Prüfinstanzen: Seeds {d['kopf']['pruef_seeds'][0]} bis {d['kopf']['pruef_seeds'][1]}, "
         f"Wahrheit je Instanz über {d['kopf']['wahrheit_seeds']} Seeds ab 14700. Zeiten in Bedienzeiten. Alle Anlagenwerte sind angenommen. Schwellen: tools/HYPOTHESEN.md (vor der Messung).", "",
         "## Urteile gegen die vorab festgelegten Hypothesen", ""]
    for u in d.get("urteile", []):
        L.append(f"* **{u['name']} – {u['status']}:** {u['text']}")
    L += ["", "## Verhältnis offen / Flotte (Tour Erlang-4, Bedienung Erlang-2; Mittel ± Standardfehler)", "",
          "| c | ρ0 | " + " | ".join(f"v = {v}" for v in f["v"]) + " |", "|---|---|" + "---|" * len(f["v"])]
    for ci, c in enumerate(f["c"]):
        for ri, r in enumerate(f["rho0"]):
            L.append(f"| {c} | {r:g} | " + " | ".join(f"{x[0]:.2f} ± {x[1]:.2f}" for x in f["verhaeltnis"][ci][ri]) + " |")
    L += ["", "Dasselbe mit der nominalen Last ρ0 als Rate des offenen Modells (wer den Durchsatz der Flotte nicht kennt):", "",
          "| c | ρ0 | " + " | ".join(f"v = {v}" for v in f["v"]) + " |", "|---|---|" + "---|" * len(f["v"])]
    for ci, c in enumerate(f["c"]):
        for ri, r in enumerate(f["rho0"]):
            L.append(f"| {c} | {r:g} | " + " | ".join(f"{x[0]:.2f}" for x in f["verhaeltnis_nominal"][ci][ri]) + " |")
    L += ["", "## Tourstreuung (Q2): c = 2, ρ0 = 0,9, v = 8", ""]
    for r in d["tourstreuung"]:
        L.append(f"* Erlang-{r['kt']}: Verhältnis {r['verhaeltnis'][0]:.2f} ± {r['verhaeltnis'][1]:.2f}")
    p = d["fahrplan"]
    L += ["", "## Fahrplan-Welt: mittlere Wartezeit (c = 2, Bedienung Erlang-2), Zeilen ρ, Spalten Verspätung d in Takten", ""]
    for ri, r in enumerate(p["rho"]):
        L += [f"**ρ = {r:g}** (Poisson: {p['poisson'][ri][0]:.2f})", "", "| m | " + " | ".join(f"d = {x:g}" for x in p["d"]) + " |", "|---|" + "---|" * len(p["d"])]
        for mi, m in enumerate(p["m"]):
            L.append(f"| {m} | " + " | ".join(f"{x[0]:.2f}" for x in p["welt"][ri][mi]) + " |")
        L.append("")
    a = d.get("auswertung")
    if a:
        L += ["## Prüfung gegen 200 frische Instanzen", "",
              f"* Gesamttreffer (Aussage „Poisson reicht“ / „reicht nicht“ stimmt mit der Simulation überein): {a['gesamt'][0]} von {a['gesamt'][1]}",
              f"* Flotte-Welten: {a['flotte'][0]} von {a['flotte'][1]}; Fahrplan-Welten: {a['fahrplan'][0]} von {a['fahrplan'][1]}",
              f"* im Raster: {a['im_raster'][0]} von {a['im_raster'][1]}; außerhalb des Rasters: {a['ausserhalb'][0]} von {a['ausserhalb'][1]}",
              f"* einfachere Fahrplan-Stufe innerhalb von 25 %: {a['stufe_alle'][0]} von {a['stufe_alle'][1]}; ohne die Fälle, in denen das Modell die Welt selbst ist: {a['stufe'][0]} von {a['stufe'][1]}",
              f"* Vergleich „immer: Poisson reicht nicht“: {a['basis']['gesamt'][0]} von {a['basis']['gesamt'][1]} (Flotte {a['basis']['flotte'][0]} von {a['basis']['flotte'][1]}, Fahrplan {a['basis']['fahrplan'][0]} von {a['basis']['fahrplan'][1]}, außerhalb {a['basis']['ausserhalb'][0]} von {a['basis']['ausserhalb'][1]})",
              f"* Poisson verworfen und tatsächlich mehr als 25 % daneben: {a['verwurf'][0]} von {a['verwurf'][1]}",
              f"* Vierfeldertafel (Regel / Simulation): " + ", ".join(f"{k}: {v}" for k, v in a["matrix"].items()), ""]
    (ROOT / "tools" / "ERGEBNIS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    melde("tools/ERGEBNIS.md geschrieben")


if __name__ == "__main__":
    {"tabellen": tabellen, "pruefung": pruefung, "urteile": urteile, "bericht": bericht}[sys.argv[1] if len(sys.argv) > 1 else "tabellen"]()
