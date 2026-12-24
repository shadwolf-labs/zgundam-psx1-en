"""small overview of many pictures.   python tools/sheet.py OUT.png STEP FILES..."""
import sys
from PIL import Image, ImageDraw
o, step, f = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
f = f[::step]; W, H, C = 160, 84, 12
s = Image.new('RGB', (W * C, H * ((len(f) + C - 1) // C)))
for i, x in enumerate(f):
    p = Image.open(x).convert('RGB').resize((W, H)); d = ImageDraw.Draw(p); d.text((1, 0), x.replace('\\', '/').split('/')[-1][1:-4].lstrip('0'), fill=(255, 0, 255)); s.paste(p, (i % C * W, i // C * H))
s.save(o); print(s.size)
