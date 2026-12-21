# Hypothesen und Schwellen (vorab festgelegt, vor jeder Messung dieses Stücks)

Stand: 2026-12-20, vor dem ersten Lauf von `tools/messreihe.py`. Die Schwellen unten werden nach der Messung nicht verschoben; ein Urteil „widerlegt“ bleibt stehen.
Zeiten in mittleren Bedienzeiten. Alle Anlagenwerte sind angenommen.

## Festlegungen

* **Abstand eines Modells zur Welt:** `|W_Modell − W_Welt| / max(W_Welt, 0,05)`. Die Untergrenze 0,05 Bedienzeiten verhindert, dass bei fast verschwindender Wartezeit jeder Bruchteil als riesiger Fehler zählt.
* **„Modell reicht“:** Abstand höchstens **25 %** (TOL = 0,25).
* **Welten** (was die Simulation als Wahrheit rechnet): *Flotte* (V Fahrzeuge fahren Touren Erlang-kt, kommen zu c Bedienern zurück; Auswertung im Zeitfenster, in dem alle noch fahren), *Fahrplan* (Pulk von m Fahrzeugen je Fahrplanzeit, Verspätung exponentiell mit Mittel d Takte, Rate λ = ρ·c), *Zufall* (Poisson mit λ = ρ·c).
* **Modelle zur Wahl:** Poisson (offen), Einzelfahrplan (m = 1, pünktlich), Pulk-Fahrplan pünktlich (m, d = 0), Pulk-Fahrplan mit Verspätung (m, d), Flotte. Poisson-Bezug der Flotte: gleiche Rate wie der gemessene Durchsatz der Flotte (wie in Stück 3).
* **Seeds:** Tabellen der Regel 14400 bis 14439 (40 Seeds); Prüfinstanzen 14500 bis 14699 (eine Instanz je Seed; die Wahrheit jeder Instanz wird mit 8 Seeds 14700 + 8·i … gemittelt).
* **Regel (Aufbau, vor der Messung):** Flotte-Welt: das Verhältnis offen/Flotte wird aus der Tabelle (c, ρ0, v) in log v, ρ0 und log c linear interpoliert; ist es ≤ 1,25, reicht Poisson, sonst Flotte. Fahrplan-Welt: aus den Tabellen der Abstände der Modelle (ρ, log m, d) wird trilinear interpoliert; empfohlen wird das einfachste Modell in der Reihenfolge Poisson, Einzelfahrplan, Pulk pünktlich, Pulk mit Verspätung, dessen interpolierter Abstand höchstens 25 % beträgt; sonst Pulk mit Verspätung. Zufall-Welt: Poisson.
* **Prüfinstanzen:** 100 Flotte-Welten (c ∈ {1, 2, 3, 4}, ρ0 gleichverteilt in [0,60; 0,95], v = V/c logarithmisch gleichverteilt in [2; 32], kt ∈ {2, 4, 16}, ks ∈ {1, 2, 4}) und 100 Fahrplan-Welten (c ∈ {1, 2, 3, 4}, ρ gleichverteilt in [0,50; 0,90], m ∈ {1, …, 16}, d gleichverteilt in [0; 2] Takten mit Wahrscheinlichkeit ¾, sonst 0, ks ∈ {1, 2, 4}). „Im Raster“ heißt: Flotte c ∈ {1, 2, 4}, kt = 4, ks = 2, ρ0 ∈ [0,70; 0,90]; Fahrplan c = 2, ks = 2.

## Hypothesen

* **Q1 (Tabelle der Flotte).** Die Verhältnisse offen/Flotte (Tour Erlang-4, Bedienung Erlang-2) fallen in v und reproduzieren die Planungsmessung (Seeds 13100 bis 13139, nach der Schlüsselkorrektur) in jeder Zelle c ∈ {1, 2, 4}, ρ0 ∈ {0,7; 0,9}, v ∈ {2, 4, 8, 16, 32} auf höchstens 15 %.
* **Q2 (Tourstreuung, P8-E3).** Bei c = 2, ρ0 = 0,9, v = 8 steigt das Verhältnis offen/Flotte mit sinkender Tourstreuung: Erlang-2 < Erlang-4 < Erlang-16, jeder Abstand mindestens 2 Standardfehler.
* **R1 (Gesamttreffer).** Von den 200 Prüfinstanzen stimmt die Aussage der Regel „Poisson reicht“ beziehungsweise „Poisson reicht nicht“ in mindestens **80 %** mit der Simulation überein (Poisson liegt höchstens beziehungsweise mehr als 25 % neben der Welt).
* **R2 (je Weltart).** Dieselbe Trefferquote liegt in beiden Weltarten (Flotte, Fahrplan) je bei mindestens **75 %**.
* **R3 (Stufe des Fahrplans).** In den Fahrplan-Welten, in denen die Regel eine einfachere Stufe als „Pulk-Fahrplan mit Verspätung“ empfiehlt, liegt das empfohlene Modell in mindestens **80 %** dieser Fälle höchstens 25 % neben der Welt.
* **R4 (Verworfenes Modell).** In den Fällen, in denen die Regel Poisson verwirft, liegt Poisson in mindestens **70 %** (Vorgabe aus dem Plan: mindestens die Hälfte) mehr als 25 % neben der Welt.
* **R5 (außerhalb des Rasters).** Die Trefferquote der Instanzen außerhalb des Rasters liegt bei mindestens **70 %** (schwächer, weil dort nichts gemessen wurde).
* **R6 (Mini-Instanz von Hand).** V = 2, c = 1: die Regel empfiehlt Flotte; ein offenes Poisson-Modell mit nomineller Last 1 ist instabil.

## Nachtrag nach der Messung (unabhängige Prüfung; die Festlegungen oben sind unverändert)

* **Fahrplan-Regel:** Oben steht „aus den Tabellen der Abstände der Modelle wird trilinear interpoliert“. Der Code (`qwk_regel.waits_fahrplan`) interpoliert die **Wartezeiten** und bildet den Abstand danach.
* **R3:** Die Auswertung zählte zuerst nur die Fälle, in denen die empfohlene Stufe nicht die Welt selbst ist. Die Hypothese oben nennt diesen Ausschluss nicht; das Urteil gilt nach ihrem Wortlaut, die strengere Zählung steht daneben.
* **Q2:** Oben ist nicht festgelegt, ob die zwei Standardfehler gepaart (dieselben Seeds) oder getrennt gerechnet werden; die beiden Rechenweisen geben verschiedene Urteile, beide stehen im Ergebnis.
