"""Randfälle: leere Eingaben, Extremwerte der Regler, Fehlermeldungen statt stiller Fehler."""

import numpy as np
import pytest

import qwk_algorithm as A
import qwk_regel as R


def test_knoten_ohne_ankuenfte_gibt_ein_leeres_feld():
    assert A.knoten([], [], 3).size == 0


def test_knoten_ohne_bediener_ist_ein_fehler():
    with pytest.raises(ValueError):
        A.knoten([0.0], [1.0], 0)


def test_strom_ist_nur_bis_nr_255_eindeutig_definiert():
    A.strom(14400, 3, 255)
    with pytest.raises(ValueError):
        A.strom(14400, 3, 256)
    with pytest.raises(ValueError):
        A.strom(14400, 3, -1)


def test_strom_kollidiert_nicht_wie_die_vorlage_ab_nr_16():
    """In der Vorlage `tk_zufall.strom_zustand` (Faktor 16) ist (Seed, Zweck, 16) = (Seed, Zweck + 1, 0); hier nicht."""
    assert A.strom(14400, 3, 16) != A.strom(14400, 4, 0)
    zustaende = {A.strom(14400, z, n) for z in range(1, 6) for n in range(256)}
    assert len(zustaende) == 5 * 256


def test_flotte_grenzen_der_fahrzeugzahl():
    with pytest.raises(ValueError):
        A.ziehe_flotte(0, 3.0, 4, 2, 5, 1)
    with pytest.raises(ValueError):
        A.ziehe_flotte(A.FAHRZEUGE_MAX + 1, 3.0, 4, 2, 5, 1)
    assert A.ziehe_flotte(1, 3.0, 4, 2, 5, 1).tour.shape == (1, 5)


def test_tour_mittel_zu_kleine_flotte_und_last_ausserhalb():
    with pytest.raises(ValueError):
        A.tour_mittel_aus_last(1, 2, 0.9)      # 1 / 1,8 − 1 < 0
    with pytest.raises(ValueError):
        A.tour_mittel_aus_last(10, 2, 1.0)


def test_fenster_auswertung_fehler():
    lauf = A.simuliere(A.ziehe_flotte(4, 3.0, 4, 2, 5, 1), 2)
    with pytest.raises(ValueError):
        A.fenster_auswertung(lauf, 4)          # warm muss kleiner als Zyklen − 1 sein


def test_modell_poisson_instabil_und_warm_zu_gross():
    with pytest.raises(ValueError):
        A.modell_poisson(2.0, 2, 2, 14400)
    with pytest.raises(ValueError):
        A.modell_poisson(1.0, 2, 2, 14400, n=100, warm=100)


def test_erlang_c_nur_fuer_last_unter_1():
    with pytest.raises(ValueError):
        A.erlang_c_wq(2, 1.0)


def test_fahrplan_pulk_null_ist_ein_fehler_und_ohne_verspaetung_gleich_dem_plan():
    with pytest.raises(ValueError):
        A.quelle_fahrplan(0, 0.0, 0.5, 2, 10, 1)
    assert np.array_equal(A.quelle_fahrplan(2, 0.0, 0.5, 2, 10, 1), A.quelle_fahrplan(2, 0.0, 0.5, 2, 10, 2))


def test_regel_unbekannte_art_und_fehlendes_v(tab):
    with pytest.raises(ValueError):
        R.empfehle(tab, "Schiff", 0.8, 2)
    with pytest.raises(ValueError):
        R.empfehle(tab, "Flotte", 0.8, 2)


def test_regel_flotte_nicht_mehr_fahrzeuge_als_bediener(tab):
    """v ≤ 1: kein Fahrzeug wartet je, das offene Modell wäre instabil: Flotte, nie Poisson, und keine Tabellenlesung (Verhältnis unendlich)."""
    e = R.empfehle(tab, "Flotte", 0.9, 2, v=1.0)
    assert e.modell == R.FLOTTE and not e.poisson_reicht and e.schaetzung["verhaeltnis"] == float("inf")


def test_regel_zufall_ist_immer_poisson(tab):
    for rho in (0.5, 0.95):
        e = R.empfehle(tab, "Zufall", rho, 3)
        assert e.modell == R.POISSON and e.poisson_reicht and e.hinweise == ()
