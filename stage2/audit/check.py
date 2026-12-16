"""Validate rendered frames and their JSON records for assembly."""
import hashlib, io, json, math, struct, zlib
from PIL import Image

# First frame of each shot in the approved 60 fps cut.
CUTS = ((1, 'saikung'), (361, 'lion'), (721, 'peak'), (5041, 'lion'),
        (5461, 'saikung'), (5941, 'ngong'), (6421, 'tsing'), (6841, 'taio'), (7261, 'tst'))

def shot(f):
    return next(name for start, name in reversed(CUTS) if f >= start)

def current(path,size,meta=None):
    # Pillow.load alone can accept a PNG with missing trailer or invalid IDAT CRC.
    buf=path.read_bytes()
    if meta is not None:meta['file_hash']=hashlib.sha256(buf).hexdigest()
    if path.suffix.lower()=='.png':
        if buf[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('not a PNG')
        p=8
        while True:
            n,tag=struct.unpack_from('>I4s',buf,p)
            q=p+n+8
            if q+4>len(buf):raise ValueError('truncated '+str(tag))
            if zlib.crc32(memoryview(buf)[p+4:q])!=struct.unpack_from('>I',buf,q)[0]:
                raise ValueError('bad CRC '+str(tag))
            p=q+4
            if tag==b'IEND':
                if n or p!=len(buf):raise ValueError('bad PNG trailer')
                break
    with Image.open(io.BytesIO(buf)) as im:
        if im.size!=size:raise ValueError('size %sx%s'%im.size)
        im.load()
        return im.convert('RGB')

def read(f,path,size,metadata):
    meta={} if metadata else None
    try:
        img=current(path,size,meta)
    except (OSError,ValueError,SyntaxError,struct.error,Image.DecompressionBombError) as e:
        return f,None,str(e),None
    if metadata:
        try:
            m=json.loads(path.with_suffix('.json').read_text())
            target=1945+min(81,max(0,(f-1081)*81/3600))
            tests={'sha256':m['sha256']==meta['file_hash'],'frame':m['frame']==f,
                   'year':abs(m['year']-target)<.0001,'width':m['width']==size[0],
                   'shot':m['shot']==shot(f),'engine':m['engine']=='CYCLES',
                   'gpu':bool(m['gpu']),'oidn_gpu':m['oidn_gpu'] is True,
                   'view':m['transform']=='AgX','composite':m['composite']=='GPU'}
            nums=[*m['eye'],*m['target'],m['lens'],m['alt'],m['az']]
            if len(nums)!=9 or not all(map(math.isfinite,nums)):raise ValueError('bad pose')
            meta.update({k:m[k] for k in ('eye','target','lens','alt','az','revision','mode')})
            meta['failed']=','.join(k for k,v in tests.items() if not v)
        except (OSError,KeyError,ValueError,TypeError) as e:meta['failed']=str(e)
    return f,img,hashlib.sha256(img.tobytes()).hexdigest(),meta
