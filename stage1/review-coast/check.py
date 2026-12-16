"""Record luma and small corner details from the first-pass JPGs for the internal review."""
from PIL import Image, ImageDraw
from pathlib import Path
import csv

out = Path("stage1/review-coast")
shots = ("saikung", "taio", "tsing")
files = [p for place in shots for p in sorted(Path("stage1/r01").glob(place + "_r01_f*.jpg"))]
assert len(files) == 12
patches = Image.new("RGB", (4*282, 3*124), "#1a1a1a")
draw = ImageDraw.Draw(patches)
with (out/"values.csv").open("w") as dest:
    writer = csv.writer(dest)
    writer.writerow(["frame", "patch", "Y_mean", "fraction_Y_lt_16","fraction_Y_lt_32"])
    for n, p in enumerate(files):
        with Image.open(p) as img:
            assert img.size == (1280, 720)
            x, y = n % 4 * 282, n // 4 * 124
            draw.text((x+2,y+1), p.stem, fill="#ffffff")
            patches.paste(img.crop((40,630,180,682)).resize((280,104), Image.Resampling.NEAREST), (x,y+18))
            if "taio" in p.name:
                boxes = {"left_lower":(0,340,380,610), "right_lower":(930,340,1280,610), "lower_half":(0,360,1280,720)}
            elif "saikung" in p.name:
                boxes = {"columns":(0,255,300,466)}
            else:
                boxes = {"water":(510,492,1000,710)}
            for name, rect in boxes.items():
                h = img.crop(rect).convert("L").histogram()
                writer.writerow((p.stem,name,*(round(x/sum(h),4) for x in
                    (sum(i*n for i,n in enumerate(h)), sum(h[:16]), sum(h[:32])))))
patches.save(out/"corner-private.jpg", quality=94)
