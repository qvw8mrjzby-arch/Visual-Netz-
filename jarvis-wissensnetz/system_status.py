"""Systemstatus für Jarvis und das Jarvis-HUD auf dem PC.

Der Systemwächter (Repo Visual-Netz-, system/waechter.py) prüft alle 3 Stunden alle Projekte.
gehirn_sync.py kopiert das Ergebnis nach JarvisWissen/system/. Dieses Modul liest es – lokal zuerst,
sonst direkt von GitHub – und liefert es fertig für Anzeige oder Sprachausgabe.

Im HUD (oder in Jarvis) benutzen:

    from system_status import lese_status, kurz, sprechtext, edgelab
    st = lese_status()          # dict wie system/status.json (oder None)
    print(kurz(st))             # "🟢 System: 14 ok"
    jarvis.sage(sprechtext(st)) # ganzer Satz zum Vorlesen
    edgelab()                   # was das Edge Lab zuletzt ans HUD geschickt hat (falls vorhanden)

Von Hand:  python system_status.py
"""

from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from jarvis_wissen import lade_config

URL = "https://raw.githubusercontent.com/qvw8mrjzby-arch/Visual-Netz-/HEAD/system/status.json"
WORT = {"ok": "alles läuft", "warnung": "läuft, mit Warnungen", "fehler": "braucht Aufmerksamkeit",
        "unbekannt": "noch nicht geprüft", "pausiert": "pausiert", "lokal": "läuft lokal"}
SYMBOL = {"ok": "🟢", "warnung": "🟡", "fehler": "🔴", "unbekannt": "⚪", "pausiert": "⏸️", "lokal": "💻"}


def _lokal() -> Path:
    cfg = lade_config()
    return Path(os.path.expandvars(cfg["ordner"])) / "system" / "status.json"


def lese_status(online: bool = True) -> dict | None:
    """Lokale Kopie, wenn jünger als 4 Std.; sonst GitHub; sonst die lokale Kopie, egal wie alt."""
    lokal = None
    try:
        lokal = json.loads(_lokal().read_text(encoding="utf-8"))
        alter = datetime.now(timezone.utc) - datetime.fromisoformat(lokal["erstellt"])
        if alter.total_seconds() < 4 * 3600:
            return lokal
    except (OSError, ValueError, KeyError):
        pass
    if online:
        try:
            with urllib.request.urlopen(URL, timeout=8) as r:
                return json.load(r)
        except Exception:
            pass
    return lokal


def kurz(st: dict | None) -> str:
    if not st:
        return "⚪ System: kein Status"
    z = st.get("zaehler", {})
    teile = [f"{SYMBOL.get(st['gesamt'], '⚪')} System: {z.get('ok', 0)} ok"]
    if z.get("warnung"):
        teile.append(f"{z['warnung']} Warnung")
    if z.get("fehler"):
        teile.append(f"{z['fehler']} Fehler")
    return ", ".join(teile)


def sprechtext(st: dict | None) -> str:
    if not st:
        return "Den Systemstatus habe ich gerade nicht."
    t = f"Systemcheck: insgesamt {WORT.get(st['gesamt'], st['gesamt'])}. "
    t += ". ".join(f"{p['name']}: {WORT.get(p['ampel'], p['ampel'])}" for p in st.get("projekte", [])) + "."
    if st.get("hinweise"):
        t += " Achtung: " + ". ".join(st["hinweise"][:3]) + "."
    return t


def edgelab() -> dict | None:
    """Letzte Zusammenfassung, die das Edge Lab ans HUD geschickt hat (jarvis/tools/edgelab-daten.json)."""
    cfg = lade_config()
    basis = Path(os.path.expandvars(os.path.expanduser(cfg.get("jarvis_gehirn") or "%USERPROFILE%\\jarvis\\brain"))).parent
    for p in (basis / "tools" / "edgelab-daten.json",):
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return None


if __name__ == "__main__":
    st = lese_status()
    print(kurz(st))
    print(sprechtext(st))
    e = edgelab()
    if e:
        sysinfo = e.get("system") or {}
        print(f"Edge Lab: {e.get('total', {}).get('sess', 0)} Sessions, Gerät-Fehler: {sysinfo.get('fehler', 0)}")
