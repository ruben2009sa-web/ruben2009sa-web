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
    /// Runs the night. It starts the salida, keeps the band in step with the cuadrilla,
    /// announces each stretch of the itinerary as the paso reaches it, and decides when
    /// the estación de penitencia is over.
    /// </summary>
    public class GameDirector : MonoBehaviour
    {
        public GameMode Mode = GameMode.Procesion;

        public PasoController Paso;
        public PasoAutopilot Autopilot;
        public CortejoManager Cortejo;
        public BandManager Band;
        public CrowdManager Crowd;
        public MarchaSynth Marcha;
        public AmbienceDirector Ambience;
        public MobileHUD Hud;
        public ProcessionCamera CameraRig;
        public MapData Map;
        public RouteTracker Route;
        public ChurchBuild Church;

        SalidaSequence _salida;
        ProcessionPhase _lastPhase = ProcessionPhase.Salida;
        string _lastSegment = "";
        float _distance;
        float _stoppedFor;
        bool _reachedCathedral;
        bool _finished;

        public bool Finished { get { return _finished; } }
        public float RouteDistance { get { return _distance; } }

        public void Begin(GameMode mode)
        {
            Mode = mode;
            switch (mode)
            {
                case GameMode.Procesion:
                case GameMode.Gestion:
                    _salida = SalidaSequence.Begin(Paso, Cortejo, Band, Church, Ambience,
                                                   Marcha, Hud, transform);
                    if (Autopilot != null) Autopilot.Active = false;
                    if (Hud != null) Hud.SetControlsVisible(true);
                    break;

                case GameMode.Libre:
                    StartInTheStreet(false);
                    break;

                case GameMode.Espectador:
                    StartInTheStreet(true);
                    break;
            }
        }

        /// <summary>Skips the salida and puts the paso on the street, already up.</summary>
        void StartInTheStreet(bool automatic)
        {
            float start = 14f;
            Vector2 p = Route.PositionAt(start);
            Vector2 dir = Route.DirectionAt(start);
            Paso.Teleport(p, Mathf.Atan2(dir.x, dir.y) * Mathf.Rad2Deg);
            Paso.Give(Order.Levantar);

            Cortejo.StartMarching();
            Cortejo.SetAllVisible(true);
            Band.State = BandState.Esperando;
            Band.StartPlaying();
            if (Marcha != null) Marcha.Playing = true;

            if (Autopilot != null) Autopilot.Active = automatic;
            if (Hud != null) Hud.SetControlsVisible(!automatic);
        }

        void Update()
        {
            if (Paso == null || Route == null) return;
            float dt = Time.deltaTime;

            _distance = Route.ProjectDistance(Paso.Position, _distance, 26f);
            int index = Route.IndexAt(_distance);

            UpdateBand(dt);
            UpdateObjective();
            AnnounceProgress(index);

            if (Crowd != null && Ambience != null) Ambience.CrowdDensity = Crowd.DensityAtPaso;

            // --- the end of the estación: back at the door of San Pedro ---
            if (!_finished && _distance > Route.TotalLength - 6f &&
                (Mode == GameMode.Procesion || Mode == GameMode.Gestion || Mode == GameMode.Espectador))
            {
                _finished = true;
                if (Band != null) Band.StopPlaying();
                if (Marcha != null) Marcha.Playing = false;
                if (Ambience != null) { Ambience.RingBells(1f); Ambience.Cheer(1f); }
                if (Hud != null)
                    Hud.Warn("Entrada en el templo. Estación de penitencia completada.", 8f);
            }
        }

        /// <summary>
        /// The band follows the cuadrilla, not a click track: the tempo is taken straight
        /// from how fast the costaleros are stepping, and the march stops when they stop.
        /// </summary>
        void UpdateBand(float dt)
        {
            if (Band == null) return;

            float cadence = PasoController.CadenceFor(Paso.Gait);
            float bpm = Mathf.Clamp(cadence * 60f, 44f, 96f);
            Band.Bpm = bpm;
            if (Marcha != null) Marcha.TargetBpm = bpm;

            bool moving = Paso.IsUp && Mathf.Abs(Paso.Speed) > 0.03f;
            if (moving) _stoppedFor = 0f; else _stoppedFor += dt;

            // A band keeps playing through a short halt and falls silent on a long one.
            if (Band.State == BandState.Tocando && _stoppedFor > 6f)
            {
                Band.StopPlaying();
                if (Marcha != null) Marcha.Playing = false;
            }
            else if (Band.State == BandState.Callada && moving && _salidaDone)
            {
                Band.StartPlaying();
                if (Marcha != null) Marcha.Playing = true;
            }
        }

        bool _salidaDone { get { return _salida == null || _salida.Finished; } }

        void UpdateObjective()
        {
            if (Hud == null) return;
            if (_salida != null && !_salida.Finished) { Hud.Objective = _salida.Objective; return; }

            switch (Mode)
            {
                case GameMode.Libre: Hud.Objective = "Modo libre"; break;
                case GameMode.Espectador: Hud.Objective = "Modo espectador"; break;
                default:
                    Hud.Objective = _finished ? "Completada"
                        : (_reachedCathedral ? "De regreso al templo" : "Hacia la Carrera Oficial");
                    break;
            }
        }

        void AnnounceProgress(int index)
        {
            ProcessionPhase phase = Map.PhaseAt(index);
            string segment = Map.SegmentNameAt(index);

            if (phase != _lastPhase)
            {
                _lastPhase = phase;
                if (Hud != null)
                {
                    switch (phase)
                    {
                        case ProcessionPhase.CarreraOficial:
                            Hud.Warn("Cruz en Carrera de la Virgen — comienza la CARRERA OFICIAL", 5f);
                            if (Ambience != null) Ambience.Cheer(1f);
                            break;
                        case ProcessionPhase.Catedral:
                            Hud.Warn("Plaza de las Pasiegas — puerta de la Catedral", 5f);
                            _reachedCathedral = true;
                            break;
                        case ProcessionPhase.Regreso:
                            Hud.Warn("Fin de la Carrera Oficial — de vuelta al templo", 5f);
                            break;
                        case ProcessionPhase.Entrada:
                            Hud.Warn("¡La entrada! Mete el paso en la iglesia", 5f);
                            break;
                    }
                }
            }

            if (segment != _lastSegment)
            {
                _lastSegment = segment;
                // The Tribuna Oficial deserves its own moment.
                if (segment.Contains("Ganivet") && Ambience != null)
                {
                    Ambience.Cheer(1f);
                    if (Hud != null) Hud.Warn("Tribuna Oficial — Calle Ángel Ganivet", 4f);
                }
            }
        }
    }
}
