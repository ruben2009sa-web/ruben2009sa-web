#!/bin/bash
# Compila el juego con el compilador y las DLL AUTENTICAS del editor de Unity.
# No abre el editor, asi que no necesita licencia. Uso: compilar_real.sh [ruta a Editor/Data]
D=${1:-/opt/unity/Editor/Data}
cd "$(dirname "$0")/../.."
O=${SALIDA:-$(mktemp -d)}; mkdir -p "$O"
CSC="$D/NetCoreRuntime/dotnet $D/DotNetSdkRoslyn/csc.dll -nologo -noconfig -nostdlib -target:library -langversion:9.0 -unsafe"
REF="$D/UnityReferenceAssemblies/unity-4.8-api"
BASE=""; for f in "$REF"/{mscorlib,System,System.Core,System.Xml}.dll "$REF"/Facades/netstandard.dll; do BASE="$BASE -r:$f"; done
ENG=""; for f in "$D"/Managed/UnityEngine/UnityEngine*.dll; do ENG="$ENG -r:$f"; done
EDI=""; for f in "$D"/Managed/UnityEngine/UnityEditor*.dll; do EDI="$EDI -r:$f"; done
DEF="-define:UNITY_6000_0_OR_NEWER;UNITY_2022_1_OR_NEWER;UNITY_ANDROID;PACKAGE_PHYSICS;PACKAGE_PHYSICS2D;PACKAGE_ANIMATION"
UI=$D/Resources/PackageManager/BuiltInPackages/com.unity.ugui/Runtime
UISRC=$(find "$UI" -name '*.cs' | grep -v /TMP/)
$CSC $BASE $ENG $DEF -nowarn:0618,0649,0169,0414 -out:$O/UnityEngine.UI.dll $UISRC > $O/ui.txt || { echo "UGUI no compila"; grep error $O/ui.txt | head; exit 1; }
$CSC $BASE $ENG $DEF -r:$O/UnityEngine.UI.dll -nowarn:0649,0169,0414 -out:$O/Juego.dll $(find Assets/Scripts -name '*.cs') > $O/juego.txt; A=$?
grep -E "error|warning" $O/juego.txt | sort -u; [ $A = 0 ] || exit 1
$CSC $BASE $ENG $EDI $DEF -define:UNITY_EDITOR -r:$O/UnityEngine.UI.dll -r:$O/Juego.dll -out:$O/Editor.dll $(find Assets/Editor -name '*.cs') > $O/editor.txt; B=$?
grep -E "error|warning" $O/editor.txt | sort -u; [ $B = 0 ] || exit 1
echo "[OK] juego y editor compilan contra Unity real"
