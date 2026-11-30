using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Granada.Util
{
    /// <summary>
    /// Minimal, allocation-conscious JSON reader. Unity's JsonUtility cannot deserialise
    /// nested arrays such as [[x,z],[x,z]], which the Granada map data is full of, so the
    /// project ships its own parser instead of reshaping the data.
    /// </summary>
    public class JsonValue
    {
        public enum Kind { Null, Bool, Number, String, Array, Object }

        public Kind Type = Kind.Null;
        public bool Bool;
        public double Number;
        public string Str;
        public List<JsonValue> Array;
        public Dictionary<string, JsonValue> Object;

        public static JsonValue Parse(string text)
        {
            int i = 0;
            JsonValue v = ParseValue(text, ref i);
            return v;
        }

        public JsonValue this[string key]
        {
            get
            {
                JsonValue v;
                if (Object != null && Object.TryGetValue(key, out v)) return v;
                return null;
            }
        }

        public JsonValue this[int index]
        {
            get
            {
                if (Array != null && index >= 0 && index < Array.Count) return Array[index];
                return null;
            }
        }

        public int Count { get { return Array != null ? Array.Count : 0; } }
        public bool Has(string key) { return Object != null && Object.ContainsKey(key); }

        public float AsFloat(float fallback = 0f)
        {
            return Type == Kind.Number ? (float)Number : fallback;
        }

        public int AsInt(int fallback = 0)
        {
            return Type == Kind.Number ? (int)Math.Round(Number) : fallback;
        }

        public string AsString(string fallback = "")
        {
            return Type == Kind.String ? Str : fallback;
        }

        // ---------------------------------------------------------------- parsing

        static void SkipWhitespace(string s, ref int i)
        {
            while (i < s.Length)
            {
                char c = s[i];
                if (c == ' ' || c == '\t' || c == '\n' || c == '\r') i++;
                else break;
            }
        }

        static JsonValue ParseValue(string s, ref int i)
        {
            SkipWhitespace(s, ref i);
            if (i >= s.Length) return new JsonValue();

            char c = s[i];
            if (c == '{') return ParseObject(s, ref i);
            if (c == '[') return ParseArray(s, ref i);
            if (c == '"') return new JsonValue { Type = Kind.String, Str = ParseString(s, ref i) };
            if (c == 't') { i += 4; return new JsonValue { Type = Kind.Bool, Bool = true }; }
            if (c == 'f') { i += 5; return new JsonValue { Type = Kind.Bool, Bool = false }; }
            if (c == 'n') { i += 4; return new JsonValue(); }
            return ParseNumber(s, ref i);
        }

        static JsonValue ParseObject(string s, ref int i)
        {
            var v = new JsonValue { Type = Kind.Object, Object = new Dictionary<string, JsonValue>() };
            i++; // '{'
            SkipWhitespace(s, ref i);
            if (i < s.Length && s[i] == '}') { i++; return v; }
            while (i < s.Length)
            {
                SkipWhitespace(s, ref i);
                string key = ParseString(s, ref i);
                SkipWhitespace(s, ref i);
                if (i < s.Length && s[i] == ':') i++;
                v.Object[key] = ParseValue(s, ref i);
                SkipWhitespace(s, ref i);
                if (i < s.Length && s[i] == ',') { i++; continue; }
                if (i < s.Length && s[i] == '}') { i++; break; }
                break;
            }
            return v;
        }

        static JsonValue ParseArray(string s, ref int i)
        {
            var v = new JsonValue { Type = Kind.Array, Array = new List<JsonValue>() };
            i++; // '['
            SkipWhitespace(s, ref i);
            if (i < s.Length && s[i] == ']') { i++; return v; }
            while (i < s.Length)
            {
                v.Array.Add(ParseValue(s, ref i));
                SkipWhitespace(s, ref i);
                if (i < s.Length && s[i] == ',') { i++; continue; }
                if (i < s.Length && s[i] == ']') { i++; break; }
                break;
            }
            return v;
        }

        static string ParseString(string s, ref int i)
        {
            if (i >= s.Length || s[i] != '"') return string.Empty;
            i++;
            var sb = new StringBuilder();
            while (i < s.Length)
            {
                char c = s[i++];
                if (c == '"') break;
                if (c == '\\' && i < s.Length)
                {
                    char e = s[i++];
                    switch (e)
                    {
                        case 'n': sb.Append('\n'); break;
                        case 't': sb.Append('\t'); break;
                        case 'r': sb.Append('\r'); break;
                        case 'b': sb.Append('\b'); break;
                        case 'f': sb.Append('\f'); break;
                        case 'u':
                            if (i + 4 <= s.Length)
                            {
                                int code = Convert.ToInt32(s.Substring(i, 4), 16);
                                sb.Append((char)code);
                                i += 4;
                            }
                            break;
                        default: sb.Append(e); break;
                    }
                }
                else sb.Append(c);
            }
            return sb.ToString();
        }

        static JsonValue ParseNumber(string s, ref int i)
        {
            int start = i;
            while (i < s.Length)
            {
                char c = s[i];
                if (char.IsDigit(c) || c == '-' || c == '+' || c == '.' || c == 'e' || c == 'E') i++;
                else break;
            }
            double d;
            double.TryParse(s.Substring(start, i - start), NumberStyles.Float,
                            CultureInfo.InvariantCulture, out d);
            return new JsonValue { Type = Kind.Number, Number = d };
        }
    }
}
