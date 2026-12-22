from pathlib import Path
import tempfile
import shutil
import zipfile
import yaml
from maixtool.app_release import pack
from PIL import Image, ImageDraw


def icon():
    im = Image.new('RGBA', (512, 512))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, 508, 508), 119, '#006B59')
    for left in [True, False]:
        pts = [(65, 208), (143, 208), (242, 257), (242, 418), (147, 375), (65, 375)]
        d.polygon([(x if left else 512-x, y) for x,y in pts], '#FFFAE8' if left else '#C3F0DA')
    d.polygon([(256, 52), (172, 154), (212, 154), (152, 211), (256, 254), (360, 211), (300, 154), (340, 154)], '#FFD685')
    for x in [225, 287]:
        d.ellipse((x-10, 170, x+10, 196), '#153C39')
    d.arc((237, 182, 275, 211), 10, 170, '#153C39', 7)
    d.line([(303, 312), (333, 334), (390, 266)], '#006B59', 17, joint='curve')
    im.resize((128, 128), Image.Resampling.LANCZOS).save('icon.png')


if __name__ == '__main__':
    icon()
    files = yaml.safe_load(Path('app.yaml').read_text(encoding='utf8'))['files']
    with tempfile.TemporaryDirectory() as tmp:
        for name in files:
            shutil.copyfile(name, Path(tmp) / name)
        pkg = Path(pack(tmp))
        with zipfile.ZipFile(pkg) as z:
            assert not z.testzip() and set(z.namelist()) == {'pinetutor/'+f for f in files}
        Path('dist').mkdir(exist_ok=True)
        print(shutil.copyfile(pkg, Path('dist') / pkg.name))
