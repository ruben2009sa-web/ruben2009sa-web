#!/bin/bash
# Compila y ejecuta el juego FUERA de Unity, contra un stub de la API de UnityEngine.
#
# Sirve para comprobar, sin abrir el editor, que:
#   - todo el C# compila,
#   - los datos reales de Granada se cargan bien,
#   - la ciudad se genera sin errores,
#   - el paso recorre el itinerario oficial completo,
#   - las órdenes del capataz hacen lo que deben.
#
# Requiere mono:  sudo apt-get install mono-mcs mono-runtime
set -e
cd "$(dirname "$0")"
OUT=$(mktemp -d)
ASSETS=../../Assets

echo "--- stubs de la API de Unity ---"
mcs -target:library -out:$OUT/stub.dll UnityStub_Math.cs UnityStub_Engine.cs UnityStub_UI.cs
mcs -target:library -out:$OUT/editorstub.dll -r:$OUT/stub.dll UnityEditorStub.cs

echo "--- scripts del juego ---"
mcs -target:library -out:$OUT/game.dll -r:$OUT/stub.dll -nowarn:0169,0414,0649 \
    $(find $ASSETS/Scripts -name '*.cs')
echo "--- scripts de editor ---"
mcs -target:library -out:$OUT/editor.dll -r:$OUT/stub.dll -r:$OUT/editorstub.dll -r:$OUT/game.dll \
    -nowarn:0169,0414,0649 $(find $ASSETS/Editor -name '*.cs')

echo "--- pruebas de integración ---"
mcs -target:exe -out:$OUT/harness.exe -r:$OUT/stub.dll -r:$OUT/game.dll -nowarn:0169,0414,0649 Harness.cs
mono $OUT/harness.exe "$(cd $ASSETS/Resources && pwd)/granada_map.json"

echo
echo "--- presupuesto de geometría por nivel de calidad ---"
mcs -target:exe -out:$OUT/perf.exe -r:$OUT/stub.dll -r:$OUT/game.dll -nowarn:0169,0414,0649 Perf.cs
mono $OUT/perf.exe
rm -rf $OUT
