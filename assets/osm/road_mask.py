"""Rasterise current road centrelines for the Victoria Harbour material."""
import json
import os
from pathlib import Path

for env in ("GDAL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[env] = "1"
if hasattr(os, "sched_setaffinity"):
    os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:3])

from hashlib import file_digest
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow as pa
import rasterio
from rasterio.features import rasterize
from rasterio.transform import Affine
import shapely

pa.set_cpu_count(1)
pa.set_io_thread_count(1)

OUT = Path("assets/osm")
SHAPE = (6901, 8001)
ORIGIN = (835000, 817000)
START = (-5500, -5500)
STEP = 2
# Full rendered width in metres per mapped carriageway. Later classes win at junctions.
WIDTHS = {
    2: {"service": 3.5, "living_street": 4, "residential": 5.8, "unclassified": 5.5,
        "tertiary": 7, "tertiary_link": 5},
    1: {"primary": 10.5, "primary_link": 5.8, "secondary": 8.5, "secondary_link": 5.5},
    3: {"motorway": 12, "motorway_link": 7, "trunk": 11, "trunk_link": 6.5},
}


def load_roads():
    hashes = json.loads((OUT / "stats.json").read_text())["sha256"]
    for name in ["roads.parquet", "roads_tags.parquet"]:
        path = OUT / name
        with path.open("rb") as f:
            assert hashes[str(path)] == file_digest(f, "sha256").hexdigest()
    roads = gpd.read_parquet(OUT / "roads.parquet", use_threads=False)
    tags = pd.read_parquet(OUT / "roads_tags.parquet", use_threads=False)
    assert roads.crs.to_epsg() == 2326 and roads.index.equals(tags.index)
    assert tags.id.is_unique
    return roads.join(tags)


def main():
    roads = load_roads()
    x, y = np.add(ORIGIN, START)
    # Positive Y pixel size, first cell centred at local (-5500, -5500).
    tx = Affine(STEP, 0, x - STEP / 2, 0, STEP, y - STEP / 2)
    assert tx * (0.5, 0.5) == (829500, 811500)
    assert tx * (SHAPE[1] - 0.5, SHAPE[0] - 0.5) == (845500, 825300)
    w, h = SHAPE[1] * STEP, SHAPE[0] * STEP
    aoi = shapely.box(tx.c - 6, tx.f - 6, tx.c + w + 6, tx.f + h + 6)
    roads = roads.loc[roads.intersects(aoi)].copy()
    counts = {"all_in_padded_region": len(roads)}
    for label, column, acceptable in (
        ("motor_vehicles", "highway", set().union(*WIDTHS.values())),
        ("without_tunnels", "tunnel", {"", "no"}),
        ("without_bridges", "bridge", {"", "no"}),
        ("without_indoor", "indoor", {"", "no"}),
        ("surface_location", "location", {"", "surface"}),
        ("ground_layer", "layer", {"", "0"}),
    ):
        roads = roads.loc[roads[column].isin(acceptable)]
        counts[label] = len(roads)

    mask = np.zeros(SHAPE, dtype=np.uint8)
    evidence = {}
    for value, widths in WIDTHS.items():
        group = roads.loc[roads.highway.isin(widths)]
        radius = group.highway.map(widths).to_numpy(dtype=float) / 2
        surfaces = shapely.buffer(group.geometry.array, radius, quad_segs=4)
        assert shapely.is_valid(surfaces).all()
        rasterize(surfaces, out=mask, transform=tx, default_value=value, all_touched=False)
        # Every retained centreline vertex in bounds must map to this class before overlays.
        coords = shapely.get_coordinates(group.geometry.array)
        ji = np.rint((coords - (x, y)) / STEP).astype(int)
        ji = ji[((ji >= 0) & (ji < SHAPE[::-1])).all(axis=1)]
        assert len(ji) and np.all(mask[ji[:, 1], ji[:, 0]] == value)
        evidence[value] = {"lines": len(group), "checked_vertices": len(ji)}
    tmp = OUT / "roads.part.npy"
    np.save(tmp, mask, allow_pickle=False)
    result = np.load(tmp, mmap_mode="r", allow_pickle=False)
    assert result.shape == SHAPE and result.dtype == np.uint8
    assert np.array_equal(result, mask)
    unique, pixels = np.unique(result, return_counts=True)
    assert unique.tolist() == [0, 1, 2, 3] and pixels.sum() == result.size
    with tmp.open("rb") as f:
        digest = file_digest(f, "sha256").hexdigest()
    stats = {
        "sha256": digest, "dtype": "uint8", "shape": list(SHAPE), "step_m": STEP,
        "first_xy_local": START, "last_xy_local": [10500, 8300], "epsg2326_origin": ORIGIN,
        "rasterio": rasterio.__version__, "widths_m": WIDTHS, "counts_after_filters": counts,
        "vertex_checks_before_overlays": evidence, "priority_high_to_low": [3, 1, 2],
        "highway": roads.highway.value_counts().to_dict(), "pixels_0_1_2_3": pixels.tolist(),
    }
    tmp.replace(OUT / "roads.npy")
    (OUT / "roads_stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
