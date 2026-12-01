"""Vistas previas. Sin esto se modela a ciegas."""
import bpy, math, os
from mathutils import Vector


def _encuadrar(objs, camara, holgura=1.22):
    minv = Vector((1e9, 1e9, 1e9))
    maxv = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            minv = Vector((min(minv[i], p[i]) for i in range(3)))
            maxv = Vector((max(maxv[i], p[i]) for i in range(3)))
    centro = (minv + maxv) * 0.5
    radio = max((maxv - minv).length * 0.5, 0.1)
    return centro, radio * holgura


def preview(objs, ruta, angulo=38.0, elevacion=16.0, size=(900, 1100),
            samples=28, nocturno=False, fondo=(0.05, 0.05, 0.07)):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False   # esta compilacion de Blender no trae OIDN
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Filmic' if not nocturno else 'Filmic'
    scene.view_settings.look = 'Medium High Contrast'

    world = bpy.data.worlds.get("PreviewWorld") or bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*fondo, 1)
    bg.inputs[1].default_value = 0.35 if not nocturno else 0.08

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 58
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    centro, radio = _encuadrar(objs, cam)
    a = math.radians(angulo)
    e = math.radians(elevacion)
    dist = radio * 2.5
    cam.location = centro + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e),
                                    math.sin(e))) * dist
    direccion = centro - cam.location
    cam.rotation_euler = direccion.to_track_quat('-Z', 'Y').to_euler()

    luces = []
    if nocturno:
        # luz calida baja, como la de la candeleria y los faroles de la calle
        escala = max(0.12, (radio / 2.5) ** 2)
        for pos, energia, color in (((0.0, radio * 0.6, radio * 0.25), 220, (1.0, 0.62, 0.28)),
                                    ((-radio, -radio, radio * 1.3), 420, (1.0, 0.74, 0.42)),
                                    ((radio * 1.4, -radio * 0.6, radio * 0.9), 160, (0.5, 0.6, 1.0))):
            d = bpy.data.lights.new("P", type='POINT')
            d.energy = energia * escala
            d.color = color
            d.shadow_soft_size = 0.35
            o = bpy.data.objects.new("P", d)
            o.location = centro + Vector(pos)
            bpy.context.collection.objects.link(o)
            luces.append(o)
    else:
        # La potencia va con el cuadrado del tamanyo en los dos sentidos: un
        # edificio de cincuenta metros sale a oscuras si no se sube, y una
        # figura de metro setenta sale quemada si no se baja.
        escala = max(0.12, (radio / 2.5) ** 2)
        for pos, energia, tam in (((-1.3, -1.6, 1.5), 900, 3.0),
                                  ((1.7, -0.6, 0.9), 420, 2.5),
                                  ((0.2, 1.8, 1.2), 300, 3.0)):
            d = bpy.data.lights.new("A", type='AREA')
            d.energy = energia * escala
            d.size = tam * radio * 0.5
            o = bpy.data.objects.new("A", d)
            o.location = centro + Vector(pos) * radio
            direccion = centro - o.location
            o.rotation_euler = direccion.to_track_quat('-Z', 'Y').to_euler()
            bpy.context.collection.objects.link(o)
            luces.append(o)

    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    scene.render.filepath = ruta
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)

    for o in luces:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    return ruta
