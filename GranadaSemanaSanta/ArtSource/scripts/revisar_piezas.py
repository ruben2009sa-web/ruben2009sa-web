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
    grender.preview(objs, salida, angulo=30, elevacion=10, size=(700, 800), samples=24)
    print("   ->", salida)
