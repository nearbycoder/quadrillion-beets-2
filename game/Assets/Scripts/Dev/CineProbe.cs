using System.Collections;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.UIElements;

namespace Beets
{
    /// <summary>
    /// Lane Y: watch a cutscene or a transition frame by frame. The AutoTest command "seq name seconds [every] [audio]"
    /// plays that much game time at a steady 30 frames a second (and no faster than real time, so the interface's
    /// own transitions keep their pace), draws every frame, logs the camera, the fades and the music each frame to
    /// name.csv, saves every Nth frame (with the interface laid over it) as name/NNNN.jpg, and with "audio" records
    /// what the game sounds like to name.wav. Does nothing unless asked.
    /// </summary>
    [DefaultExecutionOrder(400)]
    public class CineProbe : MonoBehaviour
    {
        string dir, label;
        int every = 3, frames, f;
        float real0;
        bool rec;
        RenderTexture small, smallUi, ui;
        Texture2D a, b;
        StringBuilder csv;
        System.Collections.Generic.List<float> wav;
        VisualElement fade, flash, bar;
        System.Reflection.FieldInfo ambF;
        public bool On => frames > 0;

        public static IEnumerator Seq(AutoTest t, string[] a, string outDir)
        {
            var p = t.GetComponent<CineProbe>() ?? t.gameObject.AddComponent<CineProbe>();
            p.Begin(a, outDir);
            while (p.On) yield return null;
        }
        void Begin(string[] arg, string outDir)
        {
            float F(int i) => float.Parse(arg[i], CultureInfo.InvariantCulture);
            label = arg[1];
            frames = Mathf.RoundToInt(F(2) * 30);
            every = arg.Length > 3 ? (int)F(3) : 3;
            rec = arg.Length > 4 && arg[4] == "audio";
            dir = Path.Combine(outDir, label);
            Directory.CreateDirectory(dir);
            f = 0;
            csv = new StringBuilder("f,t,real,x,y,z,fx,fy,fz,ux,uy,uz,fov,near,shotW,cine,busy,frozen,fade,flash,bars,px,py,pz,zone,speak,amb,music\n");
            if (!small)
            {
                small = new RenderTexture(960, 540, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
                smallUi = new RenderTexture(960, 540, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
                this.a = new Texture2D(960, 540, TextureFormat.RGBA32, false);
                b = new Texture2D(960, 540, TextureFormat.RGBA32, false);
            }
            foreach (var d in FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
                if (d.panelSettings.targetTexture)
                    ui = d.panelSettings.targetTexture;
            fade = Hud.I.Root.Q("fade");
            flash = Hud.I.Root.Q("flash");
            bar = Hud.I.Root.Q("barT");
            ambF = typeof(Sfx).GetField("amb", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            Time.captureDeltaTime = 1 / 30f;
            real0 = Time.realtimeSinceStartup;
            if (rec)
            {
                wav = new System.Collections.Generic.List<float>();
                if (!AudioRenderer.Start()) rec = false;
                AudioListener.volume = Sfx.Master = .8f;
            }
            Debug.Log($"BEETS seq {label} start {frames} frames");
        }
        static string N(float v) => v.ToString("0.####", CultureInfo.InvariantCulture);
        void LateUpdate()
        {
            if (frames <= 0) return;
            var G = Game.I;
            var cam = Camera.main;
            if (!Application.isBatchMode) { } // a window draws by itself
            else cam.Render();
            var c = cam.transform;
            Vector3 p = c.position, fw = c.forward, up = c.up, pp = G.Player.transform.position;
            var sfx = FindFirstObjectByType<Sfx>();
            var amb = sfx && ambF != null ? ambF.GetValue(sfx) as AudioSource : null;
            csv.Append(f).Append(',').Append(N(Time.time)).Append(',').Append(N(Time.realtimeSinceStartup - real0)).Append(',')
               .Append(N(p.x)).Append(',').Append(N(p.y)).Append(',').Append(N(p.z)).Append(',')
               .Append(N(fw.x)).Append(',').Append(N(fw.y)).Append(',').Append(N(fw.z)).Append(',')
               .Append(N(up.x)).Append(',').Append(N(up.y)).Append(',').Append(N(up.z)).Append(',')
               .Append(N(cam.fieldOfView)).Append(',').Append(N(cam.nearClipPlane)).Append(',').Append(N(G.Player.ShotW)).Append(',')
               .Append(Cine.Playing ? 1 : 0).Append(',').Append(Scenes.Busy ? 1 : 0).Append(',').Append(G.Player.Frozen ? 1 : 0).Append(',')
               .Append(N(fade != null ? fade.resolvedStyle.opacity : -1)).Append(',').Append(N(flash != null ? flash.resolvedStyle.opacity : -1)).Append(',')
               .Append(bar != null && bar.ClassListContains("on") ? 1 : 0).Append(',')
               .Append(N(pp.x)).Append(',').Append(N(pp.y)).Append(',').Append(N(pp.z)).Append(',').Append(G.Zone).Append(',')
               .Append(Voice.Speaking ? 1 : 0).Append(',')
               .Append(amb ? (amb.clip ? amb.clip.name : "-") + ":" + N(amb.volume) : "-").Append(',')
               .Append(Sfx.Playing).Append('\n');
            if (f % every == 0 && Application.isBatchMode) Save();
            if (rec)
            {
                var buf = new Unity.Collections.NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * 2, Unity.Collections.Allocator.Temp);
                AudioRenderer.Render(buf);
                wav.AddRange(buf);
                buf.Dispose();
            }
            f++;
            // no faster than real time, so that waits and transitions timed on the real clock keep their length
            float due = real0 + f / 30f, now = Time.realtimeSinceStartup;
            if (due > now) System.Threading.Thread.Sleep(Mathf.CeilToInt((due - now) * 1000));
            if (--frames > 0) return;
            Time.captureDeltaTime = 0;
            File.WriteAllText(Path.Combine(dir, "..", label + ".csv"), csv.ToString());
            if (rec)
            {
                AudioRenderer.Stop();
                AudioListener.volume = Sfx.Master = 0;
                Wav(Path.Combine(dir, "..", label + ".wav"));
            }
            Debug.Log($"BEETS seq {label} done {f} frames in {Time.realtimeSinceStartup - real0:0.0}s");
        }
        void Save()
        {
            var rt = Camera.main.targetTexture;
            if (!rt) return;
            Graphics.Blit(rt, small);
            var o = RenderTexture.active;
            RenderTexture.active = small;
            a.ReadPixels(new Rect(0, 0, 960, 540), 0, 0);
            var pa = a.GetPixels32();
            if (ui)
            {
                Graphics.Blit(ui, smallUi);
                RenderTexture.active = smallUi;
                b.ReadPixels(new Rect(0, 0, 960, 540), 0, 0);
                var q = b.GetPixels32();
                for (int i = 0; i < pa.Length; i++)
                {
                    int k = 255 - q[i].a;
                    pa[i] = new Color32((byte)Mathf.Min(255, q[i].r + pa[i].r * k / 255), (byte)Mathf.Min(255, q[i].g + pa[i].g * k / 255),
                                        (byte)Mathf.Min(255, q[i].b + pa[i].b * k / 255), 255);
                }
            }
            RenderTexture.active = o;
            a.SetPixels32(pa);
            File.WriteAllBytes(Path.Combine(dir, f.ToString("0000") + ".jpg"), a.EncodeToJPG(82));
        }
        /// <summary>"yz ..." set-ups for the harness: "yz gate Z" (key given, standing on the near side, unlock it), "yz rail A B"
        /// (ride from station A to B), "yz lift" (the mine lift down, repaired), "yz talk id" (in front of them, talk),
        /// "yz face x y z" (look at a point).</summary>
        public static void Cmd(string[] a)
        {
            var G = Game.I;
            var P = G.Player;
            float F(int i) => float.Parse(a[i], CultureInfo.InvariantCulture);
            Vector3 Flat(Vector3 v) { v.y = 0; return v.normalized; }
            switch (a[1])
            {
            case "gate":
            {
                int z = (int)F(2);
                var g = System.Linq.Enumerable.First(FindObjectsByType<Gate>(FindObjectsSortMode.None), x => x.zone == z);
                G.GiveKey(z);
                Vector3 gp = g.transform.position, d = Flat(-gp);
                if (z == 0) d = -d; // the Allotments gate is opened from inside the Allotments
                var at = G.W.OnGround(gp.x + d.x * 3, gp.z + d.z * 3);
                P.Place(at, Quaternion.LookRotation(-d).eulerAngles.y);
                P.LookAt(gp + Vector3.up * 1);
                g.Use();
                break;
            }
            case "rail":
            {
                Station s0 = null, s1 = null;
                foreach (var s in Station.All)
                {
                    if (s.id == (int)F(2)) s0 = s;
                    if (s.id == (int)F(3)) s1 = s;
                }
                P.Place(s0.Stand, s0.transform.eulerAngles.y + 180);
                s0.Ride(s1);
                break;
            }
            case "lift":
            {
                var e = System.Linq.Enumerable.First(FindObjectsByType<Elevator>(FindObjectsSortMode.None), x => x.to == (a.Length > 2 ? a[2] : "cave"));
                G.Flags.Add(e.uid); // repaired
                Vector3 ep = e.transform.position, f = e.transform.forward;
                P.Place(G.W.OnGround(ep.x + f.x * 3, ep.z + f.z * 3), Quaternion.LookRotation(-f).eulerAngles.y);
                P.LookAt(ep + Vector3.up * 1.4f);
                e.Use();
                break;
            }
            case "talk":
            {
                var n = Npc.All.Find(x => x.id == a[2]);
                if (!n) break;
                Vector3 np = n.transform.position, d = n.transform.forward;
                P.Place(G.W.OnGround(np.x + d.x * 2.4f, np.z + d.z * 2.4f), Quaternion.LookRotation(-d).eulerAngles.y);
                P.LookAt(n.Head);
                Scenes.Converse(n);
                break;
            }
            case "stone": // a Mandrake into stone N, as a player would
            {
                var st = System.Linq.Enumerable.First(FindObjectsByType<StandingStone>(FindObjectsSortMode.None), x => x.id == (int)F(2));
                G.Held.Add(-1);
                Vector3 sp = st.transform.position, d = Flat(-sp);
                P.Place(G.W.OnGround(sp.x + d.x * 2.6f, sp.z + d.z * 2.6f), Quaternion.LookRotation(-d).eulerAngles.y);
                P.LookAt(sp + Vector3.up * 1.2f);
                st.Use();
                break;
            }
            case "lever": // in front of the big lever, and pull it
            {
                var l = FindFirstObjectByType<BigLever>();
                Vector3 lp = l.transform.position, d = Flat(l.transform.forward);
                P.Place(G.W.OnGround(lp.x + d.x * 2.2f, lp.z + d.z * 2.2f), Quaternion.LookRotation(-d).eulerAngles.y);
                P.LookAt(lp + Vector3.up * 1);
                Scenes.Ending(l);
                break;
            }
            case "near": // in front of someone, looking at them, ready to talk ("story talk id" next)
            {
                var n = Npc.All.Find(x => x.id == a[2]);
                if (!n) break;
                Vector3 np = n.transform.position, d = Flat(n.transform.forward);
                P.Place(G.W.OnGround(np.x + d.x * 2.4f, np.z + d.z * 2.4f), Quaternion.LookRotation(-d).eulerAngles.y);
                P.LookAt(n.Head);
                break;
            }
            case "face":
                P.LookAt(new Vector3(F(2), F(3), F(4)));
                break;
            }
        }
        void Wav(string file)
        {
            using var w = new BinaryWriter(File.Create(file));
            int rate = AudioSettings.outputSampleRate, n = wav.Count * 2;
            w.Write("RIFF".ToCharArray());
            w.Write(36 + n);
            w.Write("WAVEfmt ".ToCharArray());
            w.Write(16);
            w.Write((short)1);
            w.Write((short)2);
            w.Write(rate);
            w.Write(rate * 4);
            w.Write((short)4);
            w.Write((short)16);
            w.Write("data".ToCharArray());
            w.Write(n);
            foreach (float v in wav) w.Write((short)(Mathf.Clamp(v, -1, 1) * 32767));
        }
    }
}
