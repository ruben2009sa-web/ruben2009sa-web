"""
Revisa piezas sueltas de un modelo y las renderiza por separado.

    blender --background --python ArtSource/scripts/revisar_piezas.py -- paso_palio varales virgen

Sin esto se modela a ciegas: una pieza puede estar bien medida y verse fatal.
"""
import bpy, sys, os, math
from mathutils import Vector

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "lib"))
sys.path.insert(0, os.path.join(RAIZ, "scripts"))
import gbuild as B
import grender

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
modulo = args[0] if args else "paso_palio"
piezas = args[1:] or ["varales"]

ruta = os.path.join(RAIZ, "scripts", modulo + ".py")
src = open(ruta).read().replace("\nmain()\n", "\n")
mod = {"__file__": ruta, "__name__": modulo}
exec(compile(src, modulo + ".py", "exec"), mod)

for pieza in piezas:
    B.limpiar_escena()
    mt = mod["mats"]()
    objs = [o for o in mod[pieza](mt) if o]
    zs = [(o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box]
    print(f"[{pieza}] {len(objs)} objetos  Z[{min(zs):.2f}, {max(zs):.2f}]")
    salida = os.path.join(RAIZ, "previews", "piezas", f"{modulo}_{pieza}.png")
    if os.environ.get("CERCA"):      # CERCA="x,y,z,radio" encuadra un detalle
        x, y, z, r = map(float, os.environ["CERCA"].split(","))
        bpy.ops.mesh.primitive_cube_add(size=2 * r / 1.732, location=(x, y, z)); c = bpy.context.active_object; c.hide_render = True
        grender.preview([c], salida, angulo=float(os.environ.get("ANG", 20)), elevacion=6, size=(700, 800), samples=64); continue
    grender.preview(objs, salida, angulo=30, elevacion=10, size=(700, 800), samples=48)
    print("   ->", salida)
