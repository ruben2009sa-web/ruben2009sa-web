using System;
using UnityEngine;
using Granada.City;
using Granada.Data;

namespace Granada.Paso
{
    /// <summary>
    /// Moves the paso the way a cuadrilla of costaleros moves it, not the way a vehicle
    /// moves. Nothing here is instantaneous: the paso only advances while the cuadrilla is
    /// actually stepping, it takes the better part of a second to answer a change of
    /// cadence, and it can only change heading while there is a step underway — which is
    /// why corners have to be revirado instead of steered through.
    /// </summary>
    public class PasoController : MonoBehaviour
    {
        // ---------------------------------------------------------------- configuration
        public PasoSpec Spec = PasoSpec.Palio();
        public Occupancy Occupancy;
        public PasoVisual Visual;

        // ---------------------------------------------------------------- live state
        public CarryState Carry { get; private set; }
        public Gait Gait { get; private set; }
        public TurnMode Turn { get; private set; }
        public bool OnKnees { get; private set; }
        public bool Reversing { get; private set; }

        public Vector2 Position;
        public float Heading;             // degrees, 0 = +Z (north)
        public float Speed { get; private set; }
        public float TurnInput;           // -1 left .. +1 right, held by the capataz buttons
        public int StepCount { get; private set; }
        public float StepPhase { get; private set; }   // 0..1 across one costalero step
        public bool Blocked { get; private set; }
        public float DistanceWalked { get; private set; }

        public Order LastOrder { get; private set; }
        public float LastOrderTime { get; private set; }

        public event Action<int> OnStep;          // each time a foot lands
        public event Action<Order> OnOrder;
        public event Action OnBlockedByWall;
        public event Action<bool> OnCarryChanged; // true when up on the costaleros

        // ---------------------------------------------------------------- internals
        float _carryY;            // current height of the underside of the parihuela
        float _carryTargetY;
        float _turnRate;          // degrees per second, smoothed
        float _swayPhase;
        float _idlePhase;
        float _blockedTimer;
        float _cadence;           // steps per second, smoothed

        const float AccelUp = 0.42f;     // the paso is heavy; it gathers way slowly
        const float AccelDown = 1.25f;   // but a cuadrilla can stop it quickly
        const float TurnLag = 1.35f;     // how fast the commanded turn rate is reached

        void Awake()
        {
            Carry = CarryState.EnTierra;
            Gait = Gait.Parado;
            Turn = TurnMode.Recto;
            _carryY = Spec.GroundHeight;
            _carryTargetY = Spec.GroundHeight;
        }

        // ---------------------------------------------------------------- orders

        public void Give(Order order)
        {
            LastOrder = order;
            LastOrderTime = Time.time;

            switch (order)
            {
                case Order.Levantar:
                    if (Carry == CarryState.EnTierra || Carry == CarryState.Arriando)
                        Carry = CarryState.Levantando;
                    break;

                case Order.Arriar:
                    Gait = Gait.Parado;
                    Reversing = false;
                    if (Carry == CarryState.Levantado || Carry == CarryState.Levantando)
                        Carry = CarryState.Arriando;
                    break;

                case Order.Parar:
                    Gait = Gait.Parado;
                    Reversing = false;
                    Turn = TurnMode.Recto;
                    TurnInput = 0f;
                    break;

                case Order.Adelante:
                    Reversing = false;
                    if (Gait == Gait.Parado) Gait = Gait.Normal;
                    break;

                case Order.Atras:
                    Reversing = true;
                    Gait = Gait.Racheo;     // backwards is always short, careful steps
                    break;

                case Order.AndarDespacio: Gait = Gait.Despacio; Reversing = false; break;
                case Order.AndarNormal: Gait = Gait.Normal; Reversing = false; break;
                case Order.AndarDeFrente: Gait = Gait.DeFrente; Reversing = false; Turn = TurnMode.Recto; break;
                case Order.Racheo: Gait = Gait.Racheo; break;

                case Order.Izquierda: TurnInput = -1f; break;
                case Order.Derecha: TurnInput = 1f; break;

                case Order.GirarProgresivo: Turn = TurnMode.Progresivo; break;
                case Order.Revirar:
                    Turn = TurnMode.Revirar;
                    Gait = Gait.Racheo;
                    break;

                case Order.Igualar:
                    Gait = Gait.Parado;
                    Turn = TurnMode.Recto;
                    TurnInput = 0f;
                    break;

                case Order.DeRodillas:
                    OnKnees = !OnKnees;
                    break;
            }

            if (OnOrder != null) OnOrder(order);
        }

        /// <summary>Altura actual de la parihuela; la cuadrilla se agacha segun esto.</summary>
        public float CarryY { get { return _carryY; } }
        public bool IsUp { get { return Carry == CarryState.Levantado; } }

        /// <summary>Height of the very top of the paso above the street, right now.</summary>
        public float TopHeight
        {
            get
            {
                float top = _carryY + Spec.CanastillaHeight;
                return top + Spec.RemateHeight;
            }
        }

        public Vector3 WorldPosition { get { return new Vector3(Position.x, 0f, Position.y); } }
        public Vector2 Forward2D
        {
            get
            {
                float r = Heading * Mathf.Deg2Rad;
                return new Vector2(Mathf.Sin(r), Mathf.Cos(r));
            }
        }

        public void Teleport(Vector2 position, float heading)
        {
            Position = position;
            Heading = heading;
            Speed = 0f;
            _turnRate = 0f;
        }

        // ---------------------------------------------------------------- per frame

        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;

            UpdateCarry(dt);
            UpdateCadence(dt);
            UpdateSteering(dt);
            UpdateMovement(dt);
            UpdateVisual(dt);
        }

        void UpdateCarry(float dt)
        {
            float lifted = Spec.CarryHeight - (OnKnees ? Spec.ArriarDrop : 0f);

            switch (Carry)
            {
                case CarryState.Levantando:
                    _carryTargetY = lifted;
                    // a levantá is a push, not a lift: fast at first, then settles
                    _carryY = Mathf.MoveTowards(_carryY, _carryTargetY, 0.55f * dt);
                    if (Mathf.Abs(_carryY - _carryTargetY) < 0.005f)
                    {
                        Carry = CarryState.Levantado;
                        if (OnCarryChanged != null) OnCarryChanged(true);
                    }
                    break;

                case CarryState.Arriando:
                    _carryTargetY = Spec.GroundHeight;
                    _carryY = Mathf.MoveTowards(_carryY, _carryTargetY, 0.40f * dt);
                    if (Mathf.Abs(_carryY - _carryTargetY) < 0.005f)
                    {
                        Carry = CarryState.EnTierra;
                        if (OnCarryChanged != null) OnCarryChanged(false);
                    }
                    break;

                case CarryState.Levantado:
                    _carryTargetY = lifted;
                    _carryY = Mathf.MoveTowards(_carryY, _carryTargetY, 0.30f * dt);
                    break;

                case CarryState.EnTierra:
                    _carryY = Mathf.MoveTowards(_carryY, Spec.GroundHeight, 0.40f * dt);
                    break;
            }
        }

        public static float CadenceFor(Gait gait)
        {
            switch (gait)
            {
                case Gait.Despacio: return 1.00f;
                case Gait.Normal: return 1.30f;
                case Gait.DeFrente: return 1.46f;
                case Gait.Racheo: return 2.10f;
            }
            return 0f;
        }

        public static float StepLengthFor(Gait gait)
        {
            switch (gait)
            {
                case Gait.Despacio: return 0.31f;
                case Gait.Normal: return 0.43f;
                case Gait.DeFrente: return 0.51f;
                case Gait.Racheo: return 0.19f;
            }
            return 0f;
        }

        void UpdateCadence(float dt)
        {
            float target = IsUp ? CadenceFor(Gait) : 0f;
            if (Turn == TurnMode.Revirar) target = Mathf.Min(target, 2.1f);
            if (OnKnees) target *= 0.55f;          // on the knees nobody walks fast
            if (Blocked) target = 0f;
            _cadence = Mathf.MoveTowards(_cadence, target, (target > _cadence ? 1.4f : 3.0f) * dt);
        }

        void UpdateSteering(float dt)
        {
            // How hard the cuadrilla can turn depends on what it has been told to do.
            float maxRate;
            switch (Turn)
            {
                case TurnMode.Progresivo: maxRate = 9f; break;
                case TurnMode.Revirar: maxRate = 17f; break;
                default: maxRate = 3.5f; break;      // keeping a straight line honest
            }

            // A paso cannot change heading unless feet are moving: revirar works on the
            // spot because the cuadrilla is racheando, not because it is standing still.
            float activity = Turn == TurnMode.Revirar
                ? Mathf.Clamp01(_cadence / 1.6f)
                : Mathf.Clamp01(Mathf.Abs(Speed) / 0.35f);

            float commanded = TurnInput * maxRate * activity;
            if (!IsUp) commanded = 0f;
            _turnRate = Mathf.MoveTowards(_turnRate, commanded, maxRate / TurnLag * dt);
            Heading += _turnRate * dt * (Reversing ? -1f : 1f);
            if (Heading > 360f) Heading -= 360f;
            if (Heading < 0f) Heading += 360f;
        }

        void UpdateMovement(float dt)
        {
            float targetSpeed = _cadence * StepLengthFor(Gait);
            if (Turn == TurnMode.Revirar) targetSpeed *= 0.12f;   // a revirá barely advances
            if (Reversing) targetSpeed = -Mathf.Min(targetSpeed, 0.22f);
            if (!IsUp) targetSpeed = 0f;

            float accel = Mathf.Abs(targetSpeed) > Mathf.Abs(Speed) ? AccelUp : AccelDown;
            Speed = Mathf.MoveTowards(Speed, targetSpeed, accel * dt);

            // Step phase advances with the cadence, and each completed step is an event:
            // the costaleros, the sway and the sound of the chicotá all hang off it.
            if (_cadence > 0.01f)
            {
                StepPhase += _cadence * dt;
                while (StepPhase >= 1f)
                {
                    StepPhase -= 1f;
                    StepCount++;
                    if (OnStep != null) OnStep(StepCount);
                }
            }
            else
            {
                StepPhase = Mathf.MoveTowards(StepPhase, 0f, dt);
            }

            // The blocked flag is held for a moment after a hit: it stops the paso bouncing
            // between blocked and free every frame, and gives the capataz time to see it.
            if (Blocked)
            {
                _blockedTimer -= dt;
                if (_blockedTimer <= 0f) Blocked = false;
            }

            if (Mathf.Abs(Speed) < 1e-4f) return;

            Vector2 next = Position + Forward2D * (Speed * dt);
            if (WouldHitWall(next))
            {
                Speed = 0f;
                _cadence = 0f;
                if (!Blocked && OnBlockedByWall != null) OnBlockedByWall();
                Blocked = true;
                _blockedTimer = 0.5f;
                return;
            }

            DistanceWalked += Mathf.Abs(Speed) * dt;
            Position = next;
        }

        /// <summary>Tests the four corners of the paso plus a probe ahead of the front.</summary>
        bool WouldHitWall(Vector2 candidate)
        {
            if (Occupancy == null) return false;

            Vector2 f = Forward2D;
            Vector2 r = new Vector2(f.y, -f.x);
            float hl = Spec.Length * 0.5f;
            float hw = Spec.Width * 0.5f;

            for (int sx = -1; sx <= 1; sx += 2)
                for (int sz = -1; sz <= 1; sz += 2)
                {
                    Vector2 corner = candidate + f * (hl * sz) + r * (hw * sx);
                    if (Occupancy.IsSolid(corner)) return true;
                }

            Vector2 probe = candidate + f * (hl + 0.35f) * Mathf.Sign(Speed == 0f ? 1f : Speed);
            return Occupancy.IsSolid(probe);
        }

        // ---------------------------------------------------------------- presentation

        void UpdateVisual(float dt)
        {
            if (Visual == null || Visual.Root == null) return;

            Visual.Root.transform.position = WorldPosition;
            Visual.Root.transform.rotation = Quaternion.Euler(0f, Heading, 0f);

            // Carry height: this is what the salida depends on.
            Visual.CarryRoot.localPosition = new Vector3(0f, _carryY, 0f);

            // The sway. One step is one full rise and fall; the roll alternates sides,
            // which is what gives a paso its gait when you watch it from the front.
            _idlePhase += dt * 0.55f;
            float moving = Mathf.Clamp01(_cadence / 1.3f);
            float amp = Mathf.Lerp(0.006f, 0.030f, moving);
            if (Gait == Gait.Racheo) amp *= 0.55f;

            float phase = StepPhase * Mathf.PI * 2f;
            float bob = -Mathf.Abs(Mathf.Sin(phase)) * amp + Mathf.Sin(_idlePhase * 2.1f) * 0.004f;

            int parity = (StepCount & 1) == 0 ? 1 : -1;
            float roll = Mathf.Sin(phase * 0.5f) * parity * Mathf.Lerp(0.25f, 1.9f, moving);
            if (Turn == TurnMode.Revirar) roll += _turnRate * 0.08f;
            float pitch = Mathf.Sin(phase + 1.1f) * Mathf.Lerp(0.1f, 0.85f, moving)
                          - Mathf.Clamp(Speed, -0.6f, 0.9f) * 0.7f;

            // yaw wobble: the paso never tracks perfectly straight
            float yaw = Mathf.Sin(_idlePhase * 1.37f) * 0.35f * moving;

            Visual.SwayRoot.localPosition = new Vector3(Mathf.Sin(phase) * amp * 0.35f * parity, bob, 0f);
            Visual.SwayRoot.localRotation = Quaternion.Euler(pitch, yaw, roll);

            // The canopy lags behind the body by a fraction of a beat.
            if (Visual.PalioRoot != null)
            {
                float lag = Mathf.Sin(phase - 0.9f) * Mathf.Lerp(0.15f, 1.15f, moving);
                Visual.PalioRoot.localRotation = Quaternion.Euler(lag * 0.5f, 0f, lag * parity);
            }

            // Candle flames flicker harder the more the paso is moving.
            for (int i = 0; i < Visual.CandleLights.Count; i++)
            {
                var l = Visual.CandleLights[i];
                if (l == null) continue;
                l.intensity = 1.85f + Mathf.Sin(Time.time * (7f + i * 2.3f)) * 0.22f
                                    + moving * 0.25f;
            }
        }

        // ---------------------------------------------------------------- helpers for UI

        public string GaitLabel
        {
            get
            {
                if (!IsUp) return Carry == CarryState.Levantando ? "Levantando" : "En tierra";
                switch (Gait)
                {
                    case Gait.Parado: return "Parado";
                    case Gait.Despacio: return "Despacio";
                    case Gait.Normal: return "Andando";
                    case Gait.DeFrente: return "De frente";
                    case Gait.Racheo: return "Racheando";
                }
                return "";
            }
        }

        public float SpeedKmh { get { return Mathf.Abs(Speed) * 3.6f; } }
    }
}
