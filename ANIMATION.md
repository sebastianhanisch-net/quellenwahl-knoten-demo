# ANIMATION.md: Draufsicht des Knotens (Schnittstelle und Format)

Diese Datei beschreibt die Draufsicht von „Quellenwahl“: Quelle links, Warteschlange in der Mitte, die c Bediener rechts, jedes Fahrzeug ein Punkt. Bauart und Regeln folgen der Referenz im Hub (`drehkreuz-ringsorter-demo`, `ANIMATION.md`); das Format der Szene ist hier eigen. Modellannahmen, keine Branchendaten.

## 1. Was die Komponente ist

Drei Dateien, ohne Bibliothek und ohne Netzzugriff:

| Datei | Aufgabe |
|---|---|
| `qwk_szene.py` | baut aus dem Protokoll eines Laufs (Ankunft, Wartezeit, Bedienzeit je Fahrzeug) eine Szene als JSON-Struktur und bettet sie in die Seite ein (`seite`). Rechnet nichts Neues. |
| `qwk_draufsicht.html` | selbstgenügende Seite (HTML, CSS, zwei Skripte plus Datenblock): Block `daten` (die Szenen), Block `kern` (Auswertung und Zeichnen, ohne DOM benutzbar, für Tests), Block `ui` (Regler, Tasten, Zeitschleife). |
| `tests/draufsicht_pruefen.js` | prüft die Seite mit Node ohne Browser (Auswertung gegen eine unabhängige Zählung, Zeichnen gegen einen Ersatz-Zeichenkontext, Bedienung gegen ein nachgebautes `document`/`window`). Wird übersprungen, wenn `node` fehlt. |

Die App ruft `qwk_szene.szene_live(...)` und `qwk_szene.seite(...)` und zeigt das Ergebnis mit `st.iframe(html, height="content")` (Streamlit 1.64 oder neuer; die Seite meldet ihre Höhe selbst mit der Nachricht `streamlit:iframe:setSize`). Hell und Dunkel: `seite(felder, dunkel)` mit `qwk_layout.dunkles_design()`. Zwei Felder stehen nebeneinander (Poisson und die gewählte Quelle; ist Poisson gewählt, der Pulk-Fahrplan) und teilen sich einen Zeitregler.

## 2. Funktionen von `qwk_szene.py`

| Funktion | Zweck |
|---|---|
| `tick(t)` | Tick einer Zeit in Bedienzeiten: `floor(10 · t + 0,5)`, Halbes nach oben. |
| `szene(c, a, w, s, von, dauer, kopf=None)` | Szene für den Ausschnitt `[von, von + dauer)` aus den Feldern eines Laufs: Ankunftszeiten `a` (aufsteigend), Wartezeiten `w`, Bedienzeiten `s`. Die Felder dürfen länger sein als der Ausschnitt. Wirft `ValueError`, wenn das Protokoll sich widerspricht (mehr als `c` Fahrzeuge zugleich in Bedienung). |
| `von_tick(rho, c)` | Beginn des Ausschnitts, gleich für alle Quellen: der Tick der Zeit, zu der bei mittlerer Rate `rho · c` die Ankunft Nummer `WARM` fällig wäre (dahinter liegt das Einschwingen). |
| `szene_live(rho, c, k, m, seed, quelle, dauer=300, n=None)` | rechnet den Lauf so weit, dass alle Ankünfte des Ausschnitts darin liegen (Ankünfte verdoppeln, bis es reicht), und ruft `szene`. `n` erzwingt die Zahl der Ankünfte (nur für Tests: jeder ausreichend lange Lauf liefert dieselbe Szene). |
| `felder_quellen(gewaehlt)` | die zwei Quellen nebeneinander. |
| `seite(felder, dunkel)` | HTML mit eingebetteten Szenen; `felder` ist eine Liste von `(Titel, Szene)`, ein oder zwei Felder. |
| `szene_text(sz)`, `szene_hash(sz)` | kanonische Textform (Schlüssel sortiert, ohne Leerzeichen) und ihr SHA-256. |
| Konstanten `SZENE_DAUER`, `TICKS_JE_ZEIT` | Ausschnitt der App: 300 Ticks, zehn Ticks je Bedienzeit (30 Bedienzeiten, wie das Zeitfenster darüber). |

Alles ist ganzzahlig oder gerundet (nur Multiplikation, Addition, `floor`; kein `**`, kein pow, exp oder log): dieselbe Szene auf jeder Plattform. Ein Test prüft das am Syntaxbaum. Der Kern (`qwk_algorithm.py`, `qwk_scenario.py`) bleibt unverändert; die Szene liest nur seine Ergebnisse.

## 3. Format der Szene (`format` = 1)

Alle Ticks sind Ticks des Laufs, nicht auf den Beginn des Ausschnitts bezogen. Gezeigt werden die Stände **am Ende** der Ticks `von − 1` (Anfangsstand, alle Zähler 0) bis `bis − 1`. `null` heißt: nie oder erst ab `bis` (Ereignisse ab `bis` stehen nicht in der Szene, damit sie nicht von der Länge des Laufs abhängt).

| Feld | Inhalt |
|---|---|
| `format` | Versionsnummer des Formats |
| `kopf` | `c`, `ticks_je_zeit`, dazu die Angaben, die der Aufrufer mitgibt (`rho`, `k`, `m`, `seed`, `quelle`); nur zur Anzeige. `m` ist `null` bei Poisson. |
| `von`, `bis` | Ausschnitt `[von, bis)` |
| `fahrzeuge` | Fahrzeuge des Ausschnitts, nach Nummer: alle, die vor `bis` ankommen und nicht schon vor `von` abgefertigt sind |
| `schlange` | `schlange[j]` = Fahrzeuge, die am Ende des Ticks `von − 1 + j` angekommen und noch nicht gestartet sind, `j = 0 … dauer` |
| `belegt` | `belegt[j]` = Bediener in Bedienung am Ende des Ticks `von − 1 + j` |
| `summe` | Zähler am Ende des Ausschnitts (nur Ereignisse in `[von, bis)`): `angekommen`, `gestartet`, `abgefertigt`, `warte_ticks` (Summe von Start minus Ankunft über die Gestarteten), `schlange_max` |
| `ende` | Stand am Ende des Ausschnitts: `schlange`, `belegt`; gleich den Feldern `schlange[-1]` und `belegt[-1]` |

Ein Fahrzeug (`fahrzeuge[i]`):

| Feld | Bedeutung | Herkunft |
|---|---|---|
| `nr` | Nummer im Lauf | Lauf |
| `an` | Ankunftstick | `tick(a)` |
| `st` | Starttick der Bedienung, sonst `null` | `tick(a + w)` |
| `en` | Endtick der Bedienung, sonst `null` | `tick(a + w + s)` |
| `bed` | Bediener (0 …) | abgeleitet: das Fahrzeug mit dem kleinsten `(st, nr)` kommt zuerst, es nimmt den niedrigsten Bediener, der zu `st` frei ist (`en` des Vorgängers ≤ `st`) |

Ein Pulk besteht aus Fahrzeugen mit demselben `an`. Wegen der Rundung können zwei Fahrzeuge, die im Lauf knapp nacheinander ankommen, im selben Tick stehen; Reihenfolge und Nummern bleiben erhalten.

## 4. Was die Seite zeigt

* **Quelle** (links): Name der Quelle, bei Pulk-Fahrplan `m`, und „+n“ für die Fahrzeuge, die in den letzten drei Ticks angekommen sind.
* **Warteschlange** (Mitte): ein Punkt je wartendes Fahrzeug, dunkler und röter mit der bisherigen Wartezeit (volle Farbe ab fünf Bedienzeiten), gelber Ring in den ersten drei Ticks. Das älteste Fahrzeug steht rechts unten, damit ein Pulk sich sichtbar aufstaut. Passen nicht alle hin, steht „+n weitere“.
* **Bediener** (rechts): ein Kasten je Bediener mit Fortschrittskreis `(t + 1 − st) / (en − st)` und der Fahrzeugnummer.
* **Verlauf** (unten): die Schlangenlänge über den ganzen Ausschnitt; senkrechte Linie = jetziger Tick.
* **Zähler:** angekommen, gestartet, abgefertigt (seit Beginn des Ausschnitts), Schlange jetzt, Bediener belegt, mittlere Wartezeit der bisher Gestarteten und längste Wartezeit der jetzt Wartenden, jeweils in Bedienzeiten mit Dezimalkomma.
* **Bedienung:** Neustart, −1 Tick, Abspielen/Pause, +1 Tick, Tempo (2 bis 40 Ticks je Sekunde), Zeitregler, Tastatur (Leertaste, Pfeile, Umschalttaste, Pos1/Ende, +/−), Legende als aufklappbarer Abschnitt, Text für Screenreader.

## 5. Regeln

1. **Die Szene rechnet nichts.** Sie rundet Zeitstempel auf Ticks und leitet nur ab, was daraus folgt (Bediener, Schlangenlänge, Belegung). Die mittlere Wartezeit der Draufsicht ist aus gerundeten Ticks gebildet; sie weicht von der Messung der App (ungerundet, über mehrere Läufe) um die Rundung ab (je Fahrzeug höchstens eine Zehntel Bedienzeit) und gilt nur für den Ausschnitt.
2. **Kurzer und langer Lauf liefern dieselbe Szene** (Test mit `n`).
3. **Zähler der Szene = Zähler des Laufs**, gezählt am Protokoll mit denselben Rundungen (Test).
4. **Nichts von außen:** keine Adresse, kein Nachladen, kein `eval`; Daten stehen im Block `daten` und enthalten `<` nur als JSON-Escape.
5. **Hell und Dunkel**, Bedienung per Tastatur, bei „weniger Bewegung“ ist das Tempo auf 2 Ticks je Sekunde voreingestellt; die Wiedergabe startet nie von selbst.

## 6. Stand der Prüfungen

Szene, Format, Determinismus, Gleichheit kurzer und langer Läufe, Zähler gegen unabhängige Zählung und die Seite (selbstgenügend, Datenblock einbettbar, Höhenmeldung, Node-Prüfung) stehen in `tests/test_szene.py` und `tests/test_draufsicht.py`. Ein Blick im Browser-Fenster ersetzt nur die Sicht, nicht die Tests.
