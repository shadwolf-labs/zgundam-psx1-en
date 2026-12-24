"""Contact sheet of screenshots: python -X utf8 tools/contact.py OUT.png [COLS] FILE.png ...  (labels = file names)"""
import os, sys
from PIL import Image, ImageDraw
out = sys.argv[1]
cols = int(sys.argv[2]) if sys.argv[2].isdigit() else 5
files = sys.argv[3:] if sys.argv[2].isdigit() else sys.argv[2:]
W, H = 320, 252
rows = (len(files) + cols - 1) // cols
sh = Image.new('RGB', (cols * W, rows * H), (40, 40, 60))
d = ImageDraw.Draw(sh)
for n, f in enumerate(files):
    im = Image.open(f).convert('RGB'); im.thumbnail((W, H - 12))
    x, y = (n % cols) * W, (n // cols) * H
    sh.paste(im, (x, y + 12)); d.text((x + 2, y), os.path.basename(f), fill=(255, 255, 0))
sh.save(out)
