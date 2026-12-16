from survey import *
from shapely.geometry import box
for x,y,w,h in zip(*[iter(map(int,sys.argv[1:]))]*4):
    area=box(835000+x-w,817000+y-h,835000+x+w,817000+y+h)
    nearby=lands[lands.geometry.intersects(area)&(lands.geometry.area>300)]
    print(nearby[['BuildingNameEN','TopHeight','BaseHeight','Shape_Area']].to_string())
