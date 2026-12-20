"""Diagramme (Plotly): Wartezeit je Modell neben der Welt, Verhältnis offen/Flotte über v, Stufenkarte des Fahrplans, Prüfinstanzen der Regel."""

import numpy as np
import plotly.graph_objects as go

import qwk_constants as C
import qwk_regel as R

FARBE_STUFE = ["#8c8c8c", "#2F6B65", "#4c78a8", "#c0504d"]
NAME_STUFE = [R.POISSON, R.EINZEL, R.PULK, R.PULK_VERSP]


def build_balken(lv: dict, empfohlen: str) -> go.Figure:
    """Mittlere Wartezeit der Welt (Linie mit Band ± 25 %) und je Modell ein Balken; das empfohlene Modell ist umrandet."""
    w = lv["welt"][0]
    namen = list(lv["modelle"])
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=namen, y=[lv["modelle"][n]["mittel"] for n in namen],
        error_y=dict(type="data", array=[lv["modelle"][n]["se"] for n in namen], visible=True),
        marker=dict(color=[C.COLOR_EMPFOHLEN if lv["modelle"][n]["reicht"] else C.COLOR_FALSCH for n in namen],
                    line=dict(color=["black" if n == empfohlen else "rgba(0,0,0,0)" for n in namen], width=3)),
        hovertemplate="%{x}: %{y:.2f} Bedienzeiten<extra></extra>", name="Modell"))
    fig.add_hrect(y0=w * (1 - C.TOL), y1=w * (1 + C.TOL), fillcolor=C.COLOR_WELT, opacity=0.15, line_width=0)
    fig.add_hline(y=w, line=dict(color=C.COLOR_WELT, width=2), annotation_text=f"Welt: {w:.2f}", annotation_position="top left")
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=30, b=10), yaxis_title="mittlere Wartezeit (Bedienzeiten)", showlegend=False)
    return fig


def build_flotte_kurve(tab: dict, c: int, rho0: float, v_live: float | None = None) -> go.Figure:
    """Verhältnis offen/Flotte über v bei c und ρ0, interpoliert aus der Tabelle (Linie) mit den gemessenen Punkten; die Schwelle 1 + TOL als gestrichelte Linie."""
    vs = np.geomspace(2, 32, 61)
    q = [R.verhaeltnis_flotte(tab, c, rho0, float(v))[0] for v in vs]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=vs, y=q, mode="lines", name="interpoliert", line=dict(color=C.COLOR_EMPFOHLEN)))
    t = tab["flotte"]
    xs = t["v"]
    ys = [R.verhaeltnis_flotte(tab, c, rho0, float(v))[0] for v in xs]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers", name="gemessene Raster (interpoliert in c, ρ0)", marker=dict(color=C.COLOR_EMPFOHLEN, size=9)))
    fig.add_hline(y=1 + C.TOL, line=dict(color=C.COLOR_FALSCH, dash="dash"), annotation_text="25 %: darunter reicht Poisson", annotation_position="top right")
    if v_live is not None:
        fig.add_vline(x=min(max(v_live, 2), 32), line=dict(color=C.COLOR_WELT, width=2))
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=30, b=10), xaxis=dict(title="Fahrzeuge je Bediener v", type="log", tickvals=list(xs), ticktext=[str(x) for x in xs]),
                      yaxis_title="Wartezeit offen / Flotte", legend=dict(orientation="h", y=-0.3))
    return fig


def build_stufenkarte(karte: dict, m_live: int | None, d_live: float | None) -> go.Figure:
    """Welche Stufe reicht bei welchem Pulk m und welcher Verspätung d (Takte)? Eine Farbe je Stufe; der gewählte Fall ist markiert."""
    fig = go.Figure()
    fig.add_trace(go.Heatmap(x=karte["m"], y=karte["d"], z=karte["stufe"], zmin=0, zmax=3, showscale=False,
                             colorscale=[[0, FARBE_STUFE[0]], [0.25, FARBE_STUFE[0]], [0.2501, FARBE_STUFE[1]], [0.5, FARBE_STUFE[1]], [0.5001, FARBE_STUFE[2]], [0.75, FARBE_STUFE[2]],
                                         [0.7501, FARBE_STUFE[3]], [1, FARBE_STUFE[3]]],
                             customdata=[[NAME_STUFE[int(z)] for z in zeile] for zeile in karte["stufe"]], hovertemplate="m = %{x}, d = %{y} Takte<br>%{customdata}<extra></extra>"))
    for i, n in enumerate(NAME_STUFE):   # Legende
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=12, color=FARBE_STUFE[i], symbol="square"), name=n))
    if m_live is not None and d_live is not None:
        fig.add_trace(go.Scatter(x=[m_live], y=[d_live], mode="markers", marker=dict(size=14, color="white", line=dict(color="black", width=3)), name="gewählt", hoverinfo="skip"))
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=30, b=10), xaxis_title="Pulkgröße m", yaxis_title="Verspätung d (Takte)", legend=dict(orientation="h", y=-0.28))
    return fig


def build_pruefung(zeilen: list[dict], art: str) -> go.Figure:
    """Die Prüfinstanzen einer Weltart: Abstand von Poisson zur Welt (Prozent) über v (Flotte) bzw. m (Fahrplan); Farbe = Aussage der Regel."""
    fig = go.Figure()
    sel = [r for r in zeilen if r["art"] == art]
    x_key = "v" if art == "Flotte" else "m"
    for reicht, farbe, name in ((True, C.COLOR_EMPFOHLEN, "Regel: Poisson reicht"), (False, C.COLOR_FALSCH, "Regel: Poisson reicht nicht")):
        pts = [r for r in sel if r["poisson_reicht_regel"] == reicht]
        fig.add_trace(go.Scatter(x=[r[x_key] for r in pts], y=[100 * min(r["abstand_poisson"], 5.0) for r in pts], mode="markers", name=name, marker=dict(color=farbe, size=8),
                                 text=[f"Instanz {r['i']}: ρ = {r['rho']:.2f}, c = {r['c']}" for r in pts], hovertemplate="%{text}<br>Abstand %{y:.0f} %<extra></extra>"))
    fig.add_hline(y=100 * C.TOL, line=dict(color="black", dash="dash"), annotation_text="25 %", annotation_position="top left")
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=30, b=10), xaxis=dict(title="Fahrzeuge je Bediener v" if art == "Flotte" else "Pulkgröße m", type="log" if art == "Flotte" else "linear"),
                      yaxis_title="Abstand von Poisson zur Welt (%, bei 500 % gekappt)", legend=dict(orientation="h", y=-0.3))
    return fig
