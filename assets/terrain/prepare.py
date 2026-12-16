"""Build a south-first gridded Hong Kong DTM from the Lands Department archive."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import zipfile

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "GDAL_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "terrain"
DTM = DATA / "Whole_HK_DTM_5m.zip"
ASC = DTM.with_suffix(".asc")
SHA = "785718f462ae6de3c9e1fed2bf9fe5affe1c1d739c0a969fd62cf3680b4b33ab"
ASC_SHA = "f347015e3986e91555db870621b34500216d5fa83d883d4aa890efbada3b84d0"
URL = "https://www.landsd.gov.hk/landsd_psi_data/SMO/data/Whole_HK_DTM_5m.zip"
X0, Y0 = -35000, -17000


def fetch():
    DATA.mkdir(exist_ok=True, parents=True)
    if not DTM.exists():
        tmp = DTM.with_suffix(".part")
        subprocess.run(["curl", "-fsSL", "--connect-timeout", "12", "--max-time", "120",
                        "-D", DATA / "response.txt", "-o", tmp, URL], check=True)
        tmp.replace(DTM)
    with DTM.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != SHA:
            raise ValueError("The Lands Department archive has changed. Check metadata before proceeding.")
    with zipfile.ZipFile(DTM) as archive:
        intact = False
        if ASC.exists() and ASC.stat().st_size == archive.getinfo(ASC.name).file_size:
            with ASC.open("rb") as src:
                intact = hashlib.file_digest(src, "sha256").hexdigest() == ASC_SHA
        if not intact:
            tmp = ASC.with_suffix(".tmp")
            with archive.open(ASC.name) as src, tmp.open("wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 ** 2)
            tmp.replace(ASC)


def read_grid():
    fetch()
    with ASC.open("rb") as fp:
        args = dict(fp.readline().decode("ascii").split() for _ in range(6))
        dx = float(args["cellsize"])
        assert dx == 5
        assert float(args["xllcorner"]) + dx / 2 - 835000 == X0
        assert float(args["yllcorner"]) + dx / 2 - 817000 == Y0
        raw = np.loadtxt(fp, dtype=np.int16)
    assert raw.shape == (int(args["nrows"]), int(args["ncols"])) == (9601, 12751)
    assert not np.any(raw == int(args["NODATA_value"]))
    raw = raw[::-1, :].copy()
    tmp = HERE / "original5.tmp.npy"
    np.save(tmp, raw, allow_pickle=False)
    tmp.replace(HERE/"original5.npy")
    return raw


def save_dem(z):
    assert z.shape == (4801, 6376)
    assert np.isfinite(z).all()
    tmp = HERE / "dem.tmp.npz"
    np.savez(tmp, z=np.ascontiguousarray(z, dtype=np.float32), x0=X0, y0=Y0, step=10)
    tmp.replace(HERE/"dem.npz")


def remove_decks(z, step):
    """Reconstruct selected harbour crossings using DTM transects.

    Positions refer to the original HK80 grid in metres. The paths track the
    centre of the elevated *raster cells*, not engineering centre lines.
    Estimate the ground only from lower sections on each side of each deck.
    """
    def transects(xyz, flip=False, fade=90):
        # (distance along x, transverse centre y, transverse half width)
        # Swap x and y for the near north-south crossing.
        a = z.T if flip else z
        s,c,r=np.asarray(xyz, dtype=float).T
        for u in np.arange(s[0],s[-1]+step,step):
            mid=np.interp(u,s,c)
            half=np.interp(u,s,r)
            x=int((u-800000)/step)
            y0=int(np.floor((mid-half-800000)/step))
            y1=int(np.ceil((mid+half-800000)/step))
            line=a[y0:y1+1,x]
            ground=np.linspace(line[0],line[-1],len(line))
            # Taper at the joins to the approaches, never raise a low site.
            t=np.clip(min(u-s[0],s[-1]-u)/fade,0,1)
            line -= t*t*(3-2*t) * np.maximum(0,line-ground)

    # Kap Shui Mun, Ma Wan viaduct and Tsing Ma.
    transects([
        (823370,822510,50),(823600,822675,55),(824000,822955,55),
        (824100,823030,60),(824200,823090,60),(824300,823140,60),
        (824440,823190,60),(824700,823265,60),(825700,823565,65),
        (826460,823790,70),(826710,823870,85)])
    # Ting Kau, north-south orientation
    transects([(824420,826555,70),(824600,826460,60),
               (825300,826120,65),(825620,825970,85)],flip=True)
    # Stonecutters and approaches.
    transects([(829060,821700,120),(829300,821550,110),(829500,821400,145),
               (829700,821210,125),(830100,820875,135),(830500,820550,130),
               (830900,820220,105),(831100,820150,90),(831200,820140,90),
               (831300,820165,90),(831600,820380,85)])
    # Crossings of Rambler Channel
    transects([(829040,824475,50),(829680,824600,50),(829830,824665,55)],fade=60)
    transects([(829150,824370,50),(829650,824180,50),(829950,824060,50)],fade=60)
    transects([(829380,823215,120),(829700,823295,120),(830060,823415,140)],fade=60)
    return z


def limit_parker(z, step):
    # Two compact spikes north-east of Mount Parker's 532 m summit.
    # Apply the LandsD summit height only as an upper bound at these sites.
    for e, n in [(840850,814345),(841070,814390)]:
        i, j = round((n-800000)/step), round((e-800000)/step)
        radius = int(np.ceil(35 / step))
        view = z[i-radius:i+radius+1,j-radius:j+radius+1]
        yy, xx = np.ogrid[i-radius:i+radius+1,j-radius:j+radius+1]
        within = (yy*step+800000-n)**2+(xx*step+800000-e)**2<=35**2
        view[within] = np.minimum(view[within],532)
    return z


if __name__ == "__main__":
    high = read_grid()
    print("5 m", high.shape, high.min(), high.max(), np.count_nonzero(high), flush=True)
    z = remove_decks(high[::2, ::2].astype(np.float32),10)
    print("10 m deck corrections",np.count_nonzero(z != high[::2, ::2]))
    limit_parker(z,10)
    print("10 m all corrections",np.count_nonzero(z != high[::2, ::2]))
    save_dem(z)
