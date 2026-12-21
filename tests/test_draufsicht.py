"""Draufsicht (`qwk_draufsicht.html`, gebaut mit `qwk_szene.seite`): die Seite ist selbstgenügend (keine Bibliothek, keine Adresse), die Szene lässt sich ohne Fehler im Datenblock
einbetten, das Skript wird mit Node gegen eine unabhängige Zählung aus den Rohfeldern der Szene und gegen ein nachgebautes document/window geprüft (überspringt sich ohne Node),
und die App bettet die Draufsicht mit der Szene zu den Reglern der Seitenleiste ein."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import streamlit
from streamlit.testing.v1 import AppTest

import qwk_constants as C
import qwk_szene as Z

NODE = shutil.which("node")
DEMO = Path(__file__).resolve().parent.parent
VORLAGE = (DEMO / "qwk_draufsicht.html").read_text(encoding="utf-8")
NACHRICHT = "streamlit:iframe:setSize"
APP_PFAD = str(DEMO / "app.py")
PRUEFER = Path(__file__).with_name("draufsicht_pruefen.js")
TIMEOUT = 300


def _szene(**kw):
    args = dict(feld="Welt", art="Fahrplan", rho=0.8, c=2, ks=2, seed=14400, m=8, d=0.5)
    args.update(kw)
    return Z.szene_feld(**args)


def _block(seite, id_):
    return re.search(r'<script id="%s"[^>]*>(.*?)</script>' % id_, seite, flags=re.S).group(1)


def _node(seite_text, tmp_path):
    seite = tmp_path / "seite.html"
    seite.write_text(seite_text, encoding="utf-8")
    return subprocess.run([NODE, str(PRUEFER), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=300)


# ---------------------------------------------------------------- Seite
def test_seite_ist_selbstgenuegend_ohne_bibliothek_und_ohne_adresse():
    seite = Z.seite([("Test", _szene())], False)
    for text in (VORLAGE, seite):
        assert not re.search(r"https?:|//[a-z]|src\s*=|href\s*=|<link|<img|<iframe|<object|<embed|@import|url\(|import\(|fetch\(|XMLHttpRequest|WebSocket|sendBeacon|eval\(", text, flags=re.I)
        assert text.count("<script") == 3 and text.count("</script>") == 3 and text.count("<style>") == 1
    assert "__DATEN__" not in seite and VORLAGE.count("__DATEN__") == 1


def test_szene_ist_ohne_fehler_im_datenblock_einbettbar():
    """Ein Titel mit `</script>` oder `<!--` beendet den Block nicht: `<` steht als JSON-Escape; der Block liest sich verlustfrei zurück."""
    sz = _szene()
    boeser = '</script><script>alert(1)</script><!-- & "x"  '
    seite = Z.seite([(boeser, sz)], True)
    assert seite.count("</script>") == 3 and "<!--" not in _block(seite, "daten") and "<" not in _block(seite, "daten")
    daten = json.loads(_block(seite, "daten"))
    assert daten["dunkel"] is True and daten["felder"][0]["titel"] == boeser and daten["felder"][0]["szene"] == sz
    zwei = json.loads(_block(Z.seite([("A", sz), ("B", _szene(feld="Poisson"))], False), "daten"))
    assert [f["titel"] for f in zwei["felder"]] == ["A", "B"] and zwei["dunkel"] is False


def test_seite_meldet_ihre_hoehe_mit_der_nachricht_die_streamlit_versteht():
    assert NACHRICHT in VORLAGE
    dateien = list((Path(streamlit.__file__).parent / "static" / "static" / "js").glob("IFrame*.js"))
    assert dateien and any(NACHRICHT in d.read_text(encoding="utf-8") for d in dateien)


def test_hell_und_dunkel_reduzierte_bewegung_und_tastatur_stehen_in_der_seite():
    assert "html.dunkel" in VORLAGE and 'classList.add("dunkel")' in VORLAGE and "prefers-reduced-motion: reduce" in VORLAGE
    for taste in ("ArrowLeft", "ArrowRight", "Home", "End", "Space", "keydown"):
        assert taste in VORLAGE, taste
    for knopf in ("b-anfang", "b-zurueck", "b-spiel", "b-vor", "tempo", "regler", "felder", "legende"):
        assert 'id="%s"' % knopf in VORLAGE, knopf
    assert 'aria-live="off"' in VORLAGE and "sr-only" in VORLAGE and "tabindex" in VORLAGE
    assert not re.search(r"(?<!Zufalls-)Seeds?\b", VORLAGE)
    assert not re.search(r"(trägt|tragen|Saatwert|Schwanz)", VORLAGE, flags=re.I)


def test_nicht_nur_farbe_traegt_die_aussage():
    """Wartezeit steht auch als Zahl (Zähler, Text „längste Wartezeit“), Bediener belegt/frei mit Beschriftung und Fahrzeugnummer, neue Fahrzeuge mit Ring und „+n“."""
    for text in ("längste Wartezeit", "Warteschlange: ", "Bediener ", "frei", '"Fz "', "weitere", "gerade da"):
        assert text in VORLAGE, text
    assert "pal.flash" in VORLAGE and "WARTE_VOLL" in VORLAGE


def test_dunkel_und_hell_haben_dieselben_palettenfelder():
    hell = re.search(r"return dunkel \? \{(.*?)\} : \{(.*?)\};", VORLAGE, flags=re.S)
    felder_d = set(re.findall(r"(\w+):", hell.group(1)))
    felder_h = set(re.findall(r"(\w+):", hell.group(2)))
    assert felder_d == felder_h and {"bg", "kurz", "lang", "flash", "bediener", "frei", "cursor"} <= felder_d


# ---------------------------------------------------------------- Skript mit Node
SZENEN = [
    ("fahrplan_standard", [("Welt", dict())]),
    ("poisson_c1", [("Poisson", dict(feld="Poisson", c=1, ks=1, rho=0.9))]),
    ("c4_hohe_last", [("Pulk", dict(c=4, rho=0.9, m=16, seed=14402, ks=4))]),
    ("flotte", [("Flotte", dict(art="Flotte", V=24, rho=0.9, d=0.0, m=1))]),
]


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("name,felder", SZENEN, ids=[n for n, _ in SZENEN])
def test_skript_der_draufsicht(tmp_path, name, felder):
    lauf = _node(Z.seite([(t, _szene(**kw)) for t, kw in felder], name == "c4_hohe_last"), tmp_path)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Fehler: 0" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_skript_mit_zwei_feldern_und_dunklem_design(tmp_path):
    lauf = _node(Z.seite([("Welt", _szene()), ("Poisson", _szene(feld="Poisson"))], True), tmp_path)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Fehler: 0" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_des_skripts_findet_eine_verfaelschte_szene(tmp_path):
    """Negativkontrolle: stimmt der Verlauf der Schlangenlänge nicht mit den Fahrzeugen überein, schlägt die JS-Prüfung an (sie prüft also wirklich)."""
    sz = _szene()
    sz["schlange"][100] += 1
    lauf = _node(Z.seite([("kaputt", sz)], False), tmp_path)
    assert lauf.returncode != 0 and "Verlauf der Szene" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_findet_einen_falschen_zaehler_in_der_summe(tmp_path):
    sz = _szene()
    sz["summe"]["gestartet"] += 1
    lauf = _node(Z.seite([("kaputt", sz)], False), tmp_path)
    assert lauf.returncode != 0 and "Zähler am Ende" in lauf.stdout


# ---------------------------------------------------------------- Einbindung in die App
def _iframes(at):
    return [e for e in at.main if e.type == "iframe"]


def _iframe_daten(at):
    rahmen = _iframes(at)
    assert len(rahmen) == 1
    return json.loads(_block(rahmen[0].proto.srcdoc, "daten"))


def _app():
    at = AppTest.from_file(APP_PFAD, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_bettet_die_draufsicht_mit_dem_lauf_der_seitenleiste_ein():
    at = _app()
    daten = _iframe_daten(at)
    assert [f["titel"] for f in daten["felder"]] == ["Flotte (Welt)", "Poisson"]
    for feld, name in zip(daten["felder"], ("Welt", "Poisson")):
        sz = feld["szene"]
        assert (sz["kopf"]["rho"], sz["kopf"]["c"], sz["kopf"]["ks"], sz["kopf"]["seed"], sz["kopf"]["art"]) == (0.9, 2, 2, C.DEFAULT_SEED, "Flotte")
        assert sz == Z.szene_feld(name, "Flotte", 0.9, 2, 2, C.DEFAULT_SEED, V=24, kt=4)
        assert sz["bis"] - sz["von"] == Z.SZENE_DAUER
    assert daten["dunkel"] is False
    texte = " ".join(c.value for c in at.caption)
    assert "Die Draufsicht spielt das Protokoll eines eigenen, kurzen Laufs ab" in texte and "gelten nur für diesen Ausschnitt" in texte
    assert any("Draufsicht" in s.value for s in at.subheader)


def test_app_zeigt_bei_einem_fahrplan_die_welt_neben_dem_empfohlenen_modell():
    at = _app()
    at.selectbox(key="art_select").set_value("Fahrplan")
    at.slider(key="m_slider").set_value(8)
    at.slider(key="rho_slider").set_value(0.6)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    daten = _iframe_daten(at)
    assert [f["titel"] for f in daten["felder"]] == ["Fahrplan (Welt)", "Poisson"]           # der empfohlene pünktliche Pulk ist bei d = 0 die Welt selbst
    assert [f["szene"]["kopf"]["m"] for f in daten["felder"]] == [8, None]
    at.slider(key="d_slider").set_value(0.5)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert [f["titel"] for f in _iframe_daten(at)["felder"]][0] == "Fahrplan (Welt)"


def test_app_bei_zufall_stellt_der_welt_poisson_gegenueber():
    at = _app()
    at.selectbox(key="art_select").set_value("Zufall")
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert [f["titel"] for f in _iframe_daten(at)["felder"]] == ["Zufall (Welt)", "Poisson"]


def test_requirements_verlangt_die_streamlit_version_mit_st_iframe():
    zeilen = (DEMO / "requirements.txt").read_text(encoding="utf-8").splitlines()
    ver = [z for z in zeilen if z.lower().startswith("streamlit")]
    assert ver and re.fullmatch(r"streamlit>=1\.(6[4-9]|[7-9]\d)", ver[0].strip()), ver
