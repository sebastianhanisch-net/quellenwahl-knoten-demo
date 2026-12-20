"""Orakel: ein anderer Rechenweg als der Kern. Zweitsimulation (Ereignisliste) gegen den Knoten; Engset (exakt) gegen die Flotte; Erlang C und Pollaczek-Chintschin gegen das offene Modell.

Alle Läufe haben feste Seeds (nicht die der Messreihe), sodass der Test immer dasselbe prüft."""

import math

import numpy as np
import pytest

import qwk_algorithm as A
from oracle_ereignisliste import knoten_ereignisse


def _mittel_se(x):
    a = np.asarray(x, dtype=float)
    return a.mean(), a.std(ddof=1) / math.sqrt(len(a))


@pytest.mark.parametrize("c", (1, 2, 3))
def test_knoten_gleich_ereignisliste_auf_zufallsinstanzen(c):
    for seed in range(15000, 15030):
        a = A.quelle_poisson(0.8 * c, 200, seed)
        s = A.bedienzeiten(seed, 200, 2)
        assert np.allclose(A.knoten(a, s, c), knoten_ereignisse(a.tolist(), s.tolist(), c), atol=1e-9), (c, seed)


def test_knoten_gleich_ereignisliste_bei_pulk_und_gleichstand():
    """Pulk-Fahrplan: viele Ankünfte zur selben Zeit (Gleichstand) und ganzzahlige Bedienzeiten: auch der Gleichstand wird gleich behandelt."""
    a = A.quelle_fahrplan(4, 0.0, 0.5, 1, 60, 1)
    s = np.tile([1.0, 2.0, 1.0], 20)
    assert np.allclose(A.knoten(a, s, 2), knoten_ereignisse(a.tolist(), s.tolist(), 2), atol=1e-12)


@pytest.mark.parametrize("V,c", ((6, 2), (12, 2), (8, 1)))
def test_flotte_exponentiell_stimmt_mit_engset_ueberein(V, c):
    """Exponentielle Tour und Bedienzeit: die Flotte ist ein Geburts-Sterbe-Prozess; Simulation im Zeitfenster gegen die exakte Wartezeit und den Durchsatz (höchstens 3 Standardfehler)."""
    tm = A.tour_mittel_aus_last(V, c, 0.9)
    w_ex, d_ex = A.engset(V, tm, c)
    waits, durch = [], []
    for seed in range(15100, 15300):
        w, d = A.welt_flotte(V, c, 0.9, 1, 1, seed, 360, 30)
        waits.append(w)
        durch.append(d)
    (mw, sw), (md, sd) = _mittel_se(waits), _mittel_se(durch)
    assert abs(mw - w_ex) <= 3 * sw, (mw, sw, w_ex)
    assert abs(md - d_ex) <= 3 * sd, (md, sd, d_ex)


def test_flotte_lauf_ist_in_sich_stimmig():
    """Invarianten statt zweiter Rechnung: nie mehr als c Fahrzeuge zugleich in Bedienung, Bedienung in der Reihenfolge der Ankunft (FIFO), Bedienbeginn nie vor der Ankunft."""
    c = 2
    lauf = A.simuliere(A.ziehe_flotte(9, 3.5, 4, 2, 40, 15400), c)
    a, w, e = lauf.ank.ravel(), lauf.wait.ravel(), lauf.ende.ravel()
    start = a + w
    assert (w >= -1e-12).all()
    ordnung = np.lexsort((np.arange(a.size), a))
    assert np.all(np.diff(start[ordnung]) >= -1e-9)                       # FIFO: Beginn in Ankunftsreihenfolge nicht fallend
    zeiten = np.concatenate([start, e])
    art = np.concatenate([np.ones(a.size), -np.ones(a.size)])
    o = np.lexsort((art, zeiten))                                         # bei gleicher Zeit zuerst Ende (−1), dann Start (+1)
    assert np.cumsum(art[o]).max() <= c


def test_offenes_modell_stimmt_mit_erlang_c_ueberein():
    """M/M/2, ρ = 0,8: mittlere Wartezeit 16/9 Bedienzeiten (Erlang C), 60 feste Seeds, höchstens 3 Standardfehler."""
    m, se = _mittel_se([A.modell_poisson(1.6, 2, 1, s) for s in range(15500, 15560)])
    assert abs(m - A.erlang_c_wq(2, 0.8)) <= 3 * se, (m, se)


def test_offenes_modell_stimmt_mit_pollaczek_chintschin_ueberein():
    """M/E2/1, ρ = 0,8: W_q = ρ (1 + 1/2) / (2 (1 − ρ)) = 3,0 Bedienzeiten."""
    m, se = _mittel_se([A.modell_poisson(0.8, 1, 2, s, n=20000, warm=500) for s in range(15600, 15640)])
    assert abs(m - 3.0) <= 3 * se, (m, se)


def test_einzelfahrplan_mit_fester_bedienzeit_wartet_nie():
    """D/D/1 mit Takt 1 / ρ > Bedienzeit: der Einzelfahrplan mit fester Bedienzeit wartet nie (Erlang-64 ≈ fest: Wartezeit unter 0,05)."""
    assert A.welt_fahrplan(1, 0.0, 0.5, 1, 64, 15700) < 0.05
