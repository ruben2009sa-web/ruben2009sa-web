namespace Granada.Util
{
    /// <summary>
    /// Deterministic xorshift RNG. The whole city is generated procedurally, so the world
    /// must come out identical on every device and every run; UnityEngine.Random is global
    /// state shared with other systems and is not safe for that.
    /// </summary>
    public class Rnd
    {
        uint _state;

        public Rnd(int seed)
        {
            _state = seed == 0 ? 0x9E3779B9u : (uint)seed;
        }

        public uint NextUInt()
        {
            _state ^= _state << 13;
            _state ^= _state >> 17;
            _state ^= _state << 5;
            return _state;
        }

        /// <summary>Uniform in [0,1).</summary>
        public float Value { get { return (NextUInt() & 0xFFFFFF) / 16777216f; } }

        public float Range(float min, float max) { return min + (max - min) * Value; }

        public int RangeInt(int minInclusive, int maxExclusive)
        {
            if (maxExclusive <= minInclusive) return minInclusive;
            return minInclusive + (int)(NextUInt() % (uint)(maxExclusive - minInclusive));
        }

        public bool Chance(float probability) { return Value < probability; }

        public T Pick<T>(T[] items) { return items[RangeInt(0, items.Length)]; }
    }
}
