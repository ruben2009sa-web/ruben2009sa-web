"""
Materiales PBR para la Semana Santa de Granada.

Cada material se construye como un grafo de nodos procedural (vetas, grano,
fibra, rayado del pan de oro, hilo de bordado) y despues se HORNEA a mapas de
imagen con gbake.py. En Unity no llega ningun procedural: llegan texturas.
"""
import bpy
from mathutils import Vector


def _new(name):
    mat = bpy.data.materials.get(name)
    if mat:
        bpy.data.materials.remove(mat)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _set(bsdf, socket, value):
    """Los nombres de sockets cambian entre versiones de Blender; no reventar."""
    if socket in bsdf.inputs:
        bsdf.inputs[socket].default_value = value
        return True
    return False


def _tex_coord(nt, x=-1200):
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.location = (x, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (x + 200, 0)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    return coord, mapping


def _bump(nt, bsdf, height_socket, strength=0.2, distance=0.01):
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (100, -400)
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    nt.links.new(height_socket, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return bump


# ---------------------------------------------------------------- metales

def pan_de_oro(name="PanDeOro"):
    """Oro de talla dorada: no es un amarillo plano, sino pan de oro bruñido
    sobre madera, con el rayado del bruñido y el desgaste de los cantos."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (18.0, 18.0, 18.0)

    # vetas finas del bruñido
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-800, 200)
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Y'
    wave.inputs["Scale"].default_value = 9.0
    wave.inputs["Distortion"].default_value = 14.0
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

    # suciedad y desgaste
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-800, -150)
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.45
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-520, -150)
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.74, 0.55, 0.20, 1)   # oro sombreado
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (1.00, 0.82, 0.38, 1)   # oro limpio
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    _set(bsdf, "Metallic", 1.0)

    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.location = (-250, 100)
    rough.inputs["From Min"].default_value = 0.0
    rough.inputs["From Max"].default_value = 1.0
    rough.inputs["To Min"].default_value = 0.16
    rough.inputs["To Max"].default_value = 0.32
    nt.links.new(wave.outputs["Fac"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])

    _bump(nt, bsdf, wave.outputs["Fac"], strength=0.06, distance=0.0015)
    return mat


def plata(name="Plata"):
    """Plata de ley de varales y respiraderos: mas fria y mas pulida."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (22.0, 22.0, 22.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-800, 0)
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-520, 0)
    ramp.color_ramp.elements[0].position = 0.44
    ramp.color_ramp.elements[0].color = (0.80, 0.82, 0.86, 1)
    ramp.color_ramp.elements[1].position = 0.60
    ramp.color_ramp.elements[1].color = (0.94, 0.95, 0.97, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    _set(bsdf, "Metallic", 1.0)
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.location = (-250, 120)
    rough.inputs["To Min"].default_value = 0.10
    rough.inputs["To Max"].default_value = 0.28
    nt.links.new(noise.outputs["Fac"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    _bump(nt, bsdf, noise.outputs["Fac"], strength=0.04, distance=0.001)
    return mat


# ---------------------------------------------------------------- tejidos

def terciopelo(name="Terciopelo", color=(0.26, 0.03, 0.07)):
    """Terciopelo de faldones y bambalinas: la clave es el brillo de borde
    (sheen) y el pelo fino del tejido, no el color."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (120.0, 120.0, 120.0)

    fibre = nt.nodes.new("ShaderNodeTexNoise")
    fibre.location = (-800, 0)
    fibre.inputs["Scale"].default_value = 55.0
    fibre.inputs["Detail"].default_value = 10.0
    fibre.inputs["Roughness"].default_value = 0.75
    nt.links.new(mapping.outputs["Vector"], fibre.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-520, 0)
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (color[0] * 0.55, color[1] * 0.55, color[2] * 0.55, 1)
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (color[0] * 1.25, color[1] * 1.25, color[2] * 1.25, 1)
    nt.links.new(fibre.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", 0.86)
    # el terciopelo vive del sheen
    if not _set(bsdf, "Sheen Weight", 0.85):
        _set(bsdf, "Sheen", 0.85)
    _set(bsdf, "Sheen Roughness", 0.32)
    if "Sheen Tint" in bsdf.inputs:
        try:
            bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.85, 0.85, 1.0)
        except (TypeError, ValueError):
            bsdf.inputs["Sheen Tint"].default_value = 0.5
    _bump(nt, bsdf, fibre.outputs["Fac"], strength=0.16, distance=0.0008)
    return mat


def bordado(name="Bordado", fondo=(0.22, 0.02, 0.05)):
    """Bordado en oro sobre terciopelo: hilo metalico en relieve siguiendo un
    dibujo vegetal. El relieve es lo que lo hace leer como bordado."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (10.0, 10.0, 10.0)

    # dibujo: ondas cruzadas distorsionadas = roleos vegetales
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.location = (-1000, 250)
    w1.wave_type = 'RINGS'
    w1.inputs["Scale"].default_value = 3.0
    w1.inputs["Distortion"].default_value = 9.0
    w1.inputs["Detail"].default_value = 3.0
    nt.links.new(mapping.outputs["Vector"], w1.inputs["Vector"])

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.location = (-1000, -50)
    w2.wave_type = 'BANDS'
    w2.bands_direction = 'DIAGONAL'
    w2.inputs["Scale"].default_value = 5.0
    w2.inputs["Distortion"].default_value = 12.0
    nt.links.new(mapping.outputs["Vector"], w2.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.location = (-760, 100)
    mix.data_type = 'FLOAT'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1.0
    nt.links.new(w1.outputs["Fac"], mix.inputs[2])
    nt.links.new(w2.outputs["Fac"], mix.inputs[3])

    patron = nt.nodes.new("ShaderNodeMapRange")
    patron.location = (-560, 100)
    # el hilo cubre ~30% de la superficie: por debajo queda el terciopelo
    patron.inputs["From Min"].default_value = 0.30
    patron.inputs["From Max"].default_value = 0.46
    patron.clamp = True
    nt.links.new(mix.outputs[0], patron.inputs["Value"])

    col = nt.nodes.new("ShaderNodeMixRGB")
    col.location = (-320, 200)
    col.inputs["Color1"].default_value = (fondo[0], fondo[1], fondo[2], 1)
    col.inputs["Color2"].default_value = (0.95, 0.76, 0.32, 1)   # hilo de oro
    nt.links.new(patron.outputs["Result"], col.inputs["Fac"])
    nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])

    met = nt.nodes.new("ShaderNodeMapRange")
    met.location = (-320, -60)
    met.inputs["To Min"].default_value = 0.0
    met.inputs["To Max"].default_value = 1.0
    nt.links.new(patron.outputs["Result"], met.inputs["Value"])
    nt.links.new(met.outputs["Result"], bsdf.inputs["Metallic"])

    rgh = nt.nodes.new("ShaderNodeMapRange")
    rgh.location = (-320, -260)
    rgh.inputs["To Min"].default_value = 0.88     # terciopelo
    rgh.inputs["To Max"].default_value = 0.30     # hilo
    nt.links.new(patron.outputs["Result"], rgh.inputs["Value"])
    nt.links.new(rgh.outputs["Result"], bsdf.inputs["Roughness"])

    _bump(nt, bsdf, patron.outputs["Result"], strength=0.55, distance=0.0025)
    return mat


def tela(name="Tela", color=(0.12, 0.11, 0.14), rough=0.78):
    """Tejido liso de tunica: sarga con trama visible de cerca."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (200.0, 200.0, 200.0)

    weave = nt.nodes.new("ShaderNodeTexWave")
    weave.location = (-800, 0)
    weave.wave_type = 'BANDS'
    weave.bands_direction = 'DIAGONAL'
    weave.inputs["Scale"].default_value = 260.0
    weave.inputs["Distortion"].default_value = 2.0
    nt.links.new(mapping.outputs["Vector"], weave.inputs["Vector"])

    grime = nt.nodes.new("ShaderNodeTexNoise")
    grime.location = (-800, -250)
    grime.inputs["Scale"].default_value = 7.0
    grime.inputs["Detail"].default_value = 5.0
    nt.links.new(mapping.outputs["Vector"], grime.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-520, -250)
    ramp.color_ramp.elements[0].color = (color[0] * 0.78, color[1] * 0.78, color[2] * 0.78, 1)
    ramp.color_ramp.elements[1].color = (color[0] * 1.15, color[1] * 1.15, color[2] * 1.15, 1)
    nt.links.new(grime.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", rough)
    if not _set(bsdf, "Sheen Weight", 0.25):
        _set(bsdf, "Sheen", 0.25)
    _bump(nt, bsdf, weave.outputs["Fac"], strength=0.25, distance=0.0008)
    return mat


# ---------------------------------------------------------------- madera, cera, flores

def madera(name="Madera", color=(0.19, 0.11, 0.06)):
    """Madera de la parihuela y los varales de respeto."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (6.0, 6.0, 6.0)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-800, 0)
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Z'
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 18.0
    wave.inputs["Detail"].default_value = 6.0
    wave.inputs["Detail Scale"].default_value = 2.0
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-520, 0)
    ramp.color_ramp.elements[0].color = (color[0] * 0.6, color[1] * 0.6, color[2] * 0.6, 1)
    ramp.color_ramp.elements[1].color = (color[0] * 1.5, color[1] * 1.5, color[2] * 1.5, 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", 0.52)
    _bump(nt, bsdf, wave.outputs["Fac"], strength=0.22, distance=0.003)
    return mat


def cera(name="Cera"):
    """Cera de los cirios: translucida, con el goteo en la superficie."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (30.0, 30.0, 30.0)

    drip = nt.nodes.new("ShaderNodeTexNoise")
    drip.location = (-800, 0)
    drip.inputs["Scale"].default_value = 16.0
    drip.inputs["Detail"].default_value = 4.0
    nt.links.new(mapping.outputs["Vector"], drip.inputs["Vector"])

    _set(bsdf, "Base Color", (0.96, 0.93, 0.84, 1))
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", 0.42)
    _set(bsdf, "Subsurface Weight", 0.35)
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (0.012, 0.008, 0.005)
    _bump(nt, bsdf, drip.outputs["Fac"], strength=0.3, distance=0.004)
    return mat


def flor(name="Flor", color=(0.93, 0.92, 0.88)):
    """Petalos: casi blancos, suaves, con algo de translucidez."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (40.0, 40.0, 40.0)

    veins = nt.nodes.new("ShaderNodeTexNoise")
    veins.location = (-800, 0)
    veins.inputs["Scale"].default_value = 55.0
    veins.inputs["Detail"].default_value = 6.0
    nt.links.new(mapping.outputs["Vector"], veins.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-520, 0)
    ramp.color_ramp.elements[0].color = (color[0] * 0.80, color[1] * 0.80, color[2] * 0.76, 1)
    ramp.color_ramp.elements[1].color = (min(1, color[0] * 1.05), min(1, color[1] * 1.05), min(1, color[2] * 1.05), 1)
    nt.links.new(veins.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", 0.56)
    _set(bsdf, "Subsurface Weight", 0.25)
    _bump(nt, bsdf, veins.outputs["Fac"], strength=0.2, distance=0.001)
    return mat


def hoja(name="Hoja"):
    return flor(name, color=(0.16, 0.28, 0.13))


def piel(name="Piel", tono=(0.80, 0.62, 0.50)):
    mat, nt, bsdf = _new(name)
    _set(bsdf, "Base Color", (tono[0], tono[1], tono[2], 1))
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", 0.46)
    _set(bsdf, "Subsurface Weight", 0.18)
    if "Subsurface Radius" in bsdf.inputs:
        bsdf.inputs["Subsurface Radius"].default_value = (0.012, 0.005, 0.003)
    return mat


def teja(name="Teja", color=(0.44, 0.22, 0.14)):
    """
    Teja arabe. El relieve de las canales va al mapa de normales: asi un
    tejado es un plano con dos triangulos y sigue leyendo como tejado.
    """
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 1.0)

    canales = nt.nodes.new("ShaderNodeTexWave")
    canales.location = (-900, 150)
    canales.wave_type = 'BANDS'
    canales.bands_direction = 'X'
    canales.wave_profile = 'SIN'
    canales.inputs["Scale"].default_value = 3.2
    canales.inputs["Distortion"].default_value = 0.6
    nt.links.new(mapping.outputs["Vector"], canales.inputs["Vector"])

    desgaste = nt.nodes.new("ShaderNodeTexNoise")
    desgaste.location = (-900, -150)
    desgaste.inputs["Scale"].default_value = 11.0
    desgaste.inputs["Detail"].default_value = 7.0
    nt.links.new(mapping.outputs["Vector"], desgaste.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.location = (-660, 0)
    mix.data_type = 'FLOAT'
    mix.inputs[0].default_value = 0.38
    nt.links.new(canales.outputs["Fac"], mix.inputs[2])
    nt.links.new(desgaste.outputs["Fac"], mix.inputs[3])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-440, 0)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (color[0] * 0.58, color[1] * 0.58, color[2] * 0.62, 1)
    ramp.color_ramp.elements[1].position = 0.76
    ramp.color_ramp.elements[1].color = (min(1, color[0] * 1.30), min(1, color[1] * 1.25),
                                         min(1, color[2] * 1.20), 1)
    nt.links.new(mix.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", 0.80)
    _bump(nt, bsdf, canales.outputs["Fac"], strength=1.0, distance=0.05)
    return mat


def hierro(name="Hierro", color=(0.055, 0.055, 0.060)):
    """Forja de rejas, balcones y faroles."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (30.0, 30.0, 30.0)
    picado = nt.nodes.new("ShaderNodeTexNoise")
    picado.location = (-800, 0)
    picado.inputs["Scale"].default_value = 45.0
    picado.inputs["Detail"].default_value = 6.0
    nt.links.new(mapping.outputs["Vector"], picado.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-520, 0)
    ramp.color_ramp.elements[0].color = (color[0], color[1], color[2], 1)
    ramp.color_ramp.elements[1].color = (color[0] * 2.6, color[1] * 2.4, color[2] * 2.2, 1)
    nt.links.new(picado.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set(bsdf, "Metallic", 0.85)
    _set(bsdf, "Roughness", 0.52)
    _bump(nt, bsdf, picado.outputs["Fac"], strength=0.18, distance=0.002)
    return mat


def enfoscado(name="Enfoscado", color=(0.84, 0.80, 0.72)):
    """Revoco encalado de las fachadas de Granada."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (1.4, 1.4, 1.4)
    grano = nt.nodes.new("ShaderNodeTexNoise")
    grano.location = (-900, 120)
    grano.inputs["Scale"].default_value = 120.0
    grano.inputs["Detail"].default_value = 8.0
    nt.links.new(mapping.outputs["Vector"], grano.inputs["Vector"])
    manchas = nt.nodes.new("ShaderNodeTexNoise")
    manchas.location = (-900, -140)
    manchas.inputs["Scale"].default_value = 3.5
    manchas.inputs["Detail"].default_value = 5.0
    nt.links.new(mapping.outputs["Vector"], manchas.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.location = (-660, 0)
    mix.data_type = 'FLOAT'
    mix.inputs[0].default_value = 0.42
    nt.links.new(manchas.outputs["Fac"], mix.inputs[2])
    nt.links.new(grano.outputs["Fac"], mix.inputs[3])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-440, 0)
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (color[0] * 0.82, color[1] * 0.82, color[2] * 0.80, 1)
    ramp.color_ramp.elements[1].position = 0.70
    ramp.color_ramp.elements[1].color = (min(1, color[0] * 1.08), min(1, color[1] * 1.08),
                                         min(1, color[2] * 1.06), 1)
    nt.links.new(mix.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", 0.88)
    _bump(nt, bsdf, mix.outputs[0], strength=0.30, distance=0.004)
    return mat


def vidrio(name="Vidrio"):
    """
    Cristal del guardabrisas. Como todo se hornea a texturas opacas, no se
    resuelve con transparencia real: se resuelve con un material muy claro,
    muy pulido y casi sin color, que es como lee un tubo de cristal con una
    vela dentro a la distancia a la que se ve en el juego.
    """
    mat, nt, bsdf = _new(name)
    _set(bsdf, "Base Color", (0.88, 0.90, 0.92, 1))
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Roughness", 0.06)
    _set(bsdf, "IOR", 1.45)
    return mat


def piedra(name="Piedra", color=(0.74, 0.69, 0.58)):
    """Piedra de las fachadas: arenisca con grano y juntas erosionadas."""
    mat, nt, bsdf = _new(name)
    coord, mapping = _tex_coord(nt)
    mapping.inputs["Scale"].default_value = (2.0, 2.0, 2.0)

    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.location = (-900, 150)
    grain.inputs["Scale"].default_value = 85.0
    grain.inputs["Detail"].default_value = 9.0
    grain.inputs["Roughness"].default_value = 0.62
    nt.links.new(mapping.outputs["Vector"], grain.inputs["Vector"])

    blotch = nt.nodes.new("ShaderNodeTexNoise")
    blotch.location = (-900, -150)
    blotch.inputs["Scale"].default_value = 5.0
    blotch.inputs["Detail"].default_value = 6.0
    nt.links.new(mapping.outputs["Vector"], blotch.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.location = (-660, 0)
    mix.data_type = 'FLOAT'
    mix.inputs[0].default_value = 0.45
    nt.links.new(blotch.outputs["Fac"], mix.inputs[2])
    nt.links.new(grain.outputs["Fac"], mix.inputs[3])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-460, 0)
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (color[0] * 0.70, color[1] * 0.70, color[2] * 0.70, 1)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (min(1, color[0] * 1.12), min(1, color[1] * 1.12), min(1, color[2] * 1.12), 1)
    nt.links.new(mix.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    _set(bsdf, "Metallic", 0.0)
    rgh = nt.nodes.new("ShaderNodeMapRange")
    rgh.location = (-250, -200)
    rgh.inputs["To Min"].default_value = 0.62
    rgh.inputs["To Max"].default_value = 0.92
    nt.links.new(mix.outputs[0], rgh.inputs["Value"])
    nt.links.new(rgh.outputs["Result"], bsdf.inputs["Roughness"])
    _bump(nt, bsdf, mix.outputs[0], strength=0.55, distance=0.006)
    return mat
