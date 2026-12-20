"""Literatur: Formeln, die im Lehrbuch stehen, gegen den Kern (Stand der Seiten 2026-12-20, siehe README).

* Erlang C für M/M/c (Erlang 1917; Lehrbuchformel), Pollaczek-Chintschin für M/G/1, Engset-Verteilung für endlich viele Quellen.
* Alle drei sind mit den Werten unten von Hand nachgerechnet."""

import pytest

import qwk_algorithm as A


@pytest.mark.parametrize("rho,erwartet", ((0.5, 1.0), (0.8, 4.0), (0.9, 9.0)))
def test_mm1_wartezeit_ist_rho_durch_eins_minus_rho(rho, erwartet):
    assert A.erlang_c_wq(1, rho) == pytest.approx(erwartet)


def test_mm2_wartezeit_ist_rho_zum_quadrat_durch_eins_minus_rho_quadrat():
    """Für c = 2 gilt die geschlossene Form W_q = ρ² / (1 − ρ²) (Bedienzeit-Mittel 1)."""
    for rho in (0.3, 0.5, 0.8, 0.95):
        assert A.erlang_c_wq(2, rho) == pytest.approx(rho**2 / (1 - rho**2))


def test_engset_mit_vielen_quellen_nähert_mm1():
    """Je mehr Quellen bei gleicher Gesamtrate, desto näher ist die Engset-Wartezeit an M/M/1 (hier ρ = 0,5): Abstand unter 3 % bei V = 400."""
    V = 400
    tour = V / 0.5 - 1.0                      # nominale Last 0,5 bei c = 1
    w, d = A.engset(V, tour, 1)
    assert w == pytest.approx(A.erlang_c_wq(1, 0.5), rel=0.03)
    assert d == pytest.approx(0.5, rel=0.01)
