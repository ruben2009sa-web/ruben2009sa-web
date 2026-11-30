using System;
using System.Collections.Generic;
using UnityEngine;

namespace UnityEngine.EventSystems
{
    public class UIBehaviour : MonoBehaviour { }
    public class EventSystem : UIBehaviour { public static EventSystem current { get { return null; } } public bool IsPointerOverGameObject() { return false; } public bool IsPointerOverGameObject(int id) { return false; } }
    public class StandaloneInputModule : UIBehaviour { }
    public class BaseInputModule : UIBehaviour { }
    public class PointerEventData { public Vector2 position { get; set; } public int pointerId { get; set; } }
    public interface IPointerDownHandler { void OnPointerDown(PointerEventData e); }
    public interface IPointerUpHandler { void OnPointerUp(PointerEventData e); }
    public interface IDragHandler { void OnDrag(PointerEventData e); }
    public interface IBeginDragHandler { void OnBeginDrag(PointerEventData e); }
    public interface IEndDragHandler { void OnEndDrag(PointerEventData e); }
    public interface IPointerClickHandler { void OnPointerClick(PointerEventData e); }
}

namespace UnityEngine.Events
{
    public class UnityEventBase { }
    public class UnityEvent : UnityEventBase
    {
        public void AddListener(Action call) { }
        public void RemoveAllListeners() { }
        public void Invoke() { }
    }
    public class UnityEvent<T> : UnityEventBase
    {
        public void AddListener(Action<T> call) { }
        public void RemoveAllListeners() { }
        public void Invoke(T arg) { }
    }
}

namespace UnityEngine.UI
{
    using UnityEngine.Events;
    using UnityEngine.EventSystems;

    public enum CanvasScalerMode { ConstantPixelSize, ScaleWithScreenSize, ConstantPhysicalSize }
    public enum RenderMode { ScreenSpaceOverlay, ScreenSpaceCamera, WorldSpace }
    public enum TextAnchor2 { UpperLeft }

    public class Canvas : Behaviour
    {
        public RenderMode renderMode { get; set; }
        public int sortingOrder { get; set; }
        public Camera worldCamera { get; set; }
        public float planeDistance { get; set; }
        public bool pixelPerfect { get; set; }
    }

    public class CanvasScaler : Behaviour
    {
        public CanvasScalerMode uiScaleMode { get; set; }
        public Vector2 referenceResolution { get; set; }
        public float matchWidthOrHeight { get; set; }
        public float referencePixelsPerUnit { get; set; }
        public ScreenMatchMode screenMatchMode { get; set; }
        public enum ScreenMatchMode { MatchWidthOrHeight, Expand, Shrink }
    }

    public class GraphicRaycaster : Behaviour { }
    public class CanvasGroup : Behaviour
    {
        public float alpha { get; set; }
        public bool interactable { get; set; }
        public bool blocksRaycasts { get; set; }
    }

    public class Graphic : UIBehaviour
    {
        public Color color { get; set; }
        public bool raycastTarget { get; set; }
        public RectTransform rectTransform { get { return null; } }
    }

    public class Image : Graphic
    {
        public Sprite sprite { get; set; }
        public Type type { get; set; }
        public float fillAmount { get; set; }
        public bool preserveAspect { get; set; }
        public new enum Type { Simple, Sliced, Tiled, Filled }
    }

    public class RawImage : Graphic { public Texture texture { get; set; } public Rect uvRect { get; set; } }

    public class Text : Graphic
    {
        public string text { get; set; }
        public Font font { get; set; }
        public int fontSize { get; set; }
        public TextAnchor alignment { get; set; }
        public FontStyle fontStyle { get; set; }
        public bool resizeTextForBestFit { get; set; }
        public HorizontalWrapMode horizontalOverflow { get; set; }
        public VerticalWrapMode verticalOverflow { get; set; }
        public float lineSpacing { get; set; }
    }

    public class Selectable : UIBehaviour
    {
        public bool interactable { get; set; }
        public Graphic targetGraphic { get; set; }
        public ColorBlock colors { get; set; }
        public Transition transition { get; set; }
        public enum Transition { None, ColorTint, SpriteSwap, Animation }
    }

    public struct ColorBlock
    {
        public Color normalColor, highlightedColor, pressedColor, selectedColor, disabledColor;
        public float colorMultiplier, fadeDuration;
        public static ColorBlock defaultColorBlock { get { return new ColorBlock(); } }
    }

    public class Button : Selectable
    {
        public ButtonClickedEvent onClick { get { return new ButtonClickedEvent(); } }
        public class ButtonClickedEvent : UnityEvent { }
    }

    public class Slider : Selectable
    {
        public float value { get; set; }
        public float minValue { get; set; }
        public float maxValue { get; set; }
        public SliderEvent onValueChanged { get { return new SliderEvent(); } }
        public class SliderEvent : UnityEvent<float> { }
    }

    public class Toggle : Selectable
    {
        public bool isOn { get; set; }
        public ToggleEvent onValueChanged { get { return new ToggleEvent(); } }
        public class ToggleEvent : UnityEvent<bool> { }
    }

    public class LayoutElement : UIBehaviour
    {
        public float preferredWidth { get; set; }
        public float preferredHeight { get; set; }
        public float minWidth { get; set; }
        public float minHeight { get; set; }
    }

    public class HorizontalOrVerticalLayoutGroup : UIBehaviour
    {
        public float spacing { get; set; }
        public TextAnchor childAlignment { get; set; }
        public bool childForceExpandWidth { get; set; }
        public bool childForceExpandHeight { get; set; }
        public bool childControlWidth { get; set; }
        public bool childControlHeight { get; set; }
        public RectOffset padding { get; set; }
    }
    public class HorizontalLayoutGroup : HorizontalOrVerticalLayoutGroup { }
    public class VerticalLayoutGroup : HorizontalOrVerticalLayoutGroup { }
    public class ContentSizeFitter : UIBehaviour
    {
        public FitMode horizontalFit { get; set; }
        public FitMode verticalFit { get; set; }
        public enum FitMode { Unconstrained, MinSize, PreferredSize }
    }
    public class ScrollRect : UIBehaviour
    {
        public RectTransform content { get; set; }
        public bool horizontal { get; set; }
        public bool vertical { get; set; }
        public RectTransform viewport { get; set; }
        public float verticalNormalizedPosition { get; set; }
    }
    public class Mask : UIBehaviour { public bool showMaskGraphic { get; set; } }
    public class RectMask2D : UIBehaviour { }
}

namespace UnityEngine
{
    public enum TextAnchor { UpperLeft, UpperCenter, UpperRight, MiddleLeft, MiddleCenter, MiddleRight, LowerLeft, LowerCenter, LowerRight }
    public enum FontStyle { Normal, Bold, Italic, BoldAndItalic }
    public enum HorizontalWrapMode { Wrap, Overflow }
    public enum VerticalWrapMode { Truncate, Overflow }
    public class RectOffset
    {
        public RectOffset() { }
        public RectOffset(int l, int r, int t, int b) { left = l; right = r; top = t; bottom = b; }
        public int left { get; set; }
        public int right { get; set; }
        public int top { get; set; }
        public int bottom { get; set; }
    }
}
