# Quellenwahl: Reicht Zufall als Modell der Ankünfte? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-quellenwahl-knoten-demo.streamlit.app/)** *(geplante Adresse, **noch nicht deployt**: der Link zeigt bis zum Deploy ins Leere)*

Stück 8 der Reihe „Quelle aus Touren“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Stücke 1 bis 5 (Quellen am Knoten, Verspätung am Fahrplan, Flotte statt Strom, Zwei Quellen an einem Knoten)
**führen vor**, wie die Wartezeit von der Quelle abhängt; dieses Stück **wählt**: Welches ist das einfachste Modell der Ankünfte, das die mittlere Wartezeit noch auf 25 % trifft? Die Stücke 1, 2, 3 und 5 (Stück 4 ist ein Reiter in Stück 3) sind noch nicht deployt und nicht auf der Website.

## Warum dieses Problem

Wer die Wartezeit an einem Knoten schätzt, nimmt meist Poisson-Ankünfte: zufällig, mit gleichbleibender Rate. Das ist bequem und oft falsch: Eine **Flotte** fährt Touren und kommt zurück (wer wartet, fehlt als nächste Ankunft),
ein **Fahrplan** bringt Pulks, und Verspätung verwischt sie wieder. Die Demo gibt eine **Regel** an, die aus der Beschreibung des Verkehrs das einfachste Modell wählt, und **prüft die Regel** an 200 frischen Simulationen.
**Alle Anlagenwerte sind angenommen**; nichts ist an einer Anlage gemessen.

## Modell

Knoten mit *c* gleichen Bedienern, eine Schlange, Reihenfolge der Ankunft (FIFO), unbegrenzter Warteraum, Bedienzeit Erlang-*k* mit Mittel 1 (alle Zeiten in Bedienzeiten). Drei **Welten** (die Wahrheit der Simulation):

* **Flotte:** *V* = *v* · *c* Fahrzeuge fahren Touren (Erlang-*k*, nominale Last ρ0 ohne Warten) und kehren zurück. Ausgewertet wird nur im Zeitfenster, in dem alle Fahrzeuge noch fahren (sonst Rechtszensierung).
* **Fahrplan:** Pulks von *m* Fahrzeugen je Fahrplanzeit, jedes um eine Exponentielle mit Mittel *d* Takte verspätet, Last ρ.
* **Zufall:** Poisson-Ankünfte.

**Maß:** Abstand eines Modells zur Welt = |*W*<sub>Modell</sub> − *W*<sub>Welt</sub>| / max(*W*<sub>Welt</sub>; 0,05 Bedienzeiten); **„reicht“ heißt Abstand höchstens 25 %.** Das offene Vergleichsmodell der Flotte hat die Rate des gemessenen
Durchsatzes der Flotte (wie in Stück 3). **„Poisson reicht“ für eine Flotte setzt also voraus, dass man diesen Durchsatz kennt.** Der 📐-Expander der App enthält die Formeln.

## Methodik

* **Regel (liest nur Tabellen, rechnet nicht):** *Flotte:* Das Verhältnis offen / Flotte wird aus einer Tabelle (*c* = 1, 2, 4; ρ0 = 0,6 bis 0,9; *v* = 2 bis 32; Tour Erlang-4, Bedienung Erlang-2) in log *c*, ρ0 und log *v* interpoliert; höchstens 1,25 heißt:
  Poisson reicht. *Fahrplan:* Aus Tabellen der Wartezeiten (*c* = 2, Bedienung Erlang-2; ρ = 0,5 bis 0,9, *m* = 1 bis 16, *d* = 0 bis 2 Takte) wird das einfachste Modell der Reihe Poisson, Einzelfahrplan, Pulk-Fahrplan (pünktlich) gewählt,
  das höchstens 25 % von der Welt abweicht; sonst der Pulk-Fahrplan mit Verspätung. *Zufall:* Poisson. Außerhalb der Tabellen gilt der Rand, und die App nennt **Hinweise**.
* **Tabellen:** 40 Seeds (14400 bis 14439), je 6000 Ankünfte (die ersten 300 nicht gewertet) bzw. 360 Zyklen je Fahrzeug (die ersten 30 nicht gewertet). `tools/messreihe.py` rechnet sie, `precomputed.json` hält sie.
* **Prüfung der Regel:** 200 Instanzen mit zufälligen Parametern (je 100 Flotte- und Fahrplan-Welten; *c* = 1 bis 4, Bedienung Erlang-1, -2, -4, Tour Erlang-2, -4, -16), Seeds 14500 bis 14699, die Wahrheit je Instanz über 8 weitere Seeds gemittelt.
  Schwellen und Hypothesen standen **vor der Messung** in `tools/HYPOTHESEN.md`; zwei Abweichungen der Auswertung davon stehen dort im Nachtrag.
* **Zufall:** SplitMix64 (`qwk_zufall.py`, wörtliche Kopie von `kai-gesamt-demo/tk_zufall.py`); Ströme je (Seed, Zweck, Nummer) mit Faktor 256 statt 16 (die Vorlage verwechselt ab Nummer 16 zwei Ströme).

## Befunde (gemessen, keine Behauptungen)

| Frage | Befund |
|---|---|
| Wie stark überschätzt das offene Modell eine Flotte? (c = 2, ρ0 = 0,9, Tour Erlang-4, Bedienung Erlang-2, 40 Seeds) | Verhältnis offen / Flotte 5,78 bei *v* = 2, 2,95 bei *v* = 4, 2,08 bei *v* = 8, 1,67 bei *v* = 16, 1,44 bei *v* = 32: Auch bei 32 Fahrzeugen je Bediener liegt Poisson hier noch 44 % über der Flotte. |
| Wo reicht Poisson für eine Flotte (Verhältnis höchstens 1,25)? | Auf dem Raster erst ab *v* = 16 (c = 4, ρ0 = 0,7: 1,20; c = 2, ρ0 = 0,6: 1,21) bis *v* = 32 (c = 2, ρ0 = 0,7: 1,13); bei ρ0 = 0,9 für c = 1, 2 und 4 noch bei *v* = 32 nicht (1,55; 1,44; 1,31), bei c = 1, ρ0 = 0,8 auch nicht (1,33). Zellen nahe 1,25 sind unsicher. |
| Und ohne Kenntnis des Durchsatzes (Rate = nominale Last ρ0 · c)? | Noch weiter daneben: Verhältnis 2,04 statt 1,44 bei c = 2, ρ0 = 0,9, *v* = 32. |
| Hängt das Verhältnis an der Streuung der Tour? (c = 2, ρ0 = 0,9, *v* = 8) | **Q2 hängt an der Rechenweise:** Erlang-2: 2,04 ± 0,05, Erlang-4: 2,08 ± 0,05, Erlang-16: 2,20 ± 0,05. Die Richtung stimmt. Mit getrennten Standardfehlern liegen die Schritte unter zwei Standardfehlern, gepaart (dieselben Seeds) sind es 2,3 und 5,8; die Hypothese legt die Rechenweise nicht fest. |
| Stimmt die Tabelle mit der Planungsmessung überein? | **Q1 bestätigt:** Das Verhältnis fällt in *v* in allen 12 Zeilen; die größte Abweichung von den 30 Werten der Planungsmessung (Seeds 13100 bis 13139) ist 7,7 % (Schwelle 15 %). |
| Fahrplan: Pulk 8, Last 60 %, pünktlich (c = 2, Erlang-2) | Wartezeit 1,42 gegen Poisson 0,42; keines der einfacheren Modelle reicht, man braucht den pünktlichen Pulk-Fahrplan selbst. Mit 2 Takten Verspätung nur noch 0,36: Poisson (0,42) liegt dann 17 % daneben und reicht wieder. |
| Fahrplan: Pulk 8, Last 80 %, 2 Takte Verspätung | Wartezeit 0,94 gegen Poisson 1,28 (Abstand 37 %): Es braucht den Pulk-Fahrplan mit Verspätung. |
| **Trifft die Regel?** (200 frische Instanzen, Aussage „Poisson reicht“ / „reicht nicht“) | **R1 bestätigt:** 183 von 200 (91,5 %, Schwelle 80 %); Flotte 95 von 100, Fahrplan 88 von 100 (**R2 bestätigt**, Schwelle je 75 %). Poisson verworfen und tatsächlich mehr als 25 % daneben: 151 von 155 Fällen (**R4 bestätigt**). Die Schwellen von R1, R4 und R5 erreicht schon die Regel „immer: Poisson reicht nicht“ (siehe nächste Zeile). |
| **Wie viel ist das wert?** | Eine Regel, die **immer** „Poisson reicht nicht“ sagt, träfe 164 von 200 (82 %), weil Poisson in 164 der 200 Instanzen wirklich mehr als 25 % danebenliegt. Die Regel gewinnt 19 Treffer dazu; je Weltart träfe „immer nein“ bei der Flotte 90 von 100 (Regel 95) und beim Fahrplan 74 von 100 (Regel 88). Gibt sie Poisson frei, stimmt das nur in 32 von 45 Fällen; die 13 Fehlgriffe liegen 26 bis 125 % daneben. |
| Stufen des Fahrplans | **R3 hängt an der Zählweise:** Wo die Regel ein einfacheres Modell als den Pulk mit Verspätung wählt, liegt es nach dem Wortlaut der Hypothese in 55 von 67 Fällen innerhalb von 25 % (Schwelle 80 %). Lässt man die 18 Fälle weg, in denen diese Stufe die Welt selbst ist (dort trivial richtig), sind es 37 von 49 (75,5 %), unter der Schwelle; in 8 der 12 Fehlgriffe ist es Poisson, in 4 Einzel- oder Pulk-Fahrplan. |
| Außerhalb des Rasters | **R5 bestätigt:** 163 von 179 (91,1 %). Im Raster (c = 1, 2, 4 mit Tour Erlang-4, Bedienung Erlang-2 und ρ0 zwischen 0,7 und 0,9 bei der Flotte; c = 2 mit Bedienung Erlang-2 beim Fahrplan) sind es nur 21 Instanzen, davon 20 Treffer. |
| Mini-Instanz | **R6 bestätigt:** V = 2 Fahrzeuge, c = 1: Die Regel empfiehlt die Flotte. Mit fester Tour 1 und fester Bedienzeit 1 wechseln sich die zwei Fahrzeuge ab (Durchsatz 1, sie warten nie); ein Poisson-Modell mit diesem Durchsatz wäre instabil. |

Die Zahlen der Tabelle stehen in `tests/test_claims.py`; die Tabellen stehen in `tools/ERGEBNIS.md` (Flottenverhältnis mit Standardfehlern), alle Standardfehler in `precomputed.json`.

## Draufsicht

Die abspielbare Draufsicht zeigt links die **Welt** und rechts ein **Vergleichsmodell** (Quelle, Schlange, Bediener; jeder Punkt ein Fahrzeug): beim Fahrplan das empfohlene Modell, wenn es einfacher ist als die Welt, sonst Poisson; bei der Flotte und beim Zufall Poisson (beim Zufall sind beide Felder gleich). Sie ordnet das Protokoll eines eigenen, kurzen Laufs um
(`qwk_szene.py`; Format in `ANIMATION.md`), gerundet auf Zehntel Bedienzeiten. Ein kurzer und ein langer Lauf liefern dieselbe Szene; ein Node-Prüfer zählt die Szene unabhängig nach. Bei der Flotte steht neben der Welt das
offene Poisson-Modell mit der Rate eines festen Laufs von 120 Zyklen; bei Fahrplan und Zufall teilen beide Felder die Bedienzeiten. Voraussetzung: Streamlit ab 1.64 (`st.iframe`).

## Ehrliche Grenzen

* **Nur die mittlere Wartezeit.** Quantile, Schlangenlängen und Verteilungsenden gehören nicht zur Regel; zwei Modelle mit gleicher mittlerer Wartezeit können sich darin stark unterscheiden.
* **Gemessen ist nur das Raster.** Die Tabelle der Flotte gilt für Tour Erlang-4 und Bedienung Erlang-2, die des Fahrplans für c = 2 und Bedienung Erlang-2. Anderswo steht der Rand der Tabelle mit Hinweis; dass die Trefferquote dort in der Prüfung nur wenig niedriger war
  (91,1 % gegen 95,2 % im Raster bei 20 von 21 Instanzen), ist ein Befund dieser 200 Instanzen, kein Beweis für die Übertragbarkeit.
* **Die Regel ist nicht viel besser als „nie Poisson“**, wenn man nur die Trefferquote ansieht (91,5 % gegen 82 %); ihr Wert liegt in den 19 zusätzlichen Treffern und in der Auskunft, *welches* Modell dann reicht.
* **Freigabe von Poisson ist unsicherer als Ablehnung:** 32 von 45 Freigaben stimmten.
* **Geprüft ist „reicht Poisson“ und ob die gewählte Stufe genügt, nicht ob sie die einfachste ausreichende ist.** Bei der Flotte ist die Antwort nach dem Nein stets die Flotte selbst.
* **Die 25 % sind eine Festlegung**, kein Naturgesetz; die Prüfinstanzen haben nur 8 Seeds je Wahrheit, sodass Fälle nahe an 25 % zufällig kippen können.
* **Ein Verkehr hat eine Welt.** Mischungen (zwei Quellen an einem Knoten) und Tagesgänge sind nicht Teil der Regel.
* **Jede Anlagenzahl ist angenommen.** Die Minutenangabe rechnet nur um.

## Verifikation

* **Kern:** Knoten von Hand (Mini-Instanzen), Engset von Hand (V = 2: Wartezeit 0,5, Durchsatz 0,8), Flotte V = 2, c = 1 mit festen Zeiten von Hand (wartet nie), Zweitsimulation als Ereignisliste (90 Zufallsinstanzen, Pulk mit Gleichstand).
* **Orakel:** Flotte mit exponentieller Tour und Bedienzeit gegen die exakte Engset-Lösung (V = 6, 12 bei c = 2 und V = 8 bei c = 1, je 200 Seeds, höchstens 3 Standardfehler); offenes Modell gegen Erlang C (c = 2, ρ = 0,8) und Pollaczek-Chintschin (c = 1, Erlang-2).
* **Eigenschaften:** mehr Last, mehr Warten (gemeinsamer Zufall); mehr Bediener, weniger Warten; Aussage „Poisson reicht“ wechselt über *v* höchstens einmal und nur von „nein“ nach „ja“, über ρ0 höchstens einmal von „ja“ nach „nein“; Interpolation trifft die Gitterpunkte und ist stetig; jede Empfehlung außerhalb des Rasters trägt einen Hinweis.
* **Presets:** jedes Preset zeigt die Empfehlung, die sein Hilfetext behauptet; Verdikte an handgesetzten Werten.
* **Draufsicht:** Szenen-, Hash- und Längenunabhängigkeitstests, Node-Prüfung des Skripts gegen eine unabhängige Zählung, Einbindung in die App.
* **Oberfläche:** AppTest-Rauchtest, Footer-Test, Layout-Test (Schnellstart oben, fester Kopf, aktives Preset hervorgehoben).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `ANIMATION.md` | Format der Szene und der Draufsicht |
| `app.py` | Streamlit-App |
| `precomputed.json` | vorgerechnete Tabellen der Regel und die Prüfung (`tools/messreihe.py`) |
| `qwk_algorithm.py` | Kern: Knoten, Flotte, Quellen, Engset, Erlang C |
| `qwk_constants.py` | Regler-Grenzen, feste Annahmen, Messaufbau, Presets |
| `qwk_draufsicht.html` | abspielbare Draufsicht (selbstgenügend) |
| `qwk_evaluation.py` | Einstellungen, Live-Vergleich, Verdikte |
| `qwk_layout.py` | Fester Kopf (Stylesheet) |
| `qwk_messung.py` | Tabellen und Prüfung der Regel, Urteile |
| `qwk_presets.py` | Permalink, Presets, Zufalls-Seed-Button |
| `qwk_regel.py` | die Regel: Interpolation und Empfehlung |
| `qwk_szene.py` | Szene der Draufsicht |
| `qwk_visualization.py` | Plotly-Abbildungen |
| `qwk_zufall.py` | SplitMix64 (Kopie) |
| `requirements-dev.txt`, `requirements.txt` | Bibliotheken |
| `tests/` | Kern, Orakel, Literatur, Eigenschaften, Regel, Presets, Verdikte, Szene, Draufsicht (Node), Layout, Footer, Laufzeit-Importe, Zahlen der README |
| `tools/` | `HYPOTHESEN.md` (vorab), `messreihe.py`, `ERGEBNIS.md` |

## Bewusst nicht umgesetzt

* **Keine Regel für andere Streuungen oder Bedienerzahlen beim Fahrplan:** nicht gemessen; die App zeigt dort den Rand der Tabelle mit Hinweis.
* **Kein Lernen der Regel:** Sie ist eine Tabelle mit Interpolation und einer Schwelle, kein angepasstes Modell; so ist jede Empfehlung nachlesbar.
* **Keine Quantile und keine Schlangenlängen** als Gütemaß.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
