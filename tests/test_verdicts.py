"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Art stehen hier."""

import qwk_evaluation as ev
import qwk_regel as R


def _e(welt, modell, reicht, verh=None):
    return R.Empfehlung(welt, modell, reicht, "Begründung.", {"verhaeltnis": verh} if verh else {}, (), True)


def _lv(welt, poisson):
    abstand = R.abstand(poisson, welt)
    return {"welt": (welt, 0.0), "modelle": {R.POISSON: {"mittel": poisson, "se": 0.0, "abstand": abstand, "reicht": abstand <= 0.25}}}


def test_empfehlung_poisson_reicht_ist_success():
    kind, text = ev.verdict_empfehlung(_e("Flotte", R.POISSON, True))
    assert kind == "success" and text.startswith("**Empfohlen: Poisson (offenes Modell).**") and "Begründung." in text


def test_empfehlung_poisson_reicht_nicht_ist_warning_und_nennt_das_modell():
    kind, text = ev.verdict_empfehlung(_e("Flotte", R.FLOTTE, False))
    assert kind == "warning" and "**Empfohlen: Flotte.** Poisson reicht hier nicht." in text
    kind, text = ev.verdict_empfehlung(_e("Fahrplan", R.PULK_VERSP, False))
    assert kind == "warning" and "**Empfohlen: Pulk-Fahrplan mit Verspätung.**" in text


def test_empfehlung_zufall_ist_info():
    kind, text = ev.verdict_empfehlung(_e("Zufall", R.POISSON, True))
    assert kind == "info" and "Empfohlen: Poisson" in text


def test_nachprobe_stimmt_bei_reicht_und_bei_reicht_nicht():
    kind, text = ev.verdict_nachprobe(_e("Flotte", R.POISSON, True), _lv(1.0, 1.2))               # 20 %: reicht
    assert kind == "success" and "20 % neben der Welt" in text and "innerhalb von 25 %" in text
    kind, text = ev.verdict_nachprobe(_e("Flotte", R.FLOTTE, False), _lv(1.0, 2.0))               # 100 %: reicht nicht
    assert kind == "success" and "100 % neben der Welt" in text and "außerhalb von 25 %" in text


def test_nachprobe_grenze_25_prozent_zaehlt_noch_als_reicht():
    assert ev.verdict_nachprobe(_e("Flotte", R.POISSON, True), _lv(1.0, 1.25))[0] == "success"
    assert ev.verdict_nachprobe(_e("Flotte", R.POISSON, True), _lv(1.0, 1.26))[0] == "error"


def test_nachprobe_widerspruch_ist_error_und_nennt_beides():
    kind, text = ev.verdict_nachprobe(_e("Flotte", R.POISSON, True), _lv(1.0, 1.5))
    assert kind == "error" and "50 % neben der Welt" in text and "„Poisson reicht“" in text and "6 Seeds" in text
    kind, text = ev.verdict_nachprobe(_e("Flotte", R.FLOTTE, False), _lv(1.0, 1.1))
    assert kind == "error" and "„Poisson reicht nicht“" in text


def test_nachprobe_empfohlene_fahrplanstufe_ausserhalb_ist_error():
    e = _e("Fahrplan", R.EINZEL, False)
    lv = _lv(1.0, 2.0)                                                                             # Poisson 100 % daneben: die Aussage „reicht nicht“ stimmt
    lv["modelle"][R.EINZEL] = {"mittel": 1.28, "se": 0.0, "abstand": 0.28, "reicht": False}
    kind, text = ev.verdict_nachprobe(e, lv)
    assert kind == "error" and "Einzelfahrplan" in text and "28 %" in text
    lv["modelle"][R.EINZEL] = {"mittel": 1.1, "se": 0.0, "abstand": 0.10, "reicht": True}
    assert ev.verdict_nachprobe(e, lv)[0] == "success"


def test_nachprobe_zufall_hat_nichts_zu_vergleichen():
    assert ev.verdict_nachprobe(_e("Zufall", R.POISSON, True), _lv(1.0, 1.0))[0] == "info"


def test_stufenkarte_zahlen_und_form(tab):
    k = ev.stufen_karte(tab, 0.6)
    assert k["m"] == list(range(1, 17)) and k["d"][0] == 0.0 and k["d"][-1] == 2.0 and k["stufe"].shape == (len(k["d"]), 16)
    assert set(k["stufe"].ravel()) <= {0, 1, 2, 3}
