"""Exportacion a Unity: FBX para el motor y .blend como archivo original."""
import bpy, os


def guardar_blend(ruta):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=ruta)
    return ruta


def triangular(obj):
    """
    Unity necesita triangulos para calcular el espacio tangente; con n-gons el
    exportador no genera tangentes y los mapas normales se ven planos.
    """
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    m = obj.modifiers.new("Triangulate", 'TRIANGULATE')
    m.quad_method = 'SHORTEST_DIAGONAL'
    m.ngon_method = 'BEAUTY'
    m.keep_custom_normals = True
    bpy.ops.object.modifier_apply(modifier="Triangulate")
    return obj


def exportar_fbx(objetos, ruta, con_animacion=False, triangular_antes=True):
    """
    Ajustes pensados para Unity: escala 1 (1 unidad de Blender = 1 metro =
    1 unidad de Unity), Y arriba, sin huesos hoja sobrantes.
    """
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    if triangular_antes:
        for o in objetos:
            if o.type == 'MESH':
                triangular(o)
    bpy.ops.object.select_all(action='DESELECT')
    tipos = {'MESH'}
    for o in objetos:
        o.select_set(True)
        if o.type == 'ARMATURE':
            tipos.add('ARMATURE')
    bpy.context.view_layer.objects.active = objetos[0]

    bpy.ops.export_scene.fbx(
        filepath=ruta,
        use_selection=True,
        apply_scale_options='FBX_SCALE_NONE',
        global_scale=1.0,
        axis_forward='-Z',
        axis_up='Y',
        object_types=tipos,
        use_mesh_modifiers=True,
        mesh_smooth_type='FACE',
        use_tspace=True,
        add_leaf_bones=False,
        primary_bone_axis='Y',
        secondary_bone_axis='X',
        bake_anim=con_animacion,
        bake_anim_use_all_bones=con_animacion,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=con_animacion,
        path_mode='STRIP',
    )
    return ruta


def informe(obj):
    m = obj.data
    tris = sum(len(p.vertices) - 2 for p in m.polygons)
    return {"objeto": obj.name, "vertices": len(m.vertices),
            "caras": len(m.polygons), "triangulos": tris,
            "materiales": len(obj.material_slots),
            "uv": len(m.uv_layers) > 0}


def con_lod(obj, nombre, tam=1.1):
    """
    Devuelve [LOD0, LOD1]. El LOD1 quita las piezas menudas (barrotes, bastidores, clavos),
    que de lejos no se ven y son casi todos los triangulos. Comparte UV y atlas. Unity crea
    el LODGroup solo, por la terminacion de los nombres.
    """
    import bmesh
    obj.name = nombre + "_LOD0"
    l = obj.copy(); l.data = obj.data.copy(); l.name = nombre + "_LOD1"; bpy.context.collection.objects.link(l)
    bm = bmesh.new(); bm.from_mesh(l.data); vistos, fuera = set(), []
    for v0 in bm.verts:
        if v0 in vistos: continue
        pila, isla = [v0], []; vistos.add(v0)
        while pila:
            v = pila.pop(); isla.append(v)
            for ed in v.link_edges:
                o = ed.other_vert(v)
                if o not in vistos: vistos.add(o); pila.append(o)
        e = sorted(max(v.co[i] for v in isla) - min(v.co[i] for v in isla) for i in range(3))
        if e[1] < tam * .5: fuera += isla          # barras, clavos y marcos finos
    bmesh.ops.delete(bm, geom=fuera, context='VERTS'); bm.to_mesh(l.data); bm.free()
    print(f"[LOD] {nombre}: {sum(len(p.vertices)-2 for p in obj.data.polygons)} -> {sum(len(p.vertices)-2 for p in l.data.polygons)} triangulos")
    return [obj, l]


def lod_figura(obj, nombre, proporcion=.20):
    """[LOD0, LOD1] de un personaje: el lejano se simplifica conservando UV, pesos y esqueleto."""
    obj.name = nombre + "_LOD0"
    l = obj.copy(); l.data = obj.data.copy(); l.name = nombre + "_LOD1"; bpy.context.collection.objects.link(l)
    m = l.modifiers.new("Lejos", 'DECIMATE'); m.ratio = proporcion
    bpy.ops.object.select_all(action='DESELECT'); l.select_set(True); bpy.context.view_layer.objects.active = l
    bpy.ops.object.modifier_move_to_index(modifier="Lejos", index=0); bpy.ops.object.modifier_apply(modifier="Lejos")
    print(f"[LOD] {nombre}: {sum(len(p.vertices)-2 for p in obj.data.polygons)} -> {sum(len(p.vertices)-2 for p in l.data.polygons)} triangulos")
    return [obj, l]
