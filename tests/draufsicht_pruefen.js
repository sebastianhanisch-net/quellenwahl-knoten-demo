/* Prüft das Skript der Draufsicht ohne Browser:  node draufsicht_pruefen.js seite.html
   1. Auswertung je Szene zu jedem Tick gegen eine unabhängige Zählung aus den Rohfeldern der Fahrzeuge, Zeichnen gegen einen Ersatz-Zeichenkontext (nur endliche Zahlen).
   2. Bedienung: das Skript der Seite läuft gegen ein nachgebautes document/window (Abspielen, Einzelschritt, Neustart, Tempo, Regler, Tastatur, reduzierte Bewegung). */
"use strict";
var fs = require("fs");
var vm = require("vm");

var html = fs.readFileSync(process.argv[2], "utf-8");
function block(id) {
  var m = html.match(new RegExp('<script id="' + id + '"[^>]*>([\\s\\S]*?)</script>'));
  if (!m) { throw new Error("Block " + id + " fehlt"); }
  return m[1];
}
var fehler = [], pruefungen = 0;
function fordere(ok, text) { pruefungen++; if (!ok && fehler.length < 12) { fehler.push(text); } }

var texte = [], gezeichnet = { kreise: 0, striche: 0 };
function kontext() {
  var z = {};
  ["save", "restore", "beginPath", "closePath", "rect", "clip", "moveTo", "lineTo", "arc", "stroke", "fill", "fillRect", "strokeRect", "setLineDash", "setTransform", "translate", "rotate"].forEach(function (n) {
    z[n] = function () {
      for (var i = 0; i < arguments.length; i++) {
        var a = arguments[i];
        if (typeof a === "number") { fordere(isFinite(a), n + " bekommt " + a); }
      }
      if (n === "arc") { gezeichnet.kreise++; }
      if (n === "stroke") { gezeichnet.striche++; }
    };
  });
  z.fillText = function (t, x, y) { texte.push(String(t)); fordere(isFinite(x) && isFinite(y), "fillText " + t + " " + x + " " + y); };
  z.measureText = function (t) { return { width: 6 * String(t).length }; };
  return z;
}

var daten = JSON.parse(block("daten"));
var modul = { exports: {} };
vm.runInNewContext(block("kern"), { module: modul, Math: Math, parseInt: parseInt, String: String });
var Kern = modul.exports;

function zaehle(sz, tk) {
  /* unabhängige Zählung aus den Rohfeldern */
  var z = { ank: 0, gest: 0, abg: 0, warte: 0, schlange: 0, belegt: 0 };
  sz.fahrzeuge.forEach(function (f) {
    if (f.an >= sz.von && f.an <= tk) { z.ank++; }
    if (f.st !== null && f.st >= sz.von && f.st <= tk) { z.gest++; z.warte += f.st - f.an; }
    if (f.en !== null && f.en >= sz.von && f.en <= tk) { z.abg++; }
    if (f.an <= tk && (f.st === null || f.st > tk)) { z.schlange++; }
    if (f.st !== null && f.st <= tk && (f.en === null || f.en > tk)) { z.belegt++; }
  });
  return z;
}

daten.felder.forEach(function (feld) {
  var sz0 = feld.szene, kopf = sz0.kopf, dauer = sz0.bis - sz0.von, t0 = sz0.von - 1, s, i;
  var sz = Kern.vorbereiten(sz0);
  fordere(sz0.schlange.length === dauer + 1 && sz0.belegt.length === dauer + 1, "Länge der Verläufe");
  for (s = 0; s <= dauer; s++) {
    var tk = t0 + s, z = Kern.auswerten(sz, tk), r = zaehle(sz0, tk);
    fordere(z.zaehler.angekommen === r.ank && z.zaehler.gestartet === r.gest && z.zaehler.abgefertigt === r.abg && z.zaehler.warteTicks === r.warte,
      "Zähler bei s=" + s + ": " + JSON.stringify(z.zaehler) + " gegen " + JSON.stringify(r));
    fordere(z.jetzt.schlange === r.schlange && z.jetzt.belegt === r.belegt, "Schlange/Belegung bei s=" + s);
    fordere(z.jetzt.schlange === sz0.schlange[s] && z.jetzt.belegt === sz0.belegt[s], "Verlauf der Szene bei s=" + s);
    fordere(z.jetzt.belegt <= kopf.c, "mehr belegt als Bediener bei s=" + s);
    fordere(z.jetzt.wartende.length === z.jetzt.schlange && z.jetzt.bedient.length === z.jetzt.belegt, "Listen bei s=" + s);
    var bedGesehen = {};
    z.jetzt.bedient.forEach(function (b) {
      fordere(b.bed >= 0 && b.bed < kopf.c && !bedGesehen[b.bed], "Bediener doppelt belegt bei s=" + s);
      bedGesehen[b.bed] = true;
      fordere(b.anteil > 0 && b.anteil <= 1.0000001, "Fortschritt außerhalb (0, 1] bei s=" + s + ": " + b.anteil);
    });
    z.jetzt.wartende.forEach(function (w) { fordere(w.seit >= 0, "negative Wartezeit"); });
  }
  var ende = Kern.auswerten(sz, sz.bis - 1);
  fordere(ende.zaehler.angekommen === sz0.summe.angekommen && ende.zaehler.gestartet === sz0.summe.gestartet && ende.zaehler.abgefertigt === sz0.summe.abgefertigt &&
    ende.zaehler.warteTicks === sz0.summe.warte_ticks, "Zähler am Ende gegen summe: " + JSON.stringify(ende.zaehler) + " " + JSON.stringify(sz0.summe));
  fordere(ende.jetzt.schlange === sz0.ende.schlange && ende.jetzt.belegt === sz0.ende.belegt, "Stand am Ende gegen ende");
  var mx = 0;
  sz0.schlange.slice(1).forEach(function (v) { mx = Math.max(mx, v); });
  fordere(mx === sz0.summe.schlange_max, "schlange_max");
  var anfang = Kern.auswerten(sz, t0);
  fordere(anfang.zaehler.angekommen === 0 && anfang.zaehler.gestartet === 0 && anfang.zaehler.abgefertigt === 0, "Anfangsstand hat Zähler 0");
  // Zeichnen: Zwischenstände, drei Breiten, hell und dunkel
  for (i = 0; i <= 24; i++) {
    var t = t0 + Math.floor(dauer * i / 24);
    var zz = Kern.auswerten(sz, t);
    [300, 560, 900].forEach(function (w) {
      [false, true].forEach(function (dunkel) {
        texte = [];
        Kern.zeichneFeld(kontext(), w, Kern.hoehe(w), sz, zz, Kern.palette(dunkel));
        fordere(texte.some(function (x) { return /^Warteschlange: \d+$/.test(x); }), "Warteschlange beschriftet");
        fordere(texte.filter(function (x) { return /^Bediener \d+$/.test(x); }).length === kopf.c, "Bedienerbeschriftungen");
        fordere(texte.indexOf("Quelle") >= 0, "Quelle beschriftet");
      });
    });
  }
  ["kurz", "lang", "neu", "belegt", "frei", "quelle", "verlauf"].forEach(function (art) { Kern.symbol(kontext(), art, 44, 30, Kern.palette(false)); });
  fordere(gezeichnet.kreise > 0 && gezeichnet.striche > 0, "es wurde gezeichnet");
  var text = Kern.beschreibung(sz, Kern.auswerten(sz, t0 + 5));
  fordere(text.indexOf(kopf.c + " Bedienern belegt") > 0 && text.indexOf("Schlange") > 0, "Text für Screenreader: " + text);
  fordere(Kern.wartefarbe(Kern.palette(false), 0) !== Kern.wartefarbe(Kern.palette(false), 10 * Kern.WARTE_VOLL), "Wartefarbe ändert sich");
});

// Bedienung
function element(tag) {
  var e = { tagName: String(tag).toUpperCase(), children: [], attrs: {}, listeners: {}, style: {}, value: "", max: "", open: false, textContent: "", clientWidth: 560 };
  e.appendChild = function (c) { e.children.push(c); return c; };
  e.setAttribute = function (k, v) { e.attrs[k] = String(v); };
  e.getAttribute = function (k) { return e.attrs[k]; };
  e.addEventListener = function (n, f) { (e.listeners[n] = e.listeners[n] || []).push(f); };
  e.classList = { add: function () {} };
  e.getContext = kontext;
  e.querySelectorAll = function (name) {
    var aus = [];
    (function suche(k) { k.children.forEach(function (c) { if (c.tagName === name.toUpperCase()) { aus.push(c); } suche(c); }); })(e);
    return aus;
  };
  return e;
}
function bedienung(reduziert) {
  var ids = {};
  ["b-anfang", "b-zurueck", "b-spiel", "b-vor", "regler", "zeit-text", "felder", "legende", "legendenkasten", "sr-text", "daten"].forEach(function (id) {
    ids[id] = element(id === "daten" ? "script" : "div");
  });
  ids.tempo = element("select");
  ["2", "5", "10", "20", "40"].forEach(function (v) { var o = element("option"); o.value = v; ids.tempo.appendChild(o); });
  ids.tempo.value = "10";
  ids.daten.textContent = block("daten");
  var rahmen = null;
  var dokument = element("document");
  dokument.getElementById = function (id) { return ids[id]; };
  dokument.createElement = element;
  dokument.documentElement = element("html");
  var fenster = { requestAnimationFrame: function (f) { rahmen = f; }, addEventListener: function () {}, devicePixelRatio: 1 };
  if (reduziert !== undefined) { fenster.matchMedia = function () { return { matches: reduziert }; }; }
  vm.runInNewContext(block("ui"), { document: dokument, window: fenster, Kern: Kern, Math: Math, JSON: JSON, Date: Date, Number: Number, String: String, Object: Object });
  var jetzt = 0;
  return {
    ids: ids, dokument: dokument,
    klick: function (id) { ids[id].listeners.click.forEach(function (f) { f(); }); },
    bild: function (ms) { jetzt += ms; var f = rahmen; rahmen = null; f(jetzt); },
    taste: function (key, extra) {
      var ev = { key: key, code: key === " " ? "Space" : key, target: { tagName: "BODY" }, shiftKey: false, ctrlKey: false, metaKey: false, altKey: false, verhindert: false, preventDefault: function () { this.verhindert = true; } };
      Object.keys(extra || {}).forEach(function (k) { ev[k] = extra[k]; });
      (dokument.listeners.keydown || []).forEach(function (f) { f(ev); });
      return ev;
    }
  };
}
var dauer = Math.min.apply(null, daten.felder.map(function (f) { return f.szene.bis - f.szene.von; }));

[undefined, false, true].forEach(function (reduziert) {
  var u = bedienung(reduziert), ids = u.ids, name = "Bedienung (reduziert=" + reduziert + ")";
  u.bild(16);
  fordere(ids.felder.children.length === daten.felder.length, name + ": Felderzahl");
  fordere(ids.regler.max === String(dauer), name + ": Reglerende " + ids.regler.max);
  fordere(ids["zeit-text"].textContent === "Anfang", name + ": Startzeit " + ids["zeit-text"].textContent);
  fordere(ids.tempo.value === (reduziert ? "2" : "10"), name + ": Starttempo " + ids.tempo.value);
  fordere(ids["b-spiel"].textContent === "Abspielen", name + ": nichts startet von selbst");
  var tempo = reduziert ? 2 : 10;
  u.klick("b-spiel"); u.bild(16);
  fordere(ids["b-spiel"].textContent === "Pause", name + ": Knopf zeigt Pause");
  for (var i = 0; i < 50; i++) { u.bild(100); }                    // 5 s Echtzeit
  var lauf = Number(ids.regler.value);
  fordere(lauf >= 5 * tempo - 1 && lauf <= 5 * tempo + 1, name + ": nach 5 s Wiedergabe steht der Regler bei " + lauf);
  fordere(/^Tick \d+ von \d+ \(\d+,\d Bedienzeiten\)$/.test(ids["zeit-text"].textContent), name + ": Zeittext " + ids["zeit-text"].textContent);
  u.klick("b-spiel"); u.bild(16);
  fordere(ids["b-spiel"].textContent === "Abspielen", name + ": Knopf zeigt Abspielen");
  var s = Number(ids.regler.value);
  fordere(Math.abs(s - lauf) <= 1, name + ": Pause hält bei einem ganzen Tick (" + lauf + " nach " + s + ")");
  u.klick("b-vor"); u.bild(16);
  fordere(Number(ids.regler.value) === s + 1, name + ": +1 Tick (" + s + " nach " + ids.regler.value + ")");
  u.klick("b-zurueck"); u.klick("b-zurueck"); u.bild(16);
  fordere(Number(ids.regler.value) === s - 1, name + ": -1 Tick");
  u.klick("b-anfang"); u.bild(16);
  fordere(Number(ids.regler.value) === 0 && ids["zeit-text"].textContent === "Anfang", name + ": Neustart");
  u.klick("b-zurueck"); u.bild(16);
  fordere(Number(ids.regler.value) === 0, name + ": nicht vor den Anfang");
  ids.regler.value = String(dauer); ids.regler.listeners.input.forEach(function (f) { f(); }); u.bild(16);
  fordere(/^Tick \d+ von \d+/.test(ids["zeit-text"].textContent) && Number(ids.regler.value) === dauer, name + ": Regler ans Ende");
  u.klick("b-vor"); u.bild(16);
  fordere(Number(ids.regler.value) === dauer, name + ": nicht über das Ende");
  u.klick("b-spiel"); u.bild(16); u.bild(100);
  fordere(Number(ids.regler.value) < 10, name + ": Abspielen am Ende beginnt von vorn: " + ids.regler.value);
  u.klick("b-spiel"); u.bild(16);
  // Tastatur
  var ev = u.taste(" "); u.bild(16);
  fordere(ev.verhindert && ids["b-spiel"].textContent === "Pause", name + ": Leertaste startet");
  u.taste(" "); u.bild(16);
  fordere(ids["b-spiel"].textContent === "Abspielen", name + ": Leertaste stoppt");
  u.taste("Home"); u.bild(16);
  u.taste("ArrowRight"); u.bild(16);
  fordere(Number(ids.regler.value) === 1, name + ": Pfeil rechts");
  u.taste("ArrowRight", { shiftKey: true }); u.bild(16);
  fordere(Number(ids.regler.value) === 11, name + ": Umschalt + Pfeil rechts");
  u.taste("ArrowLeft"); u.bild(16);
  fordere(Number(ids.regler.value) === 10, name + ": Pfeil links");
  u.taste("End"); u.bild(16);
  fordere(Number(ids.regler.value) === dauer, name + ": Ende");
  u.taste("Home"); u.bild(16);
  fordere(Number(ids.regler.value) === 0, name + ": Pos1");
  var vorher = ids.tempo.value; u.taste("+"); u.bild(16);
  fordere(Number(ids.tempo.value) > Number(vorher) || vorher === "40", name + ": Plus erhöht das Tempo");
  u.taste("-"); u.taste("-"); u.taste("-"); u.taste("-"); u.taste("-"); u.bild(16);
  fordere(ids.tempo.value === "2", name + ": Minus senkt das Tempo bis 2 Ticks/s");
  var knopf = u.taste(" ", { target: { tagName: "BUTTON" } });
  fordere(!knopf.verhindert, name + ": Leertaste auf einem Knopf wird nicht abgefangen");
  var strg = u.taste(" ", { ctrlKey: true });
  fordere(!strg.verhindert, name + ": Strg + Leertaste wird nicht abgefangen");
  u.taste("ArrowRight"); u.bild(16);
  fordere(/Schlange/.test(ids["sr-text"].textContent) && /Bedienern belegt/.test(ids["sr-text"].textContent), name + ": Text für Screenreader: " + ids["sr-text"].textContent);
  ids.legendenkasten.open = true; ids.legendenkasten.listeners.toggle.forEach(function (f) { f(); });
});

console.log("Prüfungen: " + pruefungen + ", Fehler: " + fehler.length);
fehler.forEach(function (f) { console.log("  " + f); });
process.exit(fehler.length ? 1 : 0);
