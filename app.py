"""Quellenwahl: Reicht Zufall als Modell der Ankünfte? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Welches Modell der Ankünfte (Poisson, Fahrplan, Pulk, Flotte) braucht ein Verkehr, damit die Wartezeit am Knoten auf 25 % stimmt? Eine Regel liest die Tabellen der Reihe
„Quelle aus Touren“ und wird gegen frische Simulationen geprüft. Alle Anlagenwerte sind angenommen. Aufbau und Regeln stehen im DEMO-PLAYBOOK.md (§2).

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import qwk_constants as C
import qwk_evaluation as E
import qwk_regel as R
import qwk_szene as SZ
from qwk_evaluation import Settings
from qwk_layout import dunkles_design, kopf_css
from qwk_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from qwk_visualization import build_balken, build_flotte_kurve, build_pruefung, build_stufenkarte

st.set_page_config(page_title="Quellenwahl – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _tab():
    return E.tabelle()


@st.cache_data(show_spinner=False)
def _live(art, c, rho, v, kt, ks, m, d, seed):
    return E.live(Settings(art, c, rho, v, kt, ks, m, d, C.DEFAULT_MIN, seed))


@st.cache_data(show_spinner=False)
def _szene(feld, art, rho, c, ks, seed, V, kt, m, d):
    return SZ.szene_feld(feld, art, rho, c, ks, seed, V=V if art == "Flotte" else None, kt=kt, m=m, d=d)


@st.cache_data(show_spinner=False)
def _karte(rho):
    return E.stufen_karte(_tab(), rho)


def _num(x: float) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.2f}".replace(".", ",")


st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧭 Quellenwahl")
st.markdown(
    """
Wer die Wartezeit an einem Knoten (Gate, Kai, Sortieranlage) schätzt, braucht ein Modell dafür, **wie die Fahrzeuge ankommen**. Das einfachste ist **Poisson**: zufällig, mit gleichbleibender Rate.
Für zwei Welten kann das falsch sein: eine **Flotte**, die Touren fährt und zurückkommt (wer wartet, fehlt als nächste Ankunft), und ein **Fahrplan** mit Pulks und Verspätung; zum Vergleich gibt es den **Zufall** selbst.
Diese Demo stellt die Frage: **Welches ist das einfachste Modell, das die mittlere Wartezeit noch auf 25 % trifft?** Eine kurze Regel liest dafür Tabellen aus Simulationen und wird gegen
**frische Simulationen** geprüft (Experiment 3).

**Abgrenzung:** Die Demos „Quellen am Knoten“, „Verspätung am Fahrplan“, „Flotte statt Strom“ und „Zwei Quellen an einem Knoten“ **führen vor**, wie die Wartezeit von der Quelle abhängt; diese Demo **wählt**.
`mg1-kingman-demo` erklärt die Wartezeit aus Streuungszahlen; hier geht es um die **Art der Quelle**. **Alle Anlagenwerte sind angenommen**, nichts ist an einer Anlage gemessen.
"""
)

with st.expander("So funktioniert die Wahl", expanded=True):
    st.markdown(
        """
1. **Beschreiben Sie den Verkehr:** Flotte (Fahrzeuge je Bediener *v*, nominale Last ρ ohne Warten, Streuung der Tour), Fahrplan (Pulkgröße *m*, Verspätung in Takten, Last ρ) oder Zufall.
2. **Die Regel** liest die vorgerechneten Tabellen und sagt, welches Modell reicht. *Flotte:* Das offene Poisson-Modell reicht, wenn es die Wartezeit der Flotte um höchstens 25 % überschätzt (Verhältnis offen / Flotte höchstens 1,25).
   *Fahrplan:* Das einfachste Modell der Reihe Poisson, Einzelfahrplan, Pulk-Fahrplan (pünktlich), das höchstens 25 % von der Welt abweicht; sonst der Pulk-Fahrplan mit Verspätung.
3. **Die Nachprobe** rechnet die Welt und die einfacheren Modelle live über wenige Seeds (derselbe Zufalls-Seed für alle Modelle) und zeigt, ob die Aussage der Regel zu diesem Lauf passt. Der Abstand ist |Modell − Welt| / max(Welt, 0,05 Bedienzeiten).
4. **Grenze der Regel:** Sie ist nur dort gemessen, wo die Tabellen stehen (Flotte: c = 1, 2, 4, Tour Erlang-4, Bedienung Erlang-2; Fahrplan: c = 2, Bedienung Erlang-2); anderswo steht ein **Hinweis**.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    art = st.selectbox("Wie kommen die Fahrzeuge an?", C.ARTEN, key="art_select", help="Flotte: feste Zahl Fahrzeuge fährt Touren und kehrt zurück. Fahrplan: Pulks nach Takt, mit Verspätung. Zufall: kein Muster.")
    st.markdown("**Knoten**")
    c = st.slider("Bediener c", *bounds("c_slider"), key="c_slider", help="Wie viele gleiche Bediener es gibt (eine gemeinsame Schlange).")
    rho = st.slider("Last ρ", *bounds("rho_slider"), step=0.05, key="rho_slider", help="Auslastung je Bediener. Bei der Flotte die nominale Last ohne Warten (Fahrzeuge je Bediener durch Tour plus Bedienung).")
    ks = st.select_slider("Streuung der Bedienzeit (Erlang-k)", options=C.KS_CHOICES, key="ks_select", help="k = 1: exponentiell, sehr streuend. k = 16: fast fest. Mittel immer 1 Bedienzeit. Gemessen nur für k = 2.")
    st.markdown("**Flotte** (nur bei „Flotte“)")
    v = st.slider("Fahrzeuge je Bediener v", *bounds("v_slider"), key="v_slider", help="Gilt nur bei „Flotte“. V = v · c Fahrzeuge fahren Touren. Gemessen sind v = 2 bis 32.")
    kt = st.select_slider("Streuung der Tour (Erlang-k)", options=C.KT_CHOICES, key="kt_select", help="Gilt nur bei „Flotte“. k = 1: sehr streuend, k = 64: fast feste Tourdauer. Gemessen nur für k = 4.")
    st.markdown("**Fahrplan** (nur bei „Fahrplan“)")
    m = st.slider("Pulkgröße m", *bounds("m_slider"), key="m_slider", help="Gilt nur bei „Fahrplan“. Wie viele Fahrzeuge zur selben Fahrplanzeit eintreffen. m = 1 ist der Einzelfahrplan.")
    d = st.slider("Verspätung d (in Takten)", *bounds("d_slider"), step=C.D_STEP, key="d_slider", help="Gilt nur bei „Fahrplan“. Mittlere Verspätung je Fahrzeug, exponentiell verteilt, in Abständen zweier Fahrplanzeiten.")
    st.markdown("**Anzeige**")
    minuten = st.slider("Bedienzeit in Minuten (nur Umrechnung)", *bounds("min_slider"), key="min_slider", help="Rechnet die Wartezeiten in Minuten um. Ausgedachter Wert; er ändert keine Rechnung.")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuen Seed würfeln", width="stretch", on_click=randomize_seed)

sync_query_params({"art_select": art, "c_slider": int(c), "rho_slider": float(rho), "v_slider": int(v), "kt_select": int(kt), "ks_select": int(ks), "m_slider": int(m), "d_slider": float(d),
                   "min_slider": int(minuten), "seed_input": int(seed)})

s = Settings(art, int(c), float(rho), int(v), int(kt), int(ks), int(m), float(d), int(minuten), int(seed))
tab = _tab()
e = E.empfehlung(s, tab)

# --- Empfehlung ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Empfehlung: welches Modell reicht?")
kind, text = E.verdict_empfehlung(e)
getattr(st, kind)(text)
for h in e.hinweise:
    st.warning("Hinweis, außerhalb des Gemessenen: " + h)
if s.art == "Flotte":
    st.caption(f"Die Flotte hat {s.V} Fahrzeuge für {s.c} Bediener (v = {s.v}); die mittlere Tourdauer ergibt sich aus der nominalen Last {_num(s.rho)}.")

st.subheader("🔬 Nachprobe: die Regel gegen eine neue Simulation")
lv = _live(s.art, s.c, s.rho, s.v, s.kt, s.ks, s.m, s.d, s.seed)
st.caption(f"Mittlere Wartezeit in Bedienzeiten, Mittel über {C.LIVE_ANZAHL} Läufe (Seeds {s.seed} bis {s.seed + C.LIVE_ANZAHL - 1}). Bei {s.minuten} Minuten je Bedienzeit (ausgedachter Wert) "
           f"warten die Fahrzeuge der Welt im Mittel {_num(lv['welt'][0] * s.minuten)} Minuten. Das Band ist ±25 % um die Welt: Modelle darin „reichen“.")
if s.seed <= C.WAHRHEIT_BASIS + C.WAHRHEIT_SEEDS * len(C.PRUEF_SEEDS) and s.seed + C.LIVE_ANZAHL > C.TABELLE_SEEDS[0]:
    st.caption("Achtung: Diese Seeds überschneiden sich mit denen der Tabellen oder der Prüfung; die Nachprobe ist dann kein unabhängiger Lauf.")
cols = st.columns(1 + len(lv["modelle"]))
cols[0].metric("Welt (" + s.art + ")", _num(lv["welt"][0]), delta="Referenz", delta_color="off")
for col, (name, r) in zip(cols[1:], lv["modelle"].items()):
    col.metric(name, _num(r["mittel"]), delta=f"{100 * (r['mittel'] - lv['welt'][0]) / max(lv['welt'][0], C.W_UNTER):+.0f} % gegen die Welt".replace(".", ","), delta_color="inverse")
st.plotly_chart(build_balken(lv, e.modell), width="stretch", key="balken_chart")
kind, text = E.verdict_nachprobe(e, lv)
getattr(st, kind)(text)
if s.art == "Flotte":
    st.caption("Das offene Poisson-Modell hat hier die Rate des gemessenen Durchsatzes der Flotte (wie in der Reihe sonst auch). „Poisson mit nomineller Last“ rechnet dagegen mit der Last, die man ohne Wissen über den Durchsatz kennt; es liegt in der Regel noch weiter daneben.")

st.markdown("---")

# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.subheader("🗺️ Draufsicht: die Welt neben einem Vergleichsmodell")
links, rechts = SZ.felder(s.art, e.modell, s.m, s.d)
st.caption(
    f"Links die Welt „{s.art}“, rechts das Modell „{rechts}“; Quelle links, Warteschlange in der Mitte, rechts die {s.c} Bediener; jeder Punkt ein Fahrzeug, die Farbe zeigt die bisherige Wartezeit. "
    f"Zu sehen sind {SZ.SZENE_DAUER} Ticks (je Tick eine Zehntel Bedienzeit, also {SZ.SZENE_DAUER // SZ.TICKS_JE_ZEIT} Bedienzeiten) mit Seed {s.seed}. "
    "Rechts steht beim Fahrplan das empfohlene Modell, wenn es einfacher ist als die Welt, sonst Poisson; bei Flotte und Zufall steht dort Poisson. Die Draufsicht spielt das Protokoll eines eigenen, kurzen Laufs ab, "
    "gerundet auf Zehntel Bedienzeiten; ihre Zähler gelten nur für diesen Ausschnitt, nicht für die Mittelwerte oben."
)
st.iframe(SZ.seite([(titel, _szene(f, s.art, s.rho, s.c, s.ks, s.seed, s.V, s.kt, s.m, s.d)) for titel, f in ((s.art + " (Welt)", links), (rechts, rechts))], dunkles_design()), height="content")

st.markdown("---")

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Wann reicht Poisson für eine Flotte?")
kopf = tab["kopf"]
st.caption(f"Verhältnis der Wartezeit „offen“ (Poisson bei gleichem Durchsatz) zur Wartezeit der Flotte, Tour Erlang-{tab['flotte']['kt']}, Bedienung Erlang-{tab['flotte']['ks']}; vorgerechnet, Mittel über "
           f"{kopf['anzahl_seeds']} Seeds ({kopf['seeds'][0]} bis {kopf['seeds'][1]}). Die Linie ist aus der Tabelle in c, ρ0 und v interpoliert; mit Ihren Werten c = {s.c}, ρ0 = {_num(s.rho)} "
           f"(außerhalb von {_num(tab['flotte']['rho0'][0])} bis {_num(tab['flotte']['rho0'][-1])} gilt der Rand der Tabelle).")
st.plotly_chart(build_flotte_kurve(tab, s.c, s.rho, float(s.v) if s.art == "Flotte" else None), width="stretch", key="flotte_chart")
f = tab["flotte"]
zeilen = []
for ci, cc in enumerate(f["c"]):
    for ri, rr in enumerate(f["rho0"]):
        zeilen.append({"c": cc, "ρ0": rr, **{f"v = {vv}": round(f["verhaeltnis"][ci][ri][j][0], 2) for j, vv in enumerate(f["v"])}})
st.dataframe(zeilen, hide_index=True, width="stretch")
st.caption("Je kleiner v, desto mehr überschätzt das offene Modell die Wartezeit der Flotte; unter 1,25 reicht Poisson. Die vollständige Tabelle mit Standardfehlern steht in `tools/ERGEBNIS.md` im Repository.")

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Welche Stufe reicht für einen Fahrplan?")
st.caption(f"Bei Last ρ = {_num(s.rho)} (c = {C.C_FAHRPLAN_GEMESSEN}, Bedienung Erlang-{C.KS_GEMESSEN}): Für jede Pulkgröße m und Verspätung d das einfachste Modell der Reihe Poisson, Einzelfahrplan, "
           "Pulk-Fahrplan (pünktlich), das höchstens 25 % von der Welt abweicht; sonst der Pulk-Fahrplan mit Verspätung. Aus den Tabellen interpoliert, nicht gerechnet; außerhalb der gemessenen Last 0,50 bis 0,90 gilt der Rand.")
st.plotly_chart(build_stufenkarte(_karte(s.rho), s.m if s.art == "Fahrplan" else None, s.d if s.art == "Fahrplan" else None), width="stretch", key="stufen_chart")

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🧪 Experiment 3: Die Regel gegen 200 frische Instanzen")
a = tab["auswertung"]
st.caption(f"Vorab festgelegt (`tools/HYPOTHESEN.md`): Die Tabellen der Regel stammen aus den Seeds {kopf['seeds'][0]} bis {kopf['seeds'][1]}; geprüft wird an 200 anderen Instanzen "
           f"(Seeds {kopf['pruef_seeds'][0]} bis {kopf['pruef_seeds'][1]}), je 100 Flotte- und Fahrplan-Welten mit zufälligen Parametern, die Wahrheit je Instanz über {kopf['wahrheit_seeds']} Seeds gemittelt. "
           "„Treffer“ heißt: Die Aussage der Regel „Poisson reicht“ beziehungsweise „reicht nicht“ stimmt mit der Simulation überein (Poisson höchstens beziehungsweise mehr als 25 % neben der Welt).")
st.markdown("\n".join(f"* **{u['name']} – {u['status']}:** {u['text']}" for u in tab["urteile"]))
b = a["basis"]
st.caption(f"Zum Einordnen: Eine Regel, die immer „Poisson reicht nicht“ sagt, träfe {b['gesamt'][0]} von {b['gesamt'][1]} Instanzen (Flotte {b['flotte'][0]} von {b['flotte'][1]}, "
           f"Fahrplan {b['fahrplan'][0]} von {b['fahrplan'][1]}, außerhalb des Rasters {b['ausserhalb'][0]} von {b['ausserhalb'][1]}). Die Schwellen von R1, R4 und R5 erreicht schon sie. "
           "Geprüft wird die Aussage „Poisson reicht“ und ob die gewählte Stufe genügt, nicht ob sie die einfachste ausreichende ist.")
col1, col2 = st.columns(2)
col1.plotly_chart(build_pruefung(tab["pruefung"], "Flotte"), width="stretch", key="pruef_flotte")
col2.plotly_chart(build_pruefung(tab["pruefung"], "Fahrplan"), width="stretch", key="pruef_fahrplan")
st.caption("Jeder Punkt eine Prüfinstanz. Blaue Punkte (Regel: Poisson reicht) gehören unter die 25-%-Linie, rote (Regel: Poisson reicht nicht) darüber; Punkte auf der falschen Seite sind Fehlgriffe der Regel.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was sie bedeutet | Wer setzt an |
|---|---|---|
| **Alle Anlagenwerte angenommen** | Bedienerzahl, Fahrzeugzahl, Streuung, Last, Pulk und Verspätung sind Reglerwerte; nichts stammt von einer Anlage. | – |
| **Nur das Gemessene** | Flotte: c = 1, 2, 4, Tour Erlang-4, Bedienung Erlang-2, v = 2 bis 32. Fahrplan: c = 2, Bedienung Erlang-2. Anderswo nimmt die Regel den Rand, einen interpolierten oder den gemessenen Tabellenwert und sagt es; Experiment 3 nennt die Trefferquote außerhalb. | Neue Tabellen mit `tools/messreihe.py` |
| **Nur die mittlere Wartezeit** | Maß ist die mittlere Wartezeit; Quantile, Schlangenlängen und Verteilungsenden sind nicht Teil der Regel. | – |
| **Eine Welt je Verkehr** | Entweder eine Flotte, oder ein Fahrplan, oder Zufall; Mischungen (zwei Quellen an einem Knoten) sind ein eigenes Stück der Reihe. | `zwei-quellen-knoten-demo` |
| **Gleichbleibende Last** | Kein Tagesgang, keine Stoßzeit; gemessen wird im Dauerzustand. | `time-varying-arrivals-demo` |
| **Einfacher Knoten** | Gleiche Bediener, FIFO, unbegrenzter Warteraum, keine Blockierung, Erlang-k-Bedienzeit. | Terminal- und Drehkreuz-Demos der Logistik-Simulation |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben und gesucht.** Gegeben: ein Verkehr, beschrieben durch seine Welt (Flotte, Fahrplan oder Zufall) und seine Parameter; Bedienerzahl $c$, Last $\rho$, Erlang-$k$-Bedienzeit (Mittel 1).
Gesucht: das einfachste Modell $M$ mit $\dfrac{|W_M - W_\text{Welt}|}{\max(W_\text{Welt};\,0{,}05)} \le 0{,}25$.

| Symbol | Bedeutung |
|---|---|
| $W_\text{Welt}$, $W_M$ | mittlere Wartezeit der Welt bzw. des Modells, in Bedienzeiten |
| $v = V/c$ | Fahrzeuge je Bediener der Flotte |
| $q(c,\rho_0,v)$ | Verhältnis $W_\text{offen}/W_\text{Flotte}$ aus der Tabelle |
| $m$, $d$ | Pulkgröße und mittlere Verspätung (in Takten) des Fahrplans |

**Welt Flotte.** $V$ Fahrzeuge fahren Touren (Erlang-$k_t$, Mittel $V/(\rho_0 c) - 1$); nach der Bedienung fahren sie wieder los. Der Knoten ist FIFO mit $c$ Bedienern; ausgewertet wird nur im Zeitfenster,
in dem alle Fahrzeuge noch fahren (sonst Rechtszensierung). Das offene Vergleichsmodell hat Poisson-Ankünfte mit der Rate des Durchsatzes der Flotte. Für exponentielle Tour und Bedienzeit ist die Flotte
ein Geburts-Sterbe-Prozess (Engset) mit $p_n \propto \dfrac{V!}{(V-n)!}\,(\gamma/\mu)^n \,/\, \prod_{j=1}^{n}\min(j,c)$; daraus folgt die exakte mittlere Wartezeit $W = L/\lambda_\text{eff} - 1/\mu$ (Gegenprobe in den Tests).

**Welt Fahrplan.** Fahrplanzeiten im Abstand $m/\lambda$ mit $\lambda = \rho c$, je $m$ Fahrzeuge; jedes Fahrzeug um eine unabhängige Exponentielle mit Mittel $d\cdot m/\lambda$ verspätet, danach sortiert.

**Die Regel.** Flotte: $q(c,\rho_0,v)$ wird in $\log_2 c$, $\rho_0$ und $\log_2 v$ multilinear aus der Tabelle interpoliert; $q \le 1{,}25$ heißt: Poisson reicht. Fahrplan: die Wartezeiten der Welt und der einfacheren Modelle
werden in $\rho$, $\log_2 m$ und $d$ aus der Tabelle interpoliert; empfohlen wird das erste Modell der Reihe Poisson, Einzelfahrplan, Pulk (pünktlich), dessen Abstand höchstens 0,25 beträgt, sonst der Pulk mit Verspätung.
Außerhalb der gemessenen Werte von ρ, v, m und d gilt der Rand, dazwischen wird interpoliert, und andere Erlang-k-Werte oder Bedienerzahlen des Fahrplans nehmen den gemessenen Tabellenwert; die App sagt es.

**Exakte Gegenprobe (Poisson-Quelle).** Erlang C für $M/M/c$: $W_q = C(c,\lambda)/(c-\lambda)$; Pollaczek-Chintschin für $c = 1$: $W_q = \dfrac{\rho\,(1 + c_s^2)}{2(1-\rho)}$.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
