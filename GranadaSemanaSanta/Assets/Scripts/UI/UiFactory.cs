using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Granada.UI
{
    /// <summary>
    /// Builds the whole interface from code, sized for a thumb rather than a mouse: the
    /// order buttons are 150 units tall on a 1080 wide reference, which is a comfortable
    /// touch target on any phone.
    /// </summary>
    public static class UiFactory
    {
        static Font _uiFont;

        /// <summary>Unity renamed the built-in font between versions; try both names.</summary>
        public static Font ResolveFont()
        {
            if (_uiFont != null) return _uiFont;
            _uiFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (_uiFont == null) _uiFont = Resources.GetBuiltinResource<Font>("Arial.ttf");
            if (_uiFont == null) _uiFont = Font.CreateDynamicFontFromOSFont("Arial", 32);
            return _uiFont;
        }

        public static Canvas CreateCanvas(string name, int sortOrder = 0)
        {
            var go = new GameObject(name);
            var canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = sortOrder;

            var scaler = go.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;

            go.AddComponent<GraphicRaycaster>();

            if (UnityEngine.Object.FindFirstObjectByType<EventSystem>() == null)
            {
                var es = new GameObject("EventSystem");
                es.AddComponent<EventSystem>();
                es.AddComponent<StandaloneInputModule>();
            }
            return canvas;
        }

        public static RectTransform Panel(Transform parent, Vector2 anchorMin, Vector2 anchorMax,
                                          Vector2 offsetMin, Vector2 offsetMax, Color color,
                                          string name = "Panel")
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.offsetMin = offsetMin;
            rt.offsetMax = offsetMax;
            var img = go.AddComponent<Image>();
            img.color = color;
            img.raycastTarget = color.a > 0.01f;
            return rt;
        }

        public static Text Label(Transform parent, string text, int size, TextAnchor anchor,
                                 Color color, Vector2 anchorMin, Vector2 anchorMax,
                                 Vector2 offsetMin, Vector2 offsetMax, string name = "Label")
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.offsetMin = offsetMin;
            rt.offsetMax = offsetMax;

            var t = go.AddComponent<Text>();
            t.text = text;
            t.font = ResolveFont();
            t.fontSize = size;
            t.alignment = anchor;
            t.color = color;
            t.raycastTarget = false;
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            return t;
        }

        /// <summary>A large, legible button of the kind the capataz panel is made of.</summary>
        public static Button TouchButton(Transform parent, string caption, Color background,
                                         Color textColor, Vector2 anchorMin, Vector2 anchorMax,
                                         Vector2 offsetMin, Vector2 offsetMax, Action onClick,
                                         int fontSize = 34)
        {
            var go = new GameObject("Btn_" + caption);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.offsetMin = offsetMin;
            rt.offsetMax = offsetMax;

            var img = go.AddComponent<Image>();
            img.color = background;

            var button = go.AddComponent<Button>();
            button.targetGraphic = img;
            var colors = ColorBlock.defaultColorBlock;
            colors.normalColor = Color.white;
            colors.highlightedColor = new Color(1.1f, 1.1f, 1.1f, 1f);
            colors.pressedColor = new Color(0.65f, 0.65f, 0.65f, 1f);
            colors.colorMultiplier = 1f;
            colors.fadeDuration = 0.05f;
            button.colors = colors;
            if (onClick != null) button.onClick.AddListener(() => onClick());

            Label(go.transform, caption, fontSize, TextAnchor.MiddleCenter, textColor,
                  Vector2.zero, Vector2.one, new Vector2(4f, 4f), new Vector2(-4f, -4f), "Caption");
            return button;
        }

        /// <summary>A button that reports while it is held down — used for izquierda/derecha.</summary>
        public static HoldButton HoldableButton(Transform parent, string caption, Color background,
                                                Color textColor, Vector2 anchorMin, Vector2 anchorMax,
                                                Vector2 offsetMin, Vector2 offsetMax,
                                                Action onDown, Action onUp, int fontSize = 34)
        {
            var go = new GameObject("Hold_" + caption);
            go.transform.SetParent(parent, false);
            var rt = go.AddComponent<RectTransform>();
            rt.anchorMin = anchorMin;
            rt.anchorMax = anchorMax;
            rt.offsetMin = offsetMin;
            rt.offsetMax = offsetMax;

            var img = go.AddComponent<Image>();
            img.color = background;

            var hold = go.AddComponent<HoldButton>();
            hold.Graphic = img;
            hold.NormalColor = background;
            hold.PressedColor = new Color(background.r * 1.6f, background.g * 1.6f, background.b * 1.6f,
                                          Mathf.Min(1f, background.a + 0.15f));
            hold.OnDown = onDown;
            hold.OnUp = onUp;

            Label(go.transform, caption, fontSize, TextAnchor.MiddleCenter, textColor,
                  Vector2.zero, Vector2.one, new Vector2(4f, 4f), new Vector2(-4f, -4f), "Caption");
            return hold;
        }
    }

    /// <summary>A UI button that fires while it is held, not when it is released.</summary>
    public class HoldButton : MonoBehaviour, IPointerDownHandler, IPointerUpHandler
    {
        public Action OnDown;
        public Action OnUp;
        public Image Graphic;
        public Color NormalColor = Color.white;
        public Color PressedColor = Color.white;
        public bool Held { get; private set; }

        public void OnPointerDown(PointerEventData e)
        {
            Held = true;
            if (Graphic != null) Graphic.color = PressedColor;
            if (OnDown != null) OnDown();
        }

        public void OnPointerUp(PointerEventData e)
        {
            Held = false;
            if (Graphic != null) Graphic.color = NormalColor;
            if (OnUp != null) OnUp();
        }

        void OnDisable()
        {
            if (Held)
            {
                Held = false;
                if (Graphic != null) Graphic.color = NormalColor;
                if (OnUp != null) OnUp();
            }
        }
    }
}
