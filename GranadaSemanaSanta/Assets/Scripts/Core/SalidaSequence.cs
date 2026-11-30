using System.Collections;
using UnityEngine;
using Granada.Audio;
using Granada.City;
using Granada.Cortejo;
using Granada.Paso;
using Granada.UI;

namespace Granada.Core
{
    public enum SalidaStage
    {
        Preparativos,
        LlegaLaBanda,
        SeColocaLaBanda,
        FormanLosTramos,
        PreparanElPaso,
        Iguala,
        Levanta,
        PorLaPuerta,
        EnLaCalle
    }

    /// <summary>
    /// The salida. It runs from the quiet of the street before anything happens, through
    /// the band arriving and the tramos forming, to the moment the paso has to come out
    /// through a portal it does not fit under standing up. The player drives that last part
    /// themselves: the paso only clears the lintel with the cuadrilla on its knees.
    /// </summary>
    public class SalidaSequence : MonoBehaviour
    {
        public SalidaStage Stage { get; private set; }
        public bool Finished { get; private set; }
        /// <summary>What the player should be doing, shown on the HUD.</summary>
        public string Objective { get; private set; }

        PasoController _paso;
        CortejoManager _cortejo;
        BandManager _band;
        ChurchBuild _church;
        AmbienceDirector _ambience;
        MarchaSynth _marcha;
        MobileHUD _hud;

        float _timer;
        bool _warnedLintel;
        bool _clearedDoor;

        public static SalidaSequence Begin(PasoController paso, CortejoManager cortejo,
                                           BandManager band, ChurchBuild church,
                                           AmbienceDirector ambience, MarchaSynth marcha,
                                           MobileHUD hud, Transform parent)
        {
            var go = new GameObject("Salida");
            go.transform.SetParent(parent, false);
            var s = go.AddComponent<SalidaSequence>();
            s._paso = paso;
            s._cortejo = cortejo;
            s._band = band;
            s._church = church;
            s._ambience = ambience;
            s._marcha = marcha;
            s._hud = hud;

            // The paso starts inside the nave, facing the door, resting on its patas.
            Vector3 inside = church.InteriorAnchor;
            float heading = Mathf.Atan2(church.DoorForward.x, church.DoorForward.z) * Mathf.Rad2Deg;
            paso.Teleport(new Vector2(inside.x, inside.z), heading);

            cortejo.FormUpAt(church.DoorPosition, church.DoorForward);
            cortejo.SetAllVisible(false);
            band.State = BandState.Llegando;

            s.StartCoroutine(s.Run());
            return s;
        }

        IEnumerator Run()
        {
            // ---- 1. the street before anything happens ----
            Stage = SalidaStage.Preparativos;
            Objective = "Esperando la hora de la salida";
            _ambience.RingBells(0.75f);
            yield return new WaitForSeconds(4f);

            // ---- 2. the band walks up to the church ----
            Stage = SalidaStage.LlegaLaBanda;
            Objective = "Llega la banda de música";
            _ambience.RingBells(0.5f);
            yield return new WaitForSeconds(6f);

            // ---- 3. the musicians fall in behind where the paso will stand ----
            Stage = SalidaStage.SeColocaLaBanda;
            Objective = "Los músicos se colocan";
            _band.FallIn();
            yield return new WaitForSeconds(7f);

            // ---- 4. the tramos of nazarenos form up along the street ----
            Stage = SalidaStage.FormanLosTramos;
            Objective = "Se organizan los tramos de nazarenos";
            _cortejo.SetAllVisible(true);
            yield return new WaitForSeconds(6f);

            // ---- 5. inside, the cuadrilla gets under the paso ----
            Stage = SalidaStage.PreparanElPaso;
            Objective = "Los costaleros se meten debajo del paso";
            yield return new WaitForSeconds(4f);

            // ---- 6. the igualá: everyone level, everyone ready ----
            Stage = SalidaStage.Iguala;
            Objective = "¡Igualá! Toca el llamador y levanta el paso";
            _paso.Give(Order.Igualar);
            yield return new WaitForSeconds(2.5f);

            // ---- 7. from here the player has the paso ----
            Stage = SalidaStage.Levanta;
            Objective = "Pulsa LEVANTAR para alzar el paso";
            while (!_paso.IsUp) yield return null;

            _ambience.Cheer(1f);
            yield return new WaitForSeconds(1.2f);

            // ---- 8. out through the door ----
            Stage = SalidaStage.PorLaPuerta;
            Objective = "Saca el paso: con el palio de pie no cabe por la puerta";
            while (!_clearedDoor) yield return null;

            // ---- 9. in the street: the band strikes up ----
            Stage = SalidaStage.EnLaCalle;
            Objective = "Comienza la estación de penitencia";
            _cortejo.StartMarching();
            _band.StartPlaying();
            if (_marcha != null) _marcha.Playing = true;
            _ambience.Cheer(1f);
            Finished = true;
        }

        void Update()
        {
            if (Stage != SalidaStage.PorLaPuerta) return;
            CheckDoorway();
        }

        /// <summary>
        /// The portal check. While the paso is in the doorway the top of the palio is
        /// measured against the lintel; if it is too tall the cuadrilla is stopped dead,
        /// which is exactly what happens in the street when a paso is not arriado enough.
        /// </summary>
        void CheckDoorway()
        {
            Vector3 doorPos = _church.DoorPosition;
            Vector3 fwd = _church.DoorForward;
            Vector3 right = _church.DoorRight;

            Vector3 pasoPos = _paso.WorldPosition;
            Vector3 delta = pasoPos - doorPos;

            float along = Vector3.Dot(delta, fwd);         // negative = still inside
            float lateral = Vector3.Dot(delta, right);
            bool inDoorway = along > -2.6f && along < 2.2f &&
                             Mathf.Abs(lateral) < _church.DoorWidth * 0.5f + 1.2f;

            if (inDoorway)
            {
                float clearance = _church.DoorHeight - _paso.TopHeight;
                if (clearance < 0.02f)
                {
                    // It does not fit. Stop the cuadrilla before the palio hits the stone.
                    if (_paso.Speed > 0.01f || !_warnedLintel)
                    {
                        _paso.Give(Order.Parar);
                        if (_hud != null)
                            _hud.Warn("¡El palio no pasa! Orden: DE RODILLAS (faltan " +
                                      Mathf.Abs(clearance).ToString("0.00") + " m)", 2.5f);
                        _warnedLintel = true;
                    }
                }
                else if (_hud != null && !_warnedLintel)
                {
                    _hud.Warn("Despacio… pasa justo (" + clearance.ToString("0.00") + " m)", 1.2f);
                    _warnedLintel = true;
                }
            }
            else
            {
                _warnedLintel = false;
            }

            // Out when the whole paso is clear of the threshold and in the street.
            if (along > 3.2f) _clearedDoor = true;
        }
    }
}
