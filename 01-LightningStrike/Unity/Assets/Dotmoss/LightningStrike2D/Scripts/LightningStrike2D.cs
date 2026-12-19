// 2D Lightning Strike runtime player. Licensed under the 2D Lightning Strike Asset License v1.0 (LICENSE.md).
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Dotmoss.VFX2D
{
    /// Plays one or more sprite tracks in lockstep at a fixed frame rate and drives an optional 2D light.
    [ExecuteAlways]
    public class LightningStrike2D : MonoBehaviour
    {
        [System.Serializable]
        public class Track
        {
            public string name;
            public SpriteRenderer renderer;
            public Sprite[] frames;
        }

        public Track[] tracks = new Track[0];
        [Min(1)] public float framesPerSecond = 30f;
        [Min(0.05f)] public float speed = 1f;
        public bool playOnEnable = true;
        public bool loop = false;
        [Tooltip("Seconds from one strike to the next when looping.")]
        [Min(0.1f)] public float loopInterval = 3f;

        [Header("Look")]
        [Tooltip("Multiplies every track. Use the Recolor prefab to change hue while keeping a white core.")]
        public Color tint = Color.white;
        [Range(0f, 2f)] public float glowIntensity = 1f;
        public bool shockwave = true;
        public bool sparks = true;
        public bool groundDischarge = true;

        [Header("Recolor material (optional)")]
        public bool driveRecolor = false;
        public Color coreColor = new Color(0.918f, 0.984f, 1f);
        public Color innerColor = new Color(0.275f, 0.902f, 1f);
        public Color outerColor = new Color(0.133f, 0.4f, 1f);
        public Color residueColor = new Color(0.30f, 0.20f, 0.75f);

        [Header("2D light (optional)")]
        public Light2D strikeLight;
        public bool useLight = true;
        public float lightIntensity = 2.5f;
        public AnimationCurve lightCurve = AnimationCurve.Linear(0, 0, 74, 0);

        float time;
        bool playing;
        MaterialPropertyBlock block;

        public int FrameCount => tracks != null && tracks.Length > 0 && tracks[0].frames != null ? tracks[0].frames.Length : 0;
        public float Duration => FrameCount / framesPerSecond;
        public bool IsPlaying => playing;

        void OnEnable()
        {
            if (Application.isPlaying && playOnEnable) Play(); else Apply();
        }

        public void Play() { time = 0f; playing = true; Apply(); }
        public void StopAndHide() { playing = false; time = Duration; Apply(); }
        public void SetTime(float seconds) { time = seconds; Apply(); }

        void Update()
        {
            if (!Application.isPlaying || !playing) return;
            time += Time.deltaTime * speed;
            if (time >= Duration)
            {
                if (!loop) playing = false;
                else if (time >= Mathf.Max(loopInterval, Duration)) time -= Mathf.Max(loopInterval, Duration);
            }
            Apply();
        }

        bool Shown(string trackName)
        {
            switch (trackName)
            {
                case "Shockwave": return shockwave;
                case "Sparks": return sparks;
                case "GroundDischarge": return groundDischarge;
                case "Glow": return glowIntensity > 0.001f;
                default: return true;
            }
        }

        public void Apply()
        {
            int frame = Mathf.FloorToInt(time * framesPerSecond + 1e-4f);
            bool visible = frame >= 0 && frame < FrameCount;
            if (block == null) block = new MaterialPropertyBlock();
            foreach (var t in tracks)
            {
                if (t == null || t.renderer == null || t.frames == null || t.frames.Length == 0) continue;
                bool on = visible && Shown(t.name);
                t.renderer.enabled = on;
                if (!on) continue;
                t.renderer.sprite = t.frames[Mathf.Min(frame, t.frames.Length - 1)];
                var c = tint;
                if (t.name == "Glow") c.a *= Mathf.Clamp01(glowIntensity);
                t.renderer.color = c;
                if (driveRecolor)
                {
                    t.renderer.GetPropertyBlock(block);
                    block.SetColor("_CoreColor", coreColor); block.SetColor("_InnerColor", innerColor);
                    block.SetColor("_OuterColor", outerColor); block.SetColor("_ResidueColor", residueColor);
                    block.SetFloat("_GlowAmount", glowIntensity);
                    t.renderer.SetPropertyBlock(block);
                }
            }
            if (strikeLight != null)
            {
                strikeLight.enabled = useLight && visible;
                strikeLight.intensity = visible ? Mathf.Max(0f, lightCurve.Evaluate(frame)) * lightIntensity : 0f;
            }
        }
    }
}
