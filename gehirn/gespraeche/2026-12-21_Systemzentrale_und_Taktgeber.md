# Systemzentrale und Taktgeber

Datum: 2026-12-21  
Quelle: Claude Code

Auftrag: alle Projekte verbessern und ein stärkeres System dahinter bauen, ohne die Systeme umzubauen.
- Systemzentrale (Visual-Netz-/system): Register projekte.json, Wächter waechter.py (python3 gehirn.py system), status.json + STATUS.md, Action system.yml alle 3 Std., Systemzeile oben in gehirn.py uebersicht.
- Gehirn-Dashboard: neuer Reiter System mit Herzschlag-Linie (Farbe = Gesamtstatus), Karten je Projekt, Datenalter-Balken.
- Befund: GitHub lässt viele geplante Läufe aus; Quartalszahlen brach 8 von 10 Mal ab (Nasdaq hängt bei GitHub-Runnern).
- Fix Edge Lab: fetch-earnings.mjs überspringt tote Server, Deadline 10 Min., alte Werte bleiben. Taktgeber in markt.yml/daten.yml (werktags ~stündlich).
- Marktradar: Taktgeber in news.yml (~alle 30 Min.), Push mit Wiederholung; Jarvis versteht Systemstatus und Wie alt sind deine Daten.
- Edge Lab: Systemkarte im Dashboard (hell und dunkel), zuerst in beta/index.html.
Offen: Code liegt auf Branch claude/nifty-thompson-vyryoc in edge-lab-replay, Marktadar-live-, Visual-Netz-; nach OK auf main bzw. Standard-Branch bringen (erst dann laufen Taktgeber/Wächter), Edge-Lab-Beta danach live schalten (sw.js-Cache erhöhen).
