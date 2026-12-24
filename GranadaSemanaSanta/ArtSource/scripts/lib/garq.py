"""
Piezas de arquitectura reutilizables: muros con huecos reales, cornisas sobre
cualquier planta, tejados de teja, ventanas con recercado y reja, portadas y
torres. Sirven tanto para la iglesia como para las fachadas de la ciudad.
"""
import bpy, math
import gbuild as B


# ---------------------------------------------------------------- huecos

def hueco_rect(ancho, alto, fondo, name="Hueco"):
    bpy.ops.mesh.primitive_cube_add(size=1)
    h = bpy.context.active_object
    h.name = name
    h.scale = (ancho, fondo, alto)
    bpy.ops.object.transform_apply(scale=True)
    return h


def hueco_arco(ancho, alto, fondo, name="HuecoArco", segs=12):
    """
    Hueco de medio punto: jambas rectas y arco semicircular arriba.
    Se genera como una sola pieza cerrada, nunca como dos solidos metidos uno
    dentro de otro (el solucionador exacto de booleanas no lo admite).
    """
    hw = ancho * 0.5
    arranque = alto - hw
    perfil = [(-hw, 0.0), (-hw, arranque)]
    for i in range(1, segs):
        a = math.pi - (i / segs) * math.pi
        perfil.append((math.cos(a) * hw, arranque + math.sin(a) * hw))
    perfil += [(hw, arranque), (hw, 0.0)]

    n = len(perfil)
    hd = fondo * 0.5
    verts = [(x, -hd, z) for (x, z) in perfil] + [(x, hd, z) for (x, z) in perfil]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return B.nuevo_objeto(name, verts, faces)


# ---------------------------------------------------------------- molduras

def moldura_poligono(poly, perfil, z, name, hacia_fuera=True):
    """
    Extruye un perfil a lo largo de una planta cualquiera: cornisas, impostas
    y zocalos sobre la huella real de un edificio.
    `perfil` = [(salida, altura), ...]
    """
    n = len(poly)
    m = len(perfil)
    signo = 1.0 if hacia_fuera else -1.0
    ccw = B.MeshBuilderArea(poly) > 0 if hasattr(B, "MeshBuilderArea") else _area(poly) > 0

    verts, faces = [], []
    for i in range(n):
        prev = poly[(i - 1) % n]
        cur = poly[i]
        nxt = poly[(i + 1) % n]
        d0 = _norm((cur[0] - prev[0], cur[1] - prev[1]))
        d1 = _norm((nxt[0] - cur[0], nxt[1] - cur[1]))
        n0 = (d0[1], -d0[0])
        n1 = (d1[1], -d1[0])
        bis = _norm((n0[0] + n1[0], n0[1] + n1[1])) or n1
        cos_half = max(0.35, bis[0] * n1[0] + bis[1] * n1[1])
        if not ccw:
            bis = (-bis[0], -bis[1])
        for (sal, alt) in perfil:
            d = sal * signo / cos_half
            verts.append((cur[0] + bis[0] * d, cur[1] + bis[1] * d, z + alt))
    for i in range(n):
        j = (i + 1) % n
        for k in range(m - 1):
            a = i * m + k
            faces.append((a, a + 1, j * m + k + 1, j * m + k))
    return B.nuevo_objeto(name, verts, faces)


def _area(poly):
    a = 0.0
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        a += p[0] * q[1] - q[0] * p[1]
    return a * 0.5


def _norm(v):
    m = math.hypot(v[0], v[1])
    return (v[0] / m, v[1] / m) if m > 1e-9 else None


def offset_poligono(poly, d):
    n = len(poly)
    ccw = _area(poly) > 0
    signo = 1.0 if ccw else -1.0
    out = []
    for i in range(n):
        prev, cur, nxt = poly[(i - 1) % n], poly[i], poly[(i + 1) % n]
        d0 = _norm((cur[0] - prev[0], cur[1] - prev[1])) or (1.0, 0.0)
        d1 = _norm((nxt[0] - cur[0], nxt[1] - cur[1])) or (1.0, 0.0)
        n0 = (d0[1] * signo, -d0[0] * signo)
        n1 = (d1[1] * signo, -d1[0] * signo)
        bis = _norm((n0[0] + n1[0], n0[1] + n1[1])) or n1
        cos_half = max(0.30, bis[0] * n1[0] + bis[1] * n1[1])
        out.append((cur[0] + bis[0] * d / cos_half, cur[1] + bis[1] * d / cos_half))
    return out


def simplificar(poly, tol=1.2):
    """
    Simplifica una planta cerrada (Douglas-Peucker) conservando su forma.

    Las huellas reales de OSM traen segmentos de pocos centimetros. Desfasar
    hacia dentro una planta asi produce geometria que se cruza consigo misma,
    y eso tumba el solucionador exacto de booleanas. Simplificar mantiene el
    perimetro reconocible y hace el resto de operaciones fiables.
    """
    def dp(pts):
        if len(pts) < 3:
            return pts
        a, b = pts[0], pts[-1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        largo = math.hypot(dx, dy)
        peor_i, peor_d = 0, 0.0
        for i in range(1, len(pts) - 1):
            if largo < 1e-9:
                d = math.dist(pts[i], a)
            else:
                d = abs((pts[i][0] - a[0]) * dy - (pts[i][1] - a[1]) * dx) / largo
            if d > peor_d:
                peor_d, peor_i = d, i
        if peor_d > tol:
            return dp(pts[:peor_i + 1])[:-1] + dp(pts[peor_i:])
        return [a, b]

    n = len(poly)
    if n < 5:
        return poly
    # se parte por los dos vertices mas separados para no sesgar el resultado
    mejor = (0, 1, -1.0)
    for i in range(n):
        d = math.dist(poly[i], poly[(i + n // 2) % n])
        if d > mejor[2]:
            mejor = (i, (i + n // 2) % n, d)
    i, j, _ = mejor
    tramo1 = [poly[(i + k) % n] for k in range((j - i) % n + 1)]
    tramo2 = [poly[(j + k) % n] for k in range((i - j) % n + 1)]
    res = dp(tramo1)[:-1] + dp(tramo2)[:-1]
    return res if len(res) >= 4 else poly


def muro_anillo(poly_ext, poly_int, z0, z1, name):
    """
    Caja muraria construida como un anillo: cara exterior, cara interior y
    remates arriba y abajo. Se hace con mallas, no con booleanas, porque en
    una planta real las booleanas son justo lo que falla.
    """
    n = len(poly_ext)
    verts = ([(x, y, z0) for (x, y) in poly_ext] + [(x, y, z1) for (x, y) in poly_ext] +
             [(x, y, z0) for (x, y) in poly_int] + [(x, y, z1) for (x, y) in poly_int])
    E0, E1, I0, I1 = 0, n, 2 * n, 3 * n
    faces = []
    ccw = _area(poly_ext) > 0
    for i in range(n):
        j = (i + 1) % n
        if ccw:
            faces.append((E0 + j, E0 + i, E1 + i, E1 + j))      # exterior
            faces.append((I0 + i, I0 + j, I1 + j, I1 + i))      # interior
            faces.append((E1 + i, I1 + i, I1 + j, E1 + j))      # remate superior
            faces.append((I0 + i, E0 + i, E0 + j, I0 + j))      # arranque
        else:
            faces.append((E0 + i, E0 + j, E1 + j, E1 + i))
            faces.append((I0 + j, I0 + i, I1 + i, I1 + j))
            faces.append((E1 + j, I1 + j, I1 + i, E1 + i))
            faces.append((I0 + j, E0 + j, E0 + i, I0 + i))
    return B.nuevo_objeto(name, verts, faces)


# ---------------------------------------------------------------- volumenes

def prisma(poly, z0, z1, name, tapa=True, suelo=False):
    n = len(poly)
    verts = [(x, y, z0) for (x, y) in poly] + [(x, y, z1) for (x, y) in poly]
    faces = []
    ccw = _area(poly) > 0
    for i in range(n):
        j = (i + 1) % n
        if ccw:
            faces.append((j, i, i + n, j + n))
        else:
            faces.append((i, j, j + n, i + n))
    if tapa:
        faces.append(tuple(range(2 * n - 1, n - 1, -1)) if ccw else tuple(range(n, 2 * n)))
    if suelo:
        faces.append(tuple(range(n)) if ccw else tuple(range(n - 1, -1, -1)))
    return B.nuevo_objeto(name, verts, faces)


def tejado(poly, z, alto, alero=0.55, name="Tejado"):
    """
    Cubierta a cuatro aguas: la planta se vuela un alero y se eleva una
    cumbrera rehundida. Las canales de la teja las pone el mapa de normales.
    """
    base = offset_poligono(poly, alero)
    cumbre = offset_poligono(poly, -max(1.2, alero * 2.6))
    n = len(base)
    verts = [(x, y, z) for (x, y) in base] + [(x, y, z + alto) for (x, y) in cumbre]
    faces = []
    ccw = _area(base) > 0
    for i in range(n):
        j = (i + 1) % n
        if ccw:
            faces.append((j, i, i + n, j + n))
        else:
            faces.append((i, j, j + n, i + n))
    faces.append(tuple(range(2 * n - 1, n - 1, -1)) if ccw else tuple(range(n, 2 * n)))
    faces.append(tuple(range(n)) if ccw else tuple(range(n - 1, -1, -1)))     # sofito del alero
    return B.nuevo_objeto(name, verts, faces)


# ---------------------------------------------------------------- huecos vestidos

def ventana(ancho, alto, fondo_muro, name, arco=False, reja=True, mt=None,
            mat_piedra="piedra", mat_hierro="hierro", mat_madera="madera",
            encendida=False, postigos=False):
    """
    Ventana completa: recercado de piedra, carpinteria y reja de forja. El
    hueco en si lo abre quien llama, con `hueco_rect` o `hueco_arco`.
    """
    partes = []
    # recercado
    perfil = [(0.0, 0.0), (0.085, 0.0), (0.085, 0.10), (0.0, 0.10)]
    marco_poly = [(-ancho * 0.5 - 0.06, -0.001), (ancho * 0.5 + 0.06, -0.001),
                  (ancho * 0.5 + 0.06, 0.001), (-ancho * 0.5 - 0.06, 0.001)]
    bpy.ops.mesh.primitive_cube_add(size=1)
    marco = bpy.context.active_object
    marco.name = name + "_marco"
    marco.scale = (ancho + 0.26, 0.11, alto + 0.26)
    marco.location = (0, -fondo_muro * 0.5 - 0.045, alto * 0.5)
    bpy.ops.object.transform_apply(scale=True, location=True)
    hueco = hueco_rect(ancho + 0.02, alto + 0.02, 0.4, name + "_h")
    hueco.location = (0, -fondo_muro * 0.5 - 0.045, alto * 0.5)
    bpy.ops.object.transform_apply(location=True)
    B.recortar(marco, hueco)
    B.bisel(marco, 0.012, 1)
    if mt:
        B.asignar_material(marco, mt[mat_piedra])
    partes.append(marco)

    # cristal, bastidor con cuarterones y, si `postigos`, contraventanas abiertas
    y = -fondo_muro * 0.5 + 0.10
    def caja(sc, loc, m, rot=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1); c = bpy.context.active_object
        c.scale = sc; c.location = loc; c.rotation_euler = (0, 0, rot); B.aplicar_en(c)
        if mt: B.asignar_material(c, mt[m])
        partes.append(c)
    caja((ancho, 0.02, alto), (0, y + .02, alto * .5), "ventana_luz" if (mt and encendida and "ventana_luz" in mt) else "cristal")
    for x in (-ancho * .5 + .035, 0, ancho * .5 - .035): caja((.06, .05, alto), (x, y, alto * .5), mat_madera)
    for z in (.035, alto * .36, alto * .70, alto - .035): caja((ancho, .045, .045), (0, y, z), mat_madera)
    if postigos:
        for s in (-1, 1): caja((ancho * .48, .035, alto - .02), (s * (ancho * .5 + .13 + ancho * .22), -fondo_muro * .5 - .13, alto * .5), "postigo", s * -.10)

    if reja:
        # Los barrotes verticales ya salen verticales: el cilindro de Blender
        # nace a lo largo de Z. Rotarlos y, encima, aplicar la rotacion despues
        # de haber aplicado la posicion, los lanzaba fuera del edificio.
        barras = []
        n = max(3, int(ancho / 0.14))
        y_reja = -fondo_muro * 0.5 - 0.03
        for i in range(n):
            x = (i + 0.5) / n * ancho - ancho * 0.5
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.013,
                                                depth=alto - 0.06)
            b = bpy.context.active_object
            b.name = name + f"_barrote_{i}"
            b.location = (x, y_reja, alto * 0.5)
            B.aplicar_en(b)
            barras.append(b)
        for k in range(2):
            z = alto * (0.26 + 0.46 * k)
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.012, depth=ancho)
            b = bpy.context.active_object
            b.name = name + f"_travesanyo_{k}"
            b.rotation_euler = (0, math.radians(90), 0)
            b.location = (0, y_reja, z)
            B.aplicar_en(b)
            barras.append(b)
        rej = B.unir(barras, name + "_reja")
        if mt:
            B.asignar_material(rej, mt[mat_hierro])
        partes.append(rej)
    return partes


def portada(ancho_puerta, alto_puerta, fondo_muro, name, mt,
            mat_piedra="piedra", mat_madera="madera"):
    """
    Portada renacentista: pilastras cajeadas a los lados, entablamento con
    friso y cornisa, y fronton partido con hornacina. Es lo que convierte un
    agujero en una puerta de iglesia.
    """
    partes = []
    y = -fondo_muro * 0.5 - 0.10
    hw = ancho_puerta * 0.5

    # basamento, partido: en medio tiene que pasar el paso
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1)
        base = bpy.context.active_object
        base.name = f"{name}_basamento_{sx}"
        base.scale = (1.35, 0.42, 0.62)
        base.location = (sx * (hw + 0.72), y, 0.31)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.bisel(base, 0.02, 1)
        B.asignar_material(base, mt[mat_piedra])
        partes.append(base)

    # pilastras
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1)
        pil = bpy.context.active_object
        pil.name = f"{name}_pilastra_{sx}"
        pil.scale = (0.78, 0.30, alto_puerta + 0.95)
        pil.location = (sx * (hw + 0.70), y, 0.42 + (alto_puerta + 0.95) * 0.5)
        bpy.ops.object.transform_apply(scale=True, location=True)
        # cajeado: se rehunde el centro de la pilastra
        caja = hueco_rect(0.40, alto_puerta - 0.30, 0.12, f"{name}_caja_{sx}")
        caja.location = (sx * (hw + 0.70), y - 0.115, 0.42 + (alto_puerta + 0.95) * 0.5)
        bpy.ops.object.transform_apply(location=True)
        B.recortar(pil, caja)
        B.bisel(pil, 0.014, 1)
        B.asignar_material(pil, mt[mat_piedra])
        partes.append(pil)

        # capitel
        bpy.ops.mesh.primitive_cube_add(size=1)
        cap = bpy.context.active_object
        cap.name = f"{name}_capitel_{sx}"
        cap.scale = (0.98, 0.40, 0.32)
        cap.location = (sx * (hw + 0.70), y, alto_puerta + 1.55)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.bisel(cap, 0.016, 2)
        B.asignar_material(cap, mt[mat_piedra])
        partes.append(cap)

    # dintel y entablamento
    for dz, alto_e, ancho_e, fondo_e in ((0.52, 0.42, ancho_puerta + 3.60, 0.38),
                                         (0.96, 0.32, ancho_puerta + 4.10, 0.52)):
        bpy.ops.mesh.primitive_cube_add(size=1)
        e = bpy.context.active_object
        e.name = f"{name}_entablamento_{dz}"
        e.scale = (ancho_e, fondo_e, alto_e)
        e.location = (0, y - (fondo_e - 0.30) * 0.5, alto_puerta + 1.55 + dz)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.bisel(e, 0.016, 2)
        B.asignar_material(e, mt[mat_piedra])
        partes.append(e)

    # fronton partido
    z_fr = alto_puerta + 1.55 + 1.30
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1)
        f = bpy.context.active_object
        f.name = f"{name}_fronton_{sx}"
        f.scale = (2.05, 0.42, 0.30)
        f.rotation_euler = (0, math.radians(-26 * sx), 0)
        f.location = (sx * 1.42, y - 0.06, z_fr + 0.34)
        bpy.ops.object.transform_apply(scale=True, rotation=True, location=True)
        B.asignar_material(f, mt[mat_piedra])
        partes.append(f)

    # hornacina con imagen
    horn = hueco_arco(1.25, 2.05, 0.60, name + "_hornacina")
    horn.location = (0, y + 0.16, z_fr - 0.05)
    bpy.ops.object.transform_apply(location=True)
    B.asignar_material(horn, mt[mat_piedra])
    partes.append(horn)

    # moldura del hueco: adintelada, porque un arco estrecharia el paso del palio
    for sc, loc in (((.24, .16, alto_puerta), (-hw - .12, y + .02, alto_puerta * .5)), ((.24, .16, alto_puerta), (hw + .12, y + .02, alto_puerta * .5)),
                    ((ancho_puerta + .72, .20, .30), (0, y, alto_puerta + .15))):
        bpy.ops.mesh.primitive_cube_add(size=1); m = bpy.context.active_object
        m.scale = sc; m.location = loc; B.aplicar_en(m); B.bisel(m, .02, 2); B.asignar_material(m, mt[mat_piedra]); partes.append(m)

    # hojas de la puerta, abiertas de par en par hacia la nave, con cuarterones y clavos
    for sx in (-1, 1):
        x, yy = sx * (hw + .06), fondo_muro * .5 + .05
        def tabla(sc, loc, m, b=.01):
            bpy.ops.mesh.primitive_cube_add(size=1); c = bpy.context.active_object
            c.scale = sc; c.location = loc; B.aplicar_en(c); B.bisel(c, b, 1); B.asignar_material(c, mt[m]); partes.append(c)
        L = hw - .05
        tabla((.09, L, alto_puerta - .06), (x, yy + L * .5, alto_puerta * .5), mat_madera)
        for f in range(6):
            for c in range(2): tabla((.05, L * .38, .50), (x - sx * .06, yy + L * (.27 + .46 * c), .45 + f * .68), mat_madera, .02)
        cl = []
        for f in range(7):
            for c in range(5):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4, radius=.028, location=(x - sx * .055, yy + L * (.06 + .22 * c), .12 + f * .68))
                cl.append(bpy.context.active_object)
        g = B.unir(cl, f"{name}_clavos_{sx}"); B.asignar_material(g, mt["hierro"]); partes.append(g)
    return partes
