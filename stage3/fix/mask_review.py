"""Review layout of the data texture only. North up."""
import numpy as np,sys
from PIL import Image,ImageDraw
from pathlib import Path
d=Path('stage3/fix')/sys.argv[1]
a=np.array(Image.open('stage3/streets/blocks.png'))[::-1]
def pos(x,y):return round((x+2112)/1.25),round((y+2080)/1.25)
left,bottom=pos(-1800,-1750)
right,top=pos(-550,-400)
a=a[bottom:top,left:right][::-1]
qa=Image.fromarray(np.stack((a[:,:,0],a[:,:,1],a[:,:,2]//4),axis=2)).resize((1250,1350))
draw=ImageDraw.Draw(qa)
for i in range(0,1300,100):
    draw.text((i,0),str(i-1800),fill='white');draw.text((i,1300),str(i-1800),fill='white')
    draw.text((0,i),str(-i-400),fill='white')
    for j in range(0,1400,100):draw.line((i-1,j,i+1,j),fill='white')
qa.save(d/'streets.jpg',quality=88)
