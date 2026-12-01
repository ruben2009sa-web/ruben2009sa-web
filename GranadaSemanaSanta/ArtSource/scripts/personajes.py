"""
PERSONAJES — nazareno, costalero, musico y publico.

    blender --background --python ArtSource/scripts/personajes.py -- [--quick] [tipo...]

Cada personaje sale con malla, esqueleto humanoide, pesos automaticos y varios
ciclos de animacion concatenados en una sola accion. Junto al FBX se escribe un
.clips.json con los rangos de cada ciclo para que Unity los recorte.
"""
import bpy, sys, os, math, json
from mathutils import Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "lib"))
PROY = os.path.dirname(RAIZ)

import gbuild as B
import gmat as M
import ghuman as H
import gbake
import gexport
import grender

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "--quick" in ARGS
PEDIDOS = [a for a in ARGS if not a.startswith("--")]

MODELOS = os.path.join(PROY, "Assets", "Resources", "Art", "Models")
TEXTURAS = os.path.join(PROY, "Assets", "Resources", "Art", "Textures")


# ----------------------------------------------------------------- prendas

def tunica(h, color, name="Tunica", capirote=True, capa=False):
    """
    Tunica de nazareno: cae desde el hombro hasta el suelo con vuelo y
    pliegues. Se une al cuerpo ANTES de pesar, para que se deforme al andar.
    """
    piezas = []
    e = h / H.ALTURA
    # falda: superficie de revolucion con pliegues
    segs_a, segs_v = 26, 14
    verts, faces = [], []
    z_top = 1.42 * e
    z_bot = 0.015 * e
    for j in range(segs_v + 1):
        v = j / segs_v
        z = z_top + (z_bot - z_top) * v
        r = (0.165 + 0.175 * (v ** 1.45)) * e
        for i in range(segs_a + 1):
            t = i / segs_a
            a = t * 2 * math.pi
            pl = math.sin(t * 2 * math.pi * 9) * 0.014 * e * (0.25 + 0.75 * v)
            verts.append((math.cos(a) * (r + pl), math.sin(a) * (r + pl) * 0.86, z))
    for j in range(segs_v):
        for i in range(segs_a):
            q = j * (segs_a + 1) + i
            faces.append((q, q + 1, q + segs_a + 2, q + segs_a + 1))
    falda = B.nuevo_objeto(name + "_falda", verts, faces)
    B.engrosar(falda, 0.008 * e, 0.0)
    B.suavizar(falda, 50)
    piezas.append(falda)

    # mangas y hombros
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.215 * e)
    hombros = bpy.context.active_object
    hombros.name = name + "_hombros"
    hombros.scale = (0.96, 0.74, 0.50)
    hombros.location = (0, 0, 1.360 * e)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.suavizar(hombros, 50)
    piezas.append(hombros)

    # Nada de mangas como piezas sueltas: el brazo ya va vestido pintando el
    # propio cuerpo por zonas. Un cono flotando junto al brazo se lee como una
    # lamina plana y ademas se deforma mal al animar.

    # cingulo de esparto
    bpy.ops.mesh.primitive_torus_add(major_radius=0.175 * e, minor_radius=0.020 * e,
                                     major_segments=20, minor_segments=7)
    cing = bpy.context.active_object
    cing.name = name + "_cingulo"
    cing.scale = (1.0, 0.86, 1.0)
    cing.location = (0, 0, 1.075 * e)
    bpy.ops.object.transform_apply(scale=True, location=True)
    piezas.append(cing)

    if capirote:
        bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.112 * e, radius2=0.004,
                                        depth=0.70 * e)
        cap = bpy.context.active_object
        cap.name = name + "_capirote"
        cap.location = (0, 0, 1.875 * e)
        bpy.ops.object.transform_apply(location=True)
        B.suavizar(cap, 45)
        piezas.append(cap)

        # antifaz: cae del capirote sobre los hombros
        segs_a, segs_v = 18, 7
        verts, faces = [], []
        for j in range(segs_v + 1):
            v = j / segs_v
            z = 1.530 * e - v * 0.20 * e
            r = (0.106 + 0.042 * v) * e
            for i in range(segs_a + 1):
                a = (i / segs_a) * 2 * math.pi
                verts.append((math.cos(a) * r, math.sin(a) * r * 0.90, z))
        for j in range(segs_v):
            for i in range(segs_a):
                q = j * (segs_a + 1) + i
                faces.append((q, q + 1, q + segs_a + 2, q + segs_a + 1))
        anti = B.nuevo_objeto(name + "_antifaz", verts, faces)
        B.engrosar(anti, 0.006 * e, 0.0)
        B.suavizar(anti, 50)
        piezas.append(anti)

    return piezas


def cirio(h, mt, name="Cirio"):
    """Cirio encendido, para colgarlo del hueso de la mano."""
    e = h / H.ALTURA
    cuerpo = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.021 * e, depth=0.90 * e)
    v = bpy.context.active_object
    v.name = name + "_vela"
    B.asignar_material(v, mt["cera"])
    cuerpo.append(v)
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.055 * e, radius2=0.030 * e,
                                    depth=0.055 * e)
    bob = bpy.context.active_object
    bob.name = name + "_bobeche"
    bob.location = (0, 0, -0.33 * e)
    bpy.ops.object.transform_apply(location=True)
    B.asignar_material(bob, mt["oro"])
    cuerpo.append(bob)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.016 * e, radius2=0.0,
                                    depth=0.075 * e)
    ll = bpy.context.active_object
    ll.name = name + "_llama"
    ll.location = (0, 0, 0.485 * e)
    bpy.ops.object.transform_apply(location=True)
    B.asignar_material(ll, mt["llama"])
    cuerpo.append(ll)
    return B.unir(cuerpo, name)


def zonas(mt, torso, pierna):
    return {"piel": mt["piel"], "torso": mt[torso],
            "pierna": mt[pierna], "zapato": mt["zapato"]}


def costal(h, mt, name="Costal"):
    """El costal y la morcilla: lo que el costalero lleva en la cabeza."""
    piezas = []
    e = h / H.ALTURA
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=9, radius=0.115 * e)
    c = bpy.context.active_object
    c.name = name
    c.scale = (1.10, 1.05, 0.72)
    c.location = (0, 0, 1.605 * e)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.suavizar(c, 50)
    B.asignar_material(c, mt["costal"])
    piezas.append(c)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.125 * e, minor_radius=0.045 * e,
                                     major_segments=16, minor_segments=8)
    mor = bpy.context.active_object
    mor.name = name + "_morcilla"
    mor.scale = (1.0, 0.92, 0.85)
    mor.location = (0, 0, 1.512 * e)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.suavizar(mor, 45)
    B.asignar_material(mor, mt["costal"])
    piezas.append(mor)
    return piezas


def uniforme_banda(h, mt, name="Uniforme"):
    """Solo los anyadidos rigidos: la chaqueta y el pantalon van pintados
    sobre el propio cuerpo."""
    piezas = []
    e = h / H.ALTURA
    # gorra de plato
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.118 * e, depth=0.085 * e)
    g = bpy.context.active_object
    g.name = name + "_gorra"
    g.location = (0, 0, 1.655 * e)
    bpy.ops.object.transform_apply(location=True)
    B.asignar_material(g, mt["chaqueta"])
    piezas.append(g)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.145 * e, depth=0.018 * e)
    v = bpy.context.active_object
    v.name = name + "_visera"
    v.scale = (1.0, 1.25, 1.0)
    v.location = (0, -0.035 * e, 1.612 * e)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.asignar_material(v, mt["charol"])
    piezas.append(v)
    # galones
    bpy.ops.mesh.primitive_cube_add(size=1)
    gal = bpy.context.active_object
    gal.name = name + "_galon"
    gal.scale = (0.085 * e, 0.012 * e, 0.42 * e)
    gal.location = (0, -0.118 * e, 1.235 * e)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.asignar_material(gal, mt["galon"])
    piezas.append(gal)
    return piezas


def corneta(h, mt, name="Corneta"):
    piezas = []
    e = h / H.ALTURA
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.017 * e, depth=0.46 * e)
    t = bpy.context.active_object
    t.name = name + "_tubo"
    t.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    piezas.append(t)
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.085 * e, radius2=0.020 * e,
                                    depth=0.17 * e)
    c = bpy.context.active_object
    c.name = name + "_campana"
    c.rotation_euler = (math.radians(-90), 0, 0)
    c.location = (0, 0.29 * e, 0)
    bpy.ops.object.transform_apply(rotation=True, location=True)
    piezas.append(c)
    obj = B.unir(piezas, name)
    B.suavizar(obj, 45)
    B.asignar_material(obj, mt["laton"])
    return obj


def tambor(h, mt, name="Tambor"):
    piezas = []
    e = h / H.ALTURA
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.165 * e, depth=0.175 * e)
    c = bpy.context.active_object
    c.name = name + "_caja"
    piezas.append(c)
    for z in (0.090 * e, -0.090 * e):
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.172 * e, depth=0.016 * e)
        a = bpy.context.active_object
        a.location = (0, 0, z)
        bpy.ops.object.transform_apply(location=True)
        piezas.append(a)
    obj = B.unir(piezas, name)
    B.suavizar(obj, 40)
    B.asignar_material(obj, mt["parche"])
    return obj


# ----------------------------------------------------------------- tipos

def paleta():
    return {
        "piel":      M.piel(),
        "cera":      M.cera(),
        "llama":     M.flor("Llama", color=(1.0, 0.62, 0.22)),
        "oro":       M.pan_de_oro(),
        "tunica":    M.tela("TelaTunica", color=(0.085, 0.080, 0.105), rough=0.80),
        "camisa":    M.tela("Camisa", color=(0.74, 0.72, 0.66), rough=0.72),
        "pantalon":  M.tela("Pantalon", color=(0.17, 0.17, 0.21), rough=0.76),
        "chaqueta":  M.tela("Chaqueta", color=(0.085, 0.095, 0.175), rough=0.70),
        "costal":    M.tela("Costal", color=(0.80, 0.76, 0.66), rough=0.84),
        "zapato":    M.tela("Zapato", color=(0.055, 0.050, 0.048), rough=0.45),
        "galon":     M.pan_de_oro("Galon"),
        "charol":    M.hierro("Charol", color=(0.03, 0.03, 0.035)),
        "laton":     M.pan_de_oro("Laton"),
        "parche":    M.tela("Parche", color=(0.86, 0.85, 0.82), rough=0.52),
        "calle1":    M.tela("Calle1", color=(0.20, 0.22, 0.30), rough=0.76),
        "calle2":    M.tela("Calle2", color=(0.34, 0.16, 0.16), rough=0.76),
    }


def construir(tipo, mt):
    """Devuelve (malla_unica, accesorios, altura)."""
    if tipo == "nazareno":
        h = 1.74
        cuerpo = H.cuerpo("CuerpoNaz", h=h, complexion=0.94, subdiv=1)
        H.vestir_por_zonas(cuerpo, h, zonas(mt, "tunica", "tunica"))
        ropa = tunica(h, mt["tunica"], capirote=True)
        for p in ropa:
            B.asignar_material(p, mt["tunica"])
        malla = B.unir([cuerpo] + ropa, "Nazareno")
        acc = [("cirio", cirio(h, mt), "RightHand",
                (0.235 * h / H.ALTURA, -0.055, 0.98 * h / H.ALTURA),
                (math.radians(6), 0, math.radians(-4)))]
        return malla, acc, h

    if tipo == "costalero":
        h = 1.72
        cuerpo = H.cuerpo("CuerpoCos", h=h, complexion=1.08, subdiv=1)
        H.vestir_por_zonas(cuerpo, h, zonas(mt, "camisa", "pantalon"))
        malla = B.unir([cuerpo] + costal(h, mt), "Costalero")
        return malla, [], h

    if tipo == "musico":
        h = 1.76
        cuerpo = H.cuerpo("CuerpoMus", h=h, complexion=1.0, subdiv=1)
        H.vestir_por_zonas(cuerpo, h, zonas(mt, "chaqueta", "pantalon"))
        malla = B.unir([cuerpo] + uniforme_banda(h, mt), "Musico")
        acc = [("corneta", corneta(h, mt), "RightHand",
                (0.14, -0.21, 1.33), (0, 0, math.radians(-8))),
               ("tambor", tambor(h, mt), "Hips",
                (-0.17, -0.26, 0.92), (math.radians(22), 0, math.radians(-14)))]
        return malla, acc, h

    # publico
    h = 1.70
    cuerpo = H.cuerpo("CuerpoPub", h=h, complexion=1.02, subdiv=1)
    H.vestir_por_zonas(cuerpo, h, zonas(mt, "calle1", "calle2"))
    return cuerpo, [], h


def animar(tipo, arm):
    """Genera los ciclos del personaje y devuelve la lista de clips."""
    clips = []
    f = 1
    if tipo == "nazareno":
        a, b = H.ciclo_andar(arm, f, largo=32, amplitud=15.0, brazo=5.0,
                             bob=0.014, rodilla=18.0)
        clips.append(("Andar", a, b, True)); f = b + 6
        a, b = H.ciclo_quieto(arm, f, largo=56, respiracion=1.6)
        clips.append(("Quieto", a, b, True)); f = b + 6
    elif tipo == "costalero":
        a, b = H.ciclo_andar(arm, f, largo=26, amplitud=11.0, brazo=4.0,
                             bob=0.026, rodilla=26.0)
        clips.append(("Zancada", a, b, True)); f = b + 6
        a, b = H.ciclo_andar(arm, f, largo=18, amplitud=6.0, brazo=3.0,
                             bob=0.018, rodilla=16.0)
        clips.append(("Racheo", a, b, True)); f = b + 6
        a, b = H.ciclo_quieto(arm, f, largo=48, respiracion=3.2)
        clips.append(("Iguala", a, b, True)); f = b + 6
    elif tipo == "musico":
        a, b = H.ciclo_andar(arm, f, largo=28, amplitud=18.0, brazo=8.0, bob=0.020)
        clips.append(("Marchar", a, b, True)); f = b + 6
        a, b = H.ciclo_quieto(arm, f, largo=52)
        clips.append(("Quieto", a, b, True)); f = b + 6
    else:
        a, b = H.ciclo_quieto(arm, f, largo=60)
        clips.append(("Quieto", a, b, True)); f = b + 6
        a, b = H.ciclo_andar(arm, f, largo=26, amplitud=20.0, brazo=14.0)
        clips.append(("Andar", a, b, True)); f = b + 6
    return clips


TIPOS = ["nazareno", "costalero", "musico", "publico"]


def main():
    tipos = [t for t in (PEDIDOS or TIPOS)]
    size = 512 if QUICK else 1024
    for tipo in tipos:
        B.limpiar_escena()
        mt = paleta()
        malla, accesorios, h = construir(tipo, mt)
        arm = H.esqueleto("Rig" + tipo.capitalize(), h=h)
        H.pesar(malla, arm)

        # Los accesorios se colocan en coordenadas de MUNDO (el cirio, vertical
        # junto a la mano) y despues se cuelgan del hueso conservando esa
        # posicion. Adivinar la rotacion local de un hueso a ojo da objetos
        # atravesados.
        for (nombre, obj, hueso, pos_mundo, rot_mundo) in accesorios:
            obj.location = Vector(pos_mundo)
            obj.rotation_euler = rot_mundo
            bpy.context.view_layer.update()
            mundo = obj.matrix_world.copy()
            obj.parent = arm
            obj.parent_type = 'BONE'
            obj.parent_bone = hueso
            bpy.context.view_layer.update()
            hueso_m = arm.matrix_world @ arm.pose.bones[hueso].matrix
            obj.matrix_parent_inverse = hueso_m.inverted()
            obj.matrix_world = mundo

        clips = animar(tipo, arm)
        info = gexport.informe(malla)
        print(f"[{tipo}] {info['triangulos']} tri, {h:.2f} m, "
              f"{len(arm.data.bones)} huesos, {len(clips)} clips, "
              f"{len(accesorios)} accesorios")

        nombre_fbx = tipo.capitalize()
        gbake.desplegar(malla, margen=0.006, angulo=66)
        gbake.hornear(malla, nombre_fbx, TEXTURAS, size=size,
                      ao_samples=6 if QUICK else 24)

        objetos = [malla, arm] + [a[1] for a in accesorios]
        gexport.guardar_blend(os.path.join(RAIZ, "blend", "personaje_" + tipo + ".blend"))
        gexport.exportar_fbx(objetos, os.path.join(MODELOS, nombre_fbx + ".fbx"),
                             con_animacion=True, triangular_antes=False)
        H.guardar_clips(os.path.join(MODELOS, nombre_fbx + ".clips.json"), clips)

        # La vista previa se hace en pose de REPOSO: si no, se juzga la
        # deformacion del ultimo fotograma en vez del modelo.
        arm.data.pose_position = 'REST'
        bpy.context.view_layer.update()
        grender.preview([malla] + [a[1] for a in accesorios],
                        os.path.join(RAIZ, "previews", "personajes", tipo + ".png"),
                        angulo=22, elevacion=7, size=(560, 760),
                        samples=10 if QUICK else 28)
        arm.data.pose_position = 'POSE'
        for (n, a, b, l) in clips:
            print(f"    clip {n}: fotogramas {a}-{b}")
    print("[OK] personajes terminados")


main()
