from pathlib import Path
dst=Path(__file__).resolve().parent
src=dst.parent/'stage1'
s=(src/'look.py').read_text()
s=s[:s.index('def atmosphere')]+'from stage2.sky.film import sky,atmosphere\n'+s[s.index('def material'):]
s=s.replace('    m=bpy.data.materials.new',"""    if key=='water':
        from stage2.water.film import material as sea
        return sea(ctx)
    m=bpy.data.materials.new""")
s=s.replace('        tree=min(1.,max(0,(ctx.year-1945)/40))',"""        clock=link('Forest • year',None)
        @ctx.on_frame
        def update(c):clock.location.x=c.year-1945
        update(ctx)
        tex=g.node('TexCoord');tex.object=clock
        h2=g.node('SeparateXYZ');g.feed(tex.outputs['Object'],h2.inputs[0])
        years=g.fn('SUBTRACT',H.outputs[0],h2.outputs[0])
        tree=g.fn('DIVIDE',years,40)""")
s=s[:s.index('            year=max')] + """            from timing import YEARS,frame_year
            ax=frame_year(ctx.begin);bx=frame_year(ctx.end)
            lo=max(i for i,y in enumerate(YEARS) if y<=ax)
            hi=min(i for i,y in enumerate(YEARS) if y>=bx)
            offset=g.node('VectorMath');offset.operation='ADD';g.feed(pos,offset.inputs[0]);offset.inputs[1].default_value=(5502,5502,0.)
            remap=g.node('VectorMath');remap.operation='DIVIDE';g.feed(offset.outputs[0],remap.inputs[0]);remap.inputs[1].default_value=(16004,13804,10000.)
            for i in range(lo,hi+1):
                year=YEARS[i]
                tex=g.node('TexImage')
                tex.image=bpy.data.images.load(str(ROOT/f'assets/city/surface-{year}.png'))
                tex.image.colorspace_settings.name='Non-Color';tex.extension='CLIP'
                g.feed(remap.outputs[0],tex.inputs[0]);level=tex.outputs[0]
                paving=g.mix(rgb('907c63' if year<1960 else '827f77'),rgb('505252'),g.fn('GREATER_THAN',level,.83))
                layer=g.mix(base,paving,g.fn('MULTIPLY',level,1.32))
                if i==lo:surface=layer
                else:
                    prev=YEARS[i-1]
                    surface=g.mix(surface,layer,g.fn('DIVIDE',g.fn('SUBTRACT',years,prev-1945),year-prev))
            base=surface
""" +s[s.index("        setp('Base Color',base)"):]
s=s[:s.index("    elif key=='water'")]+s[s.index('    else:\n        city='):]
s=s[:s.index('        if city:')]+"""        setp('Base Color',c)
        from stage2.cladding.film import decorate
        decorate(ctx,m,key,g,p,pos)
    atmosphere(ctx,g,p)
    return m
"""+s[s.index('def composite'):]
s+="""
    image=t.nodes.new('CompositorNodeImage');image.location=(760,-340)
    tone=t.nodes.new('CompositorNodeExposure');tone.location=(950,-370);tone.inputs[1].default_value=1.65
    over=t.nodes.new('CompositorNodeAlphaOver');over.location=(1130,0);d.location=(1420,0)
    t.links.new(image.outputs[0],tone.inputs[0]);t.links.new(c.outputs[0],over.inputs[1]);t.links.new(tone.outputs[0],over.inputs[2]);t.links.new(over.outputs[0],d.inputs[0])
    from geometry import ROOT
    def title(ctx):
        fn=str(ROOT/f'stage2/audit/type/{scene.render.resolution_x}/{ctx.shot}-{int(ctx.year)}.png')
        if image.image and image.image.filepath==fn:return
        old=image.image;image.image=bpy.data.images.load(fn)
        if old:bpy.data.images.remove(old)
    return title
"""
(dst/'look.py').write_text(s)
s=(src/'landscape.py').read_text()
i=s.index('    if ctx.shot in');j=s.index('    vertices=')
s=s[:i]+"""    bind=None
    if ctx.shot=='peak':
        from stage2.coast.film import prepare
        z,bind=prepare(ctx,X,Y,z,water,mods)
    else:
""" +''.join('    '+l for l in s[i:j].splitlines(True))+s[j:]
s=s.replace('    direct(\'HK terrain','    ob=direct(\'HK terrain').replace("    ctx.stats['terrain']","    if bind:bind(ob)\n    ctx.stats['terrain']")
s=s.replace("    direct('HK water'", """    if ctx.shot=='saikung':
        from stage2.water.film import ocean
        ocean(ctx)
    else: direct('HK water'""")
s=s.replace('    valid &= (forward', "    if ctx.shot=='peak': valid &= (forward")
(dst/'landscape.py').write_text(s)
