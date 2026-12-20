"""Kern an Mini-Instanzen, die von Hand gerechnet sind (DEMO-PLAYBOOK §1b): Knoten, Flotte, Engset, Erlang C, Quellen."""

import numpy as np
import pytest

import qwk_algorithm as A


def test_knoten_ein_bediener_von_hand():
    """Ankünfte 0, 1, 2, Bedienzeit je 2: Beginn 0, 2, 4, also Wartezeiten 0, 1, 2."""
    assert A.knoten([0.0, 1.0, 2.0], [2.0, 2.0, 2.0], 1).tolist() == [0.0, 1.0, 2.0]


def test_knoten_zwei_bediener_von_hand():
    """Drei Ankünfte zur Zeit 0, Bedienzeit 1, zwei Bediener: zwei starten sofort, der dritte wartet 1."""
    assert A.knoten([0.0, 0.0, 0.0], [1.0, 1.0, 1.0], 2).tolist() == [0.0, 0.0, 1.0]


def test_knoten_bediener_wird_nach_der_bedienung_wieder_frei():
    assert A.knoten([0.0, 5.0], [1.0, 1.0], 1).tolist() == [0.0, 0.0]


def test_engset_von_hand():
    """V = 2, Tour 1, Bedienzeit 1, c = 1: p ∝ (1, 2, 2) → p = (0,2; 0,4; 0,4); L = 1,2; Durchsatz = 2·0,2 + 1·0,4 = 0,8; W = L / Durchsatz − 1 = 0,5."""
    w, d = A.engset(2, 1.0, 1)
    assert w == pytest.approx(0.5) and d == pytest.approx(0.8)


def test_engset_ein_fahrzeug_wartet_nie():
    w, d = A.engset(1, 4.0, 1)
    assert w == pytest.approx(0.0, abs=1e-12) and d == pytest.approx(1.0 / 5.0)


def test_erlang_c_bekannte_werte():
    """M/M/1 mit ρ = 0,8: ρ/(1 − ρ) = 4. M/M/2 mit ρ = 0,8 (a = 1,6): C = 0,7111…, W_q = C / (2 · 0,2) = 16/9."""
    assert A.erlang_c_wq(1, 0.8) == pytest.approx(4.0)
    assert A.erlang_c_wq(2, 0.8) == pytest.approx(16.0 / 9.0)


def test_flotte_mini_instanz_zwei_fahrzeuge_ein_bediener():
    """V = 2, c = 1, Tour 1 und Bedienung 1 fest, die Fahrzeuge starten um 0 und 1 zeitversetzt: Sie wechseln sich ab, keines wartet je, der Durchsatz ist 1 (= c)."""
    zyklen = 12
    zug = A.Zug(tour=np.ones((2, zyklen)), bed=np.ones((2, zyklen)), start=np.array([0.0, 1.0]))
    lauf = A.simuliere(zug, 1)
    assert np.all(lauf.wait == 0.0)
    w, d, n = A.fenster_auswertung(lauf, 2)
    assert w == 0.0 and d == pytest.approx(1.0) and n > 10
    with pytest.raises(ValueError):                    # das offene Modell mit diesem Durchsatz wäre bei Last 1 instabil
        A.modell_poisson(d, 1, 2, 14400)


def test_flotte_ankuenfte_folgen_dem_zyklus():
    """Die nächste Ankunft eines Fahrzeugs ist Ende der Bedienung plus Tour."""
    zug = A.ziehe_flotte(4, 3.0, 4, 2, 6, 14400)
    lauf = A.simuliere(zug, 2)
    assert np.allclose(lauf.ank[:, 1:], lauf.ende[:, :-1] + zug.tour[:, 1:])
    assert np.allclose(lauf.ank[:, 0], zug.start + zug.tour[:, 0])


def test_flotte_wartezeit_ist_nie_negativ_und_ende_nach_start():
    lauf = A.simuliere(A.ziehe_flotte(10, 4.0, 4, 2, 20, 14401), 2)
    assert (lauf.wait >= 0).all() and (lauf.ende >= lauf.ank + lauf.wait).all()


def test_quelle_fahrplan_pulk_und_takt():
    """ρ = 0,5, c = 2 → λ = 1; Pulk 3 → Takt 3: je drei Ankünfte bei 3, 6, 9."""
    a = A.quelle_fahrplan(3, 0.0, 0.5, 2, 9, 14400)
    assert a.tolist() == [3.0, 3.0, 3.0, 6.0, 6.0, 6.0, 9.0, 9.0, 9.0]
    assert A.takt(3, 0.5, 2) == pytest.approx(3.0)


def test_quelle_fahrplan_mit_verspaetung_ist_sortiert_und_hat_die_mittlere_rate():
    a = A.quelle_fahrplan(4, 1.0, 0.8, 2, 6000, 14400)
    assert np.all(np.diff(a) >= 0)
    assert a[-1] / 6000 == pytest.approx(1.0 / (0.8 * 2), rel=0.03)    # mittlerer Abstand 1/λ


def test_quelle_poisson_mittlerer_abstand():
    a = A.quelle_poisson(2.0, 20000, 14400)
    assert a[-1] / 20000 == pytest.approx(0.5, rel=0.03)


def test_bedienzeiten_haengen_nur_von_seed_und_ks_ab():
    assert np.array_equal(A.bedienzeiten(14400, 100, 2), A.bedienzeiten(14400, 100, 2))
    assert not np.array_equal(A.bedienzeiten(14400, 100, 2), A.bedienzeiten(14401, 100, 2))
    assert A.bedienzeiten(14400, 20000, 4).mean() == pytest.approx(1.0, rel=0.02)


def test_tour_mittel_aus_last():
    """V = 24, c = 2, ρ0 = 0,9: 24 / 1,8 − 1 = 12,333…"""
    assert A.tour_mittel_aus_last(24, 2, 0.9) == pytest.approx(24 / 1.8 - 1.0)
