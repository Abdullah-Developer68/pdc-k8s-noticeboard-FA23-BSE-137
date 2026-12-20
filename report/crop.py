"""Crops the empty dark area under the last line of text in VS Code screenshots."""
import pathlib
import sys

from PIL import Image


def crop_vscode(src, dst, min_h=360, pad=26):
    im = Image.open(src).convert('RGB')
    w, h = im.size
    px = im.load()
    bg = px[w - 40, h - 60]
    x0, x1 = 360, w - 30
    last = 0
    for y in range(40, h - 26):
        hits = 0
        for x in range(x0, x1, 3):
            r, g, b = px[x, y]
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 90:
                hits += 1
                if hits > 2:
                    last = y
                    break
    bottom = min(h, max(min_h, last + pad))
    im.crop((0, 0, w, bottom)).save(dst, optimize=True)
    return bottom


if __name__ == '__main__':
    src_dir, dst_dir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    dst_dir.mkdir(parents=True, exist_ok=True)
    for f in sorted(src_dir.glob('*.png')):
        if f.name[0] in 'ct' and not f.name.startswith('test'):
            print(f.name, crop_vscode(f, dst_dir / f.name))
        elif f.name[0] == 'w':
            Image.open(f).save(dst_dir / f.name, optimize=True)
