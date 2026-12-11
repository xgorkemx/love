using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;

namespace Jade.Net
{
    /// <summary>
    /// A small client for the ENet 1.3 protocol (the transport of Godot's
    /// ENetMultiplayerPeer), written for this game: one connection to one
    /// server, reliable packets in order (acknowledged, sent again when lost,
    /// fragments put together), unreliable packets newest-first (fragments
    /// too), pings, and a clean goodbye. No compression, no checksum (Godot
    /// uses neither by default). Nothing here knows about the game.
    /// </summary>
    public sealed class EnetClient : IDisposable
    {
        public enum Status { Idle, Connecting, Connected, Closed }

        const int Mtu = 1400;
        const ushort NoPeer = 0xFFF;
        const byte CmdAck = 1, CmdConnect = 2, CmdVerify = 3, CmdDisconnect = 4, CmdPing = 5, CmdReliable = 6, CmdUnreliable = 7,
            CmdFragment = 8, CmdUnsequenced = 9, CmdBandwidth = 10, CmdThrottle = 11, CmdUnreliableFragment = 12;
        const byte FlagAck = 0x80, FlagUnsequenced = 0x40, PeerChannel = 0xFF;
        static readonly int[] CommandSize = { 0, 8, 48, 44, 8, 4, 6, 8, 24, 8, 12, 16, 24 };

        public Status State { get; private set; } = Status.Idle;
        public string Why { get; private set; } = "";          // why the connection is closed
        public int RoundTripMs { get; private set; } = 500;
        public long BytesIn { get; private set; }
        public long BytesOut { get; private set; }
        public int Resent { get; private set; }

        class Group
        {
            public byte[] Data;
            public bool[] Have;
            public int Count, Got;
        }
        class Incoming
        {
            public byte[] Data;          // a whole packet, or null while a group is filling
            public Group Parts;
        }
        class Channel
        {
            public ushort OutReliable, OutUnreliable, InReliable, InUnreliable, InUnreliableOf;
            public readonly Dictionary<ushort, Incoming> Waiting = new Dictionary<ushort, Incoming>();
            public readonly Dictionary<ushort, Group> Loose = new Dictionary<ushort, Group>();
        }
        class Sent
        {
            public byte Channel;
            public ushort Seq;
            public byte[] Command;
            public long At, First;
            public int Wait, Tries;
        }

        Socket sock;
        EndPoint remote;
        readonly Stopwatch clock = Stopwatch.StartNew();
        Channel[] channels = new Channel[0];
        ushort peerOutReliable, outPeerId = NoPeer;
        byte outSession = 0xFF;
        uint connectId;
        long lastSend, lastReceive, connectAt;
        readonly List<Sent> unacked = new List<Sent>();
        readonly List<byte[]> outbox = new List<byte[]>();
        readonly Queue<KeyValuePair<int, byte[]>> inbox = new Queue<KeyValuePair<int, byte[]>>();
        readonly byte[] buffer = new byte[4096];
        static readonly Random random = new Random();

        long Now => clock.ElapsedMilliseconds;

        /// <summary>Start connecting; `data` is what Godot reads as the peer's id (a number above 1).</summary>
        public void Connect(string host, int port, int channelCount, uint data)
        {
            Close("");
            IPAddress ip;
            if (!IPAddress.TryParse(host, out ip))
            {
                ip = null;
                foreach (var a in Dns.GetHostAddresses(host))
                    if (a.AddressFamily == AddressFamily.InterNetwork) { ip = a; break; }
                if (ip == null) throw new SocketException((int)SocketError.HostNotFound);
            }
            remote = new IPEndPoint(ip, port);
            sock = new Socket(ip.AddressFamily, SocketType.Dgram, ProtocolType.Udp) { Blocking = false };
            sock.Bind(new IPEndPoint(ip.AddressFamily == AddressFamily.InterNetworkV6 ? IPAddress.IPv6Any : IPAddress.Any, 0));
            channels = new Channel[channelCount];
            for (int i = 0; i < channelCount; i++) channels[i] = new Channel();
            peerOutReliable = 0;
            outPeerId = NoPeer;
            outSession = 0xFF;
            unacked.Clear();
            outbox.Clear();
            inbox.Clear();
            connectId = (uint)random.Next(1, int.MaxValue);
            State = Status.Connecting;
            Why = "";
            connectAt = lastReceive = Now;
            var c = new byte[48];
            c[0] = CmdConnect | FlagAck;
            c[1] = PeerChannel;
            Put16(c, 2, ++peerOutReliable);
            Put16(c, 4, 0);                      // our own number for this peer
            c[6] = 0xFF;                         // session ids: none yet
            c[7] = 0xFF;
            Put32(c, 8, Mtu);
            Put32(c, 12, 65536);                 // window size
            Put32(c, 16, (uint)channelCount);
            Put32(c, 20, 0);                     // bandwidth in / out: unlimited
            Put32(c, 24, 0);
            Put32(c, 28, 5000);                  // throttle interval, acceleration, deceleration
            Put32(c, 32, 2);
            Put32(c, 36, 2);
            Put32(c, 40, connectId);
            Put32(c, 44, data);
            Reliable(PeerChannel, peerOutReliable, c);
            Flush();
        }

        /// <summary>Send a packet. Reliable ones arrive, in order; unreliable ones may be lost, and old ones are dropped.</summary>
        public void Send(int channel, byte[] data, bool reliable)
        {
            if (State != Status.Connected || channel < 0 || channel >= channels.Length) return;
            var ch = channels[channel];
            if (reliable)
            {
                const int room = Mtu - 4 - 24;
                if (data.Length <= Mtu - 4 - 6)
                {
                    var c = new byte[6 + data.Length];
                    c[0] = CmdReliable | FlagAck;
                    c[1] = (byte)channel;
                    Put16(c, 2, ++ch.OutReliable);
                    Put16(c, 4, (ushort)data.Length);
                    Buffer.BlockCopy(data, 0, c, 6, data.Length);
                    ch.OutUnreliable = 0;
                    Reliable((byte)channel, ch.OutReliable, c);
                    return;
                }
                // too long for one datagram: in pieces, each acknowledged on its own
                int count = (data.Length + room - 1) / room;
                ushort start = (ushort)(ch.OutReliable + 1);
                for (int i = 0; i < count; i++)
                {
                    int off = i * room, len = Math.Min(room, data.Length - off);
                    var c = new byte[24 + len];
                    c[0] = CmdFragment | FlagAck;
                    c[1] = (byte)channel;
                    Put16(c, 2, ++ch.OutReliable);
                    Put16(c, 4, start);
                    Put16(c, 6, (ushort)len);
                    Put32(c, 8, (uint)count);
                    Put32(c, 12, (uint)i);
                    Put32(c, 16, (uint)data.Length);
                    Put32(c, 20, (uint)off);
                    Buffer.BlockCopy(data, off, c, 24, len);
                    Reliable((byte)channel, ch.OutReliable, c);
                }
                ch.OutUnreliable = 0;
                return;
            }
            if (data.Length > Mtu - 4 - 8) return;      // an unreliable packet of this game never is
            var u = new byte[8 + data.Length];
            u[0] = CmdUnreliable;
            u[1] = (byte)channel;
            Put16(u, 2, ch.OutReliable);
            Put16(u, 4, ++ch.OutUnreliable);
            Put16(u, 6, (ushort)data.Length);
            Buffer.BlockCopy(data, 0, u, 8, data.Length);
            outbox.Add(u);
        }

        void Reliable(byte channel, ushort seq, byte[] command)
        {
            unacked.Add(new Sent { Channel = channel, Seq = seq, Command = command, At = Now, First = Now, Wait = Math.Max(200, RoundTripMs * 3), Tries = 1 });
            outbox.Add(command);
        }

        /// <summary>The next packet that arrived, or false.</summary>
        public bool TryReceive(out int channel, out byte[] data)
        {
            if (inbox.Count == 0)
            {
                channel = 0;
                data = null;
                return false;
            }
            var kv = inbox.Dequeue();
            channel = kv.Key;
            data = kv.Value;
            return true;
        }

        /// <summary>Read what came, answer it, send again what was lost, and send what is waiting. Call it every frame.</summary>
        /// <summary>For finding faults: told of every packet sent again.</summary>
        public static Action<string> Trace;

        public void Service()
        {
            if (State == Status.Idle || State == Status.Closed || sock == null) return;
            try
            {
                while (sock.Available > 0)
                {
                    EndPoint from = new IPEndPoint(IPAddress.Any, 0);
                    int n = sock.ReceiveFrom(buffer, ref from);
                    if (n < 4 || !from.Equals(remote)) continue;
                    BytesIn += n;
                    lastReceive = Now;
                    Datagram(buffer, n);
                    if (State == Status.Closed) return;
                }
            }
            catch (SocketException e)
            {
                // "connection reset" on UDP: the port is closed, nobody is listening
                if (e.SocketErrorCode == SocketError.ConnectionReset || e.SocketErrorCode == SocketError.ConnectionRefused)
                {
                    Close("The server is not answering (nothing is listening there).");
                    return;
                }
                if (e.SocketErrorCode != SocketError.WouldBlock) { Close("Network error: " + e.SocketErrorCode); return; }
            }
            long now = Now;
            if (State == Status.Connecting && now - connectAt > 8000) { Close("The server did not answer."); return; }
            if (State == Status.Connected && now - lastReceive > 30000) { Close("The connection to the server was lost."); return; }
            foreach (var s in unacked)
            {
                if (now - s.At < s.Wait) continue;
                if (s.Tries >= 14 || now - s.First > 30000) { Close("The connection to the server was lost."); return; }
                s.At = now;
                s.Wait = Math.Min(s.Wait * 2, 4000);
                s.Tries++;
                Resent++;
                Trace?.Invoke("resend #" + s.Tries + " command " + (s.Command[0] & 15) + " channel " + s.Channel + " seq " + s.Seq + " size " + s.Command.Length + " waited " + (now - s.First) + " ms");
                outbox.Add(s.Command);
            }
            if (State == Status.Connected && now - lastSend > 500 && outbox.Count == 0)
            {
                var p = new byte[4];
                p[0] = CmdPing | FlagAck;
                p[1] = PeerChannel;
                Put16(p, 2, ++peerOutReliable);
                Reliable(PeerChannel, peerOutReliable, p);
            }
            Flush();
        }

        /// <summary>Say goodbye and close.</summary>
        public void Disconnect()
        {
            if (State == Status.Connected && sock != null)
            {
                var d = new byte[8];
                d[0] = CmdDisconnect | FlagUnsequenced;
                d[1] = PeerChannel;
                Put16(d, 2, peerOutReliable);
                outbox.Add(d);
                try { Flush(); } catch (SocketException) { }
            }
            Close("");
        }

        public void Dispose() => Disconnect();

        void Close(string why)
        {
            if (sock != null)
            {
                try { sock.Close(); } catch (SocketException) { }
                sock = null;
            }
            if (State != Status.Idle) State = Status.Closed;
            if (why != "") Why = why;
        }

        // ------------------------------------------------------------ out

        void Flush()
        {
            if (sock == null || outbox.Count == 0) return;
            var d = new byte[Mtu];
            int at = 0;
            for (int i = 0; i < outbox.Count; i++)
            {
                var c = outbox[i];
                if (at > 0 && at + c.Length > Mtu) { Transmit(d, at); at = 0; }
                if (at == 0)
                {
                    ushort id = (ushort)(outPeerId | 0x8000);
                    if (outPeerId < NoPeer) id |= (ushort)((outSession & 3) << 12);
                    Put16(d, 0, id);
                    Put16(d, 2, (ushort)Now);
                    at = 4;
                }
                Buffer.BlockCopy(c, 0, d, at, c.Length);
                at += c.Length;
            }
            if (at > 0) Transmit(d, at);
            outbox.Clear();
        }

        void Transmit(byte[] d, int n)
        {
            try
            {
                sock.SendTo(d, 0, n, SocketFlags.None, remote);
                BytesOut += n;
                lastSend = Now;
            }
            catch (SocketException e)
            {
                if (e.SocketErrorCode != SocketError.WouldBlock) Close("Network error: " + e.SocketErrorCode);
            }
        }

        // ------------------------------------------------------------ in

        void Datagram(byte[] b, int n)
        {
            ushort head = Get16(b, 0);
            if ((head & 0x4000) != 0) return;           // compressed: Godot does not, by default
            int at = 2;
            ushort sentTime = 0;
            if ((head & 0x8000) != 0)
            {
                sentTime = Get16(b, 2);
                at = 4;
            }
            while (at + 4 <= n)
            {
                int cmd = b[at] & 0x0F;
                bool wantsAck = (b[at] & FlagAck) != 0;
                byte channel = b[at + 1];
                ushort seq = Get16(b, at + 2);
                if (cmd == 0 || cmd >= CommandSize.Length || at + CommandSize[cmd] > n) return;
                int body = at;
                at += CommandSize[cmd];
                int len = 0;
                if (cmd == CmdReliable) len = Get16(b, body + 4);
                else if (cmd == CmdUnreliable || cmd == CmdUnsequenced || cmd == CmdFragment || cmd == CmdUnreliableFragment) len = Get16(b, body + 6);
                if (at + len > n) return;
                int dataAt = at;
                at += len;
                if (wantsAck)
                {
                    var a = new byte[8];
                    a[0] = CmdAck;
                    a[1] = channel;
                    Put16(a, 2, seq);
                    Put16(a, 4, seq);
                    Put16(a, 6, sentTime);
                    outbox.Add(a);
                }
                switch (cmd)
                {
                    case CmdAck:
                        Acked(channel, Get16(b, body + 4), Get16(b, body + 6));
                        break;
                    case CmdVerify:
                        if (State != Status.Connecting || Get32(b, body + 40) != connectId) break;
                        outPeerId = Get16(b, body + 4);
                        outSession = b[body + 7];
                        unacked.RemoveAll(u => u.Channel == PeerChannel && (u.Command[0] & 15) == CmdConnect);     // the verify is its answer
                        State = Status.Connected;
                        break;
                    case CmdDisconnect:
                        Flush();                            // the acknowledgement, if it asked for one
                        Close(State == Status.Connecting ? "The server refused the connection." : "The server closed the connection.");
                        return;
                    case CmdReliable:
                        if (channel < channels.Length) GotReliable(channels[channel], channel, seq, Copy(b, dataAt, len), null, 0, 0, 0, 0);
                        break;
                    case CmdFragment:
                        if (channel < channels.Length)
                            GotReliable(channels[channel], channel, Get16(b, body + 4), null, Copy(b, dataAt, len), (int)Get32(b, body + 8), (int)Get32(b, body + 12), (int)Get32(b, body + 16), (int)Get32(b, body + 20));
                        break;
                    case CmdUnreliable:
                        if (channel < channels.Length && Newer(channels[channel], seq, Get16(b, body + 4))) inbox.Enqueue(new KeyValuePair<int, byte[]>(channel, Copy(b, dataAt, len)));
                        break;
                    case CmdUnsequenced:
                        if (channel < channels.Length) inbox.Enqueue(new KeyValuePair<int, byte[]>(channel, Copy(b, dataAt, len)));
                        break;
                    case CmdUnreliableFragment:
                        if (channel < channels.Length)
                            GotLoose(channels[channel], channel, seq, Get16(b, body + 4), Copy(b, dataAt, len), (int)Get32(b, body + 8), (int)Get32(b, body + 12), (int)Get32(b, body + 16), (int)Get32(b, body + 20));
                        break;
                }
            }
        }

        void Acked(byte channel, ushort seq, ushort sentTime)
        {
            for (int i = 0; i < unacked.Count; i++)
            {
                if (unacked[i].Channel != channel || unacked[i].Seq != seq) continue;
                if (unacked[i].Tries == 1)
                {
                    int rtt = (ushort)((ushort)Now - sentTime);
                    if (rtt < 10000) RoundTripMs = Math.Max(1, (RoundTripMs * 3 + rtt) / 4);
                }
                unacked.RemoveAt(i);
                return;
            }
        }

        static bool Behind(ushort seq, ushort than) => seq == than || (ushort)(seq - than) >= 0x8000;

        /// <summary>A reliable packet, or one piece of one (`start` is then where its pieces begin).</summary>
        void GotReliable(Channel ch, int channel, ushort start, byte[] whole, byte[] piece, int count, int number, int total, int offset)
        {
            if (Behind(start, ch.InReliable)) return;           // seen before (our acknowledgement was lost)
            if (whole != null)
            {
                if (!ch.Waiting.ContainsKey(start)) ch.Waiting[start] = new Incoming { Data = whole };
            }
            else
            {
                if (count <= 0 || count > 4096 || number < 0 || number >= count || total <= 0 || total > 16 * 1024 * 1024 || offset < 0 || offset + piece.Length > total) return;
                if (!ch.Waiting.TryGetValue(start, out var inc))
                {
                    inc = new Incoming { Parts = new Group { Data = new byte[total], Have = new bool[count], Count = count } };
                    ch.Waiting[start] = inc;
                }
                var g = inc.Parts;
                if (g == null || g.Count != count || g.Data.Length != total) return;
                if (!g.Have[number])
                {
                    g.Have[number] = true;
                    g.Got++;
                    Buffer.BlockCopy(piece, 0, g.Data, offset, piece.Length);
                }
            }
            // hand on what is next in line
            while (ch.Waiting.TryGetValue((ushort)(ch.InReliable + 1), out var next))
            {
                if (next.Parts != null && next.Parts.Got < next.Parts.Count) break;
                ch.Waiting.Remove((ushort)(ch.InReliable + 1));
                ch.InReliable += (ushort)(next.Parts != null ? next.Parts.Count : 1);
                inbox.Enqueue(new KeyValuePair<int, byte[]>(channel, next.Parts != null ? next.Parts.Data : next.Data));
            }
        }

        /// <summary>Is this unreliable packet newer than the last one handed on? (Older ones are dropped.)</summary>
        bool Newer(Channel ch, ushort reliableSeq, ushort unreliableSeq)
        {
            if (reliableSeq == ch.InUnreliableOf && Behind(unreliableSeq, ch.InUnreliable)) return false;
            if (reliableSeq != ch.InUnreliableOf && Behind(reliableSeq, ch.InUnreliableOf)) return false;
            ch.InUnreliableOf = reliableSeq;
            ch.InUnreliable = unreliableSeq;
            return true;
        }

        void GotLoose(Channel ch, int channel, ushort reliableSeq, ushort start, byte[] piece, int count, int number, int total, int offset)
        {
            if (count <= 0 || count > 4096 || number < 0 || number >= count || total <= 0 || total > 16 * 1024 * 1024 || offset < 0 || offset + piece.Length > total) return;
            if (reliableSeq == ch.InUnreliableOf && Behind(start, ch.InUnreliable)) return;
            if (!ch.Loose.TryGetValue(start, out var g) || g.Count != count || g.Data.Length != total)
            {
                if (ch.Loose.Count > 8) ch.Loose.Clear();       // pieces of packets that never became whole
                g = new Group { Data = new byte[total], Have = new bool[count], Count = count };
                ch.Loose[start] = g;
            }
            if (g.Have[number]) return;
            g.Have[number] = true;
            g.Got++;
            Buffer.BlockCopy(piece, 0, g.Data, offset, piece.Length);
            if (g.Got < g.Count) return;
            ch.Loose.Remove(start);
            if (Newer(ch, reliableSeq, start)) inbox.Enqueue(new KeyValuePair<int, byte[]>(channel, g.Data));
        }

        static byte[] Copy(byte[] b, int at, int n)
        {
            var o = new byte[n];
            Buffer.BlockCopy(b, at, o, 0, n);
            return o;
        }

        static void Put16(byte[] b, int at, ushort v) { b[at] = (byte)(v >> 8); b[at + 1] = (byte)v; }
        static void Put32(byte[] b, int at, uint v) { b[at] = (byte)(v >> 24); b[at + 1] = (byte)(v >> 16); b[at + 2] = (byte)(v >> 8); b[at + 3] = (byte)v; }
        static ushort Get16(byte[] b, int at) => (ushort)((b[at] << 8) | b[at + 1]);
        static uint Get32(byte[] b, int at) => ((uint)b[at] << 24) | ((uint)b[at + 1] << 16) | ((uint)b[at + 2] << 8) | b[at + 3];
    }
}
