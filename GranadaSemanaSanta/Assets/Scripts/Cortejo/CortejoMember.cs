using UnityEngine;

namespace Granada.Cortejo
{
    public enum MemberKind
    {
        CruzDeGuia,
        Nazareno,
        Insignia,
        Estandarte,
        Ciriales,
        Presidencia,
        Acolito,
        Monaguillo,
        Capataz,
        Musico
    }

    /// <summary>
    /// One body in the cortege. Every member keeps its own place in the procession as a
    /// distance ahead of (or behind) the paso, plus how far it walks from the middle of
    /// the street — which is all that is needed to keep a 250 metre cortege in order
    /// through corners it cannot see round.
    /// </summary>
    public class CortejoMember
    {
        public MemberKind Kind;
        public Transform Root;
        public Transform Flame;
        public Granada.Art.FiguraAnimada Figura;

        public float Ahead;        // metres in front of the paso; negative is behind
        public float Lateral;      // metres right of the centre line
        public float PhaseOffset;  // keeps the two files from marching like clockwork
        public float HeightBase;
        public float Sway;

        /// <summary>Where the member is told to stand while the cortege is forming up.</summary>
        public Vector3 FormationPoint;
        public float FormationHeading;
    }
}
