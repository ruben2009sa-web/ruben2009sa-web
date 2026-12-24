using System;
using System.IO;
using System.Reflection;
using UnityEngine;
using Granada.City;
using Granada.Core;
using Granada.Data;
using Granada.Paso;

public static class Harness
{
    static void Call(object o, string method)
    {
        var m = o.GetType().GetMethod(method, BindingFlags.Instance | BindingFlags.Public |
                                              BindingFlags.NonPublic);
        if (m != null) m.Invoke(o, null);
    }

    static int _fail;
    static void Check(bool ok, string what)
    {
        Console.WriteLine((ok ? "  PASS  " : "  FAIL  ") + what);
        if (!ok) _fail++;
    }

    public static int Main(string[] args)
    {
        string path = args.Length > 0 ? args[0]
            : "../../Assets/Resources/granada_map.json";

        Console.WriteLine("=== 1. Carga del mapa ===");
        var map = MapData.Parse(File.ReadAllText(path));
        Console.WriteLine("  calles=" + map.Streets.Count + " plazas=" + map.Plazas.Count +
                          " monumentos=" + map.Landmarks.Count + " puntos=" + map.Route.Count +
                          " tramos=" + map.Segments.Count);
        Check(map.Streets.Count > 40, "se han leído los tramos de calle reales");
        Check(map.Route.Count > 1000, "el recorrido tiene resolución suficiente");
        Check(map.Landmark("san_pedro") != null, "la iglesia de salida está en los datos");
        Check(map.Landmark("catedral") != null, "la Catedral está en los datos");

        var route = new RouteTracker(map.Route);
        Console.WriteLine("  longitud del recorrido = " + route.TotalLength.ToString("0") + " m");
        Check(Math.Abs(route.TotalLength - 3809f) < 60f, "longitud del recorrido ~3,8 km");

        // the itinerary must contain all the streets the brief asked for
        string all = "";
        for (int i = 0; i < map.Segments.Count; i++) all += map.Segments[i].Name + "|";
        string[] required = { "Carrera del Darro", "Plaza Nueva", "Reyes Catolicos",
                              "Gran Via de Colon", "Pasiegas", "Catedral",
                              "Carrera de la Virgen", "Ganivet" };
        for (int i = 0; i < required.Length; i++)
            Check(all.Contains(required[i]), "el itinerario pasa por " + required[i]);

        Console.WriteLine();
        Console.WriteLine("=== 2. Construcción de la ciudad ===");
        var cfg = GameConfig.For(QualityTier.Medium);
        var mats = MaterialLibrary.Build(false);
        var sw = System.Diagnostics.Stopwatch.StartNew();
        CityResult city = null;
        try { city = CityBuilder.Build(map, mats, cfg, route); }
        catch (Exception e) { Console.WriteLine("  EXCEPCIÓN: " + e); _fail++; return 1; }
        sw.Stop();
        Console.WriteLine("  construida en " + sw.ElapsedMilliseconds + " ms, farolas=" +
                          city.LampPositions.Count);
        Check(city.Church != null, "la iglesia de salida se ha construido");
        Check(city.Cathedral != null, "la Catedral se ha construido");
        Check(city.LampPositions.Count > 100, "hay alumbrado a lo largo del recorrido");

        Console.WriteLine();
        Console.WriteLine("=== 3. La puerta de la iglesia ===");
        var church = city.Church;
        var doorXZ = new Vector2(church.DoorPosition.x, church.DoorPosition.z);
        var insideXZ = new Vector2(church.InteriorAnchor.x, church.InteriorAnchor.z);
        Check(!city.Occupancy.IsSolid(doorXZ), "el hueco de la puerta no es muro");
        Check(!city.Occupancy.IsSolid(insideXZ), "el interior de la nave es transitable");
        Vector2 tangent = new Vector2(-church.DoorForward.z, church.DoorForward.x);
        bool wallFound = false;
        for (float o = 2.0f; o <= 8f; o += 0.5f)
            if (city.Occupancy.IsSolid(doorXZ + tangent * o) ||
                city.Occupancy.IsSolid(doorXZ - tangent * o)) { wallFound = true; break; }
        Check(wallFound, "la fachada a los lados de la puerta sí es muro");

        var spec = PasoSpec.Palio();
        float standing = spec.TotalHeightCarried;
        float kneeling = standing - spec.ArriarDrop;
        Console.WriteLine("  alto del palio levantado = " + standing.ToString("0.00") +
                          " m, de rodillas = " + kneeling.ToString("0.00") +
                          " m, dintel = " + church.DoorHeight.ToString("0.00") + " m");
        Check(standing > church.DoorHeight, "de pie NO cabe por la puerta");
        Check(kneeling < church.DoorHeight, "de rodillas SÍ cabe");

        Console.WriteLine();
        Console.WriteLine("=== 4. El paso recorre Granada (capataz automático) ===");
        var paso = new PasoController();
        paso.Spec = spec;
        paso.Occupancy = city.Occupancy;
        Call(paso, "Awake");

        float start = 14f;
        Vector2 p0 = route.PositionAt(start);
        Vector2 d0 = route.DirectionAt(start);
        paso.Teleport(p0, Mathf.Atan2(d0.x, d0.y) * Mathf.Rad2Deg);

        var pilot = new PasoAutopilot();
        pilot.Paso = paso; pilot.Route = route; pilot.Active = true;

        float dt = Time.deltaTime;         // 1/60 in the stub
        float simulated = 0f;
        float maxSpeed = 0f, maxTurnPerSec = 0f, prevHeading = paso.Heading;
        int blocked = 0, steps = 0;
        paso.OnStep += s => steps++;
        bool nan = false;
        float best = 0f;

        for (int i = 0; i < 60 * 60 * 180 && !nan; i++)   // up to 3 simulated hours
        {
            Call(pilot, "Update");
            Call(paso, "Update");
            simulated += dt;

            if (float.IsNaN(paso.Position.x) || float.IsNaN(paso.Position.y) ||
                float.IsNaN(paso.Heading)) { nan = true; break; }

            maxSpeed = Mathf.Max(maxSpeed, Mathf.Abs(paso.Speed));
            float turn = Mathf.Abs(Mathf.DeltaAngle(prevHeading, paso.Heading)) / dt;
            maxTurnPerSec = Mathf.Max(maxTurnPerSec, turn);
            prevHeading = paso.Heading;
            if (paso.Blocked) blocked++;

            best = Mathf.Max(best, pilot.RouteDistance);
            if (pilot.RouteDistance > route.TotalLength - 8f) break;
        }

        Console.WriteLine("  avance máximo = " + best.ToString("0") + " m de " +
                          route.TotalLength.ToString("0") + " m");
        Console.WriteLine("  tiempo simulado = " + (simulated / 60f).ToString("0.0") + " min" +
                          "   zancadas = " + steps +
                          "   velocidad máx = " + maxSpeed.ToString("0.00") + " m/s" +
                          "   giro máx = " + maxTurnPerSec.ToString("0.0") + " °/s" +
                          "   bloqueos = " + blocked);
        Check(!nan, "no se produce ningún NaN");
        Check(best > route.TotalLength - 30f, "el paso completa el recorrido entero");
        Check(maxSpeed < 1.0f, "la velocidad se mantiene en valores de procesión (<1 m/s)");
        Check(maxTurnPerSec < 25f, "no hay giros instantáneos (<25 °/s)");
        Check(steps > 4000, "los costaleros dan zancadas durante todo el recorrido");
        Check(simulated > 60f * 50f, "la estación dura más de 50 minutos, como una real");

        Console.WriteLine();
        Console.WriteLine("=== 5. Respuesta a las órdenes del capataz ===");
        var p2 = new PasoController();
        p2.Spec = PasoSpec.Palio();
        Call(p2, "Awake");
        p2.Teleport(new Vector2(0f, 0f), 0f);
        Check(!p2.IsUp, "el paso empieza en tierra");

        p2.Give(Order.Levantar);
        for (int i = 0; i < 300; i++) Call(p2, "Update");
        Check(p2.IsUp, "LEVANTAR alza el paso");

        p2.Give(Order.AndarNormal);
        for (int i = 0; i < 180; i++) Call(p2, "Update");
        Check(p2.Speed > 0.25f && p2.Speed < 0.8f, "ANDAR NORMAL da una marcha realista (" +
              p2.Speed.ToString("0.00") + " m/s)");

        float before = p2.Heading;
        p2.Give(Order.GirarProgresivo);
        p2.TurnInput = 1f;
        for (int i = 0; i < 120; i++) Call(p2, "Update");
        float turned = Mathf.Abs(Mathf.DeltaAngle(before, p2.Heading));
        Check(turned > 2f && turned < 30f, "GIRAR PROGRESIVO vira poco a poco (" +
              turned.ToString("0.0") + "° en 2 s)");

        p2.Give(Order.Parar);
        for (int i = 0; i < 240; i++) Call(p2, "Update");
        Check(Mathf.Abs(p2.Speed) < 0.01f, "PARAR detiene el paso");

        float headingBefore = p2.Heading;
        p2.Give(Order.Revirar);
        p2.TurnInput = -1f;
        for (int i = 0; i < 300; i++) Call(p2, "Update");
        float revirado = Mathf.Abs(Mathf.DeltaAngle(headingBefore, p2.Heading));
        Vector2 moved = p2.Position;
        Check(revirado > 20f, "REVIRAR gira el paso sobre sí mismo (" + revirado.ToString("0") + "°)");
        Check(moved.magnitude < 3f, "la revirá apenas avanza (" + moved.magnitude.ToString("0.00") + " m)");

        p2.Give(Order.DeRodillas);
        float tall = p2.TopHeight;
        for (int i = 0; i < 240; i++) Call(p2, "Update");
        Check(p2.TopHeight < tall - 0.2f, "DE RODILLAS baja el paso (" +
              tall.ToString("0.00") + " m -> " + p2.TopHeight.ToString("0.00") + " m)");

        Console.WriteLine();
        Console.WriteLine("=== 6. La salida, con los modelos ===");
        UnityEngine.Resources.Raiz = Path.GetDirectoryName(Path.GetFullPath(path));
        foreach (var esp in new[] { PasoSpec.Palio(), PasoSpec.Misterio() })
        {
            var ciudad = CityBuilder.Build(map, mats, cfg, route);
            var igl = ciudad.Church;
            var puerta = new Vector2(igl.DoorPosition.x, igl.DoorPosition.z);
            Check(Vector2.Distance(puerta, route.PositionAt(0f)) < 2.5f, esp.Kind + ": la puerta del modelo cae en el inicio del recorrido");
            Check(esp.TotalHeightCarried > igl.DoorHeight && esp.TotalHeightCarried - esp.ArriarDrop < igl.DoorHeight - 0.1f,
                  esp.Kind + ": de pie no cabe (" + esp.TotalHeightCarried.ToString("0.00") + "), de rodillas si");
            var ps = new PasoController { Spec = esp, Occupancy = ciudad.Occupancy };
            Call(ps, "Awake");
            var f = new Vector2(igl.DoorForward.x, igl.DoorForward.z);
            ps.Teleport(new Vector2(igl.InteriorAnchor.x, igl.InteriorAnchor.z), Mathf.Atan2(f.x, f.y) * Mathf.Rad2Deg);
            int golpes = 0; ps.OnBlockedByWall += () => golpes++;
            ps.Give(Order.Levantar); for (int i = 0; i < 200; i++) Call(ps, "Update");
            ps.Give(Order.DeRodillas); for (int i = 0; i < 200; i++) Call(ps, "Update");
            ps.Give(Order.AndarNormal);
            float fuera = -9f; int pasosSim = 0;
            while (fuera < 3.3f && pasosSim++ < 20000) { Call(ps, "Update"); fuera = Vector2.Dot(ps.Position - puerta, f); }
            Check(fuera >= 3.3f && golpes == 0, esp.Kind + ": sale recto por la puerta sin tocar muro (" + fuera.ToString("0.0") + " m, golpes " + golpes + ")");
            ps.Give(Order.DeRodillas);
            var cap = new PasoAutopilot { Paso = ps, Route = route, Active = true };
            for (int i = 0; i < 60 * 400 && cap.RouteDistance < 60f; i++) { Call(cap, "Update"); Call(ps, "Update"); }
            Check(cap.RouteDistance >= 60f, esp.Kind + ": revira a la Carrera del Darro y sigue (" + cap.RouteDistance.ToString("0") + " m, golpes " + golpes + ")");
        }

        Console.WriteLine();
        Console.WriteLine(_fail == 0 ? "=== TODAS LAS COMPROBACIONES CORRECTAS ==="
                                     : "=== " + _fail + " COMPROBACIONES HAN FALLADO ===");
        return _fail == 0 ? 0 : 1;
    }
}
