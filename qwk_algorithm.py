"""Kern: die drei Welten (Flotte, Fahrplan, Zufall) und die Modelle, die man für sie wählen könnte. Alle Zeiten in mittleren Bedienzeiten.

Jede Funktion ist eine eigene Regel mit expliziten Ein- und Ausgaben (DEMO-PLAYBOOK §1b):
* `knoten`: FIFO-Knoten mit c Bedienern für eine fest vorgegebene, aufsteigende Ankunftsfolge (Wartezeit = Beginn − Ankunft).
* `ziehe_flotte`, `simuliere`, `fenster_auswertung`: eine Flotte aus V Fahrzeugen, die Touren fahren und zum Knoten zurückkehren. Ausgewertet wird nur im Zeitfenster,
  in dem ALLE Fahrzeuge noch fahren (sonst Rechtszensierung: die schnellsten Fahrzeuge hören früher auf, die Flotte schrumpft am Ende, die Wartezeit sinkt).
* `quelle_fahrplan`, `quelle_poisson`: die Ankunftsfolgen der Fahrplan-Welt (Pulk, Verspätung) und des Zufalls.
* `welt_*` und `modell_*`: mittlere Wartezeit je Seed; `engset` die exakte Lösung der Flotte bei exponentieller Tour und Bedienzeit.

Die Hilfsfunktionen der Flotte und des Fahrplans sind aus `flotte-statt-strom-demo` und `verspaetung-am-fahrplan-demo` übernommen (dort ausführlich geprüft); die Tests dieser Demo
prüfen sie hier erneut gegen Engset, Erlang C und eine Handrechnung."""

import heapq
from dataclasses import dataclass

import numpy as np

import qwk_zufall as z

# Zwecke der Zufallsströme; Strom = (Seed, Zweck, Nummer)
Z_ANKUNFT, Z_BEDIEN, Z_TOUR, Z_VERSPAET, Z_START = 1, 2, 3, 4, 5
FAHRZEUGE_MAX = 256  # so viele Fahrzeuge haben je Zweck einen eigenen Strom


def strom(seed: int, zweck: int, nr: int = 0) -> int:
    """Anfangszustand des Stroms (Seed, Zweck, Nummer). Eindeutig für nr < 256 (die Vorlage `tk_zufall.strom_zustand` nur für nr < 16: dort fällt (Seed, Zweck, 16) mit (Seed, Zweck + 1, 0) zusammen)."""
    if not 0 <= nr < FAHRZEUGE_MAX:
        raise ValueError(f"Nummer {nr} außerhalb von 0 bis {FAHRZEUGE_MAX - 1}")
    return z.splitmix_erste(((seed * 64 + zweck) * FAHRZEUGE_MAX + nr) & z.MASKE)


def gleich(seed: int, zweck: int, n: int, nr: int = 0) -> np.ndarray:
    return z.gleichverteilt(strom(seed, zweck, nr), n)


def expon(seed: int, zweck: int, n: int, mittel: float, nr: int = 0) -> np.ndarray:
    return -mittel * z.ln(1.0 - gleich(seed, zweck, n, nr))


def erlang(seed: int, zweck: int, n: int, mittel: float, k: int, nr: int = 0) -> np.ndarray:
    """n Erlang-k-Werte mit dem Mittel `mittel` (Summe von k Exponentiellen mit Mittel mittel/k); Variationskoeffizient 1/√k."""
    u = gleich(seed, zweck, n * k, nr).reshape(n, k)
    return (-(mittel / k) * z.ln(1.0 - u)).sum(axis=1)


def bedienzeiten(seed: int, n: int, ks: int) -> np.ndarray:
    """Erlang-ks-Bedienzeiten mit Mittel 1; hängen nur von (Seed, ks) ab: alle Quellen eines Seeds treffen auf dieselben Bedienzeiten."""
    return erlang(seed, Z_BEDIEN, n, 1.0, ks)


def knoten(ankuenfte, bediens, c: int) -> np.ndarray:
    """Wartezeiten (Beginn minus Ankunft) für eine aufsteigende Ankunftsfolge: c gleiche Bediener, eine Schlange, FIFO, unbegrenzter Warteraum."""
    if c < 1:
        raise ValueError("c muss mindestens 1 sein")
    frei = [0.0] * c
    w = np.empty(len(ankuenfte))
    for i, (a, s) in enumerate(zip(np.asarray(ankuenfte).tolist(), np.asarray(bediens).tolist())):
        f = frei[0]
        start = a if a > f else f
        w[i] = start - a
        heapq.heapreplace(frei, start + s)
    return w


# --- Flotte ---------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Zug:
    """Alle Zufallszahlen eines Flottenlaufs: Tourdauern und Bedienzeiten je (Fahrzeug, Zyklus)."""
    tour: np.ndarray   # (V, Zyklen)
    bed: np.ndarray    # (V, Zyklen)
    start: np.ndarray  # (V,)


@dataclass(frozen=True)
class Lauf:
    ank: np.ndarray
    wait: np.ndarray
    ende: np.ndarray


def tour_mittel_aus_last(V: int, c: int, rho0: float) -> float:
    """Tourdauer, bei der die Flotte ohne Warten die nominale Last rho0 (je Bediener) erzeugt: V / (rho0 · c) − 1 (Bedienzeit 1)."""
    if not 0 < rho0 < 1:
        raise ValueError("rho0 muss in (0, 1) liegen")
    t = V / (rho0 * c) - 1.0
    if t <= 0:
        raise ValueError(f"V = {V} ist zu klein für c = {c} und rho0 = {rho0}: die Tour müsste kürzer als null sein")
    return t


def ziehe_flotte(V: int, tour_mittel: float, kt: int, ks: int, zyklen: int, seed: int) -> Zug:
    """Tour Erlang-kt mit Mittel `tour_mittel`, Bedienzeit Erlang-ks mit Mittel 1; die ersten Touren starten gleichverteilt über eine Tourdauer (kein Gleichtakt)."""
    if not 1 <= V <= FAHRZEUGE_MAX:
        raise ValueError(f"V = {V} außerhalb von 1 bis {FAHRZEUGE_MAX}")
    tour = np.empty((V, zyklen))
    bed = np.empty((V, zyklen))
    for v in range(V):
        tour[v] = erlang(seed, Z_TOUR, zyklen, tour_mittel, kt, v)
        bed[v] = erlang(seed, Z_BEDIEN, zyklen, 1.0, ks, v)
    return Zug(tour, bed, gleich(seed, Z_START, V) * tour_mittel)


def simuliere(zug: Zug, c: int) -> Lauf:
    """FIFO-Knoten mit c Bedienern; ein Fahrzeug kommt nach (Start + Tour) an und fährt nach der Bedienung die nächste Tour.
    Ankünfte werden in der Reihenfolge ihrer Zeit bearbeitet (bei gleicher Zeit das kleinere Fahrzeug zuerst); jede geht an den Bediener, der am frühesten frei wird."""
    V, Z = zug.tour.shape
    if c < 1:
        raise ValueError("c muss mindestens 1 sein")
    tour, bed = zug.tour.tolist(), zug.bed.tolist()
    ank = [[0.0] * Z for _ in range(V)]
    wait = [[0.0] * Z for _ in range(V)]
    ende = [[0.0] * Z for _ in range(V)]
    ereignisse = [(float(zug.start[v]) + tour[v][0], v, 0) for v in range(V)]
    heapq.heapify(ereignisse)
    frei = [0.0] * c
    while ereignisse:
        a, v, k = heapq.heappop(ereignisse)
        f = heapq.heappop(frei)
        st = a if a > f else f
        fin = st + bed[v][k]
        heapq.heappush(frei, fin)
        ank[v][k], wait[v][k], ende[v][k] = a, st - a, fin
        if k + 1 < Z:
            heapq.heappush(ereignisse, (fin + tour[v][k + 1], v, k + 1))
    return Lauf(np.array(ank), np.array(wait), np.array(ende))


def fenster_auswertung(lauf: Lauf, warm: int) -> tuple[float, float, int]:
    """(mittlere Wartezeit, Durchsatz, Zahl der Ankünfte) im Zeitfenster, in dem ALLE Fahrzeuge noch fahren: vom Zeitpunkt, an dem das letzte Fahrzeug seinen Zyklus `warm`
    (null-basiert) erreicht, bis zu dem, an dem das erste Fahrzeug seinen letzten Zyklus erreicht. Der Durchsatz zählt die Intervalle zwischen den Ankünften (N − 1 geteilt durch die Länge)."""
    Z = lauf.ank.shape[1]
    if not 0 <= warm < Z - 1:
        raise ValueError(f"warm = {warm} passt nicht zu {Z} Zyklen")
    t_lo = float(lauf.ank[:, warm].max())
    t_hi = float(lauf.ank[:, Z - 1].min())
    if t_hi <= t_lo:
        raise ValueError("Zeitfenster ist leer: mehr Zyklen oder weniger Einschwingen wählen")
    maske = (lauf.ank >= t_lo) & (lauf.ank <= t_hi)
    n = int(maske.sum())
    return float(lauf.wait[maske].mean()), (n - 1) / (t_hi - t_lo), n


def fenster_protokoll(lauf: Lauf, warm: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Das Protokoll des Zeitfensters für die Draufsicht: (Ankunftszeiten aufsteigend, Wartezeiten, Bedienzeiten, Fensteranfang). Rechnet nichts Neues."""
    Z = lauf.ank.shape[1]
    t_lo = float(lauf.ank[:, warm].max())
    t_hi = float(lauf.ank[:, Z - 1].min())
    a, w, e = lauf.ank.ravel(), lauf.wait.ravel(), lauf.ende.ravel()
    ordnung = np.lexsort((np.arange(a.size), a))
    a, w, e = a[ordnung], w[ordnung], e[ordnung]
    keep = (a >= t_lo) & (a <= t_hi)
    return a[keep], w[keep], (e - a - w)[keep], t_lo


def welt_flotte(V: int, c: int, rho0: float, kt: int, ks: int, seed: int, zyklen: int = 360, warm: int = 30) -> tuple[float, float]:
    """Welt Flotte: (mittlere Wartezeit, Durchsatz) eines Laufs im Zeitfenster."""
    tm = tour_mittel_aus_last(V, c, rho0)
    w, d, _ = fenster_auswertung(simuliere(ziehe_flotte(V, tm, kt, ks, zyklen, seed), c), warm)
    return w, d


# --- Quellen und Modelle ----------------------------------------------------------------------------------------------------------------

def takt(m: int, rho: float, c: int) -> float:
    """Abstand zweier Fahrplanzeiten; m Fahrzeuge je Fahrplanzeit ergeben im Mittel die Rate λ = ρ · c."""
    return m / (rho * c)


def quelle_poisson(rate: float, n: int, seed: int) -> np.ndarray:
    return np.cumsum(expon(seed, Z_ANKUNFT, n, 1.0 / rate))


def quelle_fahrplan(m: int, d_takte: float, rho: float, c: int, n: int, seed: int) -> np.ndarray:
    """Fahrplan mit Pulkgröße m (m Fahrzeuge je Fahrplanzeit, erste nach einem Takt) und exponentieller Verspätung mit Mittel d Takte je Fahrzeug; aufsteigend sortiert."""
    if m < 1:
        raise ValueError("m muss mindestens 1 sein")
    t = takt(m, rho, c)
    plan = (np.arange(n) // m) * t + t
    if d_takte <= 0:
        return plan
    return np.sort(plan + expon(seed, Z_VERSPAET, n, d_takte * t))


def _mittel(a: np.ndarray, seed: int, c: int, ks: int, warm: int) -> float:
    return float(knoten(a, bedienzeiten(seed, len(a), ks), c)[warm:].mean())


def modell_poisson(rate: float, c: int, ks: int, seed: int, n: int = 6000, warm: int = 300) -> float:
    """Mittlere Wartezeit im offenen Modell mit Poisson-Ankünften der Rate `rate` (je Bedienzeit); die ersten `warm` Ankünfte zählen nicht."""
    if rate >= c:
        raise ValueError(f"Rate {rate} ≥ c = {c}: das offene Modell ist instabil, die Wartezeit unendlich")
    if not 0 <= warm < n:
        raise ValueError(f"warm = {warm} passt nicht zu n = {n}")
    return _mittel(quelle_poisson(rate, n, seed), seed, c, ks, warm)


def welt_fahrplan(m: int, d_takte: float, rho: float, c: int, ks: int, seed: int, n: int = 6000, warm: int = 300) -> float:
    """Mittlere Wartezeit der Fahrplan-Welt (Pulk m, Verspätung d Takte); d = 0 ist der pünktliche Pulk-Fahrplan, m = 1 und d = 0 der Einzelfahrplan."""
    if not 0 <= warm < n:
        raise ValueError(f"warm = {warm} passt nicht zu n = {n}")
    return _mittel(quelle_fahrplan(m, d_takte, rho, c, n, seed), seed, c, ks, warm)


def engset(V: int, tour_mittel: float, c: int, mu: float = 1.0) -> tuple[float, float]:
    """Exakte Lösung des geschlossenen M/M/c//V als Geburts-Sterbe-Kette: V Fahrzeuge, exponentielle Tour mit Mittel `tour_mittel`, exponentielle Bedienzeit mit Rate mu,
    c Bediener. Gibt (mittlere Wartezeit, Durchsatz) zurück."""
    g = 1.0 / tour_mittel
    p = [1.0]
    for n in range(V):
        p.append(p[-1] * (V - n) * g / (min(n + 1, c) * mu))
    s = sum(p)
    p = [x / s for x in p]
    L = sum(n * x for n, x in enumerate(p))
    durchsatz = sum((V - n) * g * x for n, x in enumerate(p))
    return L / durchsatz - 1.0 / mu, durchsatz


def erlang_c_wq(c: int, rho: float) -> float:
    """Mittlere Wartezeit im M/M/c (Bedienzeit-Mittel 1), Last rho je Bediener (Erlang C)."""
    if not 0 < rho < 1:
        raise ValueError("rho muss in (0, 1) liegen")
    a = rho * c
    term, s = 1.0, 1.0
    for j in range(1, c):
        term *= a / j
        s += term
    top = term * a / c / (1.0 - rho)          # a^c / c! / (1 − ρ)
    return top / (s + top) / (c * (1.0 - rho))
