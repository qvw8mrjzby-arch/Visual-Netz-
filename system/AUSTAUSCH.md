# Datenaustausch – wer gibt wem was

Ein System, viele Teile. Jede Verbindung hier ist echt und läuft automatisch.

```
            ┌────────────────────── Systemwächter (GitHub Action, alle 3 Std.) ─────────────────────┐
            │ prüft: Daten frisch? Automatik läuft?  ->  system/status.json + STATUS.md (dieses Repo) │
            └───────────────┬───────────────────────────┬───────────────────────────┬─────────────┘
                            │                           │                           │
                 Edge Lab (Browser)          Gehirn-Dashboard (claude.ai)     PC: gehirn_sync.py (alle 2 Min.)
                 EdgeSys.load()              Reiter „System“                 -> JarvisWissen/system/
                 Dashboard-Karte System                                          │
                 Jarvis-Copilot („Läuft alles?“)                                  ├─ Graphify-Wissensnetz
                            │                                                    └─ system_status.py  -> Jarvis-HUD
                            │  Jarvis-Brücke v2 (POST 127.0.0.1:8650/edgelab)              ▲
                            └──────────── Backtests, Woche, Level, Systemlage, Fehler ──────┘

  Gehirn:  iPad/Claude  <->  Repo gehirn/  <->  PC JarvisWissen   (gehirn_sync.py, beidseitig)
```

| Von | Nach | Was | Wie |
|---|---|---|---|
| Systemwächter | alle | Ampel je Projekt, Datenalter, Läufe | `system/status.json` (Repo, öffentlich lesbar) |
| Edge Lab | Jarvis-HUD | Kennzahlen, 12 neueste Sessions, Systemlage, Fehlerzahl dieses Geräts | `jarvis-bridge.js`, POST an `127.0.0.1:8650/edgelab` → `jarvis/tools/edgelab-daten.json` |
| Repo | PC | Systemstatus | `gehirn_sync.py` → `JarvisWissen/system/` |
| PC | HUD/Jarvis | Systemstatus als Text/Sprache | `jarvis-wissensnetz/system_status.py` (`lese_status`, `kurz`, `sprechtext`, `edgelab`) |
| iPad ↔ PC | beide | Fakten, Notizen, Gespräche | `gehirn_sync.py` |

Ins HUD einbauen (auf dem PC, im HUD-Code):

```python
import sys; sys.path.insert(0, r"PFAD\zu\Visual-Netz-\jarvis-wissensnetz")
from system_status import lese_status, kurz, sprechtext, edgelab
anzeige = kurz(lese_status())          # z. B. "🟢 System: 14 ok" oben im HUD
```

Regeln: keine Notizen, Fotos, Keys oder Kontodaten über die Brücke; das Repo ist öffentlich.
