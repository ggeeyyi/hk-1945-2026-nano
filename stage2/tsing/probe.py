"""Diagnose animation evaluation under Blender 4.5.17."""
import sys, bpy
from pathlib import Path
sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/'tools/film')]
from geometry import Context,link
c=Context(6421,begin=6421,end=6840)
ob=link('TS probe',None)
c.key_object(ob,lambda f: ((0.,f-6630.,0.),(0.,0.,0.),(1.,1.,1.)))
anim=ob.animation_data
scene=bpy.context.scene
scene.frame_end=8160
print('BEFORE active',anim.action_slot,'slots',list(anim.action.slots), 'curve',anim.action.fcurves[0].evaluate(6631))
for n in (6421,6631,6840):
    scene.frame_set(n)
    print('BEFORE',n,ob.location.y)
anim.action_slot=anim.action.slots[0]
for n in (6421,6631,6840):
    scene.frame_set(n)
    print('AFTER',n,ob.location.y)
