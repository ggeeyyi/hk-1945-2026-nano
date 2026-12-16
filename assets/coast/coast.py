"""Sea-facing land in HK80 metres reduced by E835000 N817000.

Invoke in the project's ordinary Python, not inside Blender. No scene state.
Uses OSM contributors' data (ODbL 1.0) and HKSAR Lands Department sheets,
see SOURCES.md for the modelled domain and interpolation assumptions.
"""
from pathlib import Path
from functools import lru_cache
import shapely as s
import math
import runpy

base=Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def present():
    return s.from_wkb((base/'current.wkb').read_bytes())

@lru_cache(maxsize=1)
def zones():
    module=runpy.run_path(str(base/'fronts.py'))
    projects=module['projects']()
    keep=s.union_all([s.Polygon(v) for v in module['islets'].values()])
    old_breakwater=s.LineString([(-403,2760),(-351,2420),(-304,2118),(-246,2007),
                                 (-167,1935),(-96,1900),(-53,1880)]).buffer(10)
    keep=s.union(keep,old_breakwater)
    rw=module['rw']
    first_strip=s.Polygon([rw(a,b) for a,b in ((-140,-162),(2630,-162),(2630,190),(-140,190))])
    g=present()
    for p in projects:
        area=s.Polygon(p['shore']+p['outer'])
        assert area.is_valid, (p['key'],s.is_valid_reason(area))
        p['mask']=s.difference(area,keep)
        if p['key']=='tokwa':
            p['mask']=p['mask'].difference(first_strip)
        p['front']=s.LineString(p['shore'])
        p['rw']=module['rw']
        if p['key']=='stone':
            p['front']=s.Polygon(module['islets']['stone']).boundary
    # Later reclamations take precedence. Measure the furthest point that is
    # eventually filled by each stage to avoid any instant changes at handover.
    newer=s.Polygon()
    for p in reversed(projects):
        active=s.difference(p['mask'],newer)
        footprint=s.intersection(g,active)
        if footprint.area<1:
            raise ValueError(f'Empty reclamation zone: {p["key"]}')
        p['footprint']=footprint
        pts=s.points(s.get_coordinates(s.segmentize(footprint,15)))
        p['depth']=max(s.distance(pts,p['front']),default=1.)*1.025+9
        # The last point submerged inside a basin can lie away from the rim.
        while not p['front'].buffer(p['depth'],quad_segs=12).covers(footprint):
            p['depth']*=1.08
        newer=s.union(newer,p['mask'])
        p['mask']=active
    return projects

def pending(p,t):
    """Seaward portion not yet filled, moving continuously from the dated front."""
    r=(t-p['start'])/(p['finish']-p['start'])
    if r<=0:return p['mask']
    if r>=1:return s.Polygon()
    if 'runway' in p:
        # Stop perpendicular to the runway axis. Also reclaim the base apron
        # laterally from the old harbour edge, as the actual pointed headland
        # is not perpendicular to the runway.
        rw=p['rw']
        start=p['runway']
        if start:
            q=start+r*(3580-start)
            face=s.Polygon([rw(x,y) for x,y in [(q,-2000),(q,2000),(4200,2000),(4200,-2000)]])
            return s.intersection(p['mask'],face)
        q=-550+r*(2624+550)
        extension=s.Polygon([rw(x,y) for x,y in [(-1600,-2400),(-1600,2400),(q,2400),(q,-2400)]])
        apron=p['front'].buffer(3500*r,quad_segs=12)
        return s.difference(p['mask'],s.intersection(apron,extension))
    return s.difference(p['mask'],p['front'].buffer(p['depth']*r,quad_segs=12))

def polygons(geom):
    if geom.geom_type in ('Polygon','MultiPolygon'):
        return geom
    return s.union_all([p for p in s.get_parts(geom) if p.geom_type in ('Polygon','MultiPolygon')])

@lru_cache(maxsize=12)
def land(year):
    """Return Polygon/MultiPolygon for any fractional project year, endpoints clamped.

    Mainland closed against the Hong Kong boundary. As in OSM coastlines, inland
    water is inside the land envelope. Only harbour project masks change with time.
    """
    t=float(year)
    if not math.isfinite(t): raise ValueError('A finite year is required')
    if t>=2018.9:return present()
    cuts=[pending(p,t) for p in zones() if t<p['finish']]
    cut=s.union_all(cuts,grid_size=0.01)
    return polygons(s.difference(present(),cut))
