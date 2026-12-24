using System.Collections;
using UnityEngine;
using Granada.Audio;
using Granada.Cam;
using Granada.City;
using Granada.Cortejo;
using Granada.Crowd;
using Granada.Data;
using Granada.Paso;
using Granada.UI;

namespace Granada.Core
{
    /// <summary>
    /// The entry point, and the only thing the scene contains. Everything else — the city,
    /// the paso, the cuadrilla, the cortege, the band, the crowd, the lighting and the
    /// interface — is built from here at runtime, which is why the project has no prefabs
    /// to wire up and nothing to configure by hand before pressing Play.
    /// </summary>
    public class GameBootstrap : MonoBehaviour
    {
        [Header("Arranque")]
        public bool SkipMenu = false;
        public GameMode StartMode = GameMode.Procesion;
        public PasoKind Paso = PasoKind.Palio;

        MapData _map;
        RouteTracker _route;
        MainMenu _menu;
        GameDirector _director;
        GameObject _world;

        void Awake()
        {
            Application.targetFrameRate = 60;
            Screen.sleepTimeout = SleepTimeout.NeverSleep;
            QualitySettings.vSyncCount = 0;

            UiFactory.ResolveFont();

            _map = MapData.Load();
            if (_map == null || _map.Route.Count < 2)
            {
                Debug.LogError("[Granada] El mapa no se ha podido cargar: " +
                               "comprueba Assets/Resources/granada_map.json");
                return;
            }
            _route = new RouteTracker(_map.Route);

            Debug.Log("[Granada] Mapa cargado: " + _map.Streets.Count + " tramos de calle, " +
                      _map.Landmarks.Count + " monumentos, recorrido de " +
                      Mathf.RoundToInt(_route.TotalLength) + " m (" + _map.Source + ")");
        }

        void Start()
        {
            if (_map == null) return;

            if (SkipMenu)
            {
                var cfg = GameConfig.For(GameConfig.DetectTier());
                cfg.Mode = StartMode;
                cfg.Paso = Paso;
                StartCoroutine(BuildWorld(StartMode, cfg));
                return;
            }

            _menu = MainMenu.Build();
            _menu.OnStart += (mode, cfg) => StartCoroutine(BuildWorld(mode, cfg));
        }

        IEnumerator BuildWorld(GameMode mode, GameConfig cfg)
        {
            // Building is spread over several frames so the loading screen keeps drawing
            // instead of the app looking frozen on a phone.
            yield return null;

            Report(cfg.Tier + " · materiales");
            var mats = MaterialLibrary.Build(cfg.Tier != QualityTier.Low);
            yield return null;

            Report("Levantando Granada…");
            Granada.Util.MeshBuilder.TotalVerticesBuilt = 0;
            Granada.Util.MeshBuilder.TotalMeshesBuilt = 0;
            var city = CityBuilder.Build(_map, mats, cfg, _route);
            _world = city.Root;
            Debug.Log("[Granada] Ciudad construida: " +
                      Granada.Util.MeshBuilder.TotalMeshesBuilt + " mallas, " +
                      Granada.Util.MeshBuilder.TotalVerticesBuilt + " vértices, " +
                      city.LampPositions.Count + " farolas.");
            yield return null;

            if (city.Church == null)
            {
                Debug.LogError("[Granada] No se ha construido la iglesia de salida.");
                yield break;
            }

            Report("Preparando el paso…");
            var spec = cfg.Paso == PasoKind.Palio ? PasoSpec.Palio() : PasoSpec.Misterio();
            spec.CostalerosPerTrabajadera = Mathf.Max(2, cfg.CostaleroCount / spec.Trabajaderas);

            var pasoGo = new GameObject("PasoController");
            pasoGo.transform.SetParent(_world.transform, false);
            var paso = pasoGo.AddComponent<PasoController>();
            paso.Spec = spec;
            paso.Occupancy = city.Occupancy;
            paso.Visual = PasoBuilder.Build(spec, mats, cfg, _world.transform);
            yield return null;

            Report("Reuniendo a la cuadrilla…");
            CostaleroGroup.Build(paso, spec, mats, cfg, paso.Visual.Root.transform);
            yield return null;

            Report("Organizando el cortejo…");
            var cortejo = CortejoManager.Build(_route, paso, mats, cfg, _world.transform);
            yield return null;

            Report("Llamando a la banda…");
            Vector2 arriba = _route.PositionExtended(-34f);
            Vector3 bandArrival = new Vector3(arriba.x, 0f, arriba.y);
            var band = BandManager.Build(_route, paso, cortejo, mats, cfg, _world.transform, bandArrival);
            yield return null;

            Report("Llenando las calles de público…");
            var crowd = CrowdManager.Build(_map, _route, paso, mats, cfg, _world.transform);
            yield return null;

            Report("Encendiendo los faroles…");
            var camera = ProcessionCamera.Build(paso.Visual.Root.transform, cfg);
            NightLighting.Build(city.LampPositions, camera.transform, cfg, _world.transform);
            yield return null;

            Report("Afinando los instrumentos…");
            var soundBank = SoundBank.Build();
            var ambience = AmbienceDirector.Build(soundBank, paso, _world.transform);

            var marchaGo = new GameObject("Marcha");
            marchaGo.transform.SetParent(band.transform, false);
            var marcha = marchaGo.AddComponent<MarchaSynth>();
            yield return null;

            Debug.Log("[Granada] Escena completa: " +
                      Granada.Util.MeshBuilder.TotalMeshesBuilt + " mallas, " +
                      Granada.Util.MeshBuilder.TotalVerticesBuilt + " vértices en total.");

            Report("Todo listo para la salida");
            var hud = MobileHUD.Build(paso, camera, _map, _route, cfg);
            hud.OnMenuPressed += BackToMenu;

            var autopilot = PasoAutopilot.Attach(paso, _route, _world.transform);

            var directorGo = new GameObject("Director");
            directorGo.transform.SetParent(_world.transform, false);
            _director = directorGo.AddComponent<GameDirector>();
            _director.Paso = paso;
            _director.Autopilot = autopilot;
            _director.Cortejo = cortejo;
            _director.Band = band;
            _director.Crowd = crowd;
            _director.Marcha = marcha;
            _director.Ambience = ambience;
            _director.Hud = hud;
            _director.CameraRig = camera;
            _director.Map = _map;
            _director.Route = _route;
            _director.Church = city.Church;

            if (_menu != null) _menu.Hide();
            _director.Begin(mode);
        }

        void Report(string message)
        {
            if (_menu != null) _menu.SetLoadingMessage(message);
        }

        void BackToMenu()
        {
            if (_world != null) Destroy(_world);
            var huds = FindObjectsByType<MobileHUD>(FindObjectsSortMode.None);
            for (int i = 0; i < huds.Length; i++) Destroy(huds[i].gameObject);
            var cams = FindObjectsByType<ProcessionCamera>(FindObjectsSortMode.None);
            for (int i = 0; i < cams.Length; i++) Destroy(cams[i].gameObject);

            _world = null;
            _director = null;
            if (_menu != null) _menu.ShowAgain();
            else
            {
                _menu = MainMenu.Build();
                _menu.OnStart += (mode, cfg) => StartCoroutine(BuildWorld(mode, cfg));
            }
        }
    }
}
