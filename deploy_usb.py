"""Install a fresh copy via Windows OpenSSH. Login is handled by SSH itself."""
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

REMOTE = '''import pathlib, sys, tempfile, zipfile, io, subprocess
payload = sys.stdin.buffer.read()
folder = pathlib.Path(tempfile.mkdtemp(prefix="PineTutor-", dir=str(pathlib.Path.home())))
print("Installed at:", folder, flush=True)
with zipfile.ZipFile(io.BytesIO(payload)) as bundle:
    for name in bundle.namelist():
        if pathlib.Path(name).name != name or not name.endswith((".py", ".md")):
            raise ValueError("Unexpected file name")
        (folder / name).write_bytes(bundle.read(name))
sys.exit(subprocess.call([sys.executable, "check_board.py"], cwd=folder))
'''


def deploy():
    package = Path(__file__).with_name('PineTutor-board.zip')
    with ZipFile(package) as z:
        if z.testzip() or not {'check_board.py', 'main.py'} <= set(z.namelist()):
            raise ValueError('Invalid deployment package')
    return subprocess.run(['ssh', '-T', '-o', 'StrictHostKeyChecking=yes',
                           '-o', 'NumberOfPasswordPrompts=1', '-o', 'ConnectTimeout=6',
                           'root@10.75.141.1', "python3 -c '" + REMOTE + "'"],
                          input=package.read_bytes()).returncode


if __name__ == '__main__':
    sys.exit(deploy())
