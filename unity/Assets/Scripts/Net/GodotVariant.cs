using System;
using System.Collections.Generic;
using System.Text;

namespace Jade.Net
{
    /// <summary>A point or direction in the game world, in the server's (Godot's) axes.</summary>
    public sealed class V3
    {
        public float X, Y, Z;
        public V3(float x, float y, float z) { X = x; Y = y; Z = z; }
        public override string ToString() => "(" + X.ToString("0.##") + ", " + Y.ToString("0.##") + ", " + Z.ToString("0.##") + ")";
    }

    /// <summary>
    /// Godot's binary form of a value (var_to_bytes / bytes_to_var, without
    /// objects), for the kinds of value the game's packets hold. Read into
    /// plain things: null, bool, double (every number), string, V3,
    /// Dictionary&lt;string, object&gt; (keys as text) and List&lt;object&gt;.
    /// Written from the same, plus int / long / float.
    /// </summary>
    public static class GodotVariant
    {
        const int Nil = 0, Bool = 1, Int = 2, Float = 3, Str = 4, Vector2 = 5, Vector2i = 6, Vector3 = 9, Vector3i = 10, Vector4 = 12, Quaternion = 15,
            Colour = 20, StringName = 21, NodePath = 22, Dict = 27, Array = 28, Bytes = 29, Int32s = 30, Int64s = 31, Float32s = 32, Float64s = 33, Strings = 34,
            Vector2s = 35, Vector3s = 36, Colours = 37;
        const int Flag64 = 1 << 16;

        // ------------------------------------------------------------ writing

        public static byte[] Encode(object value)
        {
            var o = new List<byte>(256);
            Write(o, value);
            return o.ToArray();
        }

        static void U32(List<byte> o, uint v)
        {
            o.Add((byte)v);
            o.Add((byte)(v >> 8));
            o.Add((byte)(v >> 16));
            o.Add((byte)(v >> 24));
        }

        static void F32(List<byte> o, float v) => o.AddRange(BitConverter.GetBytes(v));

        static void Text(List<byte> o, string s)
        {
            byte[] b = Encoding.UTF8.GetBytes(s);
            U32(o, (uint)b.Length);
            o.AddRange(b);
            for (int i = b.Length; i % 4 != 0; i++) o.Add(0);
        }

        static void Write(List<byte> o, object v)
        {
            switch (v)
            {
                case null:
                    U32(o, Nil);
                    break;
                case bool b:
                    U32(o, Bool);
                    U32(o, b ? 1u : 0u);
                    break;
                case int i:
                    U32(o, Int);
                    U32(o, (uint)i);
                    break;
                case long l:
                    if (l >= int.MinValue && l <= int.MaxValue)
                    {
                        U32(o, Int);
                        U32(o, (uint)(int)l);
                    }
                    else
                    {
                        U32(o, Int | Flag64);
                        o.AddRange(BitConverter.GetBytes(l));
                    }
                    break;
                case float f:
                    U32(o, Float);
                    F32(o, f);
                    break;
                case double d:
                    if ((double)(float)d == d)
                    {
                        U32(o, Float);
                        F32(o, (float)d);
                    }
                    else
                    {
                        U32(o, Float | Flag64);
                        o.AddRange(BitConverter.GetBytes(d));
                    }
                    break;
                case string s:
                    U32(o, Str);
                    Text(o, s);
                    break;
                case V3 p:
                    U32(o, Vector3);
                    F32(o, p.X);
                    F32(o, p.Y);
                    F32(o, p.Z);
                    break;
                case Dictionary<string, object> dict:
                    U32(o, Dict);
                    U32(o, (uint)dict.Count);
                    foreach (var kv in dict)
                    {
                        U32(o, Str);
                        Text(o, kv.Key);
                        Write(o, kv.Value);
                    }
                    break;
                case System.Collections.IList list:
                    U32(o, Array);
                    U32(o, (uint)list.Count);
                    foreach (object e in list) Write(o, e);
                    break;
                default:
                    throw new ArgumentException("cannot send a " + v.GetType().Name);
            }
        }

        // ------------------------------------------------------------ reading

        /// <summary>The value in `b`, or null when it is not a value this reads (never throws).</summary>
        public static object Decode(byte[] b)
        {
            try
            {
                int at = 0;
                return Read(b, ref at, 0);
            }
            catch (Exception e) when (e is IndexOutOfRangeException || e is ArgumentException || e is FormatException || e is OverflowException)
            {
                return null;
            }
        }

        static uint U32(byte[] b, ref int at)
        {
            if (at + 4 > b.Length) throw new FormatException("short");
            uint v = (uint)(b[at] | (b[at + 1] << 8) | (b[at + 2] << 16) | (b[at + 3] << 24));
            at += 4;
            return v;
        }

        static float F32(byte[] b, ref int at)
        {
            if (at + 4 > b.Length) throw new FormatException("short");
            float v = BitConverter.ToSingle(b, at);
            at += 4;
            return v;
        }

        static double Real(byte[] b, ref int at, bool wide)
        {
            if (!wide) return F32(b, ref at);
            if (at + 8 > b.Length) throw new FormatException("short");
            double v = BitConverter.ToDouble(b, at);
            at += 8;
            return v;
        }

        static string Text(byte[] b, ref int at, bool zeroEnded = false)
        {
            int n = (int)U32(b, ref at);
            if (n < 0 || at + n > b.Length) throw new FormatException("short");
            string s = Encoding.UTF8.GetString(b, at, zeroEnded && n > 0 && b[at + n - 1] == 0 ? n - 1 : n);
            at += n;
            while (at % 4 != 0) at++;
            return s;
        }

        static int Count(byte[] b, ref int at, int each)
        {
            int n = (int)(U32(b, ref at) & 0x7FFFFFFF);
            if ((long)n * each > b.Length - at) throw new FormatException("short");
            return n;
        }

        static object Read(byte[] b, ref int at, int depth)
        {
            if (depth > 48) throw new FormatException("too deep");
            uint head = U32(b, ref at);
            int type = (int)(head & 0xFF);
            bool wide = (head & Flag64) != 0;
            switch (type)
            {
                case Nil: return null;
                case Bool: return U32(b, ref at) != 0;
                case Int:
                    if (!wide) return (double)(int)U32(b, ref at);
                    if (at + 8 > b.Length) throw new FormatException("short");
                    long l = BitConverter.ToInt64(b, at);
                    at += 8;
                    return (double)l;
                case Float: return Real(b, ref at, wide);
                case Str:
                case StringName:
                    return Text(b, ref at);
                case Vector2: return new List<object> { Real(b, ref at, wide), Real(b, ref at, wide) };
                case Vector2i: return new List<object> { (double)(int)U32(b, ref at), (double)(int)U32(b, ref at) };
                case Vector3: return new V3((float)Real(b, ref at, wide), (float)Real(b, ref at, wide), (float)Real(b, ref at, wide));
                case Vector3i: return new V3((int)U32(b, ref at), (int)U32(b, ref at), (int)U32(b, ref at));
                case Vector4:
                case Quaternion:
                    return new List<object> { Real(b, ref at, wide), Real(b, ref at, wide), Real(b, ref at, wide), Real(b, ref at, wide) };
                case Colour: return new List<object> { (double)F32(b, ref at), (double)F32(b, ref at), (double)F32(b, ref at), (double)F32(b, ref at) };
                case Dict:
                {
                    int n = Count(b, ref at, 8);
                    var d = new Dictionary<string, object>(n);
                    for (int i = 0; i < n; i++)
                    {
                        object k = Read(b, ref at, depth + 1);
                        object v = Read(b, ref at, depth + 1);
                        d[k is string s ? s : k is double num ? num.ToString(System.Globalization.CultureInfo.InvariantCulture) : Convert.ToString(k, System.Globalization.CultureInfo.InvariantCulture) ?? ""] = v;
                    }
                    return d;
                }
                case Array:
                {
                    int n = Count(b, ref at, 4);
                    var list = new List<object>(n);
                    for (int i = 0; i < n; i++) list.Add(Read(b, ref at, depth + 1));
                    return list;
                }
                case Bytes:
                {
                    int n = Count(b, ref at, 1);
                    var raw = new byte[n];
                    Buffer.BlockCopy(b, at, raw, 0, n);
                    at += n;
                    while (at % 4 != 0) at++;
                    return raw;
                }
                case Int32s:
                {
                    int n = Count(b, ref at, 4);
                    var list = new List<object>(n);
                    for (int i = 0; i < n; i++) list.Add((double)(int)U32(b, ref at));
                    return list;
                }
                case Int64s:
                {
                    int n = Count(b, ref at, 8);
                    var list = new List<object>(n);
                    for (int i = 0; i < n; i++) { list.Add((double)BitConverter.ToInt64(b, at)); at += 8; }
                    return list;
                }
                case Float32s:
                {
                    int n = Count(b, ref at, 4);
                    var list = new List<object>(n);
                    for (int i = 0; i < n; i++) list.Add((double)F32(b, ref at));
                    return list;
                }
                case Float64s:
                {
                    int n = Count(b, ref at, 8);
                    var list = new List<object>(n);
                    for (int i = 0; i < n; i++) list.Add(Real(b, ref at, true));
                    return list;
                }
                case Strings:
                {
                    int n = Count(b, ref at, 4);
                    var list = new List<object>(n);
                    for (int i = 0; i < n; i++) list.Add(Text(b, ref at, true));
                    return list;
                }
                case Vector3s:
                {
                    int n = Count(b, ref at, 12);
                    var list = new List<object>(n);
                    for (int i = 0; i < n; i++) list.Add(new V3(F32(b, ref at), F32(b, ref at), F32(b, ref at)));
                    return list;
                }
                default:
                    throw new FormatException("a kind of value this game does not send: " + type);
            }
        }
    }
}
