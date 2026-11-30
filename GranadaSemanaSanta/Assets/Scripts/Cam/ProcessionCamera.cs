using UnityEngine;
using Granada.Core;
using Granada.Paso;

namespace Granada.Cam
{
    public enum CameraView
    {
        TerceraPersona,   // over the shoulder of the cuadrilla
        Frontal,          // the paso coming straight at you, the view from the street
        Lateral,          // from the pavement as it passes
        Detras,           // behind the paso, looking up the street it has just left
        Hombro,           // the capataz's own eye line, just in front of the paso
        Libre             // free camera: drag to orbit, pinch to zoom, two fingers to pan
    }

    /// <summary>
    /// The camera rig. Every view but the free one frames the paso; the free one lets the
    /// player walk round the procession and watch it from anywhere in the street.
    /// </summary>
    public class ProcessionCamera : MonoBehaviour
    {
        public CameraView View = CameraView.TerceraPersona;
        public Transform Target;              // the paso
        public Camera Camera;

        public float Distance = 9f;
        public float Height = 3.4f;
        public float Yaw;
        public float Pitch = 12f;

        Vector3 _freePosition;
        Vector3 _smoothPosition;
        Vector3 _smoothLook;
        bool _freeInitialised;
        float _pinchPrevious;

        public static ProcessionCamera Build(Transform target, GameConfig cfg)
        {
            var go = new GameObject("CamaraProcesion");
            var rig = go.AddComponent<ProcessionCamera>();
            rig.Target = target;

            var camGo = new GameObject("Camera");
            camGo.transform.SetParent(go.transform, false);
            var cam = camGo.AddComponent<Camera>();
            cam.nearClipPlane = 0.15f;
            cam.farClipPlane = cfg.Tier == QualityTier.Low ? 260f : 420f;
            cam.fieldOfView = 58f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Data.Palette.NightSky;
            camGo.AddComponent<AudioListener>();
            rig.Camera = cam;
            return rig;
        }

        public void Cycle()
        {
            View = (CameraView)(((int)View + 1) % 6);
            _freeInitialised = false;
        }

        public string ViewName
        {
            get
            {
                switch (View)
                {
                    case CameraView.TerceraPersona: return "Tercera persona";
                    case CameraView.Frontal: return "Frontal";
                    case CameraView.Lateral: return "Lateral";
                    case CameraView.Detras: return "Desde detrás";
                    case CameraView.Hombro: return "Capataz";
                    case CameraView.Libre: return "Libre";
                }
                return "";
            }
        }

        /// <summary>Touch input, fed by the HUD so it can ignore drags that hit a button.</summary>
        public void HandleDrag(Vector2 delta)
        {
            Yaw += delta.x * 0.22f;
            Pitch = Mathf.Clamp(Pitch - delta.y * 0.16f, -12f, 72f);
        }

        public void HandlePinch(float delta)
        {
            Distance = Mathf.Clamp(Distance - delta * 0.035f, 2.2f, 48f);
        }

        public void HandlePan(Vector2 delta)
        {
            if (View != CameraView.Libre) return;
            Vector3 right = Quaternion.Euler(0f, Yaw, 0f) * Vector3.right;
            Vector3 fwd = Quaternion.Euler(0f, Yaw, 0f) * Vector3.forward;
            _freePosition -= (right * delta.x + fwd * delta.y) * 0.035f;
        }

        void LateUpdate()
        {
            if (Target == null || Camera == null) return;

            Vector3 focus = Target.position + Vector3.up * 2.1f;
            Vector3 fwd = Target.forward;
            Vector3 right = Target.right;

            Vector3 wantPosition;
            Vector3 wantLook = focus;
            float lerp = 4.5f;

            switch (View)
            {
                case CameraView.TerceraPersona:
                    wantPosition = focus - fwd * Distance + Vector3.up * Height;
                    break;

                case CameraView.Frontal:
                    // standing in the street watching it come: the camera keeps its distance
                    wantPosition = focus + fwd * (Distance * 0.75f) + Vector3.up * (Height * 0.55f);
                    lerp = 2.6f;
                    break;

                case CameraView.Lateral:
                    wantPosition = focus + right * (Distance * 0.62f) + Vector3.up * (Height * 0.6f);
                    lerp = 3.0f;
                    break;

                case CameraView.Detras:
                    wantPosition = focus - fwd * (Distance * 1.5f) + Vector3.up * (Height * 1.4f);
                    break;

                case CameraView.Hombro:
                    // where the capataz stands: close, low, looking back at the canastilla
                    wantPosition = focus + fwd * 3.0f + Vector3.up * 0.0f;
                    wantLook = focus + Vector3.up * 0.2f;
                    lerp = 6f;
                    break;

                default: // Libre
                    if (!_freeInitialised)
                    {
                        _freePosition = focus;
                        _freeInitialised = true;
                    }
                    Quaternion orbit = Quaternion.Euler(Pitch, Yaw, 0f);
                    wantPosition = _freePosition + orbit * new Vector3(0f, 0f, -Distance) + Vector3.up * 1.6f;
                    wantLook = _freePosition + Vector3.up * 1.6f;
                    lerp = 9f;
                    break;
            }

            // The fixed views can be swung round with a drag too, so the player can look at
            // the salida from wherever they like without leaving the framing behind.
            if (View != CameraView.Libre && View != CameraView.Hombro)
            {
                Quaternion offset = Quaternion.Euler(0f, Yaw, 0f);
                wantPosition = focus + offset * (wantPosition - focus);
            }

            float dt = Time.deltaTime;
            _smoothPosition = Vector3.Lerp(_smoothPosition == Vector3.zero ? wantPosition : _smoothPosition,
                                           wantPosition, 1f - Mathf.Exp(-lerp * dt));
            _smoothLook = Vector3.Lerp(_smoothLook == Vector3.zero ? wantLook : _smoothLook,
                                       wantLook, 1f - Mathf.Exp(-lerp * 1.4f * dt));

            transform.position = _smoothPosition;
            Vector3 dir = _smoothLook - _smoothPosition;
            if (dir.sqrMagnitude > 0.0001f)
                transform.rotation = Quaternion.LookRotation(dir, Vector3.up);
        }
    }
}
