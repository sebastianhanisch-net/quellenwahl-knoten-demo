# Ergebnis der Messreihe (Stück 8: Quellenwahl)

Tabellen: Seeds 14400 bis 14439 (40 Seeds), Prüfinstanzen: Seeds 14500 bis 14699, Wahrheit je Instanz über 8 Seeds ab 14700. Zeiten in Bedienzeiten. Alle Anlagenwerte sind angenommen. Schwellen: tools/HYPOTHESEN.md (vor der Messung).

## Urteile gegen die vorab festgelegten Hypothesen

* **Q1 – bestätigt:** Verhältnis fällt in v in allen Zeilen: ja; größte Abweichung von der Planungsmessung 7.7 % (Schwelle 15 %)
* **Q2 – hängt an der Rechenweise:** Verhältnis bei c = 2, ρ0 = 0,9, v = 8: Erlang-2: 2.04 ± 0.05, Erlang-4: 2.08 ± 0.05, Erlang-16: 2.20 ± 0.05. Mit getrennten Standardfehlern liegen die Schritte unter zwei Standardfehlern, gepaart (dieselben Seeds) 2,3 und 5,8 Standardfehler; die Hypothese legt die Rechenweise nicht fest.
* **R1 – bestätigt:** Gesamttreffer 183 von 200 (91.5 %), Schwelle 80 %
* **R2 – bestätigt:** Flotte 95 von 100 (95.0 %), Fahrplan 88 von 100 (88.0 %), Schwelle je 75 %
* **R3 – hängt an der Rechenweise:** empfohlene einfachere Stufe innerhalb von 25 %: nach dem Wortlaut der Hypothese 55 von 67 Fällen; ohne die Fälle, in denen diese Stufe die Welt selbst ist (dort trivial richtig), 37 von 49; Schwelle 80 %
* **R4 – bestätigt:** Poisson verworfen und tatsächlich mehr als 25 % daneben: 151 von 155 Fällen, Schwelle 70 %
* **R5 – bestätigt:** außerhalb des Rasters: 163 von 179 (91.1 %), Schwelle 70 %
* **R6 – bestätigt:** V = 2, c = 1: Empfehlung Flotte

## Verhältnis offen / Flotte (Tour Erlang-4, Bedienung Erlang-2; Mittel ± Standardfehler)

| c | ρ0 | v = 2 | v = 4 | v = 8 | v = 16 | v = 32 |
|---|---|---|---|---|---|---|
| 1 | 0.6 | 4.17 ± 0.07 | 2.20 ± 0.04 | 1.58 ± 0.02 | 1.30 ± 0.01 | 1.14 ± 0.01 |
| 1 | 0.7 | 4.84 ± 0.08 | 2.47 ± 0.04 | 1.73 ± 0.03 | 1.40 ± 0.02 | 1.22 ± 0.02 |
| 1 | 0.8 | 5.73 ± 0.11 | 2.81 ± 0.05 | 1.99 ± 0.03 | 1.57 ± 0.02 | 1.33 ± 0.02 |
| 1 | 0.9 | 6.97 ± 0.16 | 3.33 ± 0.07 | 2.31 ± 0.04 | 1.82 ± 0.04 | 1.55 ± 0.04 |
| 2 | 0.6 | 3.63 ± 0.07 | 1.93 ± 0.03 | 1.43 ± 0.02 | 1.21 ± 0.02 | 1.10 ± 0.01 |
| 2 | 0.7 | 4.08 ± 0.08 | 2.18 ± 0.04 | 1.55 ± 0.02 | 1.27 ± 0.02 | 1.13 ± 0.02 |
| 2 | 0.8 | 4.79 ± 0.10 | 2.46 ± 0.05 | 1.75 ± 0.03 | 1.41 ± 0.03 | 1.23 ± 0.02 |
| 2 | 0.9 | 5.78 ± 0.16 | 2.95 ± 0.07 | 2.08 ± 0.05 | 1.67 ± 0.04 | 1.44 ± 0.04 |
| 4 | 0.6 | 3.45 ± 0.09 | 1.82 ± 0.04 | 1.33 ± 0.03 | 1.14 ± 0.02 | 1.06 ± 0.02 |
| 4 | 0.7 | 3.66 ± 0.09 | 1.94 ± 0.04 | 1.42 ± 0.03 | 1.20 ± 0.02 | 1.08 ± 0.02 |
| 4 | 0.8 | 4.14 ± 0.10 | 2.21 ± 0.05 | 1.59 ± 0.04 | 1.29 ± 0.03 | 1.15 ± 0.02 |
| 4 | 0.9 | 5.07 ± 0.16 | 2.64 ± 0.07 | 1.87 ± 0.06 | 1.53 ± 0.05 | 1.31 ± 0.04 |

Dasselbe mit der nominalen Last ρ0 als Rate des offenen Modells (wer den Durchsatz der Flotte nicht kennt):

| c | ρ0 | v = 2 | v = 4 | v = 8 | v = 16 | v = 32 |
|---|---|---|---|---|---|---|
| 1 | 0.6 | 4.84 | 2.54 | 1.75 | 1.40 | 1.19 |
| 1 | 0.7 | 6.28 | 3.18 | 2.11 | 1.61 | 1.33 |
| 1 | 0.8 | 9.15 | 4.51 | 2.92 | 2.09 | 1.62 |
| 1 | 0.9 | 17.45 | 8.49 | 5.23 | 3.54 | 2.57 |
| 2 | 0.6 | 3.95 | 2.10 | 1.52 | 1.26 | 1.12 |
| 2 | 0.7 | 4.83 | 2.57 | 1.76 | 1.38 | 1.18 |
| 2 | 0.8 | 6.73 | 3.45 | 2.29 | 1.71 | 1.39 |
| 2 | 0.9 | 12.16 | 6.22 | 3.92 | 2.72 | 2.04 |
| 4 | 0.6 | 3.58 | 1.90 | 1.37 | 1.16 | 1.07 |
| 4 | 0.7 | 4.04 | 2.14 | 1.53 | 1.24 | 1.11 |
| 4 | 0.8 | 5.22 | 2.77 | 1.88 | 1.44 | 1.23 |
| 4 | 0.9 | 8.97 | 4.65 | 2.98 | 2.14 | 1.65 |

## Tourstreuung (Q2): c = 2, ρ0 = 0,9, v = 8

* Erlang-2: Verhältnis 2.04 ± 0.05
* Erlang-4: Verhältnis 2.08 ± 0.05
* Erlang-16: Verhältnis 2.20 ± 0.05

## Fahrplan-Welt: mittlere Wartezeit (c = 2, Bedienung Erlang-2), Zeilen ρ, Spalten Verspätung d in Takten

**ρ = 0.5** (Poisson: 0.25)

| m | d = 0 | d = 0.25 | d = 0.5 | d = 1 | d = 2 |
|---|---|---|---|---|---|
| 1 | 0.02 | 0.03 | 0.04 | 0.08 | 0.12 |
| 2 | 0.05 | 0.05 | 0.08 | 0.12 | 0.16 |
| 4 | 0.45 | 0.16 | 0.15 | 0.17 | 0.20 |
| 8 | 1.41 | 0.38 | 0.24 | 0.22 | 0.22 |
| 16 | 3.39 | 0.78 | 0.37 | 0.27 | 0.25 |

**ρ = 0.6** (Poisson: 0.42)

| m | d = 0 | d = 0.25 | d = 0.5 | d = 1 | d = 2 |
|---|---|---|---|---|---|
| 1 | 0.05 | 0.07 | 0.09 | 0.14 | 0.19 |
| 2 | 0.10 | 0.10 | 0.14 | 0.20 | 0.26 |
| 4 | 0.49 | 0.22 | 0.22 | 0.26 | 0.31 |
| 8 | 1.42 | 0.48 | 0.34 | 0.34 | 0.36 |
| 16 | 3.39 | 1.02 | 0.54 | 0.42 | 0.40 |

**ρ = 0.7** (Poisson: 0.70)

| m | d = 0 | d = 0.25 | d = 0.5 | d = 1 | d = 2 |
|---|---|---|---|---|---|
| 1 | 0.13 | 0.15 | 0.18 | 0.24 | 0.32 |
| 2 | 0.20 | 0.20 | 0.24 | 0.32 | 0.41 |
| 4 | 0.57 | 0.32 | 0.34 | 0.41 | 0.49 |
| 8 | 1.47 | 0.62 | 0.49 | 0.52 | 0.57 |
| 16 | 3.40 | 1.27 | 0.76 | 0.64 | 0.65 |

**ρ = 0.8** (Poisson: 1.28)

| m | d = 0 | d = 0.25 | d = 0.5 | d = 1 | d = 2 |
|---|---|---|---|---|---|
| 1 | 0.32 | 0.34 | 0.38 | 0.45 | 0.55 |
| 2 | 0.40 | 0.39 | 0.46 | 0.55 | 0.67 |
| 4 | 0.75 | 0.53 | 0.57 | 0.68 | 0.81 |
| 8 | 1.61 | 0.84 | 0.75 | 0.83 | 0.94 |
| 16 | 3.49 | 1.57 | 1.08 | 1.01 | 1.10 |

**ρ = 0.9** (Poisson: 2.98)

| m | d = 0 | d = 0.25 | d = 0.5 | d = 1 | d = 2 |
|---|---|---|---|---|---|
| 1 | 0.93 | 0.96 | 1.01 | 1.09 | 1.21 |
| 2 | 1.02 | 1.02 | 1.09 | 1.21 | 1.38 |
| 4 | 1.36 | 1.16 | 1.23 | 1.38 | 1.59 |
| 8 | 2.19 | 1.48 | 1.45 | 1.61 | 1.83 |
| 16 | 3.98 | 2.26 | 1.85 | 1.90 | 2.14 |

## Prüfung gegen 200 frische Instanzen

* Gesamttreffer (Aussage „Poisson reicht“ / „reicht nicht“ stimmt mit der Simulation überein): 183 von 200
* Flotte-Welten: 95 von 100; Fahrplan-Welten: 88 von 100
* im Raster: 20 von 21; außerhalb des Rasters: 163 von 179
* einfachere Fahrplan-Stufe innerhalb von 25 %: 55 von 67; ohne die Fälle, in denen das Modell die Welt selbst ist: 37 von 49
* Vergleich „immer: Poisson reicht nicht“: 164 von 200 (Flotte 90 von 100, Fahrplan 74 von 100, außerhalb 147 von 179)
* Poisson verworfen und tatsächlich mehr als 25 % daneben: 151 von 155
* Vierfeldertafel (Regel / Simulation): reicht/reicht: 32, reicht/reicht nicht: 13, reicht nicht/reicht: 4, reicht nicht/reicht nicht: 151

