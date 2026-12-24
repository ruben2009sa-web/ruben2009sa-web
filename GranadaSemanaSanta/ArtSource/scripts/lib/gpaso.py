"""
Piezas comunes a cualquier paso: lo que llevan por igual un palio y un
misterio. Se parametriza por ancho y largo para que sirva a los dos.

Sistema de coordenadas: origen en la CARA INFERIOR DE LA PARIHUELA, Z arriba.
El FRENTE del paso es -Y (donde va el llamador), porque al exportar en FBX con
-Z forward / Y up el -Y de Blender se convierte en el +Z de Unity.
"""
import bpy, math
import gbuild as B


def parihuela(mt, ancho, largo, espesor=0.12, trabajaderas=6):
    partes = []
    bpy.ops.mesh.primitive_cube_add(size=1)
    tabla = bpy.context.active_object
    tabla.name = "Parihuela"
    tabla.scale = (ancho - 0.10, largo - 0.10, espesor)
    tabla.location = (0, 0, espesor * 0.5)
    bpy.ops.object.transform_apply(scale=True, location=True)
    B.bisel(tabla, 0.008, 2)
    B.asignar_material(tabla, mt["madera"])
    partes.append(tabla)

    hl = largo * 0.5
    for i in range(trabajaderas):
        y = -hl + 0.42 + i * ((largo - 0.84) / (trabajaderas - 1))
        bpy.ops.mesh.primitive_cube_add(size=1)
        t = bpy.context.active_object
        t.name = f"Trabajadera_{i}"
        t.scale = (ancho - 0.20, 0.075, 0.075)     # por dentro del faldon
        t.location = (0, y, -0.03)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.bisel(t, 0.006, 1)
        B.asignar_material(t, mt["madera"])
        partes.append(t)
    return partes


def respiraderos(mt, ancho, largo, z0=0.13, alto=0.30, grosor=0.022,
                 forma='GOTICO', material="plata", paso_hueco=0.155):
    """Respiraderos calados de verdad, con molduras de remate arriba y abajo."""
    partes = []
    hw, hl = ancho * 0.5, largo * 0.5

    for lado in range(4):
        largo_panel = (ancho - 0.14) if lado < 2 else (largo - 0.14)
        panel = B.panel_calado(largo_panel, alto, grosor, f"Respiradero_{lado}",
                               filas=1, columnas=max(8, int(largo_panel / paso_hueco)),
                               forma=forma, margen=0.026)
        B.bisel(panel, 0.003, 1)
        if lado == 0:
            panel.location = (0, -hl + 0.05, z0 + alto * 0.5)
        elif lado == 1:
            panel.location = (0, hl - 0.05, z0 + alto * 0.5)
        elif lado == 2:
            panel.rotation_euler = (0, 0, math.radians(90))
            panel.location = (-hw + 0.05, 0, z0 + alto * 0.5)
        else:
            panel.rotation_euler = (0, 0, math.radians(90))
            panel.location = (hw - 0.05, 0, z0 + alto * 0.5)
        B.aplicar_en(panel)
        B.asignar_material(panel, mt[material])
        partes.append(panel)

    perfil = [(0.0, 0.0), (0.030, 0.012), (0.038, 0.030), (0.030, 0.048), (0.0, 0.058)]
    for z, nombre in ((z0 - 0.01, "MolduraBaja"), (z0 + alto - 0.046, "MolduraAlta")):
        m = B.moldura_rectangular(perfil, ancho - 0.10, largo - 0.10, nombre,
                                  radio_esquina=0.05)
        m.location = (0, 0, z)
        B.aplicar_en(m)
        B.suavizar(m, 40)
        B.asignar_material(m, mt["oro"])
        partes.append(m)
    # mesa: tapa el tablero de madera
    bpy.ops.mesh.primitive_cube_add(size=1)
    t = bpy.context.active_object; t.scale = (ancho - .16, largo - .16, .02); t.location = (0, 0, z0 + alto + .008)
    B.aplicar_en(t); B.asignar_material(t, mt.get("mesa", mt[material])); partes.append(t)
    return partes


def pano_con_pliegues(ancho, alto, name, segs_u=28, segs_v=10, amplitud=0.022,
                      pliegues=9, curva=0.02):
    """Un paño de tela: no es un plano, tiene caida y pliegues."""
    verts, faces = [], []
    for j in range(segs_v + 1):
        v = j / segs_v
        for i in range(segs_u + 1):
            u = i / segs_u
            x = (u - 0.5) * ancho
            z = -v * alto
            onda = math.sin(u * math.pi * pliegues) * amplitud * (0.35 + 0.65 * v)
            y = onda + curva * v * v
            verts.append((x, y, z))
    for j in range(segs_v):
        for i in range(segs_u):
            a = j * (segs_u + 1) + i
            faces.append((a, a + 1, a + segs_u + 2, a + segs_u + 1))
    obj = B.nuevo_objeto(name, verts, faces)
    B.engrosar(obj, 0.006, 0.0)
    B.suavizar(obj, 50)
    return obj


def faldones(mt, ancho, largo, z_top=0.13, z_bottom=-1.22, material="terciopelo"):
    partes = []
    hw, hl = ancho * 0.5, largo * 0.5
    alto = z_top - z_bottom
    for lado in range(4):
        a = (ancho - 0.035) if lado < 2 else (largo - 0.035)   # a tope, sin huecos en la esquina
        p = pano_con_pliegues(a, alto, f"Faldon_{lado}",
                              segs_u=max(20, int(a * 12)), segs_v=12,
                              amplitud=0.026, pliegues=max(7, int(a * 4)))
        if lado == 0:
            p.location = (0, -hl + 0.02, z_top)
        elif lado == 1:
            p.location = (0, hl - 0.02, z_top)
            p.rotation_euler = (0, 0, math.radians(180))
        elif lado == 2:
            p.location = (-hw + 0.02, 0, z_top)
            p.rotation_euler = (0, 0, math.radians(-90))
        else:
            p.location = (hw - 0.02, 0, z_top)
            p.rotation_euler = (0, 0, math.radians(90))
        B.aplicar_en(p)
        B.asignar_material(p, mt[material])
        partes.append(p)
    return partes


def maniguetas(mt, ancho, largo, z=0.30, material="plata"):
    perfil = [(0.000, 0.00), (0.030, 0.00), (0.034, 0.04), (0.022, 0.09),
              (0.030, 0.15), (0.034, 0.20), (0.022, 0.25), (0.000, 0.27)]
    base = B.torno(perfil, "Manigueta", segmentos=12)
    B.suavizar(base, 45)
    partes = []
    hw, hl = ancho * 0.5, largo * 0.5
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        m = B.clonar(base, name=f"Manigueta_{i}")
        m.rotation_euler = (0, math.radians(90 * sx), 0)
        m.location = (sx * (hw - 0.06), sy * (hl - 0.30), z)
        B.aplicar_en(m)
        B.asignar_material(m, mt[material])
        partes.append(m)
    bpy.data.objects.remove(base, do_unlink=True)
    return partes


def llamador(mt, largo, z=0.30, material="oro"):
    """El llamador va siempre en el frente del paso (-Y)."""
    hl = largo * 0.5
    perfil = [(0.0, 0.0), (0.055, 0.0), (0.060, 0.018), (0.042, 0.030),
              (0.030, 0.052), (0.016, 0.062), (0.0, 0.066)]
    ll = B.torno(perfil, "Llamador", segmentos=16)
    B.suavizar(ll, 40)
    ll.rotation_euler = (math.radians(-90), 0, 0)
    ll.location = (0, -hl + 0.02, z)
    B.aplicar_en(ll)
    B.asignar_material(ll, mt[material])

    bpy.ops.mesh.primitive_torus_add(major_radius=0.052, minor_radius=0.009,
                                     major_segments=20, minor_segments=8)
    aro = bpy.context.active_object
    aro.name = "LlamadorAro"
    aro.rotation_euler = (math.radians(90), 0, 0)
    aro.location = (0, -hl - 0.03, z - 0.045)
    B.aplicar_en(aro)
    B.asignar_material(aro, mt[material])
    return [ll, aro]


def candelero(nombre, alto_vela, mt, radio=0.030, segs=10, mat_pie="oro"):
    """Candelero torneado + vela de cera + llama."""
    perfil = [(0.000, 0.000), (radio * 1.5, 0.000), (radio * 1.6, 0.012),
              (radio * 0.7, 0.022), (radio * 0.55, 0.055), (radio * 0.9, 0.072),
              (radio * 1.25, 0.082), (radio * 0.75, 0.092), (0.0, 0.094)]
    pie = B.torno(perfil, nombre + "_pie", segmentos=segs)
    B.suavizar(pie, 40)
    B.asignar_material(pie, mt[mat_pie])

    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radio * 0.62,
                                        depth=alto_vela)
    vela = bpy.context.active_object
    vela.name = nombre + "_vela"
    vela.location = (0, 0, 0.094 + alto_vela * 0.5)
    bpy.ops.object.transform_apply(location=True)
    B.bisel(vela, 0.002, 1)
    B.asignar_material(vela, mt["cera"])

    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=radio * 0.28, radius2=0.0,
                                    depth=0.075)
    llama = bpy.context.active_object
    llama.name = nombre + "_llama"
    llama.location = (0, 0, 0.094 + alto_vela + 0.038)
    bpy.ops.object.transform_apply(location=True)
    B.asignar_material(llama, mt["llama"])
    return B.unir([pie, vela, llama], nombre)


def ramo(nombre, mt, radio=0.17, n=16, mat_flor="flor", mat_hoja="hoja"):
    flores = []
    for i in range(n):
        a = i * 2.39996
        r = radio * math.sqrt((i + 0.5) / n)
        h = 0.05 + 0.10 * (1.0 - r / max(radio, 1e-5))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.030)
        p = bpy.context.active_object
        p.name = f"{nombre}_f{i}"
        p.scale = (1.0, 1.0, 0.75)
        p.location = (math.cos(a) * r, math.sin(a) * r, h)
        bpy.ops.object.transform_apply(scale=True, location=True)
        B.asignar_material(p, mt[mat_flor] if i % 4 else mt[mat_hoja])
        flores.append(p)
    return B.unir(flores, nombre)


def flor_clavel(F, c, r, mat, semilla=0):
    """Clavel de dos coronas de petalos rizados, barato en triangulos."""
    from gfigura import V
    w = lambda p: {"x": 1.0}
    for k, (rr, h) in enumerate(((1.0, .25), (.62, .75))):
        n = 7; an = [V(c) + V((0, 0, -.35*r))] * 1
        ext = [V(c) + V((math.cos(a) * rr * r * (1 + .18 * ((j*3 + semilla) % 2)), math.sin(a) * rr * r * (1 + .18 * ((j*3 + semilla) % 2)), h * r + .16 * r * ((j + k) % 2)))
               for j, a in enumerate([2*math.pi*(j + .5*k)/n + semilla for j in range(n)])]
        F.rejilla([[an[0]] * n, ext, [V(c) + V((0, 0, (h + .12) * r))] * n], mat, w, lambda i, j: (j * .01, i * .01), tapas=(False, False))
