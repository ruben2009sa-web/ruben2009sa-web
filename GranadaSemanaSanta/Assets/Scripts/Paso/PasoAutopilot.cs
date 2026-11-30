using UnityEngine;
using Granada.Data;

namespace Granada.Paso
{
    /// <summary>
    /// A capataz the computer runs: it reads the street ahead, keeps the paso on the
    /// centre line, calls for a revirá when a corner is too tight to walk round, and eases
    /// the cadence according to how much room is left. Used by the spectator mode, and
    /// available as an assist in the others.
    /// </summary>
    public class PasoAutopilot : MonoBehaviour
    {
        public PasoController Paso;
        public RouteTracker Route;
        public bool Active;
        /// <summary>Stops the paso once it reaches the end of the route.</summary>
        public bool StopAtEnd = true;

        float _distance;
        float _settle;

        public float RouteDistance { get { return _distance; } }

        public static PasoAutopilot Attach(PasoController paso, RouteTracker route, Transform parent)
        {
            var go = new GameObject("Capataz_Automatico");
            go.transform.SetParent(parent, false);
            var a = go.AddComponent<PasoAutopilot>();
            a.Paso = paso;
            a.Route = route;
            return a;
        }

        void Update()
        {
            if (!Active || Paso == null || Route == null) return;
            float dt = Time.deltaTime;

            _distance = Route.ProjectDistance(Paso.Position, _distance, 24f);

            if (!Paso.IsUp)
            {
                // get it up on the costaleros first
                if (_settle <= 0f)
                {
                    Paso.Give(Order.Levantar);
                    _settle = 2.5f;
                }
                _settle -= dt;
                return;
            }

            if (StopAtEnd && _distance >= Route.TotalLength - 1.5f)
            {
                Paso.Give(Order.Parar);
                return;
            }

            // --- aim at a point a little way up the street ---
            float lookahead = Mathf.Lerp(3.5f, 7f, Mathf.Clamp01(Mathf.Abs(Paso.Speed) / 0.7f));
            Vector2 aim = Route.PositionAt(Mathf.Min(Route.TotalLength, _distance + lookahead));
            Vector2 toAim = aim - Paso.Position;
            float wanted = Mathf.Atan2(toAim.x, toAim.y) * Mathf.Rad2Deg;
            float error = Mathf.DeltaAngle(Paso.Heading, wanted);

            // --- how sharp is what is coming? ---
            float distanceToTurn;
            float turn = Route.UpcomingTurn(_distance, 14f, out distanceToTurn);

            if (Mathf.Abs(turn) > 52f && distanceToTurn < 6f)
            {
                // too tight to walk round: revirar on the spot
                if (Paso.Turn != TurnMode.Revirar) Paso.Give(Order.Revirar);
            }
            else if (Mathf.Abs(error) > 6f)
            {
                if (Paso.Turn != TurnMode.Progresivo) Paso.Give(Order.GirarProgresivo);
            }
            else if (Paso.Turn != TurnMode.Recto && Mathf.Abs(error) < 2.5f &&
                     Mathf.Abs(turn) < 18f)
            {
                Paso.Give(Order.AndarDeFrente);
            }

            Paso.TurnInput = Mathf.Clamp(error / 14f, -1f, 1f);

            // --- cadence: slow for corners, long steps on the straight ---
            Gait wantedGait;
            if (Mathf.Abs(turn) > 52f && distanceToTurn < 8f) wantedGait = Gait.Racheo;
            else if (Mathf.Abs(turn) > 26f || Mathf.Abs(error) > 12f) wantedGait = Gait.Despacio;
            else wantedGait = Gait.Normal;

            if (Paso.Gait != wantedGait && Paso.Turn != TurnMode.Revirar)
            {
                switch (wantedGait)
                {
                    case Gait.Racheo: Paso.Give(Order.Racheo); break;
                    case Gait.Despacio: Paso.Give(Order.AndarDespacio); break;
                    default: Paso.Give(Order.AndarNormal); break;
                }
            }
            else if (Paso.Gait == Gait.Parado)
            {
                Paso.Give(Order.Adelante);
            }

            // If it has scraped a wall, back off for a moment and come at it again rather
            // than grinding against the stone.
            if (_settle > 0f)
            {
                _settle -= dt;
                if (_settle <= 0f) Paso.Give(Order.AndarDespacio);
            }
            else if (Paso.Blocked)
            {
                Paso.Give(Order.Atras);
                _settle = 1.5f;
            }
        }
    }
}
