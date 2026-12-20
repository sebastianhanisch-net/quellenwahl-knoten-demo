"""Die Regel (`qwk_regel.py`): Interpolation, Begrenzung auf den Rand, Hinweise und die Entscheidung an handgesetzten Tabellen."""

import pytest

import qwk_constants as C
import qwk_regel as R


def test_interpoliere_reproduziert_ein_lineares_feld_exakt():
    """f(x, y) = 2 x + 3 y + 1 auf einem ungleichmäßigen Gitter: multilinear ist das exakt."""
    xs, ys = [0.0, 1.0, 4.0], [10.0, 20.0]
    feld = [[2 * x + 3 * y + 1 for y in ys] for x in xs]
    for x, y in ((0.5, 12.0), (3.0, 19.0), (4.0, 10.0)):
        w, begr = R.interpoliere(feld, [xs, ys], [x, y])
        assert w == pytest.approx(2 * x + 3 * y + 1) and begr == (False, False)


def test_interpoliere_begrenzt_auf_den_rand_und_meldet_es():
    w, begr = R.interpoliere([1.0, 3.0], [[0.0, 1.0]], [5.0])
    assert w == 3.0 and begr == (True,)
    w, begr = R.interpoliere([1.0, 3.0], [[0.0, 1.0]], [-2.0])
    assert w == 1.0 and begr == (True,)


def test_interpoliere_trifft_die_gitterpunkte_genau():
    feld = [[1.0, 5.0], [2.0, 9.0]]
    assert R.interpoliere(feld, [[0, 1], [0, 1]], [1, 1])[0] == 9.0
    assert R.interpoliere(feld, [[0, 1], [0, 1]], [0, 1])[0] == 5.0


def test_abstand_hat_eine_untergrenze_im_nenner():
    assert R.abstand(0.3, 0.2) == pytest.approx(0.5)
    assert R.abstand(0.06, 0.01) == pytest.approx(0.05 / C.W_UNTER)   # Nenner 0,05 statt 0,01
    assert R.abstand(2.0, 2.0) == 0.0


def test_komma_ersetzt_nur_dezimalpunkte_in_zahlen():
    assert R.komma("Faktor 1.84 und v = 2. Danach 0.5.") == "Faktor 1,84 und v = 2. Danach 0,5."


def _tab_flotte(q):
    """Kleine Tabelle: c ∈ {1, 2, 4}, ρ0 ∈ {0,7; 0,9}, v ∈ {2, 32} mit dem Verhältnis q (überall gleich)."""
    feld = lambda: [[[[q, 0.0], [q, 0.0]] for _ in range(2)] for _ in range(3)]
    return {"flotte": {"c": [1, 2, 4], "rho0": [0.7, 0.9], "v": [2, 32], "verhaeltnis": feld()}}


def test_schwelle_der_flotte_liegt_genau_bei_1_plus_toleranz():
    assert R.empfehle(_tab_flotte(1.25), "Flotte", 0.8, 2, v=8.0).poisson_reicht          # genau 1,25 reicht
    assert not R.empfehle(_tab_flotte(1.2501), "Flotte", 0.8, 2, v=8.0).poisson_reicht
    e = R.empfehle(_tab_flotte(2.0), "Flotte", 0.8, 2, v=8.0)
    assert e.modell == R.FLOTTE and "um den Faktor 2,00" in e.begruendung and "um 100 %" in e.begruendung


def test_hinweise_nennen_jede_abweichung_vom_gemessenen_raster():
    e = R.empfehle(_tab_flotte(1.1), "Flotte", 0.95, 6, v=50.0, kt=16, ks=4)
    text = " ".join(e.hinweise)
    for stichwort in ("c = 6", "ρ0 = 0,95", "v = 50", "nicht für Erlang-16", "Erlang-2-Bedienung, nicht für Erlang-4"):
        assert stichwort in text, stichwort
    assert not e.im_raster
    assert R.empfehle(_tab_flotte(1.1), "Flotte", 0.8, 2, v=8.0).hinweise == ()


def _tab_fahrplan(welt, poisson):
    """Tabelle mit einer Wartezeit je Zelle: ρ ∈ {0,5; 0,9}, m ∈ {1, 16}, d ∈ {0, 2}; `welt` ist eine Funktion (rho_index, m_index, d_index) → Wartezeit."""
    return {"fahrplan": {"rho": [0.5, 0.9], "m": [1, 16], "d": [0.0, 2.0], "welt": [[[[welt(i, j, k), 0.0] for k in range(2)] for j in range(2)] for i in range(2)],
                         "poisson": [[poisson, 0.0], [poisson, 0.0]]}}


def test_fahrplan_waehlt_das_einfachste_modell_innerhalb_von_25_prozent():
    # Welt überall 1,0; Poisson 1,2 (20 % daneben): Poisson reicht
    e = R.empfehle(_tab_fahrplan(lambda i, j, k: 1.0, 1.2), "Fahrplan", 0.7, 2, m=4, d=1.0)
    assert e.modell == R.POISSON and e.poisson_reicht
    # Poisson 1,3 (30 % daneben), Einzelfahrplan (m = 1, d = 0) = Zelle (i, 0, 0) = 1,0: Einzelfahrplan reicht
    e = R.empfehle(_tab_fahrplan(lambda i, j, k: 1.0, 1.3), "Fahrplan", 0.7, 2, m=4, d=1.0)
    assert e.modell == R.EINZEL and not e.poisson_reicht


def test_fahrplan_faellt_auf_pulk_mit_verspaetung_zurueck():
    welt = lambda i, j, k: 1.0 + 4 * j + 2 * k       # hängt stark an m und d: keines der einfacheren Modelle trifft
    e = R.empfehle(_tab_fahrplan(welt, 1.0), "Fahrplan", 0.7, 2, m=16, d=2.0)
    assert e.modell == R.PULK_VERSP
    e = R.empfehle(_tab_fahrplan(welt, 1.0), "Fahrplan", 0.7, 2, m=16, d=0.0)
    assert e.modell == R.PULK                         # ohne Verspätung ist der pünktliche Pulk die Welt selbst
    e = R.empfehle(_tab_fahrplan(welt, 5.0), "Fahrplan", 0.7, 2, m=1, d=0.0)
    assert e.modell == R.EINZEL


def test_fahrplan_hinweise_fuer_c_und_ks_und_raender():
    e = R.empfehle(_tab_fahrplan(lambda i, j, k: 1.0, 1.0), "Fahrplan", 0.95, 3, ks=4, m=20, d=3.0)
    text = " ".join(e.hinweise)
    for stichwort in ("ρ = 0,95", "m = 20", "d = 3", "c = 3", "Erlang-4"):
        assert stichwort in text, stichwort
    assert not e.im_raster


def test_verhaeltnis_flotte_an_den_gitterpunkten_gleich_der_tabelle(tab):
    f = tab["flotte"]
    for ci, c in enumerate(f["c"]):
        for ri, r in enumerate(f["rho0"]):
            for vi, v in enumerate(f["v"]):
                assert R.verhaeltnis_flotte(tab, c, r, v)[0] == pytest.approx(f["verhaeltnis"][ci][ri][vi][0], rel=1e-12)


def test_wartezeiten_fahrplan_an_den_gitterpunkten_gleich_der_tabelle(tab):
    p = tab["fahrplan"]
    for ri, r in enumerate(p["rho"]):
        for mi, m in enumerate(p["m"]):
            for di, d in enumerate(p["d"]):
                w, _ = R.waits_fahrplan(tab, r, m, d)
                assert w["welt"] == pytest.approx(p["welt"][ri][mi][di][0], rel=1e-12)
                assert w[R.POISSON] == pytest.approx(p["poisson"][ri][0], rel=1e-12)
                assert w[R.EINZEL] == pytest.approx(p["welt"][ri][0][0][0], rel=1e-12)
                assert w[R.PULK] == pytest.approx(p["welt"][ri][mi][0][0], rel=1e-12)
