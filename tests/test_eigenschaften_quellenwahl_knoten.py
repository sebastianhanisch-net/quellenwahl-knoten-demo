"""Eigenschaften (ORACLE-PLAYBOOK §5): Aussagen, die für jede Eingabe gelten müssen, auf Gittern und festen Zufallsinstanzen."""

import numpy as np
import pytest

import qwk_algorithm as A
import qwk_constants as C
import qwk_regel as R


def test_mehr_last_mehr_warten_mit_gemeinsamem_zufall():
    """Poisson mit gleichem Seed: eine höhere Rate verschiebt jede Ankunft nach vorn, bei gleichen Bedienzeiten wartet kein Fahrzeug weniger."""
    for seed in range(15800, 15820):
        s = A.bedienzeiten(seed, 500, 2)
        w1 = A.knoten(A.quelle_poisson(0.6, 500, seed), s, 1)
        w2 = A.knoten(A.quelle_poisson(0.8, 500, seed), s, 1)
        assert (w2 >= w1 - 1e-12).all()


def test_mehr_bediener_weniger_warten():
    for seed in range(15830, 15845):
        a = A.quelle_poisson(1.5, 500, seed)
        s = A.bedienzeiten(seed, 500, 2)
        assert A.knoten(a, s, 3).sum() <= A.knoten(a, s, 2).sum() + 1e-9


def test_durchsatz_der_flotte_ueberschreitet_c_nicht_wesentlich():
    for seed in range(15850, 15860):
        _, d = A.welt_flotte(8, 2, 0.9, 4, 2, seed, 200, 20)
        assert d <= 2 * 1.05


def test_regel_poisson_reicht_hoechstens_einmal_wechselnd_ueber_v(tab):
    """Das Verhältnis offen/Flotte fällt in v; also wechselt die Aussage „Poisson reicht“ über v höchstens einmal, und zwar von „nein“ nach „ja“."""
    for c in (1, 2, 3, 4):
        for rho in (0.6, 0.7, 0.8, 0.9, 0.95):
            aussagen = [R.empfehle(tab, "Flotte", rho, c, v=float(v)).poisson_reicht for v in np.geomspace(2, 32, 40)]
            wechsel = [(a, b) for a, b in zip(aussagen, aussagen[1:]) if a != b]
            assert len(wechsel) <= 1 and all(w == (False, True) for w in wechsel), (c, rho)


def test_regel_poisson_reicht_nicht_mehr_wenn_die_last_steigt(tab):
    """Bei festem v und c wechselt die Aussage über ρ0 höchstens einmal, von „ja“ nach „nein“."""
    for c in (1, 2, 4):
        for v in (4.0, 8.0, 16.0, 32.0):
            aussagen = [R.empfehle(tab, "Flotte", rho, c, v=v).poisson_reicht for rho in np.linspace(0.6, 0.95, 36)]
            wechsel = [(a, b) for a, b in zip(aussagen, aussagen[1:]) if a != b]
            assert len(wechsel) <= 1 and all(w == (True, False) for w in wechsel), (c, v)


def test_verhaeltnis_ist_stetig_in_v(tab):
    """Eine kleine Eingabeänderung ändert die interpolierte Größe nur wenig: Sprung höchstens 5 % bei 1 % mehr v."""
    for c in (1, 2, 4):
        for rho in (0.7, 0.9):
            for v in np.geomspace(2, 31, 30):
                a = R.verhaeltnis_flotte(tab, c, rho, float(v))[0]
                b = R.verhaeltnis_flotte(tab, c, rho, float(v) * 1.01)[0]
                assert abs(b - a) / a <= 0.05


def test_jede_empfehlung_nennt_ihre_voraussetzung(tab):
    """Außerhalb des gemessenen Rasters steht mindestens ein Hinweis; im Raster keiner; jede Empfehlung hat eine Begründung."""
    for c in (1, 2, 3, 4, 5):
        for kt in (2, 4):
            for ks in (1, 2):
                e = R.empfehle(tab, "Flotte", 0.8, c, v=8.0, kt=kt, ks=ks)
                im_raster = c in C.FLOTTE_C and kt == C.KT_GEMESSEN and ks == C.KS_GEMESSEN
                assert bool(e.hinweise) == (not im_raster) and e.im_raster == im_raster and e.begruendung
    for c in (1, 2):
        for ks in (2, 4):
            e = R.empfehle(tab, "Fahrplan", 0.7, c, ks=ks, m=4, d=0.5)
            assert bool(e.hinweise) == (c != C.C_FAHRPLAN_GEMESSEN or ks != C.KS_GEMESSEN) and e.begruendung
