"""
Personajes: esqueleto, cuerpo, pesado y animacion.

El esqueleto usa los nombres estandar que Unity reconoce al configurar un
avatar Humanoid, asi que el FBX se puede importar como humanoide sin mapear
hueso por hueso.

Las animaciones se generan por claves sobre los huesos de pose y se exportan
concatenadas en una sola accion; junto al FBX se escribe un .clips.json con
los rangos de fotogramas de cada ciclo, para que Unity los recorte.
"""
import bpy, math, json, os
from mathutils import Vector, Euler
import gbuild as B

ALTURA = 1.75          # altura de referencia del adulto

# nombre, cabeza, cola, padre
def _huesos(h=ALTURA, ancho=1.0):
    e = h / ALTURA
    a = ancho
    return [
        ("Hips",          (0.000, 0.000, 0.950 * e), (0.000, 0.000, 1.060 * e), None),
        ("Spine",         (0.000, 0.000, 1.060 * e), (0.000, 0.000, 1.185 * e), "Hips"),
        ("Chest",         (0.000, 0.000, 1.185 * e), (0.000, 0.000, 1.330 * e), "Spine"),
        ("Neck",          (0.000, 0.000, 1.420 * e), (0.000, 0.000, 1.510 * e), "Chest"),
        ("Head",          (0.000, 0.000, 1.510 * e), (0.000, 0.000, 1.690 * e), "Neck"),

        ("LeftShoulder",  (0.000, 0.000, 1.400 * e), (-0.090 * a, 0.000, 1.410 * e), "Chest"),
        ("LeftUpperArm",  (-0.090 * a, 0.000, 1.410 * e), (-0.175 * a, 0.000, 1.165 * e), "LeftShoulder"),
        ("LeftLowerArm",  (-0.175 * a, 0.000, 1.165 * e), (-0.215 * a, 0.000, 0.930 * e), "LeftUpperArm"),
        ("LeftHand",      (-0.215 * a, 0.000, 0.930 * e), (-0.230 * a, 0.000, 0.830 * e), "LeftLowerArm"),

        ("RightShoulder", (0.000, 0.000, 1.400 * e), (0.090 * a, 0.000, 1.410 * e), "Chest"),
        ("RightUpperArm", (0.090 * a, 0.000, 1.410 * e), (0.175 * a, 0.000, 1.165 * e), "RightShoulder"),
        ("RightLowerArm", (0.175 * a, 0.000, 1.165 * e), (0.215 * a, 0.000, 0.930 * e), "RightUpperArm"),
        ("RightHand",     (0.215 * a, 0.000, 0.930 * e), (0.230 * a, 0.000, 0.830 * e), "RightLowerArm"),

        ("LeftUpperLeg",  (-0.095 * a, 0.000, 0.950 * e), (-0.100 * a, 0.000, 0.510 * e), "Hips"),
        ("LeftLowerLeg",  (-0.100 * a, 0.000, 0.510 * e), (-0.100 * a, 0.000, 0.090 * e), "LeftUpperLeg"),
        ("LeftFoot",      (-0.100 * a, 0.000, 0.090 * e), (-0.100 * a, -0.150 * e, 0.020 * e), "LeftLowerLeg"),

        ("RightUpperLeg", (0.095 * a, 0.000, 0.950 * e), (0.100 * a, 0.000, 0.510 * e), "Hips"),
        ("RightLowerLeg", (0.100 * a, 0.000, 0.510 * e), (0.100 * a, 0.000, 0.090 * e), "RightUpperLeg"),
        ("RightFoot",     (0.100 * a, 0.000, 0.090 * e), (0.100 * a, -0.150 * e, 0.020 * e), "RightLowerLeg"),
    ]


def esqueleto(name="Esqueleto", h=ALTURA, ancho=1.0):
    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')

    creados = {}
    for (nombre, cab, cola, padre) in _huesos(h, ancho):
        hueso = arm_data.edit_bones.new(nombre)
        hueso.head = Vector(cab)
        hueso.tail = Vector(cola)
        hueso.use_connect = False
        if padre and padre in creados:
            hueso.parent = creados[padre]
        creados[nombre] = hueso
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm


def cuerpo(name="Cuerpo", h=ALTURA, ancho=1.0, complexion=1.0, subdiv=2):
    """Cuerpo continuo ajustado al esqueleto."""
    e = h / ALTURA
    a = ancho
    c = complexion
    P = [
        (0.000, 0.000, 0.960 * e),                      # 0 pelvis (raiz)
        (0.000, 0.000, 1.120 * e),                      # 1 cintura
        (0.000, 0.000, 1.300 * e),                      # 2 pecho
        (0.000, 0.000, 1.455 * e),                      # 3 cuello
        (0.000, 0.000, 1.590 * e),                      # 4 cabeza
        (-0.150 * a, 0.000, 1.400 * e),                 # 5 hombro izq
        (-0.190 * a, 0.000, 1.165 * e),                 # 6 codo izq
        (-0.220 * a, 0.000, 0.935 * e),                 # 7 muneca izq
        (-0.232 * a, -0.020 * e, 0.855 * e),            # 8 mano izq
        (0.150 * a, 0.000, 1.400 * e),                  # 9 hombro der
        (0.190 * a, 0.000, 1.165 * e),                  # 10 codo der
        (0.220 * a, 0.000, 0.935 * e),                  # 11 muneca der
        (0.232 * a, -0.020 * e, 0.855 * e),             # 12 mano der
        (-0.095 * a, 0.000, 0.930 * e),                 # 13 cadera izq
        (-0.100 * a, 0.000, 0.520 * e),                 # 14 rodilla izq
        (-0.100 * a, 0.000, 0.100 * e),                 # 15 tobillo izq
        (-0.100 * a, -0.120 * e, 0.035 * e),            # 16 pie izq
        (0.095 * a, 0.000, 0.930 * e),                  # 17 cadera der
        (0.100 * a, 0.000, 0.520 * e),                  # 18 rodilla der
        (0.100 * a, 0.000, 0.100 * e),                  # 19 tobillo der
        (0.100 * a, -0.120 * e, 0.035 * e),             # 20 pie der
    ]
    E = [(0, 1), (1, 2), (2, 3), (3, 4),
         (2, 5), (5, 6), (6, 7), (7, 8),
         (2, 9), (9, 10), (10, 11), (11, 12),
         (0, 13), (13, 14), (14, 15), (15, 16),
         (0, 17), (17, 18), (18, 19), (19, 20)]
    R = [0.108 * c, 0.098 * c, 0.120 * c, 0.042, 0.092,
         0.050 * c, 0.040 * c, 0.031, 0.036,
         0.050 * c, 0.040 * c, 0.031, 0.036,
         0.072 * c, 0.055 * c, 0.040, 0.046,
         0.072 * c, 0.055 * c, 0.040, 0.046]
    R = [r * e for r in R]
    return B.cuerpo_skin(P, E, R, name, subdiv=subdiv, suavizado=55)


def pesar(malla, arm):
    """Enlaza la malla al esqueleto con pesos automaticos."""
    bpy.ops.object.select_all(action='DESELECT')
    malla.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    return malla


def vestir_por_zonas(malla, h, materiales, zapatos=True):
    """
    Asigna materiales por zonas del propio cuerpo en vez de anyadir prendas
    sueltas.

    Una manga o una pernera modeladas como piezas aparte flotan cerca del
    brazo, el pesado automatico las reparte entre huesos que no tocan y al
    animar se estiran en laminas. Pintando el cuerpo por zonas la ropa se
    deforma siempre bien, porque es el mismo cuerpo.

    `materiales` = dict con claves piel, torso, pierna, zapato.
    """
    e = h / ALTURA
    orden = ["piel", "torso", "pierna", "zapato"]
    malla.data.materials.clear()
    for clave in orden:
        malla.data.materials.append(materiales[clave])
    idx = {c: i for i, c in enumerate(orden)}

    for poly in malla.data.polygons:
        c = Vector((0.0, 0.0, 0.0))
        for vi in poly.vertices:
            c += malla.data.vertices[vi].co
        c /= len(poly.vertices)

        if zapatos and c.z < 0.085 * e:
            poly.material_index = idx["zapato"]
        elif c.z > 1.455 * e:
            poly.material_index = idx["piel"]          # cabeza y cuello
        elif c.z < 0.92 * e:
            poly.material_index = idx["pierna"]
        elif abs(c.x) > 0.205 * e and c.z < 1.00 * e:
            poly.material_index = idx["piel"]          # manos
        else:
            poly.material_index = idx["torso"]
    malla.data.update()
    return malla


# ----------------------------------------------------------------- animacion

def _clave(pb, frame, rot=None, loc=None):
    pb.rotation_mode = 'XYZ'
    if rot is not None:
        pb.rotation_euler = Euler([math.radians(v) for v in rot], 'XYZ')
        pb.keyframe_insert("rotation_euler", frame=frame)
    if loc is not None:
        pb.location = Vector(loc)
        pb.keyframe_insert("location", frame=frame)


def _pose(arm):
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE')
    return arm.pose.bones


def ciclo_andar(arm, inicio, largo=24, amplitud=26.0, brazo=18.0, bob=0.022,
                cadencia=1.0, rodilla=30.0):
    """
    Ciclo de marcha. `largo` fotogramas por ciclo completo (dos zancadas).
    Devuelve (inicio, fin).
    """
    pb = _pose(arm)
    for k in range(largo + 1):
        f = inicio + k
        t = (k / largo) * 2 * math.pi
        s = math.sin(t)
        c = math.cos(t)

        _clave(pb["Hips"], f, rot=(0, 0, s * 2.5),
               loc=(0, 0, -abs(math.sin(t * 2)) * bob))
        _clave(pb["Spine"], f, rot=(2.0, 0, -s * 1.6))
        _clave(pb["Chest"], f, rot=(1.5, 0, -s * 2.2))
        _clave(pb["Neck"], f, rot=(-2.0, 0, 0))
        _clave(pb["Head"], f, rot=(-1.0, 0, s * 1.2))

        # piernas en contrafase
        _clave(pb["LeftUpperLeg"], f, rot=(s * amplitud, 0, 0))
        _clave(pb["RightUpperLeg"], f, rot=(-s * amplitud, 0, 0))
        _clave(pb["LeftLowerLeg"], f, rot=(max(0.0, -s) * rodilla + 4, 0, 0))
        _clave(pb["RightLowerLeg"], f, rot=(max(0.0, s) * rodilla + 4, 0, 0))
        _clave(pb["LeftFoot"], f, rot=(-s * 10 + 4, 0, 0))
        _clave(pb["RightFoot"], f, rot=(s * 10 + 4, 0, 0))

        # brazos, en contrafase con las piernas
        _clave(pb["LeftUpperArm"], f, rot=(-s * brazo, 0, 6))
        _clave(pb["RightUpperArm"], f, rot=(s * brazo, 0, -6))
        _clave(pb["LeftLowerArm"], f, rot=(-abs(s) * 10 - 8, 0, 0))
        _clave(pb["RightLowerArm"], f, rot=(-abs(s) * 10 - 8, 0, 0))

    bpy.ops.object.mode_set(mode='OBJECT')
    return (inicio, inicio + largo)


def ciclo_quieto(arm, inicio, largo=48, respiracion=2.0):
    """Reposo: respiracion y pequenyo balanceo."""
    pb = _pose(arm)
    for k in range(largo + 1):
        f = inicio + k
        t = (k / largo) * 2 * math.pi
        s = math.sin(t)
        _clave(pb["Hips"], f, rot=(0, 0, s * 0.8), loc=(0, 0, s * 0.004))
        _clave(pb["Spine"], f, rot=(s * respiracion * 0.5, 0, 0))
        _clave(pb["Chest"], f, rot=(s * respiracion, 0, 0))
        _clave(pb["Head"], f, rot=(-s * 1.2, s * 2.0, 0))
        _clave(pb["LeftUpperArm"], f, rot=(0, 0, 7 + s * 1.5))
        _clave(pb["RightUpperArm"], f, rot=(0, 0, -7 - s * 1.5))
        _clave(pb["LeftLowerArm"], f, rot=(-12, 0, 0))
        _clave(pb["RightLowerArm"], f, rot=(-12, 0, 0))
        for lado in ("Left", "Right"):
            _clave(pb[lado + "UpperLeg"], f, rot=(0, 0, 0))
            _clave(pb[lado + "LowerLeg"], f, rot=(3, 0, 0))
            _clave(pb[lado + "Foot"], f, rot=(3, 0, 0))
    bpy.ops.object.mode_set(mode='OBJECT')
    return (inicio, inicio + largo)


def guardar_clips(ruta, clips):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    json.dump({"clips": [{"nombre": n, "inicio": a, "fin": b, "bucle": l}
                         for (n, a, b, l) in clips]}, open(ruta, "w"), indent=1)
    return ruta
