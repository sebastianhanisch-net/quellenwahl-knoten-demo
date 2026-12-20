"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, und jedes Preset zeigt die Empfehlung, die sein Hilfetext behauptet."""

import qwk_constants as C
import qwk_evaluation as ev
import qwk_presets as P


def _settings(preset: dict) -> ev.Settings:
    s0 = ev.Settings()
    return ev.Settings(art=preset.get("art", s0.art), c=preset.get("c", s0.c), rho=preset.get("rho", s0.rho), v=preset.get("v", s0.v), kt=preset.get("kt", s0.kt),
                       ks=preset.get("ks", s0.ks), m=preset.get("m", s0.m), d=preset.get("d", s0.d), minuten=preset.get("minuten", s0.minuten), seed=preset.get("seed", s0.seed))


def test_every_preset_has_help_and_expected_recommendation():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(C.PRESET_ERWARTET)
    assert all(C.PRESET_HELP[n] for n in C.PRESETS)


def test_preset_keys_are_known_and_values_inside_the_bounds():
    for preset in C.PRESETS.values():
        assert set(preset) <= set(P.PRESET_KEYS)
        s = _settings(preset)
        assert s.art in C.ARTEN and C.C_MIN <= s.c <= C.C_MAX and C.RHO_MIN <= s.rho <= C.RHO_MAX and C.V_MIN <= s.v <= C.V_MAX
        assert C.M_MIN <= s.m <= C.M_MAX and C.D_MIN <= s.d <= C.D_MAX and 0 <= s.seed <= C.SEED_MAX


def test_default_preset_equals_the_default_settings():
    assert _settings(C.PRESETS["Standardfall (Voreinstellung)"]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_jedes_preset_zeigt_die_empfehlung_die_es_behauptet(tab):
    for name, preset in C.PRESETS.items():
        e = ev.empfehlung(_settings(preset), tab)
        assert e.modell == C.PRESET_ERWARTET[name], (name, e.modell)
        assert e.im_raster or name == "Kein Muster", name        # kein Preset steht außerhalb des gemessenen Rasters


def test_hilfetexte_sagen_poisson_reicht_genau_dann_wenn_die_regel_es_sagt(tab):
    for name, preset in C.PRESETS.items():
        e = ev.empfehlung(_settings(preset), tab)
        text = C.PRESET_HELP[name]
        if "Poisson reicht nicht" in text or "reicht Poisson nicht" in text:
            assert not e.poisson_reicht, name
        if "Poisson reicht" in text and "reicht nicht" not in text:
            assert e.poisson_reicht, name


def test_die_schnellstart_flotten_liegen_auf_der_richtigen_seite_der_schwelle(tab):
    """Kleine Flotte: Verhältnis weit über 1,25; große Flotte: unter 1,25; Standardfall über 1,25 (Zahlen aus der Tabelle)."""
    q = {n: ev.empfehlung(_settings(C.PRESETS[n]), tab).schaetzung["verhaeltnis"] for n in ("Standardfall (Voreinstellung)", "Kleine Flotte: Poisson wäre falsch", "Große Flotte: Poisson reicht")}
    assert q["Kleine Flotte: Poisson wäre falsch"] > q["Standardfall (Voreinstellung)"] > 1.25 > q["Große Flotte: Poisson reicht"] > 1.0
