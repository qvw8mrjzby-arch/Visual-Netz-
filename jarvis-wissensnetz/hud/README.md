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

## Daten aus dem HUD hineinschicken (optional)

```js
const dk = document.querySelector('#datenkreis iframe').contentWindow;
dk.postMessage({ typ: 'puls', anzahl: 3 }, '*');        // z. B. wenn Jarvis antwortet
dk.postMessage({ typ: 'farbe', rgb: '255,64,72' }, '*'); // Farbe von außen setzen (Rot)
```

Der Kreis liest seine Systemlage zuerst lokal (`../system/status.json`, vom Sync gespiegelt), sonst von GitHub.
Er sendet nichts nach außen.
