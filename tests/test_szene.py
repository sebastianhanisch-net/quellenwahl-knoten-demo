"""Szene der Draufsicht (`qwk_szene.py`): Format, Determinismus, ein kurzer Lauf liefert dieselbe Szene wie ein langer, Zähler und Ticks stimmen mit dem Protokoll des Laufs überein."""

import ast
from pathlib import Path

import numpy as np
import pytest

import qwk_algorithm as A
import qwk_constants as C
import qwk_szene as Z

ROOT = Path(__file__).resolve().parent.parent
FAHRPLAN = dict(art="Fahrplan", rho=0.8, c=2, ks=2, seed=14400, m=8, d=0.5)
FLOTTE = dict(art="Flotte", rho=0.9, c=2, ks=2, seed=14400, V=24)


def test_tick_rundet_auf_zehntel_halbes_nach_oben():
    assert [Z.tick(t) for t in (0.0, 0.04, 0.05, 0.14, 0.15, 1.0)] == [0, 0, 1, 1, 2, 10]


@pytest.mark.parametrize("feld", ("Welt", "Poisson", "Einzelfahrplan", "Pulk-Fahrplan (pünktlich)", "Pulk-Fahrplan mit Verspätung"))
def test_fahrplan_szene_kurzer_gleich_langer_lauf(feld):
    kurz = Z.szene_feld(feld, **FAHRPLAN)
    lang = Z.szene_feld(feld, n=6000, **FAHRPLAN)
    assert Z.szene_hash(kurz) == Z.szene_hash(lang)


@pytest.mark.parametrize("feld", ("Welt", "Poisson"))
def test_flotte_szene_kurzer_gleich_langer_lauf(feld):
    assert Z.szene_hash(Z.szene_feld(feld, **FLOTTE)) == Z.szene_hash(Z.szene_feld(feld, zyklen=300, **FLOTTE))


def test_szene_ist_deterministisch_und_haengt_am_seed():
    a = Z.szene_feld("Welt", **FAHRPLAN)
    assert Z.szene_hash(a) == Z.szene_hash(Z.szene_feld("Welt", **FAHRPLAN))
    assert Z.szene_hash(a) != Z.szene_hash(Z.szene_feld("Welt", **{**FAHRPLAN, "seed": 14401}))


def test_beide_felder_beginnen_zum_selben_tick():
    for p in (FAHRPLAN, FLOTTE):
        assert Z.szene_feld("Welt", **p)["von"] == Z.szene_feld("Poisson", **p)["von"]


def test_format_und_kopf():
    sz = Z.szene_feld("Welt", **FAHRPLAN)
    assert sz["format"] == Z.FORMAT and sz["bis"] - sz["von"] == Z.SZENE_DAUER
    assert len(sz["schlange"]) == len(sz["belegt"]) == Z.SZENE_DAUER + 1
    k = sz["kopf"]
    assert (k["c"], k["rho"], k["ks"], k["seed"], k["m"], k["art"], k["quelle"], k["ticks_je_zeit"]) == (2, 0.8, 2, 14400, 8, "Fahrplan", "Welt", 10)
    assert Z.szene_feld("Poisson", **FAHRPLAN)["kopf"]["m"] is None and Z.szene_feld("Einzelfahrplan", **FAHRPLAN)["kopf"]["m"] == 1
    assert Z.szene_feld("Welt", **FLOTTE)["kopf"]["V"] == 24


def test_zaehler_der_szene_stimmen_mit_dem_protokoll_des_fahrplans():
    sz = Z.szene_feld("Welt", **FAHRPLAN)
    a = A.quelle_fahrplan(8, 0.5, 0.8, 2, 6000, 14400)
    s = A.bedienzeiten(14400, 6000, 2)
    w = A.knoten(a, s, 2)
    von, bis = sz["von"], sz["bis"]
    ticks = np.floor(a * 10 + 0.5).astype(int)
    assert sz["summe"]["angekommen"] == int(((ticks >= von) & (ticks < bis)).sum())
    for f in sz["fahrzeuge"][:40]:
        assert f["an"] == Z.tick(a[f["nr"]]) and (f["st"] is None or f["st"] == Z.tick(a[f["nr"]] + w[f["nr"]]))


def test_flotte_szene_liest_das_zeitfenster_ohne_neue_rechnung():
    sz = Z.szene_feld("Welt", **FLOTTE)
    lauf = A.simuliere(A.ziehe_flotte(24, A.tour_mittel_aus_last(24, 2, 0.9), 4, 2, 200, 14400), 2)
    a, w, s, t_lo = A.fenster_protokoll(lauf, Z.SZENE_WARM)
    assert sz["von"] == Z.tick(t_lo)
    for f in sz["fahrzeuge"][:30]:
        assert f["an"] == Z.tick(float(a[f["nr"]]))


def test_flotte_kennt_nur_welt_und_poisson():
    with pytest.raises(ValueError):
        Z.szene_feld("Einzelfahrplan", **FLOTTE)
    with pytest.raises(ValueError):
        Z.szene_feld("Welt", art="Flotte", rho=0.9, c=2, ks=2, seed=1)    # ohne V


def test_unbekanntes_feld_ist_ein_fehler():
    with pytest.raises(ValueError):
        Z.szene_feld("Schiff", **FAHRPLAN)


def test_widerspruechiges_protokoll_wirft():
    """Drei Fahrzeuge starten zugleich, obwohl nur 1 Bediener da ist."""
    with pytest.raises(ValueError):
        Z.szene(1, [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [5.0, 5.0, 5.0], von=0, dauer=20)


def test_felder_welt_gegen_modell():
    assert Z.felder("Flotte", "Flotte") == ("Welt", "Poisson")
    assert Z.felder("Fahrplan", "Pulk-Fahrplan (pünktlich)", 8, 0.0) == ("Welt", "Poisson")      # das empfohlene Modell ist die Welt selbst
    assert Z.felder("Fahrplan", "Einzelfahrplan", 1, 0.0) == ("Welt", "Poisson")
    assert Z.felder("Fahrplan", "Einzelfahrplan", 8, 0.0) == ("Welt", "Einzelfahrplan")
    assert Z.felder("Zufall", "Poisson") == ("Welt", "Poisson")
    assert Z.felder("Fahrplan", "Pulk-Fahrplan (pünktlich)", 8, 0.5) == ("Welt", "Pulk-Fahrplan (pünktlich)")
    assert Z.felder("Fahrplan", "Pulk-Fahrplan mit Verspätung") == ("Welt", "Poisson")


def test_szene_benutzt_nur_ganzzahl_und_rundungsrechnung():
    """Kein `**`, kein pow, exp, log, sqrt, sin, cos in qwk_szene.py; einzige Funktion aus `math` ist floor (dieselbe Szene auf jeder Plattform)."""
    baum = ast.parse((ROOT / "qwk_szene.py").read_text(encoding="utf-8"))
    for knoten in ast.walk(baum):
        assert not (isinstance(knoten, ast.BinOp) and isinstance(knoten.op, ast.Pow))
        if isinstance(knoten, ast.Call):
            f = knoten.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            assert name not in {"pow", "exp", "log", "log2", "log10", "sqrt", "sin", "cos", "tan", "random"}, name
        if isinstance(knoten, ast.Attribute) and isinstance(knoten.value, ast.Name) and knoten.value.id == "math":
            assert knoten.attr == "floor", knoten.attr
        if isinstance(knoten, ast.Constant) and isinstance(knoten.value, float):
            assert knoten.value in (0.0, 0.5)                               # Anfangswert 0,0 (Fahrplan-Welt) und das Aufrunden in `tick`


def test_kern_kennt_die_szene_nicht():
    for name in ("qwk_algorithm.py", "qwk_regel.py", "qwk_evaluation.py", "qwk_messung.py", "qwk_zufall.py"):
        assert "qwk_szene" not in (ROOT / name).read_text(encoding="utf-8"), name
