using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Granada.Cam;
using Granada.Core;
using Granada.Data;
using Granada.Paso;

namespace Granada.UI
{
    /// <summary>
    /// The capataz's panel. The left hand drives the cuadrilla — forward, back, and the two
    /// hold-to-turn buttons — and the right hand gives the orders that change how the paso
    /// is being carried. Everything is a large target, because this is played with thumbs.
    /// </summary>
    public class MobileHUD : MonoBehaviour
    {
        PasoController _paso;
        ProcessionCamera _camera;
        MapData _map;
        RouteTracker _route;

        Text _orderBanner;
        Text _street;
        Text _phase;
        Text _speed;
        Text _gait;
        Text _progress;
        Text _warning;
        Text _cameraLabel;
        Text _liftCaption;
        Button _liftButton;
        CanvasGroup _controlsGroup;

        float _bannerTimer;
        float _warningTimer;
        float _readoutTimer;
        float _routeDistance;
        int _activeTouch = -1;
        Vector2 _lastTouch;
        bool _dragging;

        public Action OnMenuPressed;
        /// <summary>Set by the director: what the player is meant to be doing right now.</summary>
        public string Objective = "";

        public static MobileHUD Build(PasoController paso, ProcessionCamera cam, MapData map,
                                      RouteTracker route, GameConfig cfg)
        {
            var canvas = UiFactory.CreateCanvas("HUD", 10);
            var hud = canvas.gameObject.AddComponent<MobileHUD>();
            hud._paso = paso;
            hud._camera = cam;
            hud._map = map;
            hud._route = route;

            Transform root = canvas.transform;
            hud.BuildInfoPanel(root);
            hud.BuildBanner(root);
            // Los mandos van en su propio grupo: en modo espectador se ocultan ellos, no la
            // camara, el mapa ni el menu.
            var mandos = UiFactory.Panel(root, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                                         Color.clear, "Mandos");
            hud._controlsGroup = mandos.gameObject.AddComponent<CanvasGroup>();
            hud.BuildMovementPad(mandos);
            hud.BuildOrderPanel(mandos);
            hud.BuildTopRight(root, map, route, paso);

            paso.OnOrder += hud.ShowOrder;
            paso.OnBlockedByWall += hud.ShowBlocked;
            return hud;
        }

        // ------------------------------------------------------------------ build

        void BuildInfoPanel(Transform root)
        {
            var panel = UiFactory.Panel(root, new Vector2(0f, 1f), new Vector2(0f, 1f),
                                        new Vector2(18f, -150f), new Vector2(430f, -18f),
                                        new Color(0.03f, 0.04f, 0.07f, 0.68f), "Info");

            _street = UiFactory.Label(panel, "", 34, TextAnchor.UpperLeft, new Color(1f, 0.92f, 0.72f),
                                      new Vector2(0f, 0f), new Vector2(1f, 1f),
                                      new Vector2(14f, 70f), new Vector2(-10f, -8f), "Calle");
            _phase = UiFactory.Label(panel, "", 24, TextAnchor.UpperLeft, new Color(0.75f, 0.78f, 0.9f),
                                     new Vector2(0f, 0f), new Vector2(1f, 1f),
                                     new Vector2(14f, 42f), new Vector2(-10f, -48f), "Tramo");
            _progress = UiFactory.Label(panel, "", 22, TextAnchor.UpperLeft, new Color(0.62f, 0.66f, 0.78f),
                                        new Vector2(0f, 0f), new Vector2(1f, 1f),
                                        new Vector2(14f, 12f), new Vector2(-10f, -78f), "Avance");

            var bar = UiFactory.Panel(root, new Vector2(0f, 1f), new Vector2(0f, 1f),
                                      new Vector2(18f, -232f), new Vector2(430f, -158f),
                                      new Color(0.03f, 0.04f, 0.07f, 0.68f), "Estado");
            _gait = UiFactory.Label(bar, "", 30, TextAnchor.MiddleLeft, new Color(0.95f, 0.95f, 0.98f),
                                    new Vector2(0f, 0f), new Vector2(0.6f, 1f),
                                    new Vector2(14f, 0f), new Vector2(0f, 0f), "Paso");
            _speed = UiFactory.Label(bar, "", 28, TextAnchor.MiddleRight, new Color(0.8f, 0.86f, 1f),
                                     new Vector2(0.6f, 0f), new Vector2(1f, 1f),
                                     new Vector2(0f, 0f), new Vector2(-14f, 0f), "Velocidad");
        }

        void BuildBanner(Transform root)
        {
            _orderBanner = UiFactory.Label(root, "", 58, TextAnchor.UpperCenter,
                                           new Color(1f, 0.86f, 0.5f),
                                           new Vector2(0.25f, 1f), new Vector2(0.75f, 1f),
                                           new Vector2(0f, -140f), new Vector2(0f, -30f), "Orden");
            _warning = UiFactory.Label(root, "", 36, TextAnchor.UpperCenter, new Color(1f, 0.42f, 0.35f),
                                       new Vector2(0.25f, 1f), new Vector2(0.75f, 1f),
                                       new Vector2(0f, -200f), new Vector2(0f, -140f), "Aviso");
        }

        void BuildMovementPad(Transform root)
        {
            var group = new GameObject("Movimiento");
            group.transform.SetParent(root, false);
            var rt = group.AddComponent<RectTransform>();
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.zero;
            rt.pivot = Vector2.zero;
            rt.anchoredPosition = new Vector2(28f, 28f);
            rt.sizeDelta = new Vector2(430f, 330f);

            Color move = new Color(0.12f, 0.16f, 0.26f, 0.90f);
            Color stop = new Color(0.40f, 0.10f, 0.11f, 0.92f);
            Color text = new Color(0.96f, 0.96f, 0.98f);

            Vector2 z = Vector2.zero;
            // ADELANTE across the top of the pad
            UiFactory.TouchButton(group.transform, "ADELANTE", move, text, z, z,
                                  new Vector2(110f, 220f), new Vector2(320f, 330f),
                                  () => _paso.Give(Order.Adelante), 32);
            // the two hold-to-turn buttons
            UiFactory.HoldableButton(group.transform, "IZQ", move, text, z, z,
                                     new Vector2(0f, 110f), new Vector2(105f, 220f),
                                     () => { _paso.Give(Order.Izquierda); },
                                     () => { _paso.TurnInput = 0f; }, 30);
            UiFactory.HoldableButton(group.transform, "DER", move, text, z, z,
                                     new Vector2(325f, 110f), new Vector2(430f, 220f),
                                     () => { _paso.Give(Order.Derecha); },
                                     () => { _paso.TurnInput = 0f; }, 30);
            UiFactory.TouchButton(group.transform, "PARAR", stop, text, z, z,
                                  new Vector2(110f, 110f), new Vector2(320f, 220f),
                                  () => _paso.Give(Order.Parar), 34);
            UiFactory.TouchButton(group.transform, "ATRÁS", move, text, z, z,
                                  new Vector2(110f, 0f), new Vector2(320f, 105f),
                                  () => _paso.Give(Order.Atras), 30);
        }

        void BuildOrderPanel(Transform root)
        {
            var group = new GameObject("Ordenes");
            group.transform.SetParent(root, false);
            var rt = group.AddComponent<RectTransform>();
            rt.anchorMin = new Vector2(1f, 0f);
            rt.anchorMax = new Vector2(1f, 0f);
            rt.pivot = new Vector2(1f, 0f);
            rt.anchoredPosition = new Vector2(-28f, 28f);
            rt.sizeDelta = new Vector2(500f, 330f);

            Color order = new Color(0.14f, 0.13f, 0.19f, 0.90f);
            Color accent = new Color(0.34f, 0.24f, 0.08f, 0.94f);
            Color text = new Color(0.97f, 0.95f, 0.9f);
            Vector2 z = Vector2.zero;

            // the levantá / arriar button is the big one: it is the order that matters most
            _liftButton = UiFactory.TouchButton(group.transform, "LEVANTAR", accent, text, z, z,
                                                new Vector2(250f, 215f), new Vector2(500f, 330f),
                                                ToggleLift, 36);
            _liftCaption = _liftButton.GetComponentInChildren<Text>();

            UiFactory.TouchButton(group.transform, "DE RODILLAS", order, text, z, z,
                                  new Vector2(0f, 215f), new Vector2(240f, 330f),
                                  () => _paso.Give(Order.DeRodillas), 28);

            UiFactory.TouchButton(group.transform, "PROGRESIVO", order, text, z, z,
                                  new Vector2(0f, 110f), new Vector2(240f, 205f),
                                  () => _paso.Give(Order.GirarProgresivo), 26);
            UiFactory.TouchButton(group.transform, "REVIRAR", order, text, z, z,
                                  new Vector2(250f, 110f), new Vector2(500f, 205f),
                                  () => _paso.Give(Order.Revirar), 28);

            UiFactory.TouchButton(group.transform, "DESPACIO", order, text, z, z,
                                  new Vector2(0f, 0f), new Vector2(158f, 100f),
                                  () => _paso.Give(Order.AndarDespacio), 24);
            UiFactory.TouchButton(group.transform, "NORMAL", order, text, z, z,
                                  new Vector2(168f, 0f), new Vector2(326f, 100f),
                                  () => _paso.Give(Order.AndarNormal), 24);
            UiFactory.TouchButton(group.transform, "DE FRENTE", order, text, z, z,
                                  new Vector2(336f, 0f), new Vector2(500f, 100f),
                                  () => _paso.Give(Order.AndarDeFrente), 24);
        }

        void BuildTopRight(Transform root, MapData map, RouteTracker route, PasoController paso)
        {
            Color btn = new Color(0.12f, 0.14f, 0.2f, 0.9f);
            Color text = new Color(0.95f, 0.95f, 0.98f);

            var cam = UiFactory.TouchButton(root, "CÁMARA", btn, text,
                                            new Vector2(1f, 1f), new Vector2(1f, 1f),
                                            new Vector2(-304f, -130f), new Vector2(-24f, -24f),
                                            () => { if (_camera != null) _camera.Cycle(); }, 28);
            _cameraLabel = cam.GetComponentInChildren<Text>();

            UiFactory.TouchButton(root, "MENÚ", btn, text,
                                             new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                                             new Vector2(-90f, -92f), new Vector2(90f, -24f),
                                             () => { if (OnMenuPressed != null) OnMenuPressed(); }, 26);

            MiniMap.Build(root, map, route, paso);
        }

        void ToggleLift()
        {
            if (_paso.IsUp || _paso.Carry == CarryState.Levantando) _paso.Give(Order.Arriar);
            else _paso.Give(Order.Levantar);
        }

        // ------------------------------------------------------------------ runtime

        void ShowOrder(Order order)
        {
            _orderBanner.text = OrderNames.Spanish(order);
            _bannerTimer = 2.2f;
        }

        void ShowBlocked()
        {
            _warning.text = "¡No cabe! El paso roza la pared";
            _warningTimer = 2.0f;
        }

        public void Warn(string message, float seconds = 3f)
        {
            _warning.text = message;
            _warningTimer = seconds;
        }

        public void SetControlsVisible(bool visible)
        {
            _controlsGroup.alpha = visible ? 1f : 0f;
            _controlsGroup.interactable = visible;
            _controlsGroup.blocksRaycasts = visible;
        }

        void Update()
        {
            float dt = Time.deltaTime;

            if (_bannerTimer > 0f)
            {
                _bannerTimer -= dt;
                if (_bannerTimer <= 0f) _orderBanner.text = "";
            }
            if (_warningTimer > 0f)
            {
                _warningTimer -= dt;
                if (_warningTimer <= 0f) _warning.text = "";
            }

            // The readouts are text: five refreshes a second is plenty, and it keeps the
            // route projection and the corner lookahead off the per-frame budget.
            _readoutTimer -= dt;
            if (_readoutTimer <= 0f)
            {
                _readoutTimer = 0.2f;
                UpdateReadouts();
            }
            HandleCameraTouch();
        }

        void UpdateReadouts()
        {
            if (_paso == null || _route == null) return;

            // Search locally around where the paso already was: scanning the whole 3.8 km
            // itinerary every time would cost more than everything else on screen.
            _routeDistance = _route.ProjectDistance(_paso.Position, _routeDistance, 30f);
            float d = _routeDistance;
            int index = _route.IndexAt(d);
            _street.text = _map.SegmentNameAt(index);
            _phase.text = PhaseName(_map.PhaseAt(index)) + (string.IsNullOrEmpty(Objective) ? "" : " · " + Objective);
            _progress.text = Mathf.RoundToInt(d) + " m de " + Mathf.RoundToInt(_route.TotalLength) + " m";

            _gait.text = _paso.GaitLabel + (_paso.OnKnees ? " (de rodillas)" : "");
            _speed.text = _paso.SpeedKmh.ToString("0.0") + " km/h";

            if (_liftCaption != null)
                _liftCaption.text = (_paso.IsUp || _paso.Carry == CarryState.Levantando)
                    ? "ARRIAR" : "LEVANTAR";

            if (_cameraLabel != null && _camera != null)
                _cameraLabel.text = _camera.ViewName.ToUpper();

            // Warn about a corner before it arrives, the way a capataz is told from the front.
            float toTurn;
            float turn = _route.UpcomingTurn(d, 16f, out toTurn);
            if (Mathf.Abs(turn) > 38f && _warningTimer <= 0f && _paso.IsUp)
            {
                _warning.text = (turn > 0f ? "Curva a la derecha" : "Curva a la izquierda")
                                + " en " + Mathf.RoundToInt(toTurn) + " m — ¡a revirar!";
                _warningTimer = 1.0f;
            }
        }

        public static string PhaseName(ProcessionPhase phase)
        {
            switch (phase)
            {
                case ProcessionPhase.Salida: return "Salida";
                case ProcessionPhase.Ida: return "Ida";
                case ProcessionPhase.CarreraOficial: return "CARRERA OFICIAL";
                case ProcessionPhase.Catedral: return "Catedral";
                case ProcessionPhase.Regreso: return "Regreso";
                case ProcessionPhase.Entrada: return "Entrada en el templo";
            }
            return "";
        }

        /// <summary>
        /// Camera control from the part of the screen the buttons do not cover: one finger
        /// turns the view, two fingers zoom and pan.
        /// </summary>
        void HandleCameraTouch()
        {
            if (_camera == null) return;

            if (Input.touchCount >= 2)
            {
                Touch a = Input.GetTouch(0);
                Touch b = Input.GetTouch(1);
                float dist = Vector2.Distance(a.position, b.position);
                if (a.phase == TouchPhase.Began || b.phase == TouchPhase.Began) _lastTouch.x = dist;
                else
                {
                    _camera.HandlePinch(dist - _lastTouch.x);
                    _lastTouch.x = dist;
                    _camera.HandlePan((a.deltaPosition + b.deltaPosition) * 0.5f);
                }
                _dragging = false;
                _activeTouch = -1;
                return;
            }

            if (Input.touchCount == 1)
            {
                Touch t = Input.GetTouch(0);
                if (t.phase == TouchPhase.Began)
                {
                    if (EventSystem.current != null &&
                        EventSystem.current.IsPointerOverGameObject(t.fingerId)) return;
                    _activeTouch = t.fingerId;
                    _lastTouch = t.position;
                    _dragging = true;
                }
                else if (_dragging && t.fingerId == _activeTouch)
                {
                    if (t.phase == TouchPhase.Moved) _camera.HandleDrag(t.deltaPosition);
                    if (t.phase == TouchPhase.Ended || t.phase == TouchPhase.Canceled)
                    {
                        _dragging = false;
                        _activeTouch = -1;
                    }
                }
                return;
            }

            // Mouse, so the game can also be driven in the editor.
            if (Input.GetMouseButtonDown(0))
            {
                if (EventSystem.current != null && EventSystem.current.IsPointerOverGameObject()) return;
                _lastTouch = Input.mousePosition;
                _dragging = true;
            }
            else if (Input.GetMouseButton(0) && _dragging)
            {
                Vector2 now = Input.mousePosition;
                _camera.HandleDrag(now - _lastTouch);
                _lastTouch = now;
            }
            else if (Input.GetMouseButtonUp(0)) _dragging = false;
        }

        void OnDestroy()
        {
            if (_paso == null) return;
            _paso.OnOrder -= ShowOrder;
            _paso.OnBlockedByWall -= ShowBlocked;
        }
    }
}
