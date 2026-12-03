"""DESPERTADOR — respaldo del reloj de GitHub. Lo corre la laptop (tarea de Windows cada 20 min) cuando está prendida.

El programador de GitHub (cron) a veces tarda horas o días en arrancar en un repo nuevo, o se salta corridas.
Esto revisa cuándo corrió por última vez cada trabajo en la nube y, si ya le tocaba, lo dispara a mano.
Si el cron de GitHub sí está corriendo, esto no hace nada (nunca duplica).

  python bot/despertador.py
"""
import json, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone

REPO = "ronyramos1719/bot-de-inversiones"
# trabajo → cada cuántos minutos debe correr como máximo
TRABAJOS = {"hora.yml": 60, "noche.yml": 24 * 60, "laboratorio.yml": 24 * 60}
HOLGURA = 10  # minutos de margen antes de dispararlo


def gh(*args):
    return subprocess.run(["gh", *args, "-R", REPO], capture_output=True, text=True, encoding="utf-8", timeout=120,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def main():
    ahora = datetime.now(timezone.utc)
    for wf, cada in TRABAJOS.items():
        r = gh("run", "list", "--workflow", wf, "--limit", "1", "--json", "createdAt,status")
        if r.returncode != 0:
            print(f"{wf}: no pude consultar ({r.stderr.strip()[:200]})")
            continue
        runs = json.loads(r.stdout or "[]")
        if runs and runs[0]["status"] in ("queued", "in_progress", "waiting", "pending"):
            print(f"{wf}: ya está corriendo")
            continue
        hace = (ahora - datetime.fromisoformat(runs[0]["createdAt"].replace("Z", "+00:00"))).total_seconds() / 60 if runs else 1e9
        if hace >= cada - HOLGURA:
            d = gh("workflow", "run", wf)
            print(f"{wf}: última hace {hace:.0f} min → disparado ({'ok' if d.returncode == 0 else d.stderr.strip()[:200]})")
        else:
            print(f"{wf}: al día (hace {hace:.0f} min)")


if __name__ == "__main__":
    if sys.stdout is None:  # pythonw (tarea sin ventana): lo impreso va a un registro
        sys.stdout = sys.stderr = open(Path.home() / "herramientas" / "despertador.log", "a", encoding="utf-8", buffering=1)
    print(f"--- {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC")
    main()
