using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Jade
{
    /// <summary>
    /// The baked world (tools/unity/export_world.gd) and what everything shares:
    /// the height field, the world file, cached assets and the conversion from
    /// the Godot project's coordinates. Unity mirrors x, the way its glTF
    /// importer mirrors the models: a Godot point (x, y, z) stands at (-x, y, z)
    /// here and a turn about the up axis runs the other way.
    /// </summary>
    public static class G
    {
        public const int ScatterLayer = 8;      // trees, rocks, bushes: drawn to a shorter distance
        public const int ActorLayer = 9;        // monsters and people: what a click can pick

        public static int NX, NZ;
        public static float XMin, ZMin, Cell, WaterY;
        public static float[] Heights;          // [j * NX + i], Godot grid order
        public static byte[] Layers;
        public static object World;             // world.json
        public static object Monsters;          // monsters.json
        public static object Manifest;          // architecture.json (sizes and box colliders)
        public static float WalkXMin, WalkXMax, WalkZMin, WalkZMax;   // Unity space

        static readonly Dictionary<string, GameObject> prefabs = new Dictionary<string, GameObject>();
        static readonly Dictionary<string, Texture2D> textures = new Dictionary<string, Texture2D>();
        static readonly Dictionary<string, Shader> shaders = new Dictionary<string, Shader>();

        public static Vector3 P(float x, float y, float z) => new Vector3(-x, y, z);
        public static Vector3 P(object list)
        {
            var l = J.L(list);
            return l.Count >= 3 ? P(J.F(l[0]), J.F(l[1]), J.F(l[2])) : Vector3.zero;
        }
        public static Quaternion Q(float x, float y, float z, float w) => new Quaternion(x, -y, -z, w);
        public static Quaternion Q(object list)
        {
            var l = J.L(list);
            return l.Count >= 4 ? Q(J.F(l[0]), J.F(l[1]), J.F(l[2]), J.F(l[3])) : Quaternion.identity;
        }
        public static Vector3 Scale(object list)
        {
            var l = J.L(list);
            return l.Count >= 3 ? new Vector3(J.F(l[0], 1), J.F(l[1], 1), J.F(l[2], 1)) : Vector3.one;
        }
        /// <summary>A Godot turn about the up axis (radians) as a Unity rotation.</summary>
        public static Quaternion Yaw(float godotRadians) => Quaternion.Euler(0f, -godotRadians * Mathf.Rad2Deg, 0f);
        public static Color Col(object list, float a = 1f)
        {
            var l = J.L(list);
            return l.Count >= 3 ? new Color(J.F(l[0], 1), J.F(l[1], 1), J.F(l[2], 1), a) : Color.white;
        }

        public static void Load()
        {
            string dir = Path.Combine(Application.streamingAssetsPath, "world");
            using (var r = new BinaryReader(File.OpenRead(Path.Combine(dir, "terrain.bin"))))
            {
                NX = r.ReadInt32();
                NZ = r.ReadInt32();
                XMin = r.ReadSingle();
                ZMin = r.ReadSingle();
                Cell = r.ReadSingle();
                WaterY = r.ReadSingle();
                byte[] raw = r.ReadBytes(NX * NZ * 4);
                Heights = new float[NX * NZ];
                Buffer.BlockCopy(raw, 0, Heights, 0, raw.Length);
                Layers = r.ReadBytes(NX * NZ);
            }
            World = MiniJson.Parse(File.ReadAllText(Path.Combine(dir, "world.json")));
            Monsters = MiniJson.Parse(Text("G/data/monsters"));
            Manifest = MiniJson.Parse(Text("G/architecture/architecture"));
            object w = J.Get(World, "walk");
            WalkXMin = -J.F(w, "x_max");
            WalkXMax = -J.F(w, "x_min");
            WalkZMin = J.F(w, "z_min");
            WalkZMax = J.F(w, "z_max");
        }

        static string Text(string path)
        {
            var t = Resources.Load<TextAsset>(path);
            if (t == null) throw new FileNotFoundException("Missing text resource " + path);
            return t.text;
        }

        /// <summary>Ground height at a Unity-space point (bilinear, like the Godot terrain).</summary>
        public static float HeightAt(float ux, float uz)
        {
            float fx = Mathf.Clamp((-ux - XMin) / Cell, 0f, NX - 1.001f);
            float fz = Mathf.Clamp((uz - ZMin) / Cell, 0f, NZ - 1.001f);
            int i = (int)fx, j = (int)fz;
            float tx = fx - i, tz = fz - j;
            float a = Heights[j * NX + i], b = Heights[j * NX + i + 1];
            float c = Heights[(j + 1) * NX + i], d = Heights[(j + 1) * NX + i + 1];
            return Mathf.Lerp(Mathf.Lerp(a, b, tx), Mathf.Lerp(c, d, tx), tz);
        }

        /// <summary>The ground layer ("grass", "sand", "paving", ...) at a Unity-space point.</summary>
        public static string LayerName(float ux, float uz)
        {
            int i = Mathf.Clamp(Mathf.RoundToInt((-ux - XMin) / Cell), 0, NX - 1);
            int j = Mathf.Clamp(Mathf.RoundToInt((uz - ZMin) / Cell), 0, NZ - 1);
            var names = J.L(J.Get(World, "layers"));
            int l = Layers[j * NX + i];
            return l < names.Count ? J.S(names[l]) : "";
        }

        public static Vector3 OnGround(Vector3 p, float lift = 0f) => new Vector3(p.x, HeightAt(p.x, p.z) + lift, p.z);

        /// <summary>On the ground, but never lower than the point itself (floors and platforms above the terrain).</summary>
        public static Vector3 OnGroundMin(Vector3 p) => new Vector3(p.x, Mathf.Max(p.y, HeightAt(p.x, p.z)), p.z);

        public static bool Walkable(float ux, float uz) =>
            ux >= WalkXMin && ux <= WalkXMax && uz >= WalkZMin && uz <= WalkZMax && HeightAt(ux, uz) > WaterY - 0.6f;

        /// <summary>Where a ray meets the ground (stepping along the height field), or false.</summary>
        public static bool RayGround(Ray ray, float maxDist, out Vector3 hit)
        {
            float step = 0.5f;
            Vector3 prev = ray.origin;
            for (float t = step; t < maxDist; t += step)
            {
                Vector3 p = ray.origin + ray.direction * t;
                if (p.y <= HeightAt(p.x, p.z))
                {
                    // refine between prev and p
                    for (int k = 0; k < 6; k++)
                    {
                        Vector3 m = (prev + p) * 0.5f;
                        if (m.y <= HeightAt(m.x, m.z)) p = m; else prev = m;
                    }
                    hit = OnGround(p);
                    return true;
                }
                prev = p;
                if (t > 60f) step = 1.5f;
            }
            hit = Vector3.zero;
            return false;
        }

        /// <summary>A model of the game ("architecture/hall.glb", "nature/Pine_1.gltf") as a prefab.</summary>
        public static GameObject Prefab(string assetPath)
        {
            if (prefabs.TryGetValue(assetPath, out var p)) return p;
            string key = "G/" + Path.ChangeExtension(assetPath, null).Replace('\\', '/');
            p = Resources.Load<GameObject>(key);
            if (p == null) Debug.LogWarning("[Jade] model not found: " + key);
            prefabs[assetPath] = p;
            return p;
        }

        public static AnimationClip[] Clips(string assetPath) =>
            Resources.LoadAll<AnimationClip>("G/" + Path.ChangeExtension(assetPath, null).Replace('\\', '/'));

        public static Texture2D Tex(string path)
        {
            if (textures.TryGetValue(path, out var t)) return t;
            t = Resources.Load<Texture2D>("G/" + Path.ChangeExtension(path, null).Replace('\\', '/'));
            textures[path] = t;
            return t;
        }

        public static Shader Shader(string name)
        {
            if (shaders.TryGetValue(name, out var s)) return s;
            s = Resources.Load<Shader>("Shaders/" + name);
            if (s == null) Debug.LogError("[Jade] shader not found: " + name);
            shaders[name] = s;
            return s;
        }

        public static void SetTex(Material m, Texture t)
        {
            if (m.HasProperty("baseColorTexture")) m.SetTexture("baseColorTexture", t);
            else if (m.HasProperty("_BaseMap")) m.SetTexture("_BaseMap", t);
            else if (m.HasProperty("_MainTex")) m.SetTexture("_MainTex", t);
        }

        /// <summary>Set a material's main colour whatever its shader calls it.</summary>
        public static void Tint(Material m, Color c)
        {
            if (m.HasProperty("baseColorFactor")) m.SetColor("baseColorFactor", c);
            else if (m.HasProperty("_BaseColor")) m.SetColor("_BaseColor", c);
            else if (m.HasProperty("_Color")) m.SetColor("_Color", c);
        }
    }
}
