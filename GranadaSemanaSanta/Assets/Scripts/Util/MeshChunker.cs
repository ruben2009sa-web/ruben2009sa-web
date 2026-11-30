using System.Collections.Generic;
using UnityEngine;

namespace Granada.Util
{
    /// <summary>
    /// Collects procedural geometry and flushes it into renderer objects before a mesh
    /// grows past the point where it stops being a good unit of culling (or overflows the
    /// 16 bit index buffer that mobile GPUs prefer).
    /// </summary>
    public class MeshChunker
    {
        readonly Transform _parent;
        readonly Material _material;
        readonly string _name;
        readonly int _vertexBudget;
        readonly bool _collider;
        readonly bool _castShadows;
        readonly List<GameObject> _chunks = new List<GameObject>();

        MeshBuilder _current = new MeshBuilder();
        int _index;

        public MeshBuilder Builder { get { return _current; } }
        public IList<GameObject> Chunks { get { return _chunks; } }

        public MeshChunker(string name, Transform parent, Material material,
                           int vertexBudget = 48000, bool addCollider = false,
                           bool castShadows = true)
        {
            _name = name;
            _parent = parent;
            _material = material;
            _vertexBudget = vertexBudget;
            _collider = addCollider;
            _castShadows = castShadows;
        }

        /// <summary>Call after each logical object; flushes when the budget is exceeded.</summary>
        public void MaybeFlush()
        {
            if (_current.VertexCount >= _vertexBudget) Flush();
        }

        public void Flush()
        {
            if (_current.IsEmpty) return;
            var go = _current.ToGameObject(_name + "_" + _index, _parent, _material,
                                           _collider, _castShadows);
            _chunks.Add(go);
            _index++;
            _current = new MeshBuilder();
        }
    }
}
