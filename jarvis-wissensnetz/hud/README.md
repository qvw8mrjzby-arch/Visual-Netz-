# Jarvis-HUD: Reiter „Brain-Kern“ (datenkreis.html)

`datenkreis.html` ist ein fertiger Reiter fürs HUD: eine 3D-Kugel aus Punkten, die man mit Maus oder Finger dreht. Links die Datenquellen als Karten (Zähler heute + Verlauf), rechts die Ausgänge (Jarvis, Edge Lab, Gehirn).
Datenpakete laufen aus den Quellen in die Kugel, ziehen durch den Kern, sammeln sich am rechten Rand und gehen an die Ausgänge.

- **Drehen:** ziehen · **Zoom:** Mausrad · **zurücksetzen:** Doppelklick
- **Farbe:** oben rechts Gold, Rot oder eigene Farbe (wird gemerkt)
- **Takt:** kommt aus `system/status.json` (alles ok = dichter Strom, Fehler = langsam)

## Einbauen (am PC, einmal)

1. Im Repo-Ordner `git pull`.
2. Im HUD einen Reiter anlegen, der die Datei lädt:

```html
<button onclick="zeigeTab('datenkreis')">Datenkreis</button>
<section id="datenkreis" class="tab">
  <iframe src="/hud/datenkreis.html" style="width:100%;height:100%;border:0;background:#05070b"></iframe>
</section>
```

Liefert der HUD-Server (127.0.0.1:8650) Dateien aus einem Ordner aus, diesen Ordner `hud/` dorthin kopieren
oder verlinken. Ohne Server geht auch `file:///…/jarvis-wissensnetz/hud/datenkreis.html`.

## Datenschub: wenn wirklich Daten fließen

Kommen neue Daten an, schießen auf einmal viele Punkte aus genau dieser Quelle in die Kugel: Die Karte leuchtet auf, zeigt „+18“, die Leitung wird heller, oben erscheint „NEUE DATEN · …“. Auslöser:

1. **Systemzentrale:** Alle 2 Minuten wird `status.json` gelesen. Hat eine Quelle (Kursarchiv, News, Kalender …) einen neueren Zeitstempel als beim letzten Mal, gibt es einen Schub.
2. **Edge Lab → HUD:** Liefert der HUD-Server `tools/edgelab-daten.json` aus (oder eine andere Datei per `datenkreis.html?feed=/pfad.json`), schaut der Reiter alle 15 s nach. Ändert sich die Datei, weil das Edge Lab einen neuen Stand geschickt hat, gibt es einen Schub zu Jarvis.
3. **Direkt aus dem HUD**, z. B. wenn Jarvis etwas lädt oder speichert, von jeder HUD-Seite aus:

```js
new BroadcastChannel('jarvis-daten').postMessage({ typ: 'daten', quelle: 'edgelab-push', anzahl: 20, ziel: 'jarvis' });
// quelle: Kartenname oder id (z. B. 'News'), ziel: 'jarvis' | 'edgelab' | 'gehirn', text: eigener Hinweis
```

Zum Ausprobieren in der Konsole des Reiters: `schub('News', 25)`.

Weitere Nachrichten an das iframe:

```js
const dk = document.querySelector('#datenkreis iframe').contentWindow;
dk.postMessage({ typ: 'puls', anzahl: 3, ziel: 'jarvis' }, '*'); // ein paar große Pakete
dk.postMessage({ typ: 'farbe', rgb: '255,64,72' }, '*');      // Farbe von außen setzen (Rot)
```

Der Reiter liest nur, er sendet nichts nach außen.
