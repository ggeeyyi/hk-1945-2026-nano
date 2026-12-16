"""Let Cycles retain static bottom-level BVHs for high-poly, non-emitting meshes.

No additional mesh data or duplicate ray hits. Two sets of ray visibility
are partitioned between linked users of exactly the same data and transform.
"""
def split_static(scene, threshold=20000, *, method='transmission', names=None):
    """Use only for audited, stationary meshes without per-frame callbacks."""
    flags=('visible_camera','visible_shadow','visible_diffuse','visible_glossy',
           'visible_transmission','visible_volume_scatter')
    secondary={'shared':flags[2:], 'transmission':('visible_transmission',)}[method]
    primary=tuple(k for k in flags if k not in secondary)
    count=0
    for ob in list(scene.objects):
        if names is not None and ob.name not in names:
            continue
        if ob.type!='MESH' or ob.hide_render or ob.data.users!=1:
            continue
        mesh=ob.data
        if len(mesh.polygons)<threshold or ob.parent or ob.constraints or ob.modifiers:
            continue
        if ob.animation_data or mesh.shape_keys or mesh.animation_data or ob.is_instancer:
            continue
        if ob.is_holdout or ob.is_shadow_catcher or any(s.link=='OBJECT' for s in ob.material_slots):
            continue
        if any(m and m.cycles.emission_sampling!='NONE' for m in mesh.materials):
            continue
        before=tuple(getattr(ob,k) for k in flags)
        if not any(getattr(ob,k) for k in primary) or not any(getattr(ob,k) for k in secondary):
            continue
        bounce=ob.copy()
        bounce.name=('Indirect • ' if method=='shared' else 'Transmission • ')+ob.name
        for key in primary:
            setattr(bounce,key,False)
        for key in secondary:
            setattr(ob,key,False)
        ob.users_collection[0].objects.link(bounce)
        assert ob.data==bounce.data
        assert all(int(getattr(ob,k))+int(getattr(bounce,k))==v for k,v in zip(flags,before))
        print('SHARED',ob.name,len(mesh.polygons),ob.location[:],flush=True)
        count+=len(mesh.polygons)
    print('TOTAL_SHARED_POLYGONS',count,flush=True)
    return count
