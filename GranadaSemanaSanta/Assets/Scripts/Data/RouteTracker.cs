using System.Collections.Generic;
using UnityEngine;

namespace Granada.Data
{
    /// <summary>
    /// A position along the processional route, expressed as a distance in metres from the
    /// church door. Everything in the cortege — paso, tramos of nazarenos, the band, the
    /// cruz de guía — is placed by its own distance along this same polyline, which is what
    /// keeps a 300 metre long procession coherent as it turns corners.
    /// </summary>
    public class RouteTracker
    {
        readonly List<Vector2> _points;
        readonly float[] _cumulative;

        public float TotalLength { get { return _cumulative[_cumulative.Length - 1]; } }
        public int PointCount { get { return _points.Count; } }

        public RouteTracker(List<Vector2> points)
        {
            _points = points;
            _cumulative = new float[points.Count];
            _cumulative[0] = 0f;
            for (int i = 1; i < points.Count; i++)
                _cumulative[i] = _cumulative[i - 1] + Vector2.Distance(points[i - 1], points[i]);
        }

        public Vector2 PositionAt(float distance)
        {
            int i = IndexAt(distance);
            if (i >= _points.Count - 1) return _points[_points.Count - 1];
            float segLen = _cumulative[i + 1] - _cumulative[i];
            float t = segLen > 1e-5f ? (distance - _cumulative[i]) / segLen : 0f;
            return Vector2.Lerp(_points[i], _points[i + 1], Mathf.Clamp01(t));
        }

        /// <summary>
        /// Como PositionAt, pero para distancias negativas prolonga la calle hacia atras.
        /// La banda espera ahi, calle arriba, mientras el paso sale de la iglesia.
        /// </summary>
        public Vector2 PositionExtended(float distance)
        {
            if (distance >= CalleDesde) return PositionAt(distance);
            return PositionAt(CalleDesde) - DirectionAt(CalleDesde + 6f, 8f) * (CalleDesde - distance);
        }
        const float CalleDesde = 6f;

        /// <summary>Unit heading of the route at a distance, smoothed over a few metres.</summary>
        public Vector2 DirectionAt(float distance, float smoothing = 6f)
        {
            Vector2 a = PositionAt(Mathf.Max(0f, distance - smoothing * 0.5f));
            Vector2 b = PositionAt(Mathf.Min(TotalLength, distance + smoothing * 0.5f));
            Vector2 d = b - a;
            if (d.sqrMagnitude < 1e-6f) return Vector2.up;
            return d.normalized;
        }

        /// <summary>
        /// Signed curvature in degrees per metre. The capataz UI uses it to warn about a
        /// corner ahead, and the costaleros use it to decide when to revirar.
        /// </summary>
        public float CurvatureAt(float distance, float window = 10f)
        {
            Vector2 before = DirectionAt(Mathf.Max(0f, distance - window), 4f);
            Vector2 after = DirectionAt(Mathf.Min(TotalLength, distance + window), 4f);
            float angle = Vector2.SignedAngle(before, after);
            return angle / Mathf.Max(1f, window * 2f);
        }

        /// <summary>Largest turn found within the next `lookahead` metres, in degrees.</summary>
        public float UpcomingTurn(float distance, float lookahead, out float distanceToTurn)
        {
            float worst = 0f;
            distanceToTurn = lookahead;
            Vector2 here = DirectionAt(distance, 6f);
            for (float d = 4f; d <= lookahead; d += 2f)
            {
                float at = Mathf.Min(TotalLength, distance + d);
                float angle = Vector2.SignedAngle(here, DirectionAt(at, 6f));
                if (Mathf.Abs(angle) > Mathf.Abs(worst))
                {
                    worst = angle;
                    distanceToTurn = d;
                }
            }
            return worst;
        }

        /// <summary>Distance in metres from the start to a given route sample.</summary>
        public float DistanceAtIndex(int index)
        {
            if (index <= 0) return 0f;
            if (index >= _cumulative.Length) return TotalLength;
            return _cumulative[index];
        }

        public int IndexAt(float distance)
        {
            distance = Mathf.Clamp(distance, 0f, TotalLength);
            int lo = 0, hi = _cumulative.Length - 1;
            while (lo < hi)
            {
                int mid = (lo + hi + 1) / 2;
                if (_cumulative[mid] <= distance) lo = mid; else hi = mid - 1;
            }
            return lo;
        }

        /// <summary>Distance along the route of the closest point to a world position.</summary>
        public float ProjectDistance(Vector2 position, float searchFrom = 0f, float searchRange = -1f)
        {
            float best = searchFrom;
            float bestSqr = float.MaxValue;
            float from = searchRange > 0f ? Mathf.Max(0f, searchFrom - searchRange) : 0f;
            float to = searchRange > 0f ? Mathf.Min(TotalLength, searchFrom + searchRange) : TotalLength;
            for (float d = from; d <= to; d += 2f)
            {
                float sqr = (PositionAt(d) - position).sqrMagnitude;
                if (sqr < bestSqr) { bestSqr = sqr; best = d; }
            }
            return best;
        }

        public Vector3 World(float distance, float y = 0f)
        {
            Vector2 p = PositionAt(distance);
            return new Vector3(p.x, y, p.y);
        }

        public Quaternion Rotation(float distance)
        {
            Vector2 d = DirectionAt(distance);
            return Quaternion.LookRotation(new Vector3(d.x, 0f, d.y), Vector3.up);
        }
    }
}
