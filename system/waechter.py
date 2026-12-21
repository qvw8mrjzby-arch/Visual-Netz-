"""Systemwächter: prüft alle Projekte aus system/projekte.json.

    python3 system/waechter.py            -> system/status.json + system/STATUS.md
    python3 system/waechter.py --kurz     -> nur eine Zeile ausgeben (für gehirn.py uebersicht)

Fragt die GitHub-API (öffentliche Repos, mit GITHUB_TOKEN/GH_TOKEN mehr Kontingent):
  - Daten: wann wurde die Datei/der Ordner zuletzt aktualisiert, im Vergleich zum erlaubten Alter
  - Automatik: letzter Lauf jeder GitHub Action, Ergebnis und Fehlerquote der letzten Läufe
Ampel je Punkt: ok / warnung / fehler / unbekannt. Nur Python-Standardbibliothek.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HIER = Path(__file__).resolve().parent
REGISTER = HIER / "projekte.json"
STATUS = HIER / "status.json"
STATUS_MD = HIER / "STATUS.md"
API = "https://api.github.com/"
RANG = {"pausiert": -1, "lokal": -1, "ok": 0, "unbekannt": 1, "warnung": 2, "fehler": 3}


def _token() -> str:
    for k in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(k):
            return os.environ[k]
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


TOKEN = _token()


def api(pfad: str):
    req = urllib.request.Request(API + pfad, headers={"Accept": "application/vnd.github+json", "User-Agent": "systemwaechter"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r)
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def _zeit(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _alter_h(s: str, jetzt: datetime) -> float:
    return round((jetzt - _zeit(s)).total_seconds() / 3600, 1)


def _alter_text(h: float) -> str:
    if h < 1:
        return f"vor {max(1, round(h * 60))} Min."
    if h < 48:
        return f"vor {round(h)} Std."
    return f"vor {round(h / 24)} Tagen"


def daten_pruefen(repo: str, d: dict, jetzt: datetime) -> dict:
    c = api(f"repos/{repo}/commits?per_page=1&path={d['pfad']}")
    if not c:
        return {"art": "daten", "name": d["name"], "ampel": "unbekannt", "text": "nicht abrufbar"}
    zeit = c[0]["commit"]["committer"]["date"]
    h = _alter_h(zeit, jetzt)
    mx = d.get("max_h")
    ampel = "ok" if not mx or h <= mx else ("warnung" if h <= mx * 2 else "fehler")
    return {"art": "daten", "name": d["name"], "ampel": ampel, "zeit": zeit, "alter_h": h, "max_h": mx,
            "text": "aktualisiert " + _alter_text(h)}


def automatik_pruefen(runs: list[dict], a: dict, jetzt: datetime) -> dict:
    eigene = [r for r in runs if r.get("name") == a["name"]]
    if not eigene:
        return {"art": "automatik", "name": a["name"], "ampel": "unbekannt", "text": "noch kein Lauf gefunden"}
    # Abgebrochen, weil schon ein neuerer Lauf da ist („verdrängt“), ist kein Fehler: GitHub ersetzt wartende Läufe
    # derselben Gruppe durch den neuesten. Solche Läufe werden übersprungen, wenn es einen neueren Lauf gibt.
    # Abgebrochene Läufe genauer ansehen (über ihre Jobs):
    #  - kein Job hat je einen Schritt ausgeführt → „verdrängt“ (GitHub hat einen wartenden Lauf durch einen neueren ersetzt)
    #  - alle Jobs außer dem Taktgeber waren erfolgreich → zählt als Erfolg (nur die Pause wurde beendet)
    #  - sonst (z. B. Zeitüberschreitung beim Datenabruf) bleibt es ein echter Abbruch
    eigene.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    weg = set()
    for r in eigene[:15]:
        if r.get("conclusion") != "cancelled":
            continue
        repo = (r.get("repository") or {}).get("full_name")
        jobs = (api(f"repos/{repo}/actions/runs/{r['id']}/jobs") or {}).get("jobs") if repo else None
        if jobs is None:
            continue
        gelaufen = [jb for jb in jobs if jb.get("steps")]
        if not gelaufen:
            weg.add(r["id"])
        elif all(jb.get("conclusion") == "success" for jb in gelaufen if jb.get("name") != "takt"):
            r["conclusion"] = "success"
    verdraengt = len(weg)
    fertig = [r for r in eigene if r.get("status") == "completed" and r["id"] not in weg]
    if not fertig:
        fertig = [r for r in eigene if r.get("status") == "completed"]
    letzter = fertig[0] if fertig else eigene[0]
    zaehl = {"success": 0, "failure": 0, "cancelled": 0, "andere": 0}
    for r in fertig[:10]:
        k = r.get("conclusion") or "andere"
        zaehl[k if k in zaehl else "andere"] += 1
    # Abgebrochene Pages-Deploys sind normal (ein neuerer Deploy ersetzt den alten) und zählen nicht als Fehler.
    pages = a["name"].startswith("pages build")
    schlecht = zaehl["failure"] + (0 if pages else zaehl["cancelled"])
    h = _alter_h(letzter["created_at"], jetzt)
    mx = a.get("max_h")
    ergebnis = letzter.get("conclusion") or letzter.get("status")
    if pages and ergebnis == "cancelled":
        ergebnis = "success"
    # Serie: wie viele der letzten Läufe in Folge nicht ok waren (nur die zählt für die Ampel)
    serie = 0
    for r in fertig:
        k = r.get("conclusion")
        if k == "success" or (pages and k == "cancelled"):
            break
        serie += 1
    if ergebnis in ("failure", "cancelled", "timed_out"):
        ampel = "fehler" if serie >= 2 else "warnung"
    elif mx and h > mx * 2:
        ampel = "fehler"
    elif mx and h > mx:
        ampel = "warnung"
    else:
        ampel = "ok"
    wort = {"success": "erfolgreich", "failure": "fehlgeschlagen", "cancelled": "abgebrochen"}.get(ergebnis, ergebnis)
    text = f"letzter Lauf {_alter_text(h)}: {wort}"
    if serie >= 2:
        text += f" · {serie}× in Folge nicht ok"
    elif schlecht:
        text += f" · davor {schlecht} von {len(fertig[:10])} nicht ok"
    if any(r.get("status") != "completed" for r in eigene):
        text += " · läuft gerade"
    if verdraengt:
        text += f" · {verdraengt} verdrängt (kein Fehler)"
    return {"art": "automatik", "name": a["name"], "ampel": ampel, "zeit": letzter["created_at"], "alter_h": h,
            "max_h": mx, "ergebnis": ergebnis, "laeufe": len(fertig[:10]), "nicht_ok": schlecht, "text": text,
            "link": letzter.get("html_url", "")}


def projekt_pruefen(p: dict, jetzt: datetime) -> dict:
    repo = p.get("repo") or ""
    if not repo:
        return {"id": p["id"], "name": p["name"], "rolle": p.get("rolle", ""), "repo": "", "live": p.get("live", ""),
                "ampel": "lokal", "letzte_aenderung": None, "punkte": []}
    if p.get("pausiert"):
        return {"id": p["id"], "name": p["name"], "rolle": p.get("rolle", ""), "repo": repo, "live": p.get("live", ""),
                "ampel": "pausiert", "letzte_aenderung": None, "punkte": [], "pausiert": True}
    punkte = [daten_pruefen(repo, d, jetzt) for d in p.get("daten", [])]
    if p.get("automatik"):
        r = api(f"repos/{repo}/actions/runs?per_page=100") or {}
        runs = r.get("workflow_runs", [])
        punkte += [automatik_pruefen(runs, a, jetzt) for a in p["automatik"]]
    letzte = api(f"repos/{repo}/commits?per_page=1")
    aenderung = letzte[0]["commit"]["committer"]["date"] if letzte else None
    if not punkte:
        # Ohne Daten/Automatik (z. B. FitTrack, läuft nur im Browser; privates Repo) gibt es nichts zu überwachen.
        ampel = "lokal"
    else:
        ampel = max((x["ampel"] for x in punkte), key=RANG.get, default="ok")
    return {"id": p["id"], "name": p["name"], "rolle": p.get("rolle", ""), "repo": repo, "live": p.get("live", ""),
            "ampel": ampel, "letzte_aenderung": aenderung, "punkte": punkte}


def pruefen() -> dict:
    reg = json.loads(REGISTER.read_text(encoding="utf-8"))
    jetzt = datetime.now(timezone.utc)
    projekte = [projekt_pruefen(p, jetzt) for p in reg["projekte"]]
    gesamt = max((p["ampel"] for p in projekte if p["ampel"] not in ("pausiert", "lokal")), key=RANG.get, default="unbekannt")
    hinweise = [f"{p['name']}: {x['name']} – {x['text']}" for p in projekte for x in p["punkte"]
                if x["ampel"] in ("warnung", "fehler")]
    return {"erstellt": jetzt.isoformat(timespec="seconds"), "gesamt": gesamt,
            "zaehler": {k: sum(1 for p in projekte for x in p["punkte"] if x["ampel"] == k) for k in RANG if k not in ("pausiert", "lokal")},
            "hinweise": hinweise, "projekte": projekte}


SYMBOL = {"ok": "🟢", "warnung": "🟡", "fehler": "🔴", "unbekannt": "⚪", "pausiert": "⏸️", "lokal": "💻"}


def kurz(st: dict) -> str:
    z = st["zaehler"]
    teile = [f"{SYMBOL[st['gesamt']]} System: {z['ok']} ok"]
    if z["warnung"]:
        teile.append(f"{z['warnung']} Warnung")
    if z["fehler"]:
        teile.append(f"{z['fehler']} Fehler")
    s = ", ".join(teile)
    if st["hinweise"]:
        s += " – " + "; ".join(st["hinweise"][:3])
    return s


def markdown(st: dict) -> str:
    z = [f"# Systemstatus", "", f"Stand: {st['erstellt'][:16].replace('T', ' ')} UTC · {kurz(st)}", ""]
    for p in st["projekte"]:
        z.append(f"## {SYMBOL[p['ampel']]} {p['name']}")
        z.append(f"{p['rolle']}" + (f" · {p['live']}" if p["live"] else ""))
        z.append("")
        for x in p["punkte"]:
            z.append(f"- {SYMBOL[x['ampel']]} {'Daten' if x['art'] == 'daten' else 'Automatik'} · {x['name']}: {x['text']}")
        z.append("")
    return "\n".join(z)


def main() -> None:
    st = pruefen()
    if "--kurz" in sys.argv:
        print(kurz(st))
        return
    STATUS.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    STATUS_MD.write_text(markdown(st), encoding="utf-8")
    print(kurz(st))


if __name__ == "__main__":
    main()
