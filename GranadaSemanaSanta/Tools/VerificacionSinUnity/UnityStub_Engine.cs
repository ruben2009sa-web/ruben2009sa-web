using System;
using System.Collections;
using System.Collections.Generic;

namespace UnityEngine.Rendering
{
    public enum IndexFormat { UInt16, UInt32 }
    public enum ShadowCastingMode { Off, On, TwoSided, ShadowsOnly }
    public enum LightShadowResolution { FromQualitySettings, Low, Medium, High, VeryHigh }
    public enum ReflectionProbeUsage { Off, BlendProbes, BlendProbesAndSkybox, Simple }
    public enum AmbientMode { Skybox, Trilight, Flat, Custom }
}

namespace UnityEngine
{
    public class Object
    {
        public string name { get; set; }
        public int GetInstanceID() { return 0; }
        public static void Destroy(Object o) { }
        public static void Destroy(Object o, float delay) { }
        public static void DestroyImmediate(Object o) { }
        public static void DontDestroyOnLoad(Object o) { }
        public static T Instantiate<T>(T original) where T : Object { return original; }
        public static T Instantiate<T>(T original, Transform parent) where T : Object { return original; }
        public static T Instantiate<T>(T original, Transform parent, bool worldPositionStays) where T : Object { return original; }
        public static T Instantiate<T>(T original, Vector3 position, Quaternion rotation) where T : Object { return original; }
        public static T Instantiate<T>(T original, Vector3 position, Quaternion rotation, Transform parent) where T : Object { return original; }
        public static T FindFirstObjectByType<T>() where T : Object { return null; }
        public static T[] FindObjectsByType<T>(FindObjectsSortMode m) where T : Object { return new T[0]; }
        public static T[] FindObjectsOfType<T>() where T : Object { return new T[0]; }
        public static T FindObjectOfType<T>() where T : Object { return null; }
        public static bool operator ==(Object a, Object b) { return ReferenceEquals(a, b); }
        public static bool operator !=(Object a, Object b) { return !ReferenceEquals(a, b); }
        public static implicit operator bool(Object o) { return !ReferenceEquals(o, null); }
        public override bool Equals(object o) { return ReferenceEquals(this, o); }
        public override int GetHashCode() { return base.GetHashCode(); }
        public override string ToString() { return name ?? "Object"; }
    }

    public enum Space { World, Self }
    public enum FindObjectsSortMode { None, InstanceID }
    public enum MaterialGlobalIlluminationFlags { None, RealtimeEmissive, BakedEmissive }
    public enum HideFlags { None, HideInHierarchy, DontSave }
    public enum RuntimePlatform { Android, IPhonePlayer, WindowsEditor, OSXEditor, LinuxEditor, WindowsPlayer }
    public enum SystemLanguage { Spanish, English, Unknown }
    public enum ScreenOrientation { Portrait, LandscapeLeft, LandscapeRight, AutoRotation }
    public enum TextureFormat { RGBA32, ARGB32, RGB24, Alpha8 }
    public enum FilterMode { Point, Bilinear, Trilinear }
    public enum TextureWrapMode { Repeat, Clamp }
    public enum CameraClearFlags { Skybox, SolidColor, Depth, Nothing }
    public enum LightType { Spot, Directional, Point, Area }
    public enum LightShadows { None, Hard, Soft }
    public enum LightRenderMode { Auto, ForcePixel, ForceVertex }
    public enum FogMode { Linear, Exponential, ExponentialSquared }
    public enum AudioType { UNKNOWN, WAV, OGGVORBIS }
    public enum TouchPhase { Began, Moved, Stationary, Ended, Canceled }
    public enum ForceMode { Force, Acceleration, Impulse, VelocityChange }
    public enum CollisionDetectionMode { Discrete, Continuous, ContinuousDynamic }
    public enum RigidbodyConstraints { None = 0, FreezeRotation = 112, FreezePositionY = 2 }

    public class Component : Object
    {
        public GameObject gameObject { get; set; }
        public Transform transform { get { return gameObject != null ? gameObject.transform : null; } }
        public T GetComponent<T>() where T : Component { return gameObject != null ? gameObject.GetComponent<T>() : null; }
        public T GetComponentInChildren<T>() where T : Component { return GetComponent<T>(); }
        public T[] GetComponentsInChildren<T>() where T : Component { return new T[0]; }
        public T[] GetComponentsInChildren<T>(bool inactive) where T : Component { return new T[0]; }
        public T AddComponent<T>() where T : Component, new() { return gameObject.AddComponent<T>(); }
        public string tag { get; set; }
    }

    public class Behaviour : Component { public bool enabled { get; set; } public bool isActiveAndEnabled { get { return enabled; } } }

    public class Transform : Component, IEnumerable
    {
        readonly List<Transform> _children = new List<Transform>();
        public Vector3 position { get; set; }
        public Vector3 localPosition { get; set; }
        public Quaternion rotation { get; set; }
        public Quaternion localRotation { get; set; }
        public Vector3 localScale { get; set; }
        public Vector3 localEulerAngles { get; set; }
        public Vector3 eulerAngles { get; set; }
        public Vector3 forward { get; set; }
        public Vector3 right { get; set; }
        public Vector3 up { get; set; }
        public Transform parent { get; set; }
        public Transform root { get { return parent ?? this; } }
        public int childCount { get { return _children.Count; } }
        public Transform GetChild(int i) { return _children[i]; }
        public void SetParent(Transform p) { parent = p; if (p != null) p._children.Add(this); }
        public void SetParent(Transform p, bool worldPositionStays) { SetParent(p); }
        public void SetAsLastSibling() { }
        public void SetAsFirstSibling() { }
        public void SetSiblingIndex(int i) { }
        public void Translate(Vector3 v) { position += v; }
        public void Translate(Vector3 v, Space s) { position += v; }
        public void Rotate(Vector3 euler) { }
        public void Rotate(Vector3 axis, float angle) { }
        public void Rotate(Vector3 axis, float angle, Space s) { }
        public void RotateAround(Vector3 point, Vector3 axis, float angle) { }
        public void LookAt(Vector3 target) { }
        public void LookAt(Transform target) { }
        public Vector3 TransformPoint(Vector3 p) { return position + p; }
        public Vector3 InverseTransformPoint(Vector3 p) { return p - position; }
        public Vector3 InverseTransformVector(Vector3 p) { return p; }
        public Vector3 TransformDirection(Vector3 d) { return d; }
        public Vector3 InverseTransformDirection(Vector3 d) { return d; }
        public Transform Find(string n) { return null; }
        public void SetPositionAndRotation(Vector3 p, Quaternion r) { position = p; rotation = r; }
        public void SetLocalPositionAndRotation(Vector3 p, Quaternion r) { localPosition = p; localRotation = r; }
        public IEnumerator GetEnumerator() { return _children.GetEnumerator(); }
        public void DetachChildren() { _children.Clear(); }
    }

    public class RectTransform : Transform
    {
        public Vector2 anchorMin { get; set; }
        public Vector2 anchorMax { get; set; }
        public Vector2 pivot { get; set; }
        public Vector2 anchoredPosition { get; set; }
        public Vector2 sizeDelta { get; set; }
        public Vector2 offsetMin { get; set; }
        public Vector2 offsetMax { get; set; }
        public Rect rect { get; set; }
    }

    public class GameObject : Object
    {
        readonly List<Component> _components = new List<Component>();
        public Transform transform { get; private set; }
        public bool activeSelf { get; private set; }
        public bool activeInHierarchy { get { return activeSelf; } }
        public int layer { get; set; }
        public string tag { get; set; }
        public HideFlags hideFlags { get; set; }

        public GameObject() : this("GameObject") { }
        public GameObject(string n)
        {
            name = n; activeSelf = true;
            transform = new Transform { gameObject = this };
            _components.Add(transform);
        }
        public GameObject(string n, params Type[] comps) : this(n) { }

        public void SetActive(bool v) { activeSelf = v; }
        public T AddComponent<T>() where T : Component, new()
        { var c = new T { gameObject = this }; _components.Add(c); return c; }
        public Component AddComponent(Type t) { return null; }
        public T GetComponent<T>() where T : Component
        { for (int i = 0; i < _components.Count; i++) if (_components[i] is T) return (T)_components[i]; return null; }
        public T GetComponentInChildren<T>() where T : Component { return GetComponent<T>(); }
        public T[] GetComponentsInChildren<T>() where T : Component { return new T[0]; }
        public T[] GetComponentsInChildren<T>(bool includeInactive) where T : Component { return new T[0]; }
        public static GameObject Find(string n) { return null; }
        public static GameObject CreatePrimitive(PrimitiveType t) { return new GameObject(t.ToString()); }
    }

    public enum PrimitiveType { Sphere, Capsule, Cylinder, Cube, Plane, Quad }

    public class MonoBehaviour : Behaviour
    {
        public MonoBehaviour() { gameObject = new GameObject(GetType().Name); }
        public Coroutine StartCoroutine(IEnumerator routine) { return new Coroutine(); }
        public void StopCoroutine(IEnumerator routine) { }
        public void StopCoroutine(Coroutine c) { }
        public void StopAllCoroutines() { }
        public void Invoke(string method, float time) { }
        public void CancelInvoke() { }
        public bool IsInvoking(string method) { return false; }
        public static void print(object o) { }
    }

    public class Coroutine : Object { }
    public class YieldInstruction { }
    public class WaitForSeconds : YieldInstruction { public WaitForSeconds(float s) { } }
    public class WaitForSecondsRealtime : YieldInstruction { public WaitForSecondsRealtime(float s) { } }
    public class WaitForEndOfFrame : YieldInstruction { }
    public class WaitForFixedUpdate : YieldInstruction { }
    public class WaitUntil : YieldInstruction { public WaitUntil(Func<bool> p) { } }

    public static class Debug
    {
        public static void Log(object m) { }
        public static void LogWarning(object m) { }
        public static void LogError(object m) { }
        public static void LogException(Exception e) { }
        public static void DrawLine(Vector3 a, Vector3 b, Color c) { }
        public static void DrawRay(Vector3 a, Vector3 b, Color c) { }
        public static bool isDebugBuild { get { return false; } }
    }

    public static class Time
    {
        public static float time { get { return 0f; } }
        public static float deltaTime { get { return 0.016f; } }
        public static float unscaledDeltaTime { get { return 0.016f; } }
        public static float unscaledTime { get { return 0f; } }
        public static float fixedDeltaTime { get { return 0.02f; } set { } }
        public static float timeScale { get; set; }
        public static int frameCount { get { return 0; } }
        public static float realtimeSinceStartup { get { return 0f; } }
        public static float smoothDeltaTime { get { return 0.016f; } }
    }

    public static class Screen
    {
        public static int width { get { return 1080; } }
        public static int height { get { return 2400; } }
        public static float dpi { get { return 400f; } }
        public static ScreenOrientation orientation { get; set; }
        public static bool autorotateToPortrait { get; set; }
        public static SleepTimeout sleepTimeout { get; set; }
        public static void SetResolution(int w, int h, bool fs) { }
    }

    public struct SleepTimeout
    {
        public static int NeverSleep { get { return -1; } }
        public static int SystemSetting { get { return -2; } }
        public static implicit operator SleepTimeout(int v) { return new SleepTimeout(); }
    }

    public static class Application
    {
        public static RuntimePlatform platform { get { return RuntimePlatform.Android; } }
        public static bool isPlaying { get { return true; } }
        public static bool isEditor { get { return false; } }
        public static bool isMobilePlatform { get { return true; } }
        public static string persistentDataPath { get { return "/data"; } }
        public static string streamingAssetsPath { get { return "/sa"; } }
        public static int targetFrameRate { get; set; }
        public static SystemLanguage systemLanguage { get { return SystemLanguage.Spanish; } }
        public static void Quit() { }
    }

    public static class SystemInfo
    {
        public static int systemMemorySize { get { return 4096; } }
        public static int graphicsMemorySize { get { return 1024; } }
        public static int processorCount { get { return 8; } }
        public static string deviceModel { get { return "stub"; } }
        public static bool supportsInstancing { get { return true; } }
    }

    public static class Resources
    {
        /// Con Raiz puesta devuelve los recursos que existan en disco, para probar tambien
        /// el camino con modelos y no solo el de respaldo.
        public static string Raiz;
        public static T Load<T>(string path) where T : Object
        {
            if (Raiz == null) return null;
            string p = System.IO.Path.Combine(Raiz, path);
            if (typeof(T) == typeof(GameObject) && System.IO.File.Exists(p + ".fbx")) return (T)(Object)new GameObject(path);
            if (typeof(T) == typeof(TextAsset) && System.IO.File.Exists(p + ".json")) return (T)(Object)new TextAsset(System.IO.File.ReadAllText(p + ".json"));
            return null;
        }
        public static Object Load(string path) { return null; }
        public static T GetBuiltinResource<T>(string path) where T : Object { return null; }
        public static void UnloadUnusedAssets() { }
    }

    public class TextAsset : Object { readonly string _t = ""; public TextAsset() { } public TextAsset(string t) { _t = t; } public string text { get { return _t; } } public byte[] bytes { get { return new byte[0]; } } }

    public class Texture : Object
    {
        public FilterMode filterMode { get; set; }
        public TextureWrapMode wrapMode { get; set; }
        public int width { get; set; }
        public int height { get; set; }
    }

    public class Texture2D : Texture
    {
        public Texture2D(int w, int h) { width = w; height = h; }
        public Texture2D(int w, int h, TextureFormat f, bool mips) { width = w; height = h; }
        public void SetPixel(int x, int y, Color c) { }
        public void SetPixels(Color[] colors) { }
        public void SetPixels32(Color32[] colors) { }
        public Color GetPixel(int x, int y) { return Color.white; }
        public void Apply() { }
        public void Apply(bool mips) { }
        public static Texture2D whiteTexture { get { return null; } }
    }

    public class Sprite : Object
    {
        public static Sprite Create(Texture2D t, Rect r, Vector2 pivot) { return null; }
        public static Sprite Create(Texture2D t, Rect r, Vector2 pivot, float ppu) { return null; }
    }

    public class Shader : Object
    {
        public static Shader Find(string name) { return null; }
        public static void SetGlobalFloat(string n, float v) { }
        public static void SetGlobalColor(string n, Color v) { }
        public static void SetGlobalVector(string n, Vector4 v) { }
    }

    public class Material : Object
    {
        public Material(Shader s) { }
        public Material(Material m) { }
        public Color color { get; set; }
        public Shader shader { get; set; }
        public int renderQueue { get; set; }
        public bool enableInstancing { get; set; }
        public MaterialGlobalIlluminationFlags globalIlluminationFlags { get; set; }
        public bool HasProperty(string n) { return true; }
        public void SetFloat(string n, float v) { }
        public void SetColor(string n, Color v) { }
        public void SetVector(string n, Vector4 v) { }
        public void SetTexture(string n, Texture t) { }
        public float GetFloat(string n) { return 0f; }
        public Color GetColor(string n) { return Color.white; }
        public void EnableKeyword(string k) { }
        public void DisableKeyword(string k) { }
    }

    public class Mesh : Object
    {
        public Rendering.IndexFormat indexFormat { get; set; }
        public Vector3[] vertices { get; set; }
        public Vector3[] normals { get; set; }
        public Vector2[] uv { get; set; }
        public Color32[] colors32 { get; set; }
        public int[] triangles { get; set; }
        public Bounds bounds { get; set; }
        public int vertexCount { get { return 0; } }
        public void Clear() { }
        public void SetVertices(List<Vector3> v) { }
        public void SetNormals(List<Vector3> v) { }
        public void SetUVs(int ch, List<Vector2> v) { }
        public void SetColors(List<Color32> v) { }
        public void SetTriangles(List<int> t, int sub) { }
        public void RecalculateNormals() { }
        public void RecalculateBounds() { }
        public void UploadMeshData(bool markNoLongerReadable) { }
        public void MarkDynamic() { }
    }

    public class Renderer : Component
    {
        public Material material { get; set; }
        public Material sharedMaterial { get; set; }
        public Material[] materials { get; set; }
        public Material[] sharedMaterials { get; set; }
        public bool enabled { get; set; }
        public Bounds bounds { get; set; }
        public Rendering.ShadowCastingMode shadowCastingMode { get; set; }
        public bool receiveShadows { get; set; }
        public Rendering.ReflectionProbeUsage reflectionProbeUsage { get; set; }
        public bool isVisible { get { return true; } }
    }

    public class MeshRenderer : Renderer { }
    public class SkinnedMeshRenderer : Renderer { public Mesh sharedMesh { get; set; } }
    public class MeshFilter : Component { public Mesh mesh { get; set; } public Mesh sharedMesh { get; set; } }

    public class LineRenderer : Renderer
    {
        public int positionCount { get; set; }
        public float startWidth { get; set; }
        public float endWidth { get; set; }
        public Color startColor { get; set; }
        public Color endColor { get; set; }
        public bool useWorldSpace { get; set; }
        public bool loop { get; set; }
        public void SetPosition(int i, Vector3 p) { }
        public void SetPositions(Vector3[] p) { }
    }

    public class Collider : Component { public bool enabled { get; set; } public bool isTrigger { get; set; } public Bounds bounds { get; set; } }
    public class BoxCollider : Collider { public Vector3 center { get; set; } public Vector3 size { get; set; } }
    public class SphereCollider : Collider { public Vector3 center { get; set; } public float radius { get; set; } }
    public class CapsuleCollider : Collider { public Vector3 center { get; set; } public float radius { get; set; } public float height { get; set; } public int direction { get; set; } }
    public class MeshCollider : Collider { public Mesh sharedMesh { get; set; } public bool convex { get; set; } }

    public class Rigidbody : Component
    {
        public Vector3 velocity { get; set; }
        public Vector3 angularVelocity { get; set; }
        public float mass { get; set; }
        public float drag { get; set; }
        public float angularDrag { get; set; }
        public bool useGravity { get; set; }
        public bool isKinematic { get; set; }
        public RigidbodyConstraints constraints { get; set; }
        public CollisionDetectionMode collisionDetectionMode { get; set; }
        public void AddForce(Vector3 f) { }
        public void AddForce(Vector3 f, ForceMode m) { }
        public void MovePosition(Vector3 p) { }
        public void MoveRotation(Quaternion q) { }
    }

    public struct RaycastHit
    {
        public Vector3 point { get; set; }
        public Vector3 normal { get; set; }
        public float distance { get; set; }
        public Collider collider { get; set; }
        public Transform transform { get; set; }
    }

    public struct Ray
    {
        public Vector3 origin, direction;
        public Ray(Vector3 o, Vector3 d) { origin = o; direction = d; }
        public Vector3 GetPoint(float d) { return origin + direction * d; }
    }

    public static class Physics
    {
        public static bool Raycast(Ray r, out RaycastHit hit, float max) { hit = new RaycastHit(); return false; }
        public static bool Raycast(Ray r, out RaycastHit hit, float max, int mask) { hit = new RaycastHit(); return false; }
        public static bool Raycast(Vector3 o, Vector3 d, out RaycastHit hit, float max) { hit = new RaycastHit(); return false; }
        public static bool Raycast(Vector3 o, Vector3 d, out RaycastHit hit, float max, int mask) { hit = new RaycastHit(); return false; }
        public static Collider[] OverlapSphere(Vector3 p, float r) { return new Collider[0]; }
        public static Vector3 gravity { get; set; }
    }

    public static class LayerMask
    {
        public static int GetMask(params string[] names) { return 0; }
        public static int NameToLayer(string n) { return 0; }
    }

    public class Camera : Behaviour
    {
        public static Camera main { get { return null; } }
        public CameraClearFlags clearFlags { get; set; }
        public Color backgroundColor { get; set; }
        public float fieldOfView { get; set; }
        public float nearClipPlane { get; set; }
        public float farClipPlane { get; set; }
        public int cullingMask { get; set; }
        public float depth { get; set; }
        public Rect rect { get; set; }
        public bool orthographic { get; set; }
        public float orthographicSize { get; set; }
        public Ray ScreenPointToRay(Vector3 p) { return new Ray(); }
        public Vector3 WorldToScreenPoint(Vector3 p) { return Vector3.zero; }
        public Vector3 ScreenToWorldPoint(Vector3 p) { return Vector3.zero; }
        public Vector3 WorldToViewportPoint(Vector3 p) { return Vector3.zero; }
    }

    public class Light : Behaviour
    {
        public LightType type { get; set; }
        public Color color { get; set; }
        public float intensity { get; set; }
        public float range { get; set; }
        public float spotAngle { get; set; }
        public LightShadows shadows { get; set; }
        public float shadowStrength { get; set; }
        public Rendering.LightShadowResolution shadowResolution { get; set; }
        public float shadowBias { get; set; }
        public float shadowNormalBias { get; set; }
        public LightRenderMode renderMode { get; set; }
        public int cullingMask { get; set; }
    }

    public static class RenderSettings
    {
        public static Color ambientLight { get; set; }
        public static Color ambientSkyColor { get; set; }
        public static Color ambientEquatorColor { get; set; }
        public static Color ambientGroundColor { get; set; }
        public static Rendering.AmbientMode ambientMode { get; set; }
        public static float ambientIntensity { get; set; }
        public static bool fog { get; set; }
        public static Color fogColor { get; set; }
        public static FogMode fogMode { get; set; }
        public static float fogDensity { get; set; }
        public static float fogStartDistance { get; set; }
        public static float fogEndDistance { get; set; }
        public static Material skybox { get; set; }
        public static Light sun { get; set; }
    }

    public static class QualitySettings
    {
        public static int vSyncCount { get; set; }
        public static int pixelLightCount { get; set; }
        public static float shadowDistance { get; set; }
        public static int antiAliasing { get; set; }
        public static int masterTextureLimit { get; set; }
        public static float lodBias { get; set; }
        public static void SetQualityLevel(int i, bool apply) { }
    }

    public class AudioClip : Object
    {
        public float length { get { return 1f; } }
        public int samples { get { return 44100; } }
        public int channels { get { return 1; } }
        public int frequency { get { return 44100; } }
        public static AudioClip Create(string name, int lengthSamples, int channels, int frequency, bool stream) { return null; }
        public static AudioClip Create(string name, int lengthSamples, int channels, int frequency, bool stream, PCMReaderCallback cb) { return null; }
        public static AudioClip Create(string name, int lengthSamples, int channels, int frequency, bool stream, PCMReaderCallback cb, PCMSetPositionCallback pos) { return null; }
        public delegate void PCMReaderCallback(float[] data);
        public delegate void PCMSetPositionCallback(int position);
        public bool SetData(float[] data, int offset) { return true; }
        public bool GetData(float[] data, int offset) { return true; }
    }

    public class AudioSource : Behaviour
    {
        public AudioClip clip { get; set; }
        public bool loop { get; set; }
        public bool playOnAwake { get; set; }
        public float volume { get; set; }
        public float pitch { get; set; }
        public float time { get; set; }
        public int timeSamples { get; set; }
        public bool isPlaying { get { return false; } }
        public float spatialBlend { get; set; }
        public float minDistance { get; set; }
        public float maxDistance { get; set; }
        public float dopplerLevel { get; set; }
        public AudioRolloffMode rolloffMode { get; set; }
        public int priority { get; set; }
        public bool mute { get; set; }
        public void Play() { }
        public void Stop() { }
        public void Pause() { }
        public void UnPause() { }
        public void PlayOneShot(AudioClip c) { }
        public void PlayOneShot(AudioClip c, float v) { }
    }

    public enum AudioRolloffMode { Logarithmic, Linear, Custom }
    public static class AudioSettings
    {
        public static int outputSampleRate { get { return 48000; } }
        public static void GetDSPBufferSize(out int bufferLength, out int numBuffers) { bufferLength = 1024; numBuffers = 2; }
    }
    public class AudioListener : Behaviour { public static float volume { get; set; } }

    public struct Touch
    {
        public int fingerId { get; set; }
        public Vector2 position { get; set; }
        public Vector2 deltaPosition { get; set; }
        public TouchPhase phase { get; set; }
        public int tapCount { get; set; }
        public float deltaTime { get; set; }
    }

    public static class Input
    {
        public static int touchCount { get { return 0; } }
        public static Touch GetTouch(int i) { return new Touch(); }
        public static Touch[] touches { get { return new Touch[0]; } }
        public static bool touchSupported { get { return true; } }
        public static Vector3 mousePosition { get { return Vector3.zero; } }
        public static bool GetMouseButton(int b) { return false; }
        public static bool GetMouseButtonDown(int b) { return false; }
        public static bool GetMouseButtonUp(int b) { return false; }
        public static bool GetKey(KeyCode k) { return false; }
        public static bool GetKeyDown(KeyCode k) { return false; }
        public static float GetAxis(string n) { return 0f; }
        public static bool anyKeyDown { get { return false; } }
        public static bool backButtonLeavesApp { get; set; }
    }

    public enum KeyCode { None, Escape, Space, W, A, S, D, Q, E, LeftArrow, RightArrow, UpArrow, DownArrow, Alpha1, Alpha2, Alpha3, Alpha4, Tab }

    public static class Random
    {
        public static float value { get { return 0.5f; } }
        public static float Range(float a, float b) { return a; }
        public static int Range(int a, int b) { return a; }
        public static Vector3 insideUnitSphere { get { return Vector3.zero; } }
        public static Vector2 insideUnitCircle { get { return Vector2.zero; } }
        public static void InitState(int seed) { }
    }

    public class ParticleSystem : Component
    {
        public void Play() { }
        public void Stop() { }
        public void Emit(int count) { }
        public MainModule main { get { return new MainModule(); } }
        public EmissionModule emission { get { return new EmissionModule(); } }
        public struct MainModule
        {
            public MinMaxCurve startLifetime { set { } }
            public MinMaxCurve startSpeed { set { } }
            public MinMaxCurve startSize { set { } }
            public MinMaxCurve startRotation { set { } }
            public ParticleSystemSimulationSpace simulationSpace { set { } }
            public Color startColor { set { } }
            public int maxParticles { set { } }
            public float duration { set { } }
            public bool loop { set { } }
        }
        public struct EmissionModule { public MinMaxCurve rateOverTime { set { } } public bool enabled { set { } } }
        public struct MinMaxCurve
        {
            public MinMaxCurve(float a, float b) { }
            public MinMaxCurve(float k, AnimationCurve c) { }
            public static implicit operator MinMaxCurve(float v) { return new MinMaxCurve(); }
        }
        public struct MinMaxGradient { public static implicit operator MinMaxGradient(Gradient g) { return new MinMaxGradient(); } }
        public struct ShapeModule { public ParticleSystemShapeType shapeType { set { } } public float radius { set { } } }
        public struct ForceOverLifetimeModule
        {
            public bool enabled { set { } } public ParticleSystemSimulationSpace space { set { } }
            public MinMaxCurve x { set { } } public MinMaxCurve y { set { } } public MinMaxCurve z { set { } }
        }
        public struct SizeOverLifetimeModule { public bool enabled { set { } } public MinMaxCurve size { set { } } }
        public struct ColorOverLifetimeModule { public bool enabled { set { } } public MinMaxGradient color { set { } } }
        public ShapeModule shape { get { return new ShapeModule(); } }
        public ForceOverLifetimeModule forceOverLifetime { get { return new ForceOverLifetimeModule(); } }
        public SizeOverLifetimeModule sizeOverLifetime { get { return new SizeOverLifetimeModule(); } }
        public ColorOverLifetimeModule colorOverLifetime { get { return new ColorOverLifetimeModule(); } }
    }
    public enum ParticleSystemSimulationSpace { Local, World, Custom }
    public enum ParticleSystemShapeType { Sphere }
    public class Gradient { public void SetKeys(GradientColorKey[] c, GradientAlphaKey[] a) { } }
    public struct GradientColorKey { public GradientColorKey(Color c, float t) { } }
    public struct GradientAlphaKey { public GradientAlphaKey(float a, float t) { } }
    public struct LOD { public float screenRelativeTransitionHeight; }
    public class LODGroup : Component { public LOD[] GetLODs() { return new LOD[0]; } public void SetLODs(LOD[] l) { } }

    public class ParticleSystemRenderer : Renderer { }

    public class AnimationCurve
    {
        public AnimationCurve(params Keyframe[] keys) { }
        public float Evaluate(float t) { return 0f; }
        public static AnimationCurve Linear(float a, float b, float c, float d) { return new AnimationCurve(); }
        public static AnimationCurve EaseInOut(float a, float b, float c, float d) { return new AnimationCurve(); }
    }
    public struct Keyframe { public Keyframe(float t, float v) { } }

    public class Font : Object
    {
        public static Font CreateDynamicFontFromOSFont(string name, int size) { return null; }
        public static string[] GetOSInstalledFontNames() { return new string[0]; }
    }

    [AttributeUsage(AttributeTargets.Class)]
    public class RequireComponent : Attribute { public RequireComponent(Type t) { } }
    [AttributeUsage(AttributeTargets.Class)]
    public class DisallowMultipleComponent : Attribute { }
    [AttributeUsage(AttributeTargets.Field)]
    public class SerializeField : Attribute { }
    [AttributeUsage(AttributeTargets.Class)]
    public class ExecuteAlways : Attribute { }
    [AttributeUsage(AttributeTargets.Field)]
    public class HeaderAttribute : Attribute { public HeaderAttribute(string s) { } }
    [AttributeUsage(AttributeTargets.Field)]
    public class RangeAttribute : Attribute { public RangeAttribute(float a, float b) { } }
    [AttributeUsage(AttributeTargets.Class)]
    public class AddComponentMenu : Attribute { public AddComponentMenu(string s) { } }
}
