"""Extract projected polygons and highway linework. Run at project root."""
from collections import Counter
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
import os
import re

for env in ("OSMIUM_POOL_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[env] = "1"
if hasattr(os, "sched_setaffinity"):
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:3])

import geopandas as gpd
import numpy as np
import osmium
import pandas as pd
import pyarrow as pa
from pyproj import Transformer
import shapely
from fetch import FILE, check

pa.set_cpu_count(1)
pa.set_io_thread_count(1)

OUT = Path("assets/osm")
ROAD_TAGS = ("bridge", "tunnel", "indoor", "layer", "start_date", "location", "name")
BUILDING_KEYS = ["id", "name", "height", "levels", "start_date", "building"]
METRIC = re.compile(r"(\d+(?:\.\d+)?)\s*(?:m|meters?|metres?|米)?", re.I)
IMPERIAL = re.compile(r"(\d+(?:\.\d+)?)\s*(?:ft|feet|'|′)(?:\s*(\d+(?:\.\d+)?)\s*(?:in|\"|″))?", re.I)
NUMBER = re.compile(r"\d+(?:\.\d+)?")


def height(s):
    s = s.strip()
    if m := METRIC.fullmatch(s):
        return float(m[1])
    if m := IMPERIAL.fullmatch(s):
        return .3048 * float(m[1]) + .0254 * float(m[2] or 0)
    return np.nan


def polygons(geom):
    if geom.is_empty:
        return
    if geom.geom_type == "Polygon":
        if geom.area > 0:
            yield geom
    elif hasattr(geom, "geoms"):
        for part in geom.geoms:
            yield from polygons(part)


class Extract(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.factory = osmium.geom.WKBFactory()
        self.buildings = []
        self.roads = []
        self.tags = []
        self.failed = {}
        self.stats = Counter()
        self.unparsed = Counter()

    def way(self, w):
        t = w.tags
        if t.get("natural") == "coastline":
            self.stats["coastline_ways"] += 1
        hw = t.get("highway")
        if not hw or t.get("area") == "yes":
            return
        self.stats["highway_ways_nonarea"] += 1
        try:
            geom = self.factory.create_linestring(w)
        except (RuntimeError, osmium.InvalidLocationError):
            self.stats["highway_geometry_failed"] += 1
            return
        self.roads.append((hw, bytes.fromhex(geom)))
        self.tags.append((f"w{w.id}", *(t.get(k, "") for k in ROAD_TAGS)))

    def area(self, a):
        t = a.tags
        use = t.get("building")
        if not use or use == "no":
            return
        self.stats["building_areas"] += 1
        key = ("w" if a.from_way() else "r") + str(a.orig_id())
        try:
            geom = self.factory.create_multipolygon(a)
        except (RuntimeError, osmium.InvalidLocationError) as error:
            self.stats["building_geometry_failed"] += 1
            self.failed[key] = dict(error=str(error), name=t.get("name", ""), building=use)
            return
        name = t.get("name") or t.get("name:zh") or t.get("name:en") or ""
        start = t.get("start_date", "")
        h = t.get("height", "").strip()
        l = t.get("building:levels", "").strip()
        metre = height(h)
        levels = float(l) if NUMBER.fullmatch(l) else np.nan
        if h and np.isnan(metre):
            self.unparsed["height " + h] += 1
        if l and np.isnan(levels):
            self.unparsed["levels " + l] += 1
        self.buildings.append((key, name, metre, levels, start, use, bytes.fromhex(geom)))


def write_frame(name, frame, expected):
    assert frame.crs.to_epsg() == 2326
    assert len(frame) > 0 and frame.geometry.geom_type.eq(expected).all()
    assert frame.geometry.is_valid.all() and not frame.geometry.is_empty.any()
    assert np.isfinite(shapely.get_coordinates(frame.geometry)).all()
    dest = OUT / (name + ".parquet")
    tmp = dest.with_suffix(".parquet.part")
    frame.to_parquet(tmp, index=False, compression="zstd")
    test = gpd.read_parquet(tmp, use_threads=False)
    assert test.crs.to_epsg() == 2326
    assert list(test.columns) == list(frame.columns)
    assert len(test) == len(frame)
    assert shapely.equals_exact(test.geometry.array, frame.geometry.array, 0.0).all()
    assert test.drop(columns="geometry").equals(frame.drop(columns="geometry").reset_index(drop=True))
    tmp.replace(dest)
    return dict(rows=len(frame), bounds_epsg2326=frame.total_bounds.tolist(), geometry=expected,
                crs="EPSG:2326", all_valid=True, roundtrip_ok=True, bytes=dest.stat().st_size)


def recover_invalid_ways(failed):
    """Keep the four inferred repairs separate from directly assembled building polygons."""
    ids = [int(k[1:]) for k in failed if k.startswith("w")]
    assert ids and len(ids) == len(failed)
    t = Transformer.from_crs(4326, 2326, always_xy=True)
    ways = (osmium.FileProcessor(str(FILE)).with_locations()
            .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
            .with_filter(osmium.filter.IdFilter(ids)))
    output = []
    for w in ways:
        assert w.is_closed()
        key = f"w{w.id}"
        geom = shapely.Polygon([t.transform(n.lon, n.lat) for n in w.nodes])
        repaired = shapely.make_valid(geom)
        largest = max(polygons(repaired), key=lambda part: part.area)
        assert largest.area / repaired.area > 0.99
        failed[key].update(reason=shapely.is_valid_reason(geom), retained_m2=largest.area,
                           discarded_m2=repaired.area - largest.area)
        tags = w.tags
        floors = tags.get("building:levels", "").strip()
        output.append((key, tags.get("name", ""), height(tags.get("height", "")),
                       float(floors) if NUMBER.fullmatch(floors) else np.nan,
                       tags.get("start_date", ""), tags["building"], largest))
    assert len(output) == len(failed)
    fixed = gpd.GeoDataFrame(output, columns=BUILDING_KEYS + ["geometry"], geometry="geometry", crs=2326)
    return write_frame("buildings_repaired", fixed, "Polygon")


def process(handler):
    # Parse WKB in bulk to minimize pyosmium callback work.
    stats = dict(counts=handler.stats, unparsed=dict(sorted(handler.unparsed.items())))
    stats["failed_buildings"] = handler.failed
    stats["software"] = {p: version(p) for p in ("osmium", "geopandas", "shapely", "numpy", "pyproj", "pandas", "pyarrow")}
    roads, lines = zip(*handler.roads)
    road = gpd.GeoDataFrame({"highway": roads}, geometry=shapely.from_wkb(lines), crs=4326).to_crs(2326)
    mask = road.is_valid & (road.length > 0)
    road = road.loc[mask].reset_index(drop=True)
    tags = pd.DataFrame(handler.tags, columns=["id", *ROAD_TAGS]).loc[mask].reset_index(drop=True)
    assert tags.id.is_unique and len(tags) == len(road)
    tmp = OUT / "roads_tags.parquet.part"
    tags.to_parquet(tmp, index=False, compression="zstd")
    assert pd.read_parquet(tmp, use_threads=False).equals(tags)
    tmp.replace(OUT / "roads_tags.parquet")
    stats["roads_tags"] = {k: int(tags[k].ne("").sum()) for k in tags.columns}
    stats["roads"] = write_frame("roads", road, "LineString")
    stats["roads"].update(length_km=road.length.sum() / 1000, highway=road.highway.value_counts().to_dict())
    print("Roads", len(road), flush=True)
    del road, roads, lines, tags
    columns = BUILDING_KEYS + ["wkb"]
    b = pd.DataFrame(handler.buildings, columns=columns)
    shapes = shapely.from_wkb(b.pop("wkb").to_numpy())
    b = gpd.GeoDataFrame(b, geometry=shapes, crs=4326).to_crs(2326)
    invalid = ~b.is_valid
    handler.stats["building_repairs"] = int(invalid.sum())
    if invalid.any():
        b.loc[invalid, "geometry"] = b.loc[invalid, "geometry"].make_valid()
    pieces = []
    for key, name, h, l, date, use, geom in b.itertuples(index=False, name=None):
        parts = list(polygons(geom))
        if not parts:
            handler.stats["building_empty"] += 1
        for i, part in enumerate(parts, 1):
            k = key if len(parts) == 1 else f"{key}.{i}"
            pieces.append((k, name, h, l, date, use, part))
    b = gpd.GeoDataFrame(pieces, columns=columns[:-1] + ["geometry"], geometry="geometry", crs=2326)
    b = b.sort_values("id", ignore_index=True)
    assert b.id.is_unique
    stats["buildings"] = write_frame("buildings", b, "Polygon")
    stats["buildings"].update(named=int(b.name.ne("").sum()), levels=int(b.levels.notna().sum()),
                              height=int(b.height.notna().sum()), start_date=int(b.start_date.ne("").sum()),
                              zero_height=int(b.height.eq(0).sum()), zero_levels=int(b.levels.eq(0).sum()),
                              duplicate_geometry=int(b.geometry.duplicated().sum()),
                              date_yyyy=int(b.start_date.str.fullmatch(r"\d{4}").sum()),
                              min_height=float(b.height.min()), max_height=float(b.height.max()),
                              min_levels=float(b.levels.min()), max_levels=float(b.levels.max()),
                              holes=int(shapely.get_num_interior_rings(b.geometry.array).sum()),
                              building=b.building.value_counts().to_dict())
    print("Buildings", len(b), flush=True)
    stats["buildings_repaired"] = recover_invalid_ways(handler.failed)
    return stats


if __name__ == "__main__":
    check(FILE)
    handler = Extract()
    handler.apply_file(str(FILE), locations=True, idx="flex_mem")
    print("Input read", handler.stats, flush=True)
    stats = process(handler)
    with osmium.io.Reader(str(FILE), osmium.osm.NOTHING) as reader:
        stats["replication_time"] = reader.header().get("osmosis_replication_timestamp")
    stats["sha256"] = {}
    for path in (FILE, OUT / "buildings.parquet", OUT / "buildings_repaired.parquet",
                 OUT / "roads.parquet", OUT / "roads_tags.parquet"):
        with path.open("rb") as stream:
            stats["sha256"][str(path)] = file_digest(stream, "sha256").hexdigest()
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n")
