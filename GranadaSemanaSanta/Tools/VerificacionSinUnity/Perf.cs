using System;
using System.IO;
using UnityEngine;
using Granada.City;
using Granada.Core;
using Granada.Cortejo;
using Granada.Crowd;
using Granada.Data;
using Granada.Paso;
using Granada.Util;

public static class Perf
{
    public static int Main()
    {
        var map = MapData.Parse(File.ReadAllText(
            "../../Assets/Resources/granada_map.json"));
        var route = new RouteTracker(map.Route);

        foreach (QualityTier tier in new[] { QualityTier.Low, QualityTier.Medium, QualityTier.High })
        {
            MeshBuilder.TotalVerticesBuilt = 0;
            MeshBuilder.TotalMeshesBuilt = 0;
            var cfg = GameConfig.For(tier);
            var mats = MaterialLibrary.Build(tier != QualityTier.Low);

            var sw = System.Diagnostics.Stopwatch.StartNew();
            var city = CityBuilder.Build(map, mats, cfg, route);
            int cityVerts = MeshBuilder.TotalVerticesBuilt, cityMeshes = MeshBuilder.TotalMeshesBuilt;

            var spec = PasoSpec.Palio();
            var paso = new PasoController { Spec = spec, Occupancy = city.Occupancy };
            paso.Visual = PasoBuilder.Build(spec, mats, cfg, null);
            CostaleroGroup.Build(paso, spec, mats, cfg, paso.Visual.Root.transform);
            var cortejo = CortejoManager.Build(route, paso, mats, cfg, null);
            BandManager.Build(route, paso, cortejo, mats, cfg, null, Vector3.zero);
            CrowdManager.Build(map, route, paso, mats, cfg, null);
            sw.Stop();

            Console.WriteLine(string.Format(
                "{0,-7} ciudad: {1,6} vert / {2,3} mallas | total: {3,7} vert / {4,4} mallas | " +
                "cortejo {5,3} figuras | farolas {6,3} | {7,5} ms",
                tier, cityVerts, cityMeshes, MeshBuilder.TotalVerticesBuilt,
                MeshBuilder.TotalMeshesBuilt, cortejo.Members.Count,
                city.LampPositions.Count, sw.ElapsedMilliseconds));
        }
        return 0;
    }
}
