"""Internal reference sheets. Run from project root with stage3/screen/test04 etc.

--plan checks reference mappings for all 19 target frames without reading pixels
or writing files. Normal runs use only available JPEGs. Rerun after the last
render, then use index.csv as the list of current pairs and sheets.
"""
import argparse
import csv
from itertools import groupby
from pathlib import Path
import re
from PIL import Image, ImageOps, ImageDraw, ImageFont


BASE = Path("data/internal-comparisons")
INDEX = BASE / "stage2/test03/index.csv"
EARLY = Path("assets/peakref/refs.csv")
TARGETS = (1, 181, 360, 361, 541, 720, 721, 901, 2859, 2881, 3430, 4861,
           5040, 5041, 5251, 5460, 5461, 5701, 5940)


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def references():
    refs = {int(row["frame"]): dict(row, reference_index=str(INDEX))
            for row in records(INDEX)}
    if 3430 not in refs:
        ref = next(r for r in records(EARLY) if r["year"] == "1995")
        # Use the date of exposure, not the stage-one target or scan date.
        refs[3430] = dict(frame="3430", number="3", shot="peak", year="1997",
                          photo_date="约1996", photo=ref["path"], title=ref["title"],
                          url=ref["url"], reference_index=str(EARLY),
                          notes="阶段一 1995 年项。第 3430 帧为 1997 年，照片约早一年。"
                                "据 Dan Lundberg 原始标题和旧天际线估年。2010 为扫描年份。"
                                "山顶东望，西九龙部分裁去。")
    return refs


def layout(folder, plan):
    refs = references()
    frames = TARGETS if plan else sorted(int(p.stem) for p in folder.glob("[0-9]" * 4 + ".jpg"))
    unknown = set(frames) - refs.keys()
    if unknown:
        print("No matching reference, skipped", sorted(unknown))
    rows = []
    for frame in frames:
        if frame not in refs:
            continue
        row = refs[frame]
        photo = Path(row["photo"])
        if not photo.is_file() or not photo.resolve().is_relative_to(Path("data").resolve()):
            raise FileNotFoundError(photo)
        filename = f"{frame:04}.jpg"
        rows.append(dict(row, preview=filename, pair=filename, source=str(folder / filename)))
    for number, members in groupby(rows, key=lambda r: int(r["number"])):
        group = list(members)
        for i in range(0, len(group), 4):
            page = group[i:i + 4]
            suffix = f"-{i // 4 + 1}" if i else ""
            name = f"{number:02}-{page[0]['shot']}{suffix}.jpg"
            for row in page:
                row["sheet"] = name
            yield name, page


def pair(row, font):
    canvas = Image.new("RGB", (1280, 388), "#162027")
    draw = ImageDraw.Draw(canvas)
    for x, key in ((0, "source"), (640, "photo")):
        with Image.open(row[key]) as raw:
            im = ImageOps.exif_transpose(raw)
            im.thumbnail((640, 360), Image.Resampling.LANCZOS)
            canvas.paste(im, (x + (640 - im.width) // 2, (360 - im.height) // 2))
    draw.text((10, 363), f"模型   {row['year']} 年     {row['shot']}   F{int(row['frame']):04}",
              font=font, fill="#ecf3f9")
    label = f"实拍   {row['photo_date']} 年     {row['title']}"
    while draw.textlength(label, font=font) > 615:
        label = label[:-2] + "…"
    draw.text((650, 363), label, font=font, fill="#f2d9aa")
    return canvas


def save(image, path):
    tmp = path.with_suffix(".jpg.tmp")
    image.save(tmp, "JPEG", quality=91, subsampling=0)
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    folder = args.folder
    if folder.resolve().parent != Path("stage3/screen").resolve() or not re.fullmatch(
            r"[a-zA-Z0-9_-]+", folder.name):
        parser.error("Expected stage3/screen/<directory>")
    pages = list(layout(folder, args.plan))
    if not pages:
        parser.error(f"No matching JPEGs in {folder}")
    out = BASE / "stage3" / folder.name
    font = ImageFont.truetype("data/fonts/NotoSansCJKsc-Regular.otf", 15)
    if not args.plan:
        out.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, page in pages:
        print(name, "1280 x", 388 * len(page), [r["frame"] for r in page])
        rows.extend(page)
        if args.plan:
            continue
        sheet = Image.new("RGB", (1280, 388 * len(page)))
        for i, row in enumerate(page):
            tile = pair(row, font)
            sheet.paste(tile, (0, i * 388))
            save(tile, out / row["pair"])
        save(sheet, out / name)
    if not args.plan:
        tmp = out / "index.csv.tmp"
        with tmp.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(out / "index.csv")
    print("Plan" if args.plan else "Wrote", len(rows), "pairs,", len(pages), "sheets,", out)


if __name__ == "__main__":
    main()
