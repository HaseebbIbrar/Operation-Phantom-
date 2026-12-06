"""Combine screenshots into a 2-column grid: python tools/grid.py out.png a.png b.png ..."""
import sys
from PIL import Image
out, names = sys.argv[1], sys.argv[2:]
ims = [Image.open(n).convert("RGB").resize((640, 360)) for n in names]
rows = (len(ims) + 1) // 2
g = Image.new("RGB", (1280, 360 * rows))
for i, im in enumerate(ims):
    g.paste(im, ((i % 2) * 640, (i // 2) * 360))
g.save(out)
