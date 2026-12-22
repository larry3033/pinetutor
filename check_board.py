"""Offline runtime check. Does not open camera, audio, touchscreen or network."""
import importlib
import os
import sys
from pathlib import Path


def check():
    print('Python', sys.version.split()[0])
    missing = []
    for name in ['maix.camera', 'maix.display', 'maix.touchscreen', 'maix.image',
                 'maix.audio', 'cv2', 'numpy', 'PIL', 'sqlite3']:
        try:
            module = importlib.import_module(name)
            print('OK', name, getattr(module, '__version__', ''))
        except Exception as exc:
            print('CHECK', name, str(exc))
            missing.append(name)
    try:
        from screen import Screen
        ui = Screen()
        ui.text(20, 40, '松果伴学')
        print('UI', ui.array().shape)
        from tutor import Tutor
        print('App', Tutor.__name__)
    except Exception as exc:
        missing.append('UI')
        print('CHECK UI', str(exc))
    hand = os.getenv('PINETUTOR_HAND_MODEL')
    paths = [hand] if hand else ['/root/models/hand_landmarks.mud', '/root/models/hand_landmarks_bf16.mud']
    print('Hand model descriptor:', any(Path(p).is_file() for p in paths))
    print('Model API configured:', bool(os.getenv('MODELBEST_API_KEY')))
    print('ASR configured:', all(os.getenv(k) for k in ['PINE_ASR_BASE_URL', 'PINE_ASR_MODEL']))
    print('Runtime checks:', ', '.join(missing) if missing else 'OK (hardware not exercised)')
    return int(bool(missing))


if __name__ == '__main__':
    sys.exit(check())
