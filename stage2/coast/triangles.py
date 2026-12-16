from pathlib import Path
exec((Path.cwd()/'stage2/coast/sites.py').read_text().split('out=dict')[0])
def interp(year):
    heights=[]
    for J,I in [(iy,ix),(iy,ix+1),(iy+1,ix),(iy+1,ix+1)]:
        f=np.clip((year-A[J,I])/.34+1,0,1)
        heights.append(-.9+(np.minimum(6.5,Z[J,I])+.9)*f*f*(3-2*f))
    w0=np.stack([1-np.maximum(u,v),np.maximum(u-v,0),np.maximum(v-u,0),np.minimum(u,v)])
    w1=np.stack([np.maximum(1-u-v,0),np.minimum(u,1-v),np.minimum(v,1-u),np.maximum(u+v-1,0)])
    return np.minimum(np.sum(heights*w0,axis=0),np.sum(heights*w1,axis=0))
ztri=interp(t)
bad=vis&(ztri<1.25)
print('bad',bad.sum())
print(np.stack((cx[bad],cy[bad],t[bad],h[bad],at[bad],ztri[bad]),axis=-1)[:22].round(2))
(root/'stage2/coast/triangles.json').write_text(json.dumps(dict(sampled=int(vis.sum()),triangle_below=int(bad.sum()),min_z=float(ztri[vis].min())),indent=2))
assert not bad.any()
