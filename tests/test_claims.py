"""Jede Zahl der README steht hier (DEMO-PLAYBOOK §4): aus `precomputed.json` gelesen oder nachgerechnet; dazu die Reproduzierbarkeit der Messreihe."""

import json
from pathlib import Path

import pytest

import qwk_algorithm as A
import qwk_constants as C
import qwk_evaluation as ev
import qwk_messung as M
import qwk_regel as R

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _q(tab, c, rho0, v):
    f = tab["flotte"]
    return f["verhaeltnis"][f["c"].index(c)][f["rho0"].index(rho0)][f["v"].index(v)]


def test_tabelle_hat_die_genannten_seeds_und_aufbau(tab):
    k = tab["kopf"]
    assert k["seeds"] == [14400, 14439] and k["anzahl_seeds"] == 40 and k["n_ankuenfte"] == 6000 and k["warm"] == 300 and k["zyklen"] == 360 and k["warm_flotte"] == 30
    assert k["pruef_seeds"] == [14500, 14699] and k["wahrheit_seeds"] == 8 and C.TOL == 0.25 and C.W_UNTER == 0.05
    assert tab["flotte"]["c"] == [1, 2, 4] and tab["flotte"]["rho0"][0] == 0.6 and tab["flotte"]["rho0"][-1] == 0.9 and tab["flotte"]["v"] == [2, 4, 8, 16, 32]
    p = tab["fahrplan"]
    assert (p["rho"][0], p["rho"][-1], p["m"][0], p["m"][-1], p["d"][0], p["d"][-1], p["c"]) == (0.5, 0.9, 1, 16, 0.0, 2.0, 2)


def test_verhaeltnis_c2_rho09_ueber_v(tab):
    erwartet = {2: 5.78, 4: 2.95, 8: 2.08, 16: 1.67, 32: 1.44}
    for v, w in erwartet.items():
        assert round(_q(tab, 2, 0.9, v)[0], 2) == w, v


def test_wo_poisson_fuer_die_flotte_reicht(tab):
    assert round(_q(tab, 4, 0.7, 16)[0], 2) == 1.20 and round(_q(tab, 2, 0.6, 16)[0], 2) == 1.21 and round(_q(tab, 2, 0.7, 32)[0], 2) == 1.13
    assert [round(_q(tab, c, 0.9, 32)[0], 2) for c in (1, 2, 4)] == [1.55, 1.44, 1.31]
    for c in (1, 2, 4):
        assert _q(tab, c, 0.9, 32)[0] > 1.25                                       # bei ρ0 = 0,9 reicht Poisson auf dem Raster nirgends
    ab16 = [(c, r) for c in (1, 2, 4) for r in tab["flotte"]["rho0"] if _q(tab, c, r, 16)[0] <= 1.25]
    assert ab16 == [(2, 0.6), (4, 0.6), (4, 0.7)]                                   # „ab v = 16“ gilt nur für diese Zeilen, sonst erst bei v = 32 oder nie


def test_nominale_rate_liegt_weiter_daneben(tab):
    f = tab["flotte"]
    ci, ri, vi = f["c"].index(2), f["rho0"].index(0.9), f["v"].index(32)
    assert round(f["verhaeltnis_nominal"][ci][ri][vi][0], 2) == 2.04
    for cc in range(3):
        for rr in range(4):
            for vv in range(5):
                assert f["verhaeltnis_nominal"][cc][rr][vv][0] > f["verhaeltnis"][cc][rr][vv][0]


def test_tourstreuung_q2(tab):
    k = {r["kt"]: r["verhaeltnis"] for r in tab["tourstreuung"]}
    assert [round(k[x][0], 2) for x in (2, 4, 16)] == [2.04, 2.08, 2.20] and [round(k[x][1], 2) for x in (2, 4, 16)] == [0.05, 0.05, 0.05]
    assert k[2][0] < k[4][0] < k[16][0]                                             # Richtung stimmt
    import math
    for a, b in ((2, 4), (4, 16)):
        assert k[b][0] - k[a][0] < 2 * math.hypot(k[a][1], k[b][1])                 # aber Schritte unter zwei Standardfehlern
    q2 = next(u for u in tab["urteile"] if u["name"] == "Q2")
    assert q2["bestaetigt"] is False and q2["status"] == "hängt an der Rechenweise"
    paare = tab["tourstreuung_gepaart"]
    assert [round(p["diff"] / p["se"], 1) for p in paare] == [2.3, 5.8] and all(p["diff"] >= 2 * p["se"] for p in paare)


def test_q1_fallend_und_abweichung(tab):
    u = next(x for x in tab["urteile"] if x["name"] == "Q1")
    assert u["bestaetigt"] and "größte Abweichung von der Planungsmessung 7.7 %" in u["text"]
    assert len(tab["flotte"]["c"]) * len(tab["flotte"]["rho0"]) == 12


def test_fahrplan_zahlen_der_readme(tab):
    p = tab["fahrplan"]
    zeile = lambda rho: p["welt"][p["rho"].index(rho)][p["m"].index(8)]
    assert round(zeile(0.6)[0][0], 2) == 1.42 and round(p["poisson"][p["rho"].index(0.6)][0], 2) == 0.42 and round(zeile(0.6)[4][0], 2) == 0.36
    e0 = R.empfehle(tab, "Fahrplan", 0.6, 2, m=8, d=0.0)
    assert e0.modell == R.PULK and round(e0.schaetzung["abstand"][R.POISSON], 2) == 0.70
    e2 = R.empfehle(tab, "Fahrplan", 0.6, 2, m=8, d=2.0)
    assert e2.modell == R.POISSON and round(e2.schaetzung["abstand"][R.POISSON], 2) == 0.17
    e3 = R.empfehle(tab, "Fahrplan", 0.8, 2, m=8, d=2.0)
    assert e3.modell == R.PULK_VERSP and round(zeile(0.8)[4][0], 2) == 0.94 and round(p["poisson"][p["rho"].index(0.8)][0], 2) == 1.28
    assert round(e3.schaetzung["abstand"][R.POISSON], 2) == 0.37


def test_pruefung_zaehlungen(tab):
    a = tab["auswertung"]
    assert a["gesamt"] == [183, 200] and a["flotte"] == [95, 100] and a["fahrplan"] == [88, 100]
    assert a["stufe_alle"] == [55, 67] and a["basis"] == {"gesamt": [164, 200], "flotte": [90, 100], "fahrplan": [74, 100], "ausserhalb": [147, 179]}
    assert a["verwurf"] == [151, 155] and a["stufe"] == [37, 49] and a["ausserhalb"] == [163, 179] and a["im_raster"] == [20, 21]
    u = {x["name"]: x["bestaetigt"] for x in tab["urteile"]}
    assert u == {"Q1": True, "Q2": False, "R1": True, "R2": True, "R3": True, "R4": True, "R5": True, "R6": True}
    assert {x["name"] for x in tab["urteile"] if x["status"] == "hängt an der Rechenweise"} == {"Q2", "R3"}
    assert round(_q(tab, 1, 0.8, 32)[0], 2) == 1.33
    assert round(183 / 200 * 100, 1) == 91.5 and round(37 / 49 * 100, 1) == 75.5 and round(163 / 179 * 100, 1) == 91.1 and round(20 / 21 * 100, 1) == 95.2


def test_vierfeldertafel_und_die_basisrate(tab):
    m = tab["auswertung"]["matrix"]
    assert m == {"reicht/reicht": 32, "reicht/reicht nicht": 13, "reicht nicht/reicht": 4, "reicht nicht/reicht nicht": 151}
    z = tab["pruefung"]
    assert sum(1 for r in z if not r["poisson_reicht_wahr"]) == 164                     # Eine Regel „immer reicht nicht“ träfe 164 von 200
    assert 183 - 164 == 19
    freigaben = [r for r in z if r["poisson_reicht_regel"]]
    assert len(freigaben) == 45 and sum(r["treffer"] for r in freigaben) == 32
    fehl = [r["abstand_poisson"] for r in freigaben if not r["treffer"]]
    assert len(fehl) == 13 and round(min(fehl) * 100) == 26 and round(max(fehl) * 100) == 125


def test_fehlgriffe_der_stufen(tab):
    z = tab["pruefung"]
    fehl = [r for r in z if r["art"] == "Fahrplan" and r["empfehlung"] != R.PULK_VERSP and not r["empfohlen_leer"] and r["abstand_empfohlen"] > C.TOL]
    assert len(fehl) == 12 and sum(r["empfehlung"] == R.POISSON for r in fehl) == 8 and sum(r["empfehlung"] != R.POISSON for r in fehl) == 4


def test_preset_zahlen_der_app_texte(tab):
    s = ev.Settings()
    assert round(ev.empfehlung(s, tab).schaetzung["verhaeltnis"], 2) == 1.84 and s.V == 24
    assert round(R.empfehle(tab, "Flotte", 0.9, 2, v=3.0).schaetzung["verhaeltnis"], 2) == 4.13
    assert round(R.empfehle(tab, "Flotte", 0.7, 4, v=32.0).schaetzung["verhaeltnis"], 2) == 1.08


def test_mini_instanz_der_readme(tab):
    w, d = A.engset(2, 1.0, 1)
    assert (round(w, 1), round(d, 1)) == (0.5, 0.8)
    e = R.empfehle(tab, "Flotte", 0.9, 1, v=2.0)
    assert e.modell == R.FLOTTE and not e.poisson_reicht


def test_readme_nennt_die_zahlen_die_hier_geprueft_werden():
    for text in ("5,78", "1,44", "2,04", "7,7 %", "183 von 200", "164 von 200", "32 von 45", "37 von 49", "163 von 179", "151 von 155", "20 von 21", "Q2 hängt an der Rechenweise", "R3 hängt an der Zählweise", "55 von 67", "1,33"):
        assert text in README, text
    assert "Mutation" not in README


def test_messreihe_ist_reproduzierbar_eine_tabellenzelle_und_fuenf_pruefinstanzen(tab):
    """Dieselben Funktionen mit denselben Seeds ergeben dieselben Zahlen wie `precomputed.json` (bitgleich, Zeilenenden egal)."""
    r = M.flotte_zelle(16, 2, 0.9, C.KT_GEMESSEN, C.KS_GEMESSEN)
    assert list(r["verhaeltnis"]) == pytest.approx(tab["flotte"]["verhaeltnis"][1][3][2], rel=1e-12)
    for i in (0, 37, 100, 150, 199):
        neu = M.pruefe_instanz(tab, M.instanz(i))
        alt = tab["pruefung"][i]
        assert neu["empfehlung"] == alt["empfehlung"] and neu["treffer"] == alt["treffer"] and neu["abstand_poisson"] == pytest.approx(alt["abstand_poisson"], rel=1e-12)
    j = json.loads((ROOT / "precomputed.json").read_text(encoding="utf-8"))
    assert M.auswertung(j["pruefung"])["gesamt"] == (183, 200)
