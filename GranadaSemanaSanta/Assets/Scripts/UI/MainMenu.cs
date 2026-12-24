using System;
using UnityEngine;
using UnityEngine.UI;
using Granada.Core;

namespace Granada.UI
{
    /// <summary>
    /// Title screen, mode picker and — for the gestión mode — the page where the cortege
    /// is planned before it ever leaves the church.
    /// </summary>
    public class MainMenu : MonoBehaviour
    {
        public Action<GameMode, GameConfig> OnStart;

        Canvas _canvas;
        RectTransform _pageMain;
        RectTransform _pageGestion;
        RectTransform _pageLoading;
        Text _loadingText;
        Text _summary;

        GameConfig _config;
        QualityTier _tier;
        GameMode _mode = GameMode.Procesion;
        Granada.Paso.PasoKind _paso = Granada.Paso.PasoKind.Palio;

        static readonly Color Back = new Color(0.035f, 0.04f, 0.065f, 0.97f);
        static readonly Color Btn = new Color(0.14f, 0.15f, 0.22f, 1f);
        static readonly Color BtnAccent = new Color(0.36f, 0.25f, 0.08f, 1f);
        static readonly Color Txt = new Color(0.96f, 0.95f, 0.93f);
        static readonly Color Dim = new Color(0.66f, 0.68f, 0.78f);

        public static MainMenu Build()
        {
            var canvas = UiFactory.CreateCanvas("Menu", 50);
            var menu = canvas.gameObject.AddComponent<MainMenu>();
            menu._canvas = canvas;
            menu._tier = GameConfig.DetectTier();
            menu._config = GameConfig.For(menu._tier);
            menu.BuildMain(canvas.transform);
            menu.BuildGestion(canvas.transform);
            menu.BuildLoading(canvas.transform);
            menu.Show(menu._pageMain);
            return menu;
        }

        RectTransform Page(Transform parent, string name)
        {
            var rt = UiFactory.Panel(parent, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero,
                                     Back, name);
            return rt;
        }

        void Show(RectTransform page)
        {
            _pageMain.gameObject.SetActive(page == _pageMain);
            _pageGestion.gameObject.SetActive(page == _pageGestion);
            _pageLoading.gameObject.SetActive(page == _pageLoading);
        }

        // ------------------------------------------------------------------ main page

        void BuildMain(Transform parent)
        {
            _pageMain = Page(parent, "PaginaPrincipal");
            Transform p = _pageMain;

            UiFactory.Label(p, "SEMANA SANTA", 86, TextAnchor.UpperCenter, new Color(1f, 0.86f, 0.52f),
                            new Vector2(0f, 1f), new Vector2(1f, 1f),
                            new Vector2(0f, -170f), new Vector2(0f, -50f), "Titulo");
            UiFactory.Label(p, "G R A N A D A", 42, TextAnchor.UpperCenter, Dim,
                            new Vector2(0f, 1f), new Vector2(1f, 1f),
                            new Vector2(0f, -230f), new Vector2(0f, -170f), "Subtitulo");
            UiFactory.Label(p, "Simulador de estación de penitencia",
                            26, TextAnchor.UpperCenter, Dim,
                            new Vector2(0f, 1f), new Vector2(1f, 1f),
                            new Vector2(0f, -275f), new Vector2(0f, -235f), "Lema");

            // --- mode buttons ---
            string[] names = { "MODO PROCESIÓN", "MODO LIBRE", "MODO ESPECTADOR", "MODO GESTIÓN" };
            string[] blurbs =
            {
                "Estación de penitencia completa: salida, Carrera Oficial y entrada",
                "Recorre Granada con el paso sin horarios",
                "Contempla la procesión; el capataz la lleva por ti",
                "Organiza el cortejo, la banda y el recorrido, y después sácalo"
            };
            GameMode[] modes = { GameMode.Procesion, GameMode.Libre, GameMode.Espectador, GameMode.Gestion };

            for (int i = 0; i < names.Length; i++)
            {
                int index = i;
                float y = -330f - i * 128f;
                UiFactory.TouchButton(p, names[i], i == 0 ? BtnAccent : Btn, Txt,
                                      new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                                      new Vector2(-440f, y - 86f), new Vector2(440f, y - 14f),
                                      () => Choose(modes[index]), 34);
                UiFactory.Label(p, blurbs[i], 22, TextAnchor.UpperCenter, Dim,
                                new Vector2(0.5f, 1f), new Vector2(0.5f, 1f),
                                new Vector2(-440f, y - 112f), new Vector2(440f, y - 88f), "Blurb" + i);
            }

            // --- que paso se saca ---
            Text rotulo = null;
            var elegir = UiFactory.TouchButton(p, "PASO: PALIO", Btn, Txt,
                                  new Vector2(1f, 1f), new Vector2(1f, 1f),
                                  new Vector2(-380f, -130f), new Vector2(-40f, -50f),
                                  () =>
                                  {
                                      bool palio = _paso == Granada.Paso.PasoKind.Palio;
                                      _paso = palio ? Granada.Paso.PasoKind.Misterio
                                                    : Granada.Paso.PasoKind.Palio;
                                      _config.Paso = _paso;
                                      rotulo.text = palio ? "PASO: MISTERIO" : "PASO: PALIO";
                                  }, 26);
            rotulo = elegir.GetComponentInChildren<Text>();

            // --- quality ---
            UiFactory.Label(p, "Calidad gráfica", 24, TextAnchor.MiddleRight, Dim,
                            new Vector2(0f, 0f), new Vector2(0f, 0f),
                            new Vector2(40f, 40f), new Vector2(300f, 100f), "CalidadTit");
            string[] tiers = { "BAJA", "MEDIA", "ALTA" };
            for (int i = 0; i < 3; i++)
            {
                int index = i;
                UiFactory.TouchButton(p, tiers[i], Btn, Txt,
                                      new Vector2(0f, 0f), new Vector2(0f, 0f),
                                      new Vector2(320f + i * 160f, 40f),
                                      new Vector2(470f + i * 160f, 100f),
                                      () => SetTier((QualityTier)index), 24);
            }
            _summary = UiFactory.Label(p, "", 22, TextAnchor.MiddleLeft, Dim,
                                       new Vector2(0f, 0f), new Vector2(1f, 0f),
                                       new Vector2(820f, 40f), new Vector2(-40f, 100f), "Resumen");
            RefreshSummary();
        }

        void SetTier(QualityTier tier)
        {
            _tier = tier;
            _config = GameConfig.For(tier);
            _config.Paso = _paso;
            RefreshSummary();
        }

        void RefreshSummary()
        {
            if (_summary == null) return;
            _summary.text = "Calidad " + _tier + " · " + _config.MaxSpectators + " espectadores · "
                          + (_config.TramoCount * _config.NazarenosPerTramo) + " nazarenos · "
                          + _config.BandSize + " músicos · sombras "
                          + (_config.Shadows ? "sí" : "no");
        }

        void Choose(GameMode mode)
        {
            _mode = mode;
            if (mode == GameMode.Gestion) { RefreshGestion(); Show(_pageGestion); }
            else StartGame();
        }

        // ------------------------------------------------------------------ gestión page

        Text _gestionText;

        void BuildGestion(Transform parent)
        {
            _pageGestion = Page(parent, "PaginaGestion");
            Transform p = _pageGestion;

            UiFactory.Label(p, "ORGANIZACIÓN DE LA HERMANDAD", 48, TextAnchor.UpperCenter,
                            new Color(1f, 0.86f, 0.52f),
                            new Vector2(0f, 1f), new Vector2(1f, 1f),
                            new Vector2(0f, -110f), new Vector2(0f, -40f), "TituloG");

            _gestionText = UiFactory.Label(p, "", 26, TextAnchor.UpperLeft, Txt,
                                           new Vector2(0f, 1f), new Vector2(1f, 1f),
                                           new Vector2(80f, -420f), new Vector2(-80f, -140f), "Datos");

            // Each row adjusts one part of the cortege.
            AddAdjuster(p, "Tramos de nazarenos", 0, () => _config.TramoCount,
                        v => _config.TramoCount = Mathf.Clamp(v, 1, 12));
            AddAdjuster(p, "Nazarenos por tramo", 1, () => _config.NazarenosPerTramo,
                        v => _config.NazarenosPerTramo = Mathf.Clamp(v, 2, 30));
            AddAdjuster(p, "Músicos de la banda", 2, () => _config.BandSize,
                        v => _config.BandSize = Mathf.Clamp(v, 4, 60));
            AddAdjuster(p, "Costaleros bajo el paso", 3, () => _config.CostaleroCount,
                        v => _config.CostaleroCount = Mathf.Clamp(v, 12, 48));
            AddAdjuster(p, "Público en la calle", 4, () => _config.MaxSpectators,
                        v => _config.MaxSpectators = Mathf.Clamp(v, 60, 1400), 80);

            UiFactory.TouchButton(p, "VOLVER", Btn, Txt,
                                  new Vector2(0f, 0f), new Vector2(0f, 0f),
                                  new Vector2(60f, 50f), new Vector2(320f, 130f),
                                  () => Show(_pageMain), 30);
            UiFactory.TouchButton(p, "SACAR LA COFRADÍA", BtnAccent, Txt,
                                  new Vector2(1f, 0f), new Vector2(1f, 0f),
                                  new Vector2(-520f, 50f), new Vector2(-60f, 130f),
                                  StartGame, 32);
        }

        void AddAdjuster(Transform p, string label, int row, Func<int> get, Action<int> set,
                         int step = 1)
        {
            float y = -440f - row * 92f;
            UiFactory.Label(p, label, 28, TextAnchor.MiddleLeft, Txt,
                            new Vector2(0f, 1f), new Vector2(0f, 1f),
                            new Vector2(110f, y - 70f), new Vector2(700f, y), "L" + row);

            UiFactory.TouchButton(p, "−", Btn, Txt,
                                  new Vector2(0f, 1f), new Vector2(0f, 1f),
                                  new Vector2(720f, y - 70f), new Vector2(800f, y),
                                  () => { set(get() - step); RefreshGestion(); }, 36);
            UiFactory.TouchButton(p, "+", Btn, Txt,
                                  new Vector2(0f, 1f), new Vector2(0f, 1f),
                                  new Vector2(900f, y - 70f), new Vector2(980f, y),
                                  () => { set(get() + step); RefreshGestion(); }, 36);
        }

        void RefreshGestion()
        {
            if (_gestionText == null) return;
            int nazarenos = _config.TramoCount * _config.NazarenosPerTramo;
            // A rough estimate of how long the cortege will be in the street.
            float cortejoLength = _config.TramoCount * (_config.NazarenosPerTramo / 2f * 1.55f + 4.6f) + 18f;
            _gestionText.text =
                "Hermandad de San Pedro y San Pablo — Carrera del Darro\n" +
                "Itinerario: Carrera del Darro · Plaza Nueva · Reyes Católicos · Puerta Real ·\n" +
                "Carrera de la Virgen (Carrera Oficial) · Ángel Ganivet · Mesones · Catedral ·\n" +
                "Gran Vía · Plaza Nueva · regreso al templo\n\n" +
                "Cortejo: " + nazarenos + " nazarenos en " + _config.TramoCount + " tramos  ·  " +
                _config.BandSize + " músicos  ·  " + _config.CostaleroCount + " costaleros\n" +
                "Longitud estimada del cortejo: " + Mathf.RoundToInt(cortejoLength) + " m\n" +
                "Público previsto: " + _config.MaxSpectators + " personas";

            string[] values = { _config.TramoCount.ToString(), _config.NazarenosPerTramo.ToString(),
                                _config.BandSize.ToString(), _config.CostaleroCount.ToString(),
                                _config.MaxSpectators.ToString() };
            for (int i = 0; i < values.Length; i++)
            {
                Transform existing = null;
                for (int c = 0; c < _pageGestion.childCount; c++)
                {
                    var child = _pageGestion.GetChild(c);
                    if (child.name == "Valor" + i) { existing = child; break; }
                }
                float y = -440f - i * 92f;
                if (existing == null)
                {
                    UiFactory.Label(_pageGestion, values[i], 32, TextAnchor.MiddleCenter,
                                    new Color(1f, 0.86f, 0.52f),
                                    new Vector2(0f, 1f), new Vector2(0f, 1f),
                                    new Vector2(800f, y - 70f), new Vector2(900f, y), "Valor" + i);
                }
                else
                {
                    var t = existing.GetComponent<Text>();
                    if (t != null) t.text = values[i];
                }
            }
        }

        // ------------------------------------------------------------------ loading page

        void BuildLoading(Transform parent)
        {
            _pageLoading = Page(parent, "PaginaCarga");
            UiFactory.Label(_pageLoading, "Granada", 72, TextAnchor.LowerCenter,
                            new Color(1f, 0.86f, 0.52f),
                            new Vector2(0f, 0.5f), new Vector2(1f, 0.5f),
                            new Vector2(0f, 20f), new Vector2(0f, 120f), "CargaTitulo");
            _loadingText = UiFactory.Label(_pageLoading, "Preparando la ciudad…", 30,
                                           TextAnchor.UpperCenter, Dim,
                                           new Vector2(0f, 0.5f), new Vector2(1f, 0.5f),
                                           new Vector2(0f, -70f), new Vector2(0f, -10f), "CargaTexto");
        }

        public void SetLoadingMessage(string message)
        {
            if (_loadingText != null) _loadingText.text = message;
        }

        void StartGame()
        {
            Show(_pageLoading);
            _config.Mode = _mode;
            _config.Tier = _tier;
            if (OnStart != null) OnStart(_mode, _config);
        }

        public void Hide()
        {
            if (_canvas != null) _canvas.gameObject.SetActive(false);
        }

        public void ShowAgain()
        {
            if (_canvas != null) _canvas.gameObject.SetActive(true);
            Show(_pageMain);
        }
    }
}
