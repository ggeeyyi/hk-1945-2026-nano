import sys
from pathlib import Path
from PIL import Image,ImageDraw
d=Path(sys.argv[1])
names=sorted(p for p in d.glob('[0-9][0-9][0-9][0-9].jpg'))
out=Image.new('RGB',(1280,360*((len(names)+1)//2)))
for i,p in enumerate(names):
    im=Image.open(p).resize((640,360),Image.Resampling.LANCZOS)
    out.paste(im,(640*(i%2),360*(i//2)))
out.save(d/'review.jpg',quality=92)
