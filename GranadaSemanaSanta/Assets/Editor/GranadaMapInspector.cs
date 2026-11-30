using System.Text;
using UnityEditor;
using UnityEngine;
using Granada.Data;

namespace Granada.EditorTools
{
    /// <summary>
    /// Reads the Granada map data and reports what is in it, without entering play mode.
    /// Useful for checking the itinerary after regenerating the data from OpenStreetMap.
    /// </summary>
    public static class GranadaMapInspector
    {
        [MenuItem("Granada/Comprobar datos del recorrido")]
        public static void Inspect()
        {
            var map = MapData.Load();
            if (map == null) { Debug.LogError("[Granada] No se encuentra el mapa."); return; }

            var sb = new StringBuilder();
            sb.AppendLine("[Granada] Datos del mapa (" + map.Source + ")");
            sb.AppendLine("  Tramos de calle: " + map.Streets.Count);
            sb.AppendLine("  Plazas: " + map.Plazas.Count + "   Monumentos: " + map.Landmarks.Count);
            sb.AppendLine("  Puntos de recorrido: " + map.Route.Count);
            sb.AppendLine("  Longitud del recorrido: " +
                          Mathf.RoundToInt(map.ComputeRouteLength()) + " m");
            sb.AppendLine("  Itinerario:");

            string last = "";
            for (int i = 0; i < map.Segments.Count; i++)
            {
                var s = map.Segments[i];
                if (s.Name == last) continue;
                last = s.Name;
                sb.AppendLine("    [" + s.Phase + "] " + s.Name);
            }
            Debug.Log(sb.ToString());
        }
    }
}
