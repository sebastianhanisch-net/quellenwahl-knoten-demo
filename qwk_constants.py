"""Konstanten: Regler-Grenzen, feste Annahmen, Messaufbau, Farben und Presets.

ALLE Anlagenwerte (Bedienerzahl, Fahrzeugzahl, Tourdauern, Streuungen, Last, Pulk, Verspätung) sind angenommen, nichts ist an einer Anlage gemessen: Die Demo zeigt,
welches Modell der Ankünfte für welchen Verkehr reicht, nicht, wie viel das an einem Standort kostet. Zeiten sind in mittleren Bedienzeiten angegeben."""

ARTEN = ("Flotte", "Fahrplan", "Zufall")
DEFAULT_ART = "Flotte"

# Regler
C_MIN, C_MAX, DEFAULT_C = 1, 4, 2
RHO_MIN, RHO_MAX, DEFAULT_RHO = 0.5, 0.95, 0.9          # Last je Bediener (bei der Flotte: nominal, also ohne Warten)
V_MIN, V_MAX, DEFAULT_V = 2, 32, 12                     # Fahrzeuge je Bediener v = V / c (gemessen: 2 bis 32); die Flotte hat V = v · c Fahrzeuge
KT_CHOICES, DEFAULT_KT = (1, 2, 4, 16, 64), 4           # Streuung der Tour: Erlang-k
KS_CHOICES, DEFAULT_KS = (1, 2, 4, 16), 2               # Streuung der Bedienzeit: Erlang-k
M_MIN, M_MAX, DEFAULT_M = 1, 16, 4                      # Pulkgröße des Fahrplans
D_MIN, D_MAX, DEFAULT_D, D_STEP = 0.0, 2.0, 0.0, 0.25  # Verspätung in Takten
MIN_MIN, MIN_MAX, DEFAULT_MIN = 1, 30, 10               # Bedienzeit in Minuten, nur für die Umrechnung der Anzeige
SEED_MAX, DEFAULT_SEED = 999999, 20000           # außerhalb aller Tabellen- und Prüf-Seeds (14400 bis 16299): die Nachprobe ist damit ein neuer Lauf

# Entscheidungsregel (vor der Messung festgelegt, tools/HYPOTHESEN.md)
TOL = 0.25                      # „Modell reicht“: Abstand zur Welt höchstens 25 %
W_UNTER = 0.05                  # Nenner des Abstands mindestens 0,05 Bedienzeiten
KT_GEMESSEN, KS_GEMESSEN = 4, 2
C_FAHRPLAN_GEMESSEN = 2

# Messaufbau
N_ANK, WARM = 6000, 300         # Ankünfte je Lauf der Fahrplan- und Zufall-Welt, Einschwingen
ZYKLEN, WARM_FLOTTE = 360, 30   # Zyklen je Fahrzeug der Flotte, Einschwingen
TABELLE_SEEDS = tuple(range(14400, 14440))   # 40 Seeds der Tabellen der Regel
PRUEF_SEEDS = tuple(range(14500, 14700))     # eine Instanz je Seed (200 Prüfinstanzen)
WAHRHEIT_SEEDS = 8                           # Seeds, über die die Wahrheit einer Prüfinstanz gemittelt wird (14700 + 8 i, …)
WAHRHEIT_BASIS = 14700
LIVE_ANZAHL = 6                              # Seeds der Live-Läufe der App (Seed, Seed + 1, …)
FLOTTE_C = (1, 2, 4)
FLOTTE_RHO0 = (0.6, 0.7, 0.8, 0.9)
FLOTTE_V = (2, 4, 8, 16, 32)
FAHRPLAN_RHO = (0.5, 0.6, 0.7, 0.8, 0.9)
FAHRPLAN_M = (1, 2, 4, 8, 16)
FAHRPLAN_D = (0.0, 0.25, 0.5, 1.0, 2.0)
KT_VERGLEICH = (2, 4, 16)                    # Q2: Tourstreuung bei c = 2, ρ0 = 0,9, v = 8

# Farben
COLOR_WELT = "#2F6B65"
COLOR_EMPFOHLEN = "#4c78a8"
COLOR_POISSON = "#8c8c8c"
COLOR_FALSCH = "#c0504d"

PRESETS = {
    "Standardfall (Voreinstellung)": {},
    "Kleine Flotte: Poisson wäre falsch": {"art": "Flotte", "v": 3},
    "Große Flotte: Poisson reicht": {"art": "Flotte", "v": 32, "c": 4, "rho": 0.7},
    "Fahrplan mit Pulk 8 bei Last 60 %": {"art": "Fahrplan", "m": 8, "rho": 0.6},
    "Verspätung verwischt den Pulk": {"art": "Fahrplan", "m": 8, "rho": 0.6, "d": 2.0},
    "Pulk 8 bei Last 80 % mit Verspätung": {"art": "Fahrplan", "m": 8, "rho": 0.8, "d": 2.0},
    "Kein Muster": {"art": "Zufall"},
}
# Welche Empfehlung jedes Preset zeigt (tests/test_presets.py prüft das gegen die Regel): "Poisson" oder der Name des Modells.
PRESET_ERWARTET = {
    "Standardfall (Voreinstellung)": "Flotte",
    "Kleine Flotte: Poisson wäre falsch": "Flotte",
    "Große Flotte: Poisson reicht": "Poisson",
    "Fahrplan mit Pulk 8 bei Last 60 %": "Pulk-Fahrplan (pünktlich)",
    "Verspätung verwischt den Pulk": "Poisson",
    "Pulk 8 bei Last 80 % mit Verspätung": "Pulk-Fahrplan mit Verspätung",
    "Kein Muster": "Poisson",
}
PRESET_HELP = {
    "Standardfall (Voreinstellung)": "12 Fahrzeuge je Bediener (24 Fahrzeuge für 2 Bediener), Tour mit Erlang-4-Streuung, nominale Last 90 %: Das offene Poisson-Modell (mit dem Durchsatz der Flotte als Rate) überschätzt die Wartezeit der Flotte um mehr als 25 %, die Regel empfiehlt die Flotte.",
    "Kleine Flotte: Poisson wäre falsch": "Drei Fahrzeuge je Bediener (sechs für zwei Bediener): Wer wartet, fehlt sofort als nächste Ankunft; die Rückkopplung macht das offene Modell unbrauchbar, die Regel empfiehlt die Flotte.",
    "Große Flotte: Poisson reicht": "32 Fahrzeuge je Bediener (128 für vier Bediener) bei nomineller Last 70 %: Die Rückkopplung ist so schwach, dass das einfache offene Modell innerhalb von 25 % liegt, wenn seine Rate der tatsächliche Durchsatz ist.",
    "Fahrplan mit Pulk 8 bei Last 60 %": "Acht Fahrzeuge zugleich je Fahrplanzeit, pünktlich, Last 60 %: Der Fahrplan wartet viel länger als der Zufall, Poisson und Einzelfahrplan reichen nicht; es braucht den pünktlichen Pulk-Fahrplan selbst.",
    "Verspätung verwischt den Pulk": "Derselbe Fahrplan, aber jedes Fahrzeug im Mittel 2 Takte verspätet: Die Verspätung löst den Pulk auf, und das einfache Poisson-Modell liegt wieder innerhalb von 25 %.",
    "Pulk 8 bei Last 80 % mit Verspätung": "Bei Last 80 % und 2 Takten Verspätung reicht Poisson nicht, und die einfacheren Fahrpläne auch nicht: Es braucht den Pulk-Fahrplan mit Verspätung.",
    "Kein Muster": "Keine Flotte, kein Fahrplan: Ankünfte ohne erkennbares Muster; Poisson ist das Modell.",
}
