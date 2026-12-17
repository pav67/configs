"""Minuteur partagé entre les sorties de Waybar."""
import fcntl
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

state = Path(os.environ["XDG_RUNTIME_DIR"]) / "waybar-tomate"
sound = Path(__file__).with_suffix(".wav")

def update(minutes=None):
    # Une seule barre peut prendre en charge la sonnerie.
    with state.open("a+") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        now = time.clock_gettime(time.CLOCK_BOOTTIME)
        if minutes is not None:
            file.truncate(0)
            if minutes:
                file.write(str(now + 60 * minutes))
            return
        file.seek(0)
        value = file.read()
        if not value:
            return None, False
        deadline = float(value)
        if deadline < 0:
            if now < -deadline:
                return 0, False
            file.truncate(0)
            return None, False
        if deadline <= now:
            file.truncate(0)
            file.write(str(-(now + 1.5)))
            return 0, True
        return math.ceil(deadline - now), False

def display():
    previous = -1
    while True:
        seconds, ring = update()
        if seconds != previous:
            if seconds is None:
                item = dict(text="\u200b", tooltip="Minuteur", **{"class": "idle"})
            else:
                item = dict(text=f"{seconds//60:02}:{seconds%60:02}",
                            tooltip="Clic gauche pour relancer · Clic droit pour annuler",
                            **{"class": "running"})
            print(json.dumps(item, ensure_ascii=False), flush=True)
            previous = seconds
        if ring:
            try:
                subprocess.run(["paplay", "--volume=65536", "--client-name=Minuteur Tomate",
                                "--stream-name=Sonnerie", sound], check=True, timeout=4)
            except (OSError, subprocess.SubprocessError) as error:
                print(error, file=sys.stderr)
        time.sleep(0.2)

if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    if len(sys.argv) > 1:
        update(int(sys.argv[1]))
    else:
        display()
