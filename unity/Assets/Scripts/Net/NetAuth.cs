using System;
using System.Security.Cryptography;
using System.Text;

namespace Jade.Net
{
    /// <summary>
    /// The account login of the game server (pc/scripts/net/auth.gd), from
    /// the client's side. The password itself is never sent: an account is
    /// made with a verifier derived from it, and a login answers the server's
    /// fresh challenge with a proof made from that verifier.
    /// </summary>
    public static class NetAuth
    {
        const int Iterations = 20000;

        public static string Hex(byte[] b)
        {
            var sb = new StringBuilder(b.Length * 2);
            foreach (byte x in b) sb.Append(x.ToString("x2"));
            return sb.ToString();
        }

        public static byte[] Unhex(string s)
        {
            if (s.Length % 2 != 0) return new byte[0];
            var b = new byte[s.Length / 2];
            for (int i = 0; i < b.Length; i++)
                if (!byte.TryParse(s.Substring(i * 2, 2), System.Globalization.NumberStyles.HexNumber, null, out b[i])) return new byte[0];
            return b;
        }

        /// <summary>What the server keeps instead of the password: SHA-256 many times over the salt, the account and the password.</summary>
        public static string Verifier(string user, string password, string salt)
        {
            using (var sha = SHA256.Create())
            {
                byte[] h = sha.ComputeHash(Encoding.UTF8.GetBytes("jc-server:" + salt + ":" + user + ":" + password));
                byte[] s = Encoding.UTF8.GetBytes(salt);
                var both = new byte[h.Length + s.Length];
                Buffer.BlockCopy(s, 0, both, h.Length, s.Length);
                for (int i = 0; i < Iterations; i++)
                {
                    Buffer.BlockCopy(h, 0, both, 0, h.Length);
                    h = sha.ComputeHash(both);
                }
                Array.Clear(both, 0, both.Length);
                return Hex(h);
            }
        }

        /// <summary>The answer to one login challenge.</summary>
        public static string Proof(string verifierHex, string nonceHex)
        {
            using (var mac = new HMACSHA256(Unhex(verifierHex)))
                return Hex(mac.ComputeHash(Unhex(nonceHex)));
        }
    }
}
