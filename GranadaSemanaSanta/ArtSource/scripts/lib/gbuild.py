"""
Ayudantes de modelado. La idea es trabajar como un modelador, no apilar cubos:
perfiles torneados, molduras extruidas por un recorrido, calados hechos con
booleanas reales, biseles y subdivision.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix


def limpiar_escena():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.length_unit = 'METERS'


def _activar(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return obj


def nuevo_objeto(name, verts, faces, edges=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, edges or [], faces)
    mesh.validate()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------- torneado

def torno(perfil, name, segmentos=24, eje='Z', cerrar=True):
    """
    Objeto de revolucion a partir de un perfil 2D.
    `perfil` = [(radio, altura), ...] de abajo arriba. Asi se hacen los varales,
    los candeleros, las jarras, la peana y los balaustres.
    """
    verts = [(r, 0.0, z) for (r, z) in perfil]
    edges = [(i, i + 1) for i in range(len(verts) - 1)]
    obj = nuevo_objeto(name, verts, [], edges)
    _activar(obj)
    scr = obj.modifiers.new("Screw", 'SCREW')
    scr.axis = eje
    scr.steps = segmentos
    scr.render_steps = segmentos
    scr.use_merge_vertices = True
    scr.use_normal_calculate = True
    scr.angle = math.radians(360.0)
    bpy.ops.object.modifier_apply(modifier="Screw")
    if cerrar:
        tapar_huecos(obj)
    return obj


def tapar_huecos(obj):
    _activar(obj)
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(obj.data)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.update_edit_mesh(obj.data)
    bpy.ops.object.mode_set(mode='OBJECT')
    return obj


# ---------------------------------------------------------------- molduras

def moldura_rectangular(perfil, ancho, fondo, name, radio_esquina=0.0):
    """
    Extruye un perfil 2D a lo largo de un rectangulo: cornisas, canto de la
    canastilla, marco del techo de palio. `perfil` = [(dx, dy), ...] en metros,
    donde dx sale hacia afuera y dy es la altura.
    """
    hw, hd = ancho * 0.5, fondo * 0.5
    if radio_esquina > 0.0:
        recorrido = []
        pasos = 4
        esquinas = [(hw, hd), (hw, -hd), (-hw, -hd), (-hw, hd)]
        for i, (cx, cz) in enumerate(esquinas):
            sx = 1 if cx > 0 else -1
            sz = 1 if cz > 0 else -1
            base = math.atan2(sz, sx)
            for s in range(pasos + 1):
                a = base + math.pi / 4 - (s / pasos) * (math.pi / 2)   # el recorrido es horario
                recorrido.append((cx - sx * radio_esquina + math.cos(a) * radio_esquina,
                                  cz - sz * radio_esquina + math.sin(a) * radio_esquina))
    else:
        recorrido = [(hw, hd), (hw, -hd), (-hw, -hd), (-hw, hd)]

    verts, faces = [], []
    n = len(recorrido)
    m = len(perfil)
    for i, (px, pz) in enumerate(recorrido):
        d = math.hypot(px, pz)
        nx, nz = (px / d, pz / d) if d > 1e-6 else (1.0, 0.0)
        for (dx, dy) in perfil:
            verts.append((px + nx * dx, pz + nz * dx, dy))
    for i in range(n):
        j = (i + 1) % n
        for k in range(m - 1):
            a = i * m + k
            b = i * m + k + 1
            c = j * m + k + 1
            d = j * m + k
            faces.append((a, b, c, d))
    return nuevo_objeto(name, verts, faces)


# ---------------------------------------------------------------- calados

def arco_apuntado(ancho, alto, fondo, name="Arco", segs=10):
    """
    Un arco apuntado como UNA sola pieza cerrada.

    Importante: el solucionador exacto de booleanas no admite cortadores que se
    autointersectan. Montar el arco con un cilindro metido dentro de un prisma
    devuelve un resultado vacio, asi que el perfil se genera entero y se extruye.
    """
    hw = ancho * 0.5
    arranque = alto * 0.52          # altura donde empieza a cerrar el arco
    perfil = [(-hw, 0.0), (-hw, arranque)]
    # dos arcos de circunferencia que se cortan en la clave
    for i in range(1, segs):
        t = i / float(segs)
        x = -hw * (1.0 - t)
        y = arranque + (alto - arranque) * math.sin(t * math.pi * 0.5)
        perfil.append((x, y))
    perfil.append((0.0, alto))
    for i in range(segs - 1, 0, -1):
        t = i / float(segs)
        x = hw * (1.0 - t)
        y = arranque + (alto - arranque) * math.sin(t * math.pi * 0.5)
        perfil.append((x, y))
    perfil += [(hw, arranque), (hw, 0.0)]

    n = len(perfil)
    hd = fondo * 0.5
    verts = [(x, -hd, y) for (x, y) in perfil] + [(x, hd, y) for (x, y) in perfil]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return nuevo_objeto(name, verts, faces)


def panel_calado(ancho, alto, grosor, name, filas=3, columnas=6,
                 forma='GOTICO', margen=0.035):
    """
    Panel con huecos reales, hechos con booleana. Es lo que convierte una chapa
    en un respiradero: se ve la luz de las velas a traves.
    """
    # OJO: primitive_cube_add(size=1) ya da un cubo de LADO 1 (vertices en +-0.5),
    # asi que la escala es la medida final, no la mitad.
    bpy.ops.mesh.primitive_cube_add(size=1)
    panel = bpy.context.active_object
    panel.name = name
    panel.scale = (ancho, grosor, alto)
    bpy.ops.object.transform_apply(scale=True)

    cortes = []
    cw = (ancho - margen * (columnas + 1)) / columnas
    ch = (alto - margen * (filas + 1)) / filas
    for f in range(filas):
        for c in range(columnas):
            x = -ancho * 0.5 + margen + c * (cw + margen) + cw * 0.5
            z = -alto * 0.5 + margen + f * (ch + margen) + ch * 0.5
            if forma == 'GOTICO':
                arco = arco_apuntado(cw * 0.80, ch * 0.92, grosor * 3,
                                     f"{name}_arco_{f}_{c}")
                arco.location = (x, 0, z - ch * 0.46)
                cortes.append(arco)
            else:
                bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=min(cw, ch) * 0.44,
                                                    depth=grosor * 3)
                cyl = bpy.context.active_object
                cyl.rotation_euler = (math.radians(90), 0, 0)
                cyl.location = (x, 0, z)
                bpy.ops.object.transform_apply(rotation=True)
                cortes.append(cyl)

    if cortes:
        cutter = unir(cortes, name + "_corte")
        _activar(panel)
        b = panel.modifiers.new("Calado", 'BOOLEAN')
        b.object = cutter
        b.operation = 'DIFFERENCE'
        b.solver = 'EXACT'
        bpy.ops.object.modifier_apply(modifier="Calado")
        bpy.data.objects.remove(cutter, do_unlink=True)
    return panel


def recortar(objetivo, herramienta, aplicar=True):
    # Con las normales del reves la booleana deja las caras del hueco mirando hacia dentro.
    for o in (objetivo, herramienta):
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    _activar(objetivo)
    b = objetivo.modifiers.new("Bool", 'BOOLEAN')
    b.object = herramienta
    b.operation = 'DIFFERENCE'
    b.solver = 'EXACT'
    if aplicar:
        bpy.ops.object.modifier_apply(modifier="Bool")
        bpy.data.objects.remove(herramienta, do_unlink=True)
    return objetivo


# ---------------------------------------------------------------- anatomia

def cuerpo_skin(puntos, aristas, radios, name, subdiv=2, suavizado=50):
    """
    Genera un cuerpo organico continuo a partir de un esqueleto de aristas.

    Montar una figura con cilindros sueltos deja juntas visibles: se ve un
    brazo de salchichas. El modificador Skin envuelve el esqueleto en una
    unica superficie, y la subdivision la suaviza, que es como se construye
    una malla base de personaje.

    puntos  = [(x, y, z), ...]
    aristas = [(i, j), ...]
    radios  = [r, ...] un radio por punto (o (rx, ry) para secciones ovaladas)
    """
    obj = nuevo_objeto(name, puntos, [], aristas)
    _activar(obj)
    m = obj.modifiers.new("Skin", 'SKIN')
    m.use_smooth_shade = True
    m.branch_smoothing = 0.35

    capa = obj.data.skin_vertices[0].data
    for i, r in enumerate(radios):
        if isinstance(r, (tuple, list)):
            capa[i].radius = (r[0], r[1])
        else:
            capa[i].radius = (r, r)
    capa[0].use_root = True

    bpy.ops.object.modifier_apply(modifier="Skin")
    if subdiv > 0:
        sub = obj.modifiers.new("Subsurf", 'SUBSURF')
        sub.levels = subdiv
        sub.render_levels = subdiv
        bpy.ops.object.modifier_apply(modifier="Subsurf")
    suavizar(obj, suavizado)
    return obj


# ---------------------------------------------------------------- acabados

def bisel(obj, ancho=0.004, segmentos=2, angulo=50):
    _activar(obj)
    m = obj.modifiers.new("Bevel", 'BEVEL')
    m.width = ancho
    m.segments = segmentos
    m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(angulo)
    m.harden_normals = False
    bpy.ops.object.modifier_apply(modifier="Bevel")
    return obj


def subdividir(obj, niveles=1):
    _activar(obj)
    m = obj.modifiers.new("Subsurf", 'SUBSURF')
    m.levels = niveles
    m.render_levels = niveles
    bpy.ops.object.modifier_apply(modifier="Subsurf")
    return obj


def engrosar(obj, grosor=0.01, offset=-1.0):
    _activar(obj)
    m = obj.modifiers.new("Solidify", 'SOLIDIFY')
    m.thickness = grosor
    m.offset = offset
    bpy.ops.object.modifier_apply(modifier="Solidify")
    return obj


def desplazar_ruido(obj, fuerza=0.01, escala=8.0, name="Pliegues"):
    """Pliegues y arrugas: lo que separa una tela de una chapa."""
    _activar(obj)
    tex = bpy.data.textures.new(name, type='CLOUDS')
    tex.noise_scale = 1.0 / max(0.001, escala)
    m = obj.modifiers.new("Displace", 'DISPLACE')
    m.texture = tex
    m.strength = fuerza
    m.mid_level = 0.5
    bpy.ops.object.modifier_apply(modifier="Displace")
    return obj


def suavizar(obj, angulo=35):
    _activar(obj)
    bpy.ops.object.shade_smooth()
    if hasattr(obj.data, "use_auto_smooth"):
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = math.radians(angulo)
    else:
        m = obj.modifiers.new("Smooth by Angle", 'SMOOTH_BY_ANGLE') \
            if 'SMOOTH_BY_ANGLE' in [e.identifier for e in
                                     bpy.types.Modifier.bl_rna.properties['type'].enum_items] else None
        if m:
            m.angle = math.radians(angulo)
    return obj


# ---------------------------------------------------------------- repetir / unir

def repetir_lineal(obj, veces, desplazamiento, name=None):
    _activar(obj)
    m = obj.modifiers.new("Array", 'ARRAY')
    m.count = veces
    m.use_relative_offset = False
    m.use_constant_offset = True
    m.constant_offset_displace = desplazamiento
    bpy.ops.object.modifier_apply(modifier="Array")
    if name:
        obj.name = name
    return obj


def clonar(obj, posicion=(0, 0, 0), rotacion=(0, 0, 0), escala=(1, 1, 1), name=None):
    nuevo = obj.copy()
    nuevo.data = obj.data.copy()
    if name:
        nuevo.name = name
    nuevo.location = posicion
    nuevo.rotation_euler = rotacion
    nuevo.scale = escala
    bpy.context.collection.objects.link(nuevo)
    return nuevo


def unir(objetos, name, borrar=True):
    """
    Une objetos en una sola malla.

    No usa `bpy.ops.object.join()`: ese operador libera los objetos absorbidos
    y resulta inestable con decenas de mallas, hasta el punto de tumbar Blender
    entero. Aqui se leen los datos de cada malla, se transforman a coordenadas
    de mundo y se escriben en una malla nueva. Es determinista y no depende del
    estado de seleccion.

    Se conservan los materiales (remapeando los indices) y el sombreado suave
    por cara. Las UV no, porque el despliegue se hace despues de unir.
    """
    # Sin esto matrix_world no refleja una location recien asignada desde Python.
    bpy.context.view_layer.update()
    nombres = []
    for o in objetos:
        if o is None:
            continue
        try:
            n = o.name
        except (ReferenceError, AttributeError):
            continue
        ob = bpy.data.objects.get(n)
        if ob is not None and ob.type == 'MESH' and len(ob.data.vertices):
            nombres.append(n)
    if not nombres:
        return None

    verts, faces, mat_idx, suaves = [], [], [], []
    materiales, indice_mat = [], {}

    for n in nombres:
        ob = bpy.data.objects[n]
        me = ob.data
        me.validate(verbose=False)
        mw = ob.matrix_world
        base = len(verts)

        remap = []
        for slot in ob.material_slots:
            m = slot.material
            clave = m.name if m else "__sin_material__"
            if clave not in indice_mat:
                indice_mat[clave] = len(materiales)
                materiales.append(m)
            remap.append(indice_mat[clave])
        if not remap:
            if "__sin_material__" not in indice_mat:
                indice_mat["__sin_material__"] = len(materiales)
                materiales.append(None)
            remap = [indice_mat["__sin_material__"]]

        for v in me.vertices:
            p = mw @ v.co
            verts.append((p.x, p.y, p.z))
        for poly in me.polygons:
            faces.append(tuple(base + i for i in poly.vertices))
            mat_idx.append(remap[min(poly.material_index, len(remap) - 1)])
            suaves.append(poly.use_smooth)

    malla = bpy.data.meshes.new(name)
    malla.from_pydata(verts, [], faces)
    malla.validate(verbose=False)
    for m in materiales:
        malla.materials.append(m)
    for i, poly in enumerate(malla.polygons):
        if i < len(mat_idx):
            poly.material_index = mat_idx[i]
            poly.use_smooth = suaves[i]
    malla.update()

    obj = bpy.data.objects.new(name, malla)
    bpy.context.collection.objects.link(obj)

    if borrar:
        for n in nombres:
            ob = bpy.data.objects.get(n)
            if ob is not None and ob is not obj:
                bpy.data.objects.remove(ob, do_unlink=True)

    _activar(obj)
    return obj


def aplicar_en(obj):
    """Aplica localizacion y rotacion de UN objeto (patron que se repite mucho)."""
    _activar(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def aplicar_transformaciones(obj):
    _activar(obj)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return obj


def asignar_material(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return obj


def contar(obj):
    return len(obj.data.vertices), len(obj.data.polygons)


def orientar(obj):
    """
    Pone hacia fuera las caras de cada pieza suelta. Unity no dibuja las caras traseras:
    una pared del reves es un agujero. Blender la pinta igual y el fallo no se ve.
    El signo sale del volumen respecto al centro de la pieza, asi que tambien vale para
    molduras y tejados, que son superficies abiertas.
    """
    import bmesh
    bm = bmesh.new(); bm.from_mesh(obj.data)
    vistas, giradas, total = set(), 0, 0
    for f0 in bm.faces:
        if f0 in vistas:
            continue
        pila, isla = [f0], []
        vistas.add(f0)
        while pila:
            f = pila.pop(); isla.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in vistas:
                        vistas.add(g); pila.append(g)
        total += 1
        antes = isla[0].normal.copy()
        bmesh.ops.recalc_face_normals(bm, faces=isla)
        area = sum(f.calc_area() for f in isla)
        if area < 1e-12:
            continue
        cen = sum((f.calc_center_median() * f.calc_area() for f in isla), Vector()) / area
        vol = sum((f.calc_center_median() - cen).dot(f.normal) * f.calc_area() for f in isla)
        if vol < 0:
            bmesh.ops.reverse_faces(bm, faces=isla)
        if antes.dot(isla[0].normal) < 0:
            giradas += 1
    bm.to_mesh(obj.data); bm.free()
    print(f"[NORMALES] {obj.name}: {giradas} de {total} piezas estaban del reves")
