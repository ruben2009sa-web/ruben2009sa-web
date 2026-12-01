"""
PASO DE MISTERIO (paso de Cristo) — modelo 3D.

    blender --background --python ArtSource/scripts/paso_misterio.py -- [--quick]

Origen en la cara inferior de la parihuela, Z arriba, frente en -Y.
La cruz remata a 3,05 m del origen: con el paso cargado a 1,48 m eso da 4,53 m
de altura total, que solo pasa el dintel de la iglesia (4,35 m) con la
cuadrilla de rodillas, igual que el palio.
"""
import bpy, sys, os, math
from mathutils import Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "lib"))
PROY = os.path.dirname(RAIZ)

import gbuild as B
import gmat as M
import gpaso as P
import gbake
import gexport
import grender

QUICK = "--quick" in sys.argv

ANCHO        = 2.60
LARGO        = 4.20
Z_PARIHUELA  = 0.12
Z_RESP       = 0.13
ALTO_RESP    = 0.30
Z_CANASTO    = 0.44      # arranque del canasto
ALTO_CANASTO = 0.64
Z_CANASTO_TOP = Z_CANASTO + ALTO_CANASTO     # 1.08
Z_CRUZ_TOP   = 3.05      # <-- lo mide el juego contra el dintel
Z_FALDON     = -1.22

HW, HL = ANCHO * 0.5, LARGO * 0.5


def mats():
    return {
        "oro":        M.pan_de_oro(),
        "plata":      M.plata(),
        "terciopelo": M.terciopelo(color=(0.055, 0.052, 0.065)),   # faldon negro de luto
        "bordado":    M.bordado(fondo=(0.09, 0.09, 0.12)),
        "madera":     M.madera(),
        "maderacruz": M.madera("MaderaCruz", color=(0.14, 0.09, 0.05)),
        "cera":       M.cera(),
        "flor":       M.flor(),
        "hoja":       M.hoja(),
        "piel":       M.piel(tono=(0.78, 0.61, 0.49)),
        "pano":       M.tela("PanoPureza", color=(0.84, 0.81, 0.72), rough=0.70),
        "roca":       M.piedra("Roca", color=(0.19, 0.17, 0.14)),
        "clavel":     M.flor("Clavel", color=(0.52, 0.04, 0.07)),
        "vidrio":     M.vidrio(),
    }


# ----------------------------------------------------------------- canasto

def canasto(mt):
    """
    El canasto: el cuerpo de madera tallada y dorada sobre el que va el
    misterio. Lleva panel rehundido, molduras, cartelas y capillas en las
    esquinas, que es lo que le da la talla.
    """
    partes = []
    ancho_c = ANCHO - 0.14
    largo_c = LARGO - 0.14

    # cuerpo
    bpy.ops.mesh.primitive_cube_add(size=1)
    cuerpo = bpy.context.active_object
    cuerpo.name = "Canasto"
    cuerpo.scale = (ancho_c, largo_c, ALTO_CANASTO)
    cuerpo.location = (0, 0, Z_CANASTO + ALTO_CANASTO * 0.5)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.bisel(cuerpo, 0.012, 2)
    B.asignar_material(cuerpo, mt["oro"])
    partes.append(cuerpo)

    # panel rehundido en cada costero: se talla quitando material
    for lado in range(4):
        lengthwise = lado < 2
        signo = 1 if lado % 2 == 0 else -1
        span = largo_c if lengthwise else ancho_c
        bpy.ops.mesh.primitive_cube_add(size=1)
        hueco = bpy.context.active_object
        if lengthwise:
            hueco.scale = (0.05, span - 0.52, ALTO_CANASTO - 0.26)
            hueco.location = (signo * (ancho_c * 0.5 - 0.012), 0,
                              Z_CANASTO + ALTO_CANASTO * 0.5)
        else:
            hueco.scale = (span - 0.52, 0.05, ALTO_CANASTO - 0.26)
            hueco.location = (0, signo * (largo_c * 0.5 - 0.012),
                              Z_CANASTO + ALTO_CANASTO * 0.5)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.recortar(cuerpo, hueco)

    # molduras de arranque y remate
    perfil = [(0.0, 0.0), (0.034, 0.014), (0.042, 0.034), (0.032, 0.052), (0.0, 0.060)]
    for z, nombre in ((Z_CANASTO - 0.012, "MolduraCanastoBaja"),
                      (Z_CANASTO_TOP - 0.048, "MolduraCanastoAlta")):
        m = B.moldura_rectangular(perfil, ancho_c, largo_c, nombre, radio_esquina=0.06)
        m.location = (0, 0, z)
        B.aplicar_en(m)
        B.suavizar(m, 40)
        B.asignar_material(m, mt["oro"])
        partes.append(m)

    # cartelas: los relieves ovalados repartidos por los costeros
    for lado in range(4):
        lengthwise = lado < 2
        signo = 1 if lado % 2 == 0 else -1
        span = largo_c if lengthwise else ancho_c
        n = 3 if lengthwise else 2
        for i in range(n):
            u = (i + 0.5) / n * (span - 0.5) - (span - 0.5) * 0.5
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=0.11)
            c = bpy.context.active_object
            c.name = f"Cartela_{lado}_{i}"
            if lengthwise:
                c.scale = (0.30, 1.0, 1.45)
                c.location = (signo * (ancho_c * 0.5 - 0.005), u,
                              Z_CANASTO + ALTO_CANASTO * 0.52)
            else:
                c.scale = (1.0, 0.30, 1.45)
                c.location = (u, signo * (largo_c * 0.5 - 0.005),
                              Z_CANASTO + ALTO_CANASTO * 0.52)
            bpy.ops.object.transform_apply(scale=True, location=True)
            B.suavizar(c, 50)
            B.asignar_material(c, mt["oro"])
            partes.append(c)

    # capillas de esquina: columnillas torneadas
    perfil_col = [(0.000, 0.000), (0.062, 0.000), (0.066, 0.030), (0.046, 0.058),
                  (0.040, 0.300), (0.052, 0.360), (0.062, 0.400), (0.048, 0.440),
                  (0.000, 0.455)]
    col = B.torno(perfil_col, "CapillaBase", segmentos=12)
    B.suavizar(col, 40)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        c = B.clonar(col, name=f"Capilla_{i}")
        c.location = (sx * (ancho_c * 0.5 - 0.02), sy * (largo_c * 0.5 - 0.02), Z_CANASTO)
        B.aplicar_en(c)
        B.asignar_material(c, mt["oro"])
        partes.append(c)
    bpy.data.objects.remove(col, do_unlink=True)

    # tapa del canasto
    bpy.ops.mesh.primitive_cube_add(size=1)
    tapa = bpy.context.active_object
    tapa.name = "TapaCanasto"
    tapa.scale = (ancho_c - 0.06, largo_c - 0.06, 0.04)
    tapa.location = (0, 0, Z_CANASTO_TOP - 0.02)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.asignar_material(tapa, mt["oro"])
    partes.append(tapa)
    return partes


# ----------------------------------------------------------------- hachones

def hachones(mt):
    """
    Cuatro candelabros de guardabrisas en las esquinas: la vela va protegida
    dentro de un tubo de cristal, que es lo que permite que aguante la noche.
    """
    partes = []
    perfil = [(0.000, 0.000), (0.120, 0.000), (0.126, 0.026), (0.086, 0.054),
              (0.058, 0.092), (0.072, 0.130), (0.050, 0.170), (0.044, 0.300),
              (0.062, 0.348), (0.078, 0.382), (0.060, 0.410), (0.000, 0.420)]
    base = B.torno(perfil, "HachonBase", segmentos=14)
    B.suavizar(base, 40)

    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x = sx * (ANCHO * 0.5 - 0.30)
        y = sy * (LARGO * 0.5 - 0.34)
        h = B.clonar(base, name=f"Hachon_{i}")
        h.location = (x, y, Z_CANASTO_TOP)
        B.aplicar_en(h)
        B.asignar_material(h, mt["oro"])
        partes.append(h)

        # guardabrisas: tubo de cristal
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.085, depth=0.46)
        g = bpy.context.active_object
        g.name = f"Guardabrisa_{i}"
        g.location = (x, y, Z_CANASTO_TOP + 0.42 + 0.23)
        bpy.ops.object.transform_apply(location=True)
        # se vacia para que sea un tubo y no un cilindro macizo
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.074, depth=0.52)
        hueco = bpy.context.active_object
        hueco.location = (x, y, Z_CANASTO_TOP + 0.42 + 0.23)
        bpy.ops.object.transform_apply(location=True)
        B.recortar(g, hueco)
        B.suavizar(g, 50)
        B.asignar_material(g, mt["vidrio"])
        partes.append(g)

        # vela dentro
        v = P.candelero(f"VelaHachon_{i}", 0.34, mt, radio=0.024, segs=8)
        v.location = (x, y, Z_CANASTO_TOP + 0.42)
        B.aplicar_en(v)
        partes.append(v)

        # remate superior
        perfil_r = [(0.000, 0.000), (0.092, 0.006), (0.078, 0.038), (0.040, 0.064),
                    (0.000, 0.072)]
        r = B.torno(perfil_r, f"RemateHachon_{i}", segmentos=12)
        B.suavizar(r, 40)
        r.location = (x, y, Z_CANASTO_TOP + 0.88)
        B.aplicar_en(r)
        B.asignar_material(r, mt["oro"])
        partes.append(r)
    bpy.data.objects.remove(base, do_unlink=True)
    return partes


# ----------------------------------------------------------------- monte y Cristo

def monte(mt):
    """El monte de roca sobre el que se alza la cruz."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.62)
    m = bpy.context.active_object
    m.name = "Monte"
    m.scale = (1.35, 1.1, 0.42)
    m.location = (0, 0.10, Z_CANASTO_TOP + 0.04)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.desplazar_ruido(m, fuerza=0.075, escala=3.5, name="Roca")
    B.suavizar(m, 28)
    B.asignar_material(m, mt["roca"])

    claveles = []
    for i in range(22):
        a = i * 2.39996
        r = 0.30 + 0.52 * math.sqrt((i + 0.5) / 22)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.062)
        f = bpy.context.active_object
        f.name = f"Clavel_{i}"
        f.scale = (1.0, 1.0, 0.72)
        f.location = (math.cos(a) * r, 0.10 + math.sin(a) * r * 0.8,
                      Z_CANASTO_TOP + 0.16)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.asignar_material(f, mt["clavel"] if i % 3 else mt["hoja"])
        claveles.append(f)
    return [m, B.unir(claveles, "Claveles")]


def cristo(mt):
    """
    Cristo crucificado.

    Las medidas salen de la restriccion del juego: el paso solo puede medir
    4,53 m cargado para pasar el dintel, asi que del canasto para arriba quedan
    1,97 m de cruz. Sobre esa cruz la figura mide 1,32 m, que es la proporcion
    correcta (la figura ocupa dos tercios largos de la cruz) aunque no sea
    tamanyo natural. Un Cristo de 1,80 m pediria una cruz de 2,80 m y entonces
    el paso no saldria por su propia puerta.
    """
    partes = []
    z_pie = Z_CANASTO_TOP + 0.16              # arranque de la cruz
    alto_cruz = Z_CRUZ_TOP - z_pie            # 1,81 m
    z_planta = z_pie + 0.26                   # donde apoyan los pies
    H = 1.32                                  # alto de la figura
    z_hombro = z_planta + H * 0.82
    z_cadera = z_planta + H * 0.53
    z_brazo = z_hombro + 0.015                # el travesanyo, a la altura del hombro
    MEDIO_BRAZO = 0.66                        # medio travesanyo

    # --- cruz ---
    bpy.ops.mesh.primitive_cube_add(size=1)
    palo = bpy.context.active_object
    palo.name = "CruzVertical"
    palo.scale = (0.104, 0.086, alto_cruz)
    palo.location = (0, 0, z_pie + alto_cruz * 0.5)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.bisel(palo, 0.006, 2)
    B.asignar_material(palo, mt["maderacruz"])
    partes.append(palo)

    bpy.ops.mesh.primitive_cube_add(size=1)
    brazo = bpy.context.active_object
    brazo.name = "CruzBrazo"
    brazo.scale = (MEDIO_BRAZO * 2, 0.082, 0.096)
    brazo.location = (0, 0, z_brazo)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.bisel(brazo, 0.006, 2)
    B.asignar_material(brazo, mt["maderacruz"])
    partes.append(brazo)

    # cartela INRI, entre la cabeza y el remate
    bpy.ops.mesh.primitive_cube_add(size=1)
    inri = bpy.context.active_object
    inri.name = "INRI"
    inri.scale = (0.26, 0.018, 0.098)
    inri.location = (0, -0.050, Z_CRUZ_TOP - 0.115)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.asignar_material(inri, mt["oro"])
    partes.append(inri)

    # supedaneo
    bpy.ops.mesh.primitive_cube_add(size=1)
    sup = bpy.context.active_object
    sup.name = "Supedaneo"
    sup.scale = (0.24, 0.10, 0.045)
    sup.location = (0, -0.062, z_planta - 0.022)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.asignar_material(sup, mt["maderacruz"])
    partes.append(sup)

    PIEL = mt["piel"]
    F = -0.068      # la figura va despegada del palo, hacia el frente

    # --- cuerpo ---
    # Se genera como UNA sola superficie a partir de un esqueleto. Montarlo con
    # cilindros sueltos deja juntas visibles en hombros y caderas.
    pel = (0.0, F, z_cadera)                       # 0 pelvis (raiz)
    pts = [pel,
           (0.0, F, z_cadera + 0.15),              # 1 cintura
           (0.0, F, z_cadera + 0.33),              # 2 pecho
           (0.0, F - 0.012, z_hombro + 0.045),     # 3 cuello
           (0.040, F - 0.030, z_hombro + 0.120),   # 4 cabeza
           (-0.145, F, z_hombro),                  # 5 hombro izq
           (-0.360, F - 0.004, z_hombro + 0.030),  # 6 codo izq
           (-0.560, F - 0.006, z_hombro + 0.044),  # 7 muneca izq
           (-0.625, F - 0.006, z_hombro + 0.050),  # 8 mano izq
           (0.145, F, z_hombro),                   # 9 hombro der
           (0.360, F - 0.004, z_hombro + 0.030),   # 10 codo der
           (0.560, F - 0.006, z_hombro + 0.044),   # 11 muneca der
           (0.625, F - 0.006, z_hombro + 0.050),   # 12 mano der
           (-0.058, F + 0.010, z_cadera - 0.04),   # 13 cadera izq
           (-0.048, F + 0.014, z_cadera - 0.36),   # 14 rodilla izq
           (-0.036, F - 0.004, z_planta + 0.075),  # 15 tobillo izq
           (-0.034, F - 0.030, z_planta + 0.020),  # 16 pie izq
           (0.058, F + 0.010, z_cadera - 0.04),    # 17 cadera der
           (0.048, F + 0.014, z_cadera - 0.36),    # 18 rodilla der
           (0.036, F - 0.004, z_planta + 0.075),   # 19 tobillo der
           (0.034, F - 0.030, z_planta + 0.020)]   # 20 pie der
    ari = [(0, 1), (1, 2), (2, 3), (3, 4),
           (2, 5), (5, 6), (6, 7), (7, 8),
           (2, 9), (9, 10), (10, 11), (11, 12),
           (0, 13), (13, 14), (14, 15), (15, 16),
           (0, 17), (17, 18), (18, 19), (19, 20)]
    rad = [0.090, 0.086, 0.112, 0.034, 0.082,
           0.066, 0.048, 0.036, 0.040,
           0.066, 0.048, 0.036, 0.040,
           0.064, 0.050, 0.038, 0.046,
           0.064, 0.050, 0.038, 0.046]
    cuerpo = B.cuerpo_skin(pts, ari, rad, "CuerpoCristo", subdiv=2, suavizado=55)
    B.asignar_material(cuerpo, PIEL)
    partes.append(cuerpo)

    # --- panyo de pureza ---
    pano = _pano_pureza("PanoPureza")
    pano.location = (0, F + 0.004, z_cadera + 0.045)
    B.aplicar_en(pano)
    B.asignar_material(pano, mt["pano"])
    partes.append(pano)

    # melena, cayendo hacia delante
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.078)
    pelo = bpy.context.active_object
    pelo.name = "Melena"
    pelo.scale = (1.02, 1.10, 1.30)
    pelo.rotation_euler = (math.radians(24), 0, math.radians(-14))
    pelo.location = (0.040, F + 0.026, z_hombro + 0.118)
    bpy.ops.object.transform_apply(scale=True, rotation=True, location=True)
    B.desplazar_ruido(pelo, fuerza=0.010, escala=22.0, name="Mechones")
    B.suavizar(pelo, 45)
    B.asignar_material(pelo, mt["maderacruz"])
    partes.append(pelo)

    # corona de espinas
    bpy.ops.mesh.primitive_torus_add(major_radius=0.084, minor_radius=0.011,
                                     major_segments=22, minor_segments=7)
    corona = bpy.context.active_object
    corona.name = "CoronaEspinas"
    corona.rotation_euler = (math.radians(26), 0, math.radians(-14))
    cz = z_hombro + 0.138
    corona.location = (0.046, F - 0.026, cz)
    bpy.ops.object.transform_apply(rotation=True, location=True)
    B.asignar_material(corona, mt["maderacruz"])
    partes.append(corona)

    # potencias
    pot = []
    for i in range(3):
        a = math.radians(-46 + i * 46)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.016, radius2=0.0, depth=0.145)
        p = bpy.context.active_object
        p.name = f"Potencia_{i}"
        p.rotation_euler = (math.radians(-18), 0, a)
        p.location = (0.046 + math.sin(a) * 0.060, F - 0.052,
                      cz + 0.078)
        bpy.ops.object.transform_apply(rotation=True, location=True)
        B.asignar_material(p, mt["oro"])
        pot.append(p)
    partes.append(B.unir(pot, "Potencias"))
    return partes


def _pano_pureza(name):
    """Paño de pureza: tela anudada a la cadera, con vuelo a un lado."""
    verts, faces = [], []
    segs_a, segs_v = 24, 9
    for j in range(segs_v + 1):
        v = j / segs_v
        for i in range(segs_a + 1):
            t = i / segs_a
            a = math.radians(-160) + math.radians(320) * t
            r = 0.104 + 0.028 * v + 0.030 * math.sin(t * math.pi)
            vuelo = max(0.0, math.sin(a + 1.1)) * 0.16 * v
            z = -v * (0.21 + vuelo * 1.6)
            pliegue = math.sin(t * math.pi * 9.0) * 0.012 * (0.3 + 0.7 * v)
            verts.append(((math.cos(a) * (r + pliegue)),
                          (math.sin(a) * (r + pliegue) * 0.66),
                          z))
    for j in range(segs_v):
        for i in range(segs_a):
            a = j * (segs_a + 1) + i
            faces.append((a, a + 1, a + segs_a + 2, a + segs_a + 1))
    obj = B.nuevo_objeto(name, verts, faces)
    B.engrosar(obj, 0.006, 0.0)
    B.suavizar(obj, 50)
    return obj


# ----------------------------------------------------------------- montaje

def main():
    B.limpiar_escena()
    mt = mats()

    partes = []
    partes += P.parihuela(mt, ANCHO, LARGO, Z_PARIHUELA, trabajaderas=7)
    partes += P.respiraderos(mt, ANCHO, LARGO, Z_RESP, ALTO_RESP,
                             forma='REDONDO', material="oro", paso_hueco=0.185)
    partes += P.faldones(mt, ANCHO, LARGO, 0.13, Z_FALDON)
    partes += P.maniguetas(mt, ANCHO, LARGO, z=0.30, material="oro")
    partes += P.llamador(mt, LARGO, z=0.30)
    partes += canasto(mt)
    partes += hachones(mt)
    partes += monte(mt)
    partes += cristo(mt)

    paso = B.unir(partes, "PasoDeMisterio")
    info = gexport.informe(paso)
    print(f"[PASO] {info['triangulos']} triangulos, {info['vertices']} vertices, "
          f"{info['materiales']} materiales")
    alto = max((paso.matrix_world @ Vector(c)).z for c in paso.bound_box)
    print(f"[PASO] altura total desde la parihuela = {alto:.3f} m (objetivo 3.050)")

    size = 512 if QUICK else 2048
    gbake.desplegar(paso, margen=0.004, angulo=66)
    rutas = gbake.hornear(paso, "PasoMisterio",
                          os.path.join(PROY, "Assets", "Resources", "Art", "Textures"),
                          size=size, ao_samples=8 if QUICK else 48)
    for k, v in rutas.items():
        print(f"[TEX] {k}: {os.path.basename(v)}")

    gexport.guardar_blend(os.path.join(RAIZ, "blend", "paso_misterio.blend"))
    gexport.exportar_fbx([paso], os.path.join(PROY, "Assets", "Resources", "Art", "Models",
                                              "PasoMisterio.fbx"))
    grender.preview([paso], os.path.join(RAIZ, "previews", "paso_misterio_estudio.png"),
                    angulo=36, elevacion=12, samples=12 if QUICK else 40)
    grender.preview([paso], os.path.join(RAIZ, "previews", "paso_misterio_noche.png"),
                    angulo=10, elevacion=6, samples=12 if QUICK else 48, nocturno=True)
    print("[OK] paso de misterio terminado")


main()
