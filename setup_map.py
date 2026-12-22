"""Configure a private board-local MAP key and check vision using a synthetic sample."""
import getpass
import os
import sys
import tempfile
import warnings
from pathlib import Path


def main():
    if os.name != 'posix' or not sys.stdin.isatty():
        raise SystemExit('Run from an interactive board terminal.')
    from cloud import Cloud
    from screen import Screen
    import cv2

    warnings.simplefilter('error', getpass.GetPassWarning)
    key = getpass.getpass('MAP API Key (hidden): ').strip()
    if not key or not key.isascii() or any(not 33 <= ord(c) <= 126 for c in key):
        raise SystemExit('Invalid input; no changes.')
    c = Cloud()
    if c.base != 'https://api.modelbest.cn/v1':
        raise SystemExit('Not the MAP endpoint; stopped.')
    c.key = key
    s = Screen()
    s.text(60, 230, '82 - 36 = 56', 64)
    ok, jpg = cv2.imencode('.jpg', s.array())
    if not ok:
        raise SystemExit('JPEG failed.')
    rows = c.recognize(jpg.tobytes())
    print('MAP response received. Sample transcription matches:',
          len(rows) == 1 and rows[0]['question'].replace(' ', '').replace('−', '-') == '82-36'
          and rows[0]['answer'] == '56' and not rows[0]['uncertain'])
    folder = Path.home() / '.config' / 'pinetutor'
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=folder, delete=False) as tmp:
        tmp.write(key)
    os.replace(tmp.name, folder / 'map.key')
    print('Saved privately. Use python3 setup_map.py run to launch.')


if __name__ == '__main__':
    if sys.argv[1:] == ['run']:
        from cloud import Cloud
        if Cloud().base != 'https://api.modelbest.cn/v1':
            raise SystemExit('Not the MAP endpoint; stopped.')
        os.environ['MODELBEST_API_KEY'] = (Path.home() / '.config/pinetutor/map.key').read_text().strip()
        from main import run
        run()
    else:
        main()
