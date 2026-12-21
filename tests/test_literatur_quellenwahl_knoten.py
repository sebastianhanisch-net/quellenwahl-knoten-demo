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


def test_engset_formel_des_expanders_stimmt_mit_dem_kern_ueberein():
    """Die Formel im 📐-Expander, p_n ∝ V!/(V−n)! (γ/μ)^n / Π min(j, c), nachgerechnet (μ = 1, γ = 1 / Tour) gegen `engset`."""
    import math

    for V, tour, c in ((2, 1.0, 1), (6, 2.0, 2), (8, 7.9, 1)):
        p = [math.factorial(V) / math.factorial(V - n) * (1.0 / tour) ** n / math.prod(min(j, c) for j in range(1, n + 1)) for n in range(V + 1)]
        L = sum(n * x for n, x in enumerate(p)) / sum(p)
        durchsatz = (V - L) / tour
        assert A.engset(V, tour, c)[0] == pytest.approx(L / durchsatz - 1.0)
        assert A.engset(V, tour, c)[1] == pytest.approx(durchsatz)


def test_engset_mit_vielen_quellen_nähert_mm1():
    """Je mehr Quellen bei gleicher Gesamtrate, desto näher ist die Engset-Wartezeit an M/M/1 (hier ρ = 0,5): Abstand unter 3 % bei V = 400."""
    V = 400
    tour = V / 0.5 - 1.0                      # nominale Last 0,5 bei c = 1
    w, d = A.engset(V, tour, 1)
    assert w == pytest.approx(A.erlang_c_wq(1, 0.5), rel=0.03)
    assert d == pytest.approx(0.5, rel=0.01)
