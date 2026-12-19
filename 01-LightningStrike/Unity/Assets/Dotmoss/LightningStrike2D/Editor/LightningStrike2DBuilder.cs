// Builds the 2D Lightning Strike sample: import settings, slicing, clips, Animator, materials, prefabs, demo scene.
// Menu: Tools > Dotmoss > 2D Lightning Strike > Rebuild Sample. Batch: -executeMethod Dotmoss.VFX2D.EditorTools.LightningStrike2DBuilder.Build
// Licensed under the 2D Lightning Strike Asset License v1.0 (LICENSE.md).
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEditor.U2D.Sprites;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Dotmoss.VFX2D.EditorTools
{
    public static class LightningStrike2DBuilder
    {
        const string Root = "Assets/Dotmoss/LightningStrike2D";
        const int Cols = 15, Rows = 5, Frames = 75, CellW = 256, CellH = 512;
        const float Fps = 30f, PixelsPerUnit = 256f;
        static readonly Vector2 Pivot = new Vector2(0.5f, 0.12f);
        static readonly string[] LayerNames = { "Glow", "Residual", "Shockwave", "GroundDischarge", "Branches", "MainLightning", "ImpactBurst", "Sparks" };
        // light curve per 30 fps frame (0..1.3), the same values the showcase uses for environment light
        static float[] lightCurve;

        [MenuItem("Tools/Dotmoss/2D Lightning Strike/Rebuild Sample")]
        public static void Build()
        {
            lightCurve = ReadLightCurve();
            EnsurePipeline();
            foreach (var f in Directory.GetFiles(Root + "/Textures", "LightningStrike_*_15x5.png")) ConfigureSheet(f.Replace('\\', '/'));
            AssetDatabase.SaveAssets();

            var additive = Mat("Lightning_Additive", "Dotmoss/2D/Lightning Additive");
            var recolor = Mat("Lightning_Recolor", "Dotmoss/2D/Lightning Recolor");
            var unlit = AssetDatabase.LoadAssetAtPath<Material>("Packages/com.unity.render-pipelines.universal/Runtime/Materials/Sprite-Unlit-Default.mat");

            Directory.CreateDirectory(Root + "/Animations"); Directory.CreateDirectory(Root + "/Prefabs"); Directory.CreateDirectory(Root + "/Scenes");
            var alphaFrames = Sprites("LightningStrike_Alpha_Standard_15x5");
            var addFrames = Sprites("LightningStrike_Additive_Standard_15x5");
            var maskFrames = Sprites("LightningStrike_Mask_Standard_15x5");

            // Animator prefabs (composite sheet, one clip each)
            var alphaPrefab = AnimatorPrefab("LightningStrike2D_Alpha", alphaFrames, unlit);
            var addPrefab = AnimatorPrefab("LightningStrike2D_Additive", addFrames, additive);
            // Layered prefab driven by the LightningStrike2D component
            var layered = LayeredPrefab(additive);
            var recolorPrefab = RecolorPrefab(maskFrames, recolor);
            BuildScene(layered, alphaPrefab, recolorPrefab, unlit);
            AssetDatabase.SaveAssets();
            Debug.Log("LS2D BUILD OK");
        }

        static float[] ReadLightCurve()
        {
            var path = Root + "/Textures/LightningStrike_Assets.json";
            var text = File.Exists(path) ? File.ReadAllText(path) : "";
            int i = text.IndexOf("\"light_curve\"");
            if (i < 0) return Enumerable.Repeat(0f, Frames).ToArray();
            int a = text.IndexOf('[', i), b = text.IndexOf(']', a);
            return text.Substring(a + 1, b - a - 1).Split(',').Select(s => float.Parse(s.Trim(), System.Globalization.CultureInfo.InvariantCulture)).ToArray();
        }

        static void EnsurePipeline()
        {
            const string rdPath = Root + "/Settings/LightningStrike2D_Renderer2D.asset", pPath = Root + "/Settings/LightningStrike2D_URP.asset";
            Directory.CreateDirectory(Root + "/Settings");
            var rd = AssetDatabase.LoadAssetAtPath<Renderer2DData>(rdPath);
            if (rd == null) { rd = ScriptableObject.CreateInstance<Renderer2DData>(); AssetDatabase.CreateAsset(rd, rdPath); }
            var p = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(pPath);
            if (p == null) { p = UniversalRenderPipelineAsset.Create(rd); AssetDatabase.CreateAsset(p, pPath); }
            GraphicsSettings.defaultRenderPipeline = p;
            for (int q = 0; q < QualitySettings.names.Length; q++) { QualitySettings.SetQualityLevel(q, false); QualitySettings.renderPipeline = p; }
            AssetDatabase.SaveAssets();
        }

        static void ConfigureSheet(string path)
        {
            var ti = (TextureImporter)AssetImporter.GetAtPath(path);
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            bool mask = path.Contains("_Mask_");
            ti.textureType = TextureImporterType.Sprite;
            ti.spriteImportMode = SpriteImportMode.Multiple;
            ti.spritePixelsPerUnit = PixelsPerUnit;
            ti.alphaIsTransparency = !mask;
            ti.sRGBTexture = !mask;
            ti.mipmapEnabled = false;
            ti.filterMode = FilterMode.Bilinear;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.maxTextureSize = 4096;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.npotScale = TextureImporterNPOTScale.None;
            ti.SaveAndReimport();

            tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            int cw = tex.width / Cols, ch = tex.height / Rows;
            var factory = new SpriteDataProviderFactories(); factory.Init();
            var dp = factory.GetSpriteEditorDataProviderFromObject(ti); dp.InitSpriteEditorDataProvider();
            var old = dp.GetSpriteRects().ToDictionary(r => r.name, r => r.spriteID);
            string baseName = Path.GetFileNameWithoutExtension(path);
            var rects = new List<SpriteRect>();
            for (int i = 0; i < Frames; i++)
            {
                int r = i / Cols, c = i % Cols; string name = $"{baseName}_{i + 1:00}";
                rects.Add(new SpriteRect
                {
                    name = name, rect = new Rect(c * cw, tex.height - (r + 1) * ch, cw, ch),
                    alignment = SpriteAlignment.Custom, pivot = Pivot, border = Vector4.zero,
                    spriteID = old.TryGetValue(name, out var id) ? id : GUID.Generate()
                });
            }
            dp.SetSpriteRects(rects.ToArray());
            var ids = dp.GetDataProvider<ISpriteNameFileIdDataProvider>();
            ids?.SetNameFileIdPairs(rects.Select(x => new SpriteNameFileIdPair(x.name, x.spriteID)).ToList());
            dp.Apply();
            ti.SaveAndReimport();
        }

        static Sprite[] Sprites(string sheet)
        {
            var path = $"{Root}/Textures/{sheet}.png";
            return AssetDatabase.LoadAllAssetsAtPath(path).OfType<Sprite>().OrderBy(s => s.name).ToArray();
        }

        static Material Mat(string name, string shader)
        {
            var path = $"{Root}/Materials/{name}.mat"; Directory.CreateDirectory(Root + "/Materials");
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find(shader)); AssetDatabase.CreateAsset(m, path); }
            m.shader = Shader.Find(shader); EditorUtility.SetDirty(m); return m;
        }

        static AnimationCurve LightCurve()
        {
            var keys = lightCurve.Select((v, i) => new Keyframe(i, v)).ToArray();
            var c = new AnimationCurve(keys);
            for (int i = 0; i < keys.Length; i++) AnimationUtility.SetKeyLeftTangentMode(c, i, AnimationUtility.TangentMode.Linear);
            for (int i = 0; i < keys.Length; i++) AnimationUtility.SetKeyRightTangentMode(c, i, AnimationUtility.TangentMode.Linear);
            return c;
        }

        static Light2D AddLight(GameObject parent)
        {
            var go = new GameObject("StrikeLight"); go.transform.SetParent(parent.transform, false); go.transform.localPosition = new Vector3(0, 0.25f, 0);
            var l = go.AddComponent<Light2D>();
            l.lightType = Light2D.LightType.Point;
            l.pointLightOuterRadius = 3.2f; l.pointLightInnerRadius = 0.2f; l.falloffIntensity = 0.6f;
            l.color = new Color(0.33f, 0.62f, 1f); l.intensity = 0f;
            return l;
        }

        static GameObject AnimatorPrefab(string name, Sprite[] frames, Material mat)
        {
            var clipPath = $"{Root}/Animations/{name}.anim";
            var clip = new AnimationClip { frameRate = Fps, name = name };
            var keys = frames.Select((s, i) => new ObjectReferenceKeyframe { time = i / Fps, value = s }).ToList();
            keys.Add(new ObjectReferenceKeyframe { time = frames.Length / Fps, value = null });   // hidden after the last drawing
            AnimationUtility.SetObjectReferenceCurve(clip, EditorCurveBinding.PPtrCurve("", typeof(SpriteRenderer), "m_Sprite"), keys.ToArray());
            var lc = LightCurve(); var scaled = new AnimationCurve(lc.keys.Select(k => new Keyframe(k.time / Fps, k.value * 2.5f)).ToArray());
            AnimationUtility.SetEditorCurve(clip, EditorCurveBinding.FloatCurve("StrikeLight", typeof(Light2D), "m_Intensity"), scaled);
            var st = AnimationUtility.GetAnimationClipSettings(clip); st.loopTime = false; AnimationUtility.SetAnimationClipSettings(clip, st);
            AssetDatabase.DeleteAsset(clipPath); AssetDatabase.CreateAsset(clip, clipPath);

            var ctrlPath = $"{Root}/Animations/{name}.controller"; AssetDatabase.DeleteAsset(ctrlPath);
            var ctrl = AnimatorController.CreateAnimatorControllerAtPath(ctrlPath);
            var sm = ctrl.layers[0].stateMachine;
            var strike = sm.AddState("Strike"); strike.motion = clip; sm.defaultState = strike;
            var idle = sm.AddState("Idle");
            strike.writeDefaultValues = false; idle.writeDefaultValues = false;   // keep the hidden end state instead of restoring frame 1
            var done = strike.AddTransition(idle); done.hasExitTime = true; done.exitTime = 1f; done.duration = 0f;
            ctrl.AddParameter("Play", AnimatorControllerParameterType.Trigger);
            var again = sm.AddAnyStateTransition(strike); again.AddCondition(AnimatorConditionMode.If, 0, "Play"); again.duration = 0f; again.canTransitionToSelf = true;

            var go = new GameObject(name);
            var sr = go.AddComponent<SpriteRenderer>(); sr.sprite = frames[0]; sr.sharedMaterial = mat; sr.sortingOrder = 10;
            go.AddComponent<Animator>().runtimeAnimatorController = ctrl;
            AddLight(go);
            var prefab = PrefabUtility.SaveAsPrefabAsset(go, $"{Root}/Prefabs/{name}.prefab"); Object.DestroyImmediate(go);
            return prefab;
        }

        static GameObject LayeredPrefab(Material additive)
        {
            var go = new GameObject("LightningStrike2D_Layered");
            var player = go.AddComponent<LightningStrike2D>();
            var tracks = new List<LightningStrike2D.Track>();
            int order = 0;
            foreach (var n in LayerNames)
            {
                var child = new GameObject(n); child.transform.SetParent(go.transform, false);
                var sr = child.AddComponent<SpriteRenderer>(); sr.sharedMaterial = additive; sr.sortingOrder = 10 + order++;
                var fr = Sprites($"LightningStrike_{n}_Standard_15x5"); sr.sprite = fr[0];
                tracks.Add(new LightningStrike2D.Track { name = n, renderer = sr, frames = fr });
            }
            player.tracks = tracks.ToArray(); player.framesPerSecond = Fps; player.strikeLight = AddLight(go); player.lightCurve = LightCurve();
            var prefab = PrefabUtility.SaveAsPrefabAsset(go, $"{Root}/Prefabs/LightningStrike2D_Layered.prefab"); Object.DestroyImmediate(go);
            return prefab;
        }

        static GameObject RecolorPrefab(Sprite[] frames, Material recolor)
        {
            var go = new GameObject("LightningStrike2D_Recolor");
            var sr = go.AddComponent<SpriteRenderer>(); sr.sharedMaterial = recolor; sr.sprite = frames[0]; sr.sortingOrder = 10;
            var player = go.AddComponent<LightningStrike2D>();
            player.tracks = new[] { new LightningStrike2D.Track { name = "Composite", renderer = sr, frames = frames } };
            player.driveRecolor = true; player.strikeLight = AddLight(go); player.lightCurve = LightCurve();
            var prefab = PrefabUtility.SaveAsPrefabAsset(go, $"{Root}/Prefabs/LightningStrike2D_Recolor.prefab"); Object.DestroyImmediate(go);
            return prefab;
        }

        static Sprite WhiteSprite()
        {
            var path = Root + "/Textures/Demo_White.png";
            if (!File.Exists(path))
            {
                var t = new Texture2D(4, 4); t.SetPixels(Enumerable.Repeat(Color.white, 16).ToArray()); File.WriteAllBytes(path, t.EncodeToPNG());
                AssetDatabase.ImportAsset(path);
            }
            var ti = (TextureImporter)AssetImporter.GetAtPath(path); ti.textureType = TextureImporterType.Sprite; ti.spriteImportMode = SpriteImportMode.Single; ti.spritePixelsPerUnit = 4; ti.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        static void BuildScene(GameObject layered, GameObject alphaPrefab, GameObject recolorPrefab, Material unlit)
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var camGo = new GameObject("Main Camera"); camGo.tag = "MainCamera";
            var cam = camGo.AddComponent<Camera>(); cam.orthographic = true; cam.orthographicSize = 2.2f; cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.075f, 0.078f, 0.09f); camGo.transform.position = new Vector3(0, 1.1f, -10);
            camGo.AddComponent<UniversalAdditionalCameraData>();
            var gl = new GameObject("Global Light 2D").AddComponent<Light2D>(); gl.lightType = Light2D.LightType.Global; gl.intensity = 0.55f; gl.color = new Color(0.8f, 0.85f, 1f);

            var lit = AssetDatabase.LoadAssetAtPath<Material>("Packages/com.unity.render-pipelines.universal/Runtime/Materials/Sprite-Lit-Default.mat");
            var white = WhiteSprite();
            var ground = new GameObject("Ground"); var gsr = ground.AddComponent<SpriteRenderer>(); gsr.sprite = white; gsr.sharedMaterial = lit;
            gsr.color = new Color(0.16f, 0.17f, 0.2f); ground.transform.localScale = new Vector3(12f, 2.4f, 1); ground.transform.position = new Vector3(0, -0.3f, 0); gsr.sortingOrder = 0;
            var wall = new GameObject("Backdrop"); var wsr = wall.AddComponent<SpriteRenderer>(); wsr.sprite = white; wsr.sharedMaterial = lit;
            wsr.color = new Color(0.12f, 0.125f, 0.145f); wall.transform.localScale = new Vector3(12f, 6f, 1); wall.transform.position = new Vector3(0, 3f, 0); wsr.sortingOrder = -1;
            var line = new GameObject("GroundLine"); var lsr = line.AddComponent<SpriteRenderer>(); lsr.sprite = white; lsr.sharedMaterial = unlit;
            lsr.color = new Color(0.3f, 0.32f, 0.38f); line.transform.localScale = new Vector3(12f, 0.02f, 1); line.transform.position = new Vector3(0, 0.9f, 0); lsr.sortingOrder = 1;

            var fx = (GameObject)PrefabUtility.InstantiatePrefab(layered); fx.transform.position = new Vector3(0, 0.9f, 0); fx.transform.localScale = Vector3.one * 1.45f;
            var p = fx.GetComponent<LightningStrike2D>(); p.loop = true; p.loopInterval = 3f;
            EditorSceneManager.SaveScene(scene, $"{Root}/Scenes/LightningStrike2D_Demo.unity");
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene($"{Root}/Scenes/LightningStrike2D_Demo.unity", true) };
        }

        // ---------------------------------------------------------------- verification
        public static void Verify()
        {
            var report = new List<string>();
            var errors = new List<string>();
            Application.logMessageReceived += (m, s, t) => { if (t == LogType.Error || t == LogType.Exception || t == LogType.Assert) errors.Add(m); };
            foreach (var f in Directory.GetFiles(Root + "/Textures", "LightningStrike_*_15x5.png"))
            {
                var sp = AssetDatabase.LoadAllAssetsAtPath(f.Replace('\\', '/')).OfType<Sprite>().OrderBy(s => s.name).ToArray();
                bool rects = sp.Length == Frames && sp.All(s => Mathf.Approximately(s.rect.width, sp[0].rect.width) && Mathf.Approximately(s.rect.height, sp[0].rect.height));
                bool pivot = sp.All(s => Vector2.Distance(s.pivot / s.rect.size, Pivot) < 1e-3f);
                bool order = sp.Length > 1 && sp[0].rect.y > sp[Frames - 1].rect.y && sp[1].rect.x > sp[0].rect.x;
                report.Add($"{Path.GetFileName(f)} sprites={sp.Length} cell={sp[0].rect.width}x{sp[0].rect.height} uniform={rects} pivot={pivot} order={order}");
            }
            report.Add("pipeline=" + (GraphicsSettings.defaultRenderPipeline ? GraphicsSettings.defaultRenderPipeline.name : "none"));
            var pa = GraphicsSettings.defaultRenderPipeline as UniversalRenderPipelineAsset;
            EditorSceneManager.OpenScene($"{Root}/Scenes/LightningStrike2D_Demo.unity");
            var cam = Camera.main; var player = Object.FindFirstObjectByType<LightningStrike2D>();
            var rt = new RenderTexture(540, 960, 24, RenderTextureFormat.ARGB32); rt.Create();
            Directory.CreateDirectory("Verify");
            var times = new[] { 0.25f, 0.5f, 0.6f, 0.63f, 0.8f, 1.0f, 1.25f, 1.7f, 2.3f, 2.6f };
            foreach (var t in times)
            {
                player.SetTime(t);
                // Batch mode runs no player loop, and Light2D builds its mesh in LateUpdate. Run that step once before capturing.
                foreach (var l2 in Object.FindObjectsByType<Light2D>(FindObjectsSortMode.None))
                    typeof(Light2D).GetMethod("LateUpdate", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)?.Invoke(l2, null);
                var req = new RenderPipeline.StandardRequest { destination = rt };
                if (RenderPipeline.SupportsRenderRequest(cam, req)) RenderPipeline.SubmitRenderRequest(cam, req);
                else { cam.targetTexture = rt; cam.Render(); cam.targetTexture = null; }
                RenderTexture.active = rt; var tex = new Texture2D(540, 960, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 540, 960), 0, 0); tex.Apply(); RenderTexture.active = null;
                File.WriteAllBytes($"Verify/unity_t{t:0.00}.png", tex.EncodeToPNG());
                var light = player.strikeLight; report.Add($"t={t:0.00} frame={Mathf.FloorToInt(t * 30 + 1e-4f) + 1} light={(light && light.enabled ? light.intensity : 0f):0.00} visible={player.tracks[5].renderer.enabled}");
            }
            // toggles
            player.SetTime(0.8f); player.shockwave = false; player.sparks = false; player.Apply();
            report.Add($"toggle shockwave off -> renderer enabled={player.tracks[2].renderer.enabled}, sparks off -> {player.tracks[7].renderer.enabled}");
            player.shockwave = true; player.sparks = true;
            // loop/reset logic (no play mode in batch): replays from frame 1 after loopInterval
            // Animator clips: sample the composite clip on a prefab instance
            foreach (var pn in new[] { "LightningStrike2D_Alpha", "LightningStrike2D_Additive" })
            {
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>($"{Root}/Prefabs/{pn}.prefab"));
                var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>($"{Root}/Animations/{pn}.anim");
                var sr = inst.GetComponent<SpriteRenderer>(); var sb = new System.Text.StringBuilder();
                foreach (var ct in new[] { 0f, 0.6f, 2.45f, 2.5f })
                { clip.SampleAnimation(inst, ct); sb.Append($" t={ct:0.00}:{(sr.sprite ? sr.sprite.name.Substring(sr.sprite.name.Length - 2) : "none")}"); }
                var ctrl = inst.GetComponent<Animator>().runtimeAnimatorController as AnimatorController;
                report.Add($"{pn} clip length={clip.length:0.000}s fps={clip.frameRate} loop={clip.isLooping} states={ctrl.layers[0].stateMachine.states.Length} sprites:{sb}");
                Object.DestroyImmediate(inst);
            }
            report.Add($"duration={player.Duration:0.000}s frames={player.FrameCount} loopInterval={player.loopInterval}");
            report.Add("errors=" + errors.Count + (errors.Count > 0 ? " first=" + errors[0] : ""));
            File.WriteAllLines("Verify/unity_report.txt", report);
            Debug.Log("LS2D VERIFY DONE\n" + string.Join("\n", report));
        }

        public static void Export()
        {
            Directory.CreateDirectory("Export");
            AssetDatabase.ExportPackage(Root, "Export/LightningStrike2D_URP2D.unitypackage", ExportPackageOptions.Recurse);
            Debug.Log("LS2D EXPORT OK");
        }
    }
}
