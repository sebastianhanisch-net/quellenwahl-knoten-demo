"""Zweitsimulation: der FIFO-Knoten als Ereignisliste mit Schlange und Bedienerzähler (anderer Rechenweg als die Freizeit-Heap im Kern)."""


def knoten_ereignisse(ankuenfte, bedienzeiten, c):
    """Wartezeiten, berechnet mit einer Ereignisliste: Ankunfts- und Abgangsereignisse in Zeitreihenfolge (bei gleicher Zeit zuerst Abgang), eine FIFO-Schlange, c Bediener."""
    n = len(ankuenfte)
    ereignisse = sorted([(a, 1, i) for i, a in enumerate(ankuenfte)])      # (Zeit, Art 1 = Ankunft, Nummer)
    beginn = [None] * n
    schlange, frei = [], c
    abgaenge = []                                                          # Liste von (Zeit, 0, Nummer)
    while ereignisse or abgaenge:
        if abgaenge and (not ereignisse or min(abgaenge) <= ereignisse[0]):
            abgaenge.sort()
            zeit, _, _ = abgaenge.pop(0)
            frei += 1
        else:
            zeit, _, i = ereignisse.pop(0)
            schlange.append(i)
        while frei > 0 and schlange:
            j = schlange.pop(0)
            beginn[j] = zeit
            frei -= 1
            abgaenge.append((zeit + bedienzeiten[j], 0, j))
    return [beginn[i] - ankuenfte[i] for i in range(n)]
