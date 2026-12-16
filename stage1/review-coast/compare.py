"""Private, unmodified RGB contact prints for viewpoint review only."""
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

OUT = Path("stage1/review-coast")
W, H = 576, 324

for place in ("saikung", "taio", "tsing"):
    with Path("shots", place, "refs.csv").open(encoding="utf-8-sig") as src:
        refs = list(dict.fromkeys(Path(row["path"]) for row in csv.DictReader(src)))
    files = sorted(Path("stage1/r01").glob(place + "_r01_f*.jpg"))
    assert len(files) == (6 if place == "saikung" else 3)
    if place == "saikung":
        rows = [[refs[0], None]] + [[files[i], files[i+3]] for i in range(3)]
    elif place == "taio":
        rows = [[r, files[i] if i < len(files) else None] for i, r in enumerate(refs)]
    else:
        rows = [[refs[0], files[0]], [files[1], files[2]]]
    canvas = Image.new("RGB", (W * 2, (H+20) * len(rows)), "#191a1b")
    draw = ImageDraw.Draw(canvas)
    for j, row in enumerate(rows):
        for i, path in enumerate(row):
            if path is None:
                continue
            with Image.open(path) as source:
                thumb = ImageOps.exif_transpose(source).convert("RGB")
                thumb.thumbnail((W, H), Image.Resampling.LANCZOS)
            x = W * i + (W-thumb.width)//2 if row[1] else W - thumb.width//2
            y = (H + 20) * j
            draw.text((x+3, y+3), str(path), fill="#efefef")
            canvas.paste(thumb, (x, y+20+(H-thumb.height)//2))
    canvas.save(OUT / (place + "-private.jpg"), quality=89, optimize=True)
