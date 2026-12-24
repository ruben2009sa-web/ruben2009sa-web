"""
Horneado de texturas PBR.

Los materiales se construyen como procedurales en Blender, pero a Unity no
llega ni un nodo: aqui se hornean a mapas de imagen (color base, normal,
rugosidad, metalicidad y oclusion) y se empaquetan como los espera Unity.
"""
import bpy, os, math


def desplegar(obj, margen=0.012, angulo=66.0):
    """Despliegue UV automatico con isla y margen suficientes para el relleno."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angulo),
                             island_margin=margen,
                             correct_aspect=True,
                             scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return obj


def _configurar_cycles(samples=1):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.bake.use_selected_to_active = False
    scene.render.bake.margin = 10
    try:
        scene.render.bake.use_pass_direct = False
        scene.render.bake.use_pass_indirect = False
    except AttributeError:
        pass


def _nodos_destino(obj, img):
    """Pone la MISMA imagen como destino de horneado en todos los materiales:
    asi un objeto con varios materiales cae en un unico atlas."""
    creados = []
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.location = (900, -500)
        tex.select = True
        nt.nodes.active = tex
        creados.append((nt, tex))
    return creados


def _quitar_nodos(creados):
    for nt, tex in creados:
        try:
            nt.nodes.remove(tex)
        except Exception:
            pass


def _emitir_canal(obj, canal):
    """
    Sustituye temporalmente el shader por una Emission alimentada por el canal
    pedido. Es la forma fiable de hornear color base, rugosidad o metalicidad
    sin que la iluminacion contamine el resultado.
    """
    guardado = []
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes:
            continue
        nt = mat.node_tree
        salida = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if salida is None or not salida.inputs["Surface"].is_linked:
            continue
        enlace_original = salida.inputs["Surface"].links[0].from_socket
        bsdf = enlace_original.node

        emis = nt.nodes.new("ShaderNodeEmission")
        emis.location = (500, -250)

        entrada = bsdf.inputs.get(canal)
        if entrada is not None and entrada.is_linked:
            nt.links.new(entrada.links[0].from_socket, emis.inputs["Color"])
        elif entrada is not None:
            v = entrada.default_value
            try:
                emis.inputs["Color"].default_value = (v[0], v[1], v[2], 1.0)
            except TypeError:
                emis.inputs["Color"].default_value = (v, v, v, 1.0)
        else:
            emis.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)

        nt.links.new(emis.outputs["Emission"], salida.inputs["Surface"])
        guardado.append((nt, salida, enlace_original, emis))
    return guardado


def _restaurar(guardado):
    for nt, salida, enlace_original, emis in guardado:
        nt.links.new(enlace_original, salida.inputs["Surface"])
        try:
            nt.nodes.remove(emis)
        except Exception:
            pass


def _nueva_imagen(nombre, size, color_no_lineal):
    img = bpy.data.images.get(nombre)
    if img:
        bpy.data.images.remove(img)
    img = bpy.data.images.new(nombre, size, size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'Non-Color' if color_no_lineal else 'sRGB'
    return img


def _guardar(img, ruta):
    img.filepath_raw = ruta
    img.file_format = 'PNG'
    img.save()
    return ruta


def hornear(obj, nombre, carpeta, size=2048, ao_samples=64, hacer_ao=True):
    """
    Hornea el juego completo de mapas de un objeto y devuelve las rutas.
    El objeto debe tener UVs y materiales ya asignados.
    """
    os.makedirs(carpeta, exist_ok=True)
    _configurar_cycles(1)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    rutas = {}

    def _bake_emit(canal, sufijo, no_lineal):
        img = _nueva_imagen(f"{nombre}_{sufijo}", size, no_lineal)
        nodos = _nodos_destino(obj, img)
        guardado = _emitir_canal(obj, canal)
        bpy.ops.object.bake(type='EMIT', use_clear=True)
        _restaurar(guardado)
        _quitar_nodos(nodos)
        rutas[sufijo] = _guardar(img, os.path.join(carpeta, f"{nombre}_{sufijo}.png"))
        bpy.data.images.remove(img)

    _bake_emit("Base Color", "Albedo", False)
    _bake_emit("Roughness", "Roughness", True)
    _bake_emit("Metallic", "Metallic", True)

    # emision: solo los materiales marcados con mat["luz"] (llamas, ventanas encendidas)
    if any(sl.material and "luz" in sl.material for sl in obj.material_slots):
        img = _nueva_imagen(f"{nombre}_Emission", max(256, size // 2), False)
        nodos = _nodos_destino(obj, img); puestos = []
        for sl in obj.material_slots:
            nt = sl.material.node_tree
            sal = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); ant = sal.inputs["Surface"].links[0].from_socket
            em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*sl.material.get("luz", (0, 0, 0)), 1)
            nt.links.new(em.outputs[0], sal.inputs["Surface"]); puestos.append((nt, sal, ant, em))
        bpy.ops.object.bake(type='EMIT', use_clear=True)
        _restaurar(puestos); _quitar_nodos(nodos)
        rutas["Emission"] = _guardar(img, os.path.join(carpeta, f"{nombre}_Emission.png"))

    # normales: Blender las hornea incluyendo el bump de los materiales
    img = _nueva_imagen(f"{nombre}_Normal", size, True)
    nodos = _nodos_destino(obj, img)
    bpy.context.scene.render.bake.normal_space = 'TANGENT'
    bpy.ops.object.bake(type='NORMAL', use_clear=True)
    _quitar_nodos(nodos)
    rutas["Normal"] = _guardar(img, os.path.join(carpeta, f"{nombre}_Normal.png"))
    bpy.data.images.remove(img)

    if hacer_ao:
        _configurar_cycles(ao_samples)
        img = _nueva_imagen(f"{nombre}_AO", size, True)
        nodos = _nodos_destino(obj, img)
        bpy.ops.object.bake(type='AO', use_clear=True)
        _quitar_nodos(nodos)
        rutas["AO"] = _guardar(img, os.path.join(carpeta, f"{nombre}_AO.png"))
        bpy.data.images.remove(img)

    return rutas
