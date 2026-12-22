import os
import sys
import time
from pathlib import Path

from tutor import Tutor


def step(ui, touch):
    try:
        if touch and hasattr(ui, "screen"):
            ui.tap(ui.screen, *touch)
        ui.tick()
    except Exception as exc:  # noqa: BLE001 - surface device/worker failures on the touchscreen
        ui.error = str(exc) or type(exc).__name__
        ui.dirty = True
    if ui.dirty:
        ui.screen = ui.render()
        ui.dirty = False
        return True
    return False


def run():
    if "--demo" in sys.argv:
        from simulate import desktop

        return desktop()
    from board import Board
    from cloud import Cloud

    os.umask(0o077)
    cloud = Cloud()
    private = Path.home() / '.config' / 'pinetutor'
    key = private / 'map.key'
    if not cloud.key and cloud.base == 'https://api.modelbest.cn/v1' and key.is_file():
        cloud.key = key.read_text().strip()
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    ui = Tutor(Board(), cloud, os.getenv('PINE_DB', str(private / 'pinetutor.sqlite3')))
    try:
        while not ui.quit_requested and not ui.device.exiting():
            if step(ui, ui.device.touch()):
                ui.device.show(ui.screen.array())
            time.sleep(0.025)
    finally:
        ui.close()


if __name__ == "__main__":
    run()
