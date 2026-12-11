using System;
using System.Collections.Generic;

namespace Jade.Net
{
    /// <summary>
    /// The game's packets over the connection (pc/scripts/net/net_proto.gd):
    /// each one a dictionary {"t": kind, ...} in Godot's binary form, sent
    /// reliably (what changes the game) or unreliably (positions).
    /// </summary>
    public sealed class NetClient : IDisposable
    {
        public const int DefaultPort = 24600, Version = 1;
        const int ReliableChannel = 0, LooseChannel = 2;      // Godot: channel 0 reliable, "transfer channel 1" = ENet channel 2
        readonly EnetClient enet = new EnetClient();
        static readonly Random random = new Random();

        public EnetClient.Status State => enet.State;
        public bool Connected => enet.State == EnetClient.Status.Connected;
        public string Why => enet.Why;
        public int RoundTripMs => enet.RoundTripMs;
        public long BytesIn => enet.BytesIn;
        public long BytesOut => enet.BytesOut;
        public int Resent => enet.Resent;
        public int Received { get; private set; }
        public int Unreadable { get; private set; }

        public void Connect(string host, int port)
        {
            // Godot's server names each peer by the number it connects with (above 1)
            enet.Connect(host, port, 4, (uint)random.Next(2, int.MaxValue));
        }

        public void Send(Dictionary<string, object> message, bool reliable = true)
        {
            enet.Send(reliable ? ReliableChannel : LooseChannel, GodotVariant.Encode(message), reliable);
        }

        public void Send(string kind, params object[] pairs)
        {
            var m = new Dictionary<string, object> { { "t", kind } };
            for (int i = 0; i + 1 < pairs.Length; i += 2) m[(string)pairs[i]] = pairs[i + 1];
            Send(m);
        }

        /// <summary>Keep the connection going and hand over the packets that came. Call it every frame.</summary>
        public void Poll(List<Dictionary<string, object>> into)
        {
            enet.Service();
            while (enet.TryReceive(out int channel, out byte[] data))
            {
                if (GodotVariant.Decode(data) is Dictionary<string, object> m && m.TryGetValue("t", out object t) && t is string)
                {
                    Received++;
                    into.Add(m);
                }
                else Unreadable++;
            }
        }

        public void Disconnect() => enet.Disconnect();
        public void Dispose() => enet.Dispose();
    }
}
