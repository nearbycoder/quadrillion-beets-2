using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.LowLevel;
using UnityEngine.PlayerLoop;
using Debug = UnityEngine.Debug;

namespace Beets
{
    /// <summary>
    /// Lane U (round 5): how soon the game answers the hands. <c>-feel lat,move,click,menus,hud</c> next to <c>-shots</c>
    /// (a script that starts a game and then waits) runs, once the player is in play:
    /// <list type="bullet">
    /// <item>lat: mouse-look trials. A mouse delta is queued through the Input System (never the OS cursor) either just
    /// before the frame reads input ("early") or after it has drawn ("late"); logs the injection time on the host clock
    /// (mach_absolute_time, as ScreenCaptureKit stamps its frames) so a screen recorder can time the picture, the frame
    /// that turned the view, and inject -> end of that frame's CPU work. <c>-vsync N</c> sets vSyncCount (AutoTest sets 0).</item>
    /// <item>move: W pressed -> frame the player moves, ms to 50% and 90% of walking speed.</item>
    /// <item>click: Hand and Pitchfork clicks -> frame the tool leaves its pose, frame the beets move, impact vs swing peak.</item>
    /// <item>menus: main-thread ms of the frame each page opens and closes on, and the frames after.</item>
    /// <item>hud: main-thread ms per frame with the HUD script on and off, alternated.</item>
    /// </list>
    /// </summary>
    public class FeelProbe : MonoBehaviour
    {
        static string modes;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(a, "-feel");
            if (i < 0 || i + 1 >= a.Length) return;
            modes = a[i + 1];
            new GameObject("FeelProbe").AddComponent<FeelProbe>();
        }
        static string Arg(string n)
        {
            var a = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(a, n);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : null;
        }

        // ---- host clock -----------------------------------------------------------------------------
        [StructLayout(LayoutKind.Sequential)]
        struct Timebase { public uint numer, denom; }
        [DllImport("/usr/lib/libSystem.B.dylib")] static extern ulong mach_absolute_time();
        [DllImport("/usr/lib/libSystem.B.dylib")] static extern int mach_timebase_info(out Timebase tb);
        static double tick = -1;
        /// <summary>Seconds on the host clock (what CMClockGetHostTimeClock and ScreenCaptureKit use).</summary>
        static double Host()
        {
            try
            {
                if (tick < 0)
                {
                    mach_timebase_info(out var tb);
                    tick = tb.numer / (double)tb.denom * 1e-9;
                }
                return mach_absolute_time() * tick;
            }
            catch (Exception)
            {
                tick = 0;
                return Stopwatch.GetTimestamp() / (double)Stopwatch.Frequency;
            }
        }

        // ---- player loop hooks -----------------------------------------------------------------------
        struct EarlyHook { }
        struct MidHook { }
        struct LateHook { }
        static Action early, mid, late;
        static double frameStart;
        static float lastFrameMs;
        static void Hook()
        {
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            Insert(ref loop, typeof(EarlyUpdate), typeof(EarlyHook), () =>
            {
                frameStart = Host();
                early?.Invoke();
            }, true);
            Insert(ref loop, typeof(PreLateUpdate), typeof(MidHook), () => mid?.Invoke(), true);
            Insert(ref loop, typeof(PostLateUpdate), typeof(LateHook), () =>
            {
                lastFrameMs = (float)((Host() - frameStart) * 1000);
                late?.Invoke();
            }, false);
            PlayerLoop.SetPlayerLoop(loop);
        }
        static void Insert(ref PlayerLoopSystem loop, Type phase, Type me, Action f, bool first)
        {
            for (int i = 0; i < loop.subSystemList.Length; i++)
                if (loop.subSystemList[i].type == phase)
                {
                    var l = new List<PlayerLoopSystem>(loop.subSystemList[i].subSystemList);
                    var s = new PlayerLoopSystem { type = me, updateDelegate = () => f() };
                    if (first) l.Insert(0, s); else l.Add(s);
                    loop.subSystemList[i].subSystemList = l.ToArray();
                }
        }

        Game G;
        Player P;
        ToolBelt T;
        static T F<T>(object o, string field) =>
            (T)o.GetType().GetField(field, System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance |
                                           System.Reflection.BindingFlags.Static).GetValue(o);
        bool paging;

        IEnumerator Start()
        {
            G = Game.I;
            while (!G || G.InMenu || !G.Player || G.Player.Frozen || Time.realtimeSinceStartup < 8) yield return null;
            P = G.Player;
            T = P.belt;
            Hook();
            Application.runInBackground = true;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            if (Arg("-vsync") is string v)
            {
                Application.targetFrameRate = -1;
                QualitySettings.vSyncCount = int.Parse(v);
            }
            else
                Application.targetFrameRate = 120; // batch mode would run at hundreds of frames a second; pace it like a screen
            In.Bot = null;
            if (Keyboard.current == null) InputSystem.AddDevice<Keyboard>();
            if (UnityEngine.InputSystem.Mouse.current == null) InputSystem.AddDevice<UnityEngine.InputSystem.Mouse>();
            AudioSettings.GetDSPBufferSize(out int bl, out int nb);
            Debug.Log($"BEETS feel start modes {modes} old {Feel.Old} vsync {QualitySettings.vSyncCount} queue {QualitySettings.maxQueuedFrames} " +
                      $"hz {Screen.currentResolution.refreshRateRatio.value:0.#} batch {Application.isBatchMode} screen {Screen.width}x{Screen.height} " +
                      $"dsp {bl}x{nb} at {AudioSettings.outputSampleRate} Hz = {bl * nb * 1000f / Mathf.Max(1, AudioSettings.outputSampleRate):0.0} ms clock {(tick > 0 ? "mach" : "stopwatch")}");
            yield return Settle(2);
            foreach (var m in modes.Split(','))
                switch (m)
                {
                case "lat": yield return Look(); break;
                case "move": yield return Move(); break;
                case "click": yield return Click(); break;
                case "menus": yield return Pages(); break;
                case "hud": yield return HudCost(); break;
                }
            Debug.Log("BEETS feel done");
            Application.Quit();
        }
        void LateUpdate()
        {
            // the window loses focus to the desktop (that pauses a player's game): carry on
            if (P && !paging && G.Paused && Menus.I.Open) Menus.I.SendMessage("Resume");
            if (!Application.isBatchMode)
            {
                Cursor.lockState = CursorLockMode.None; // never hold on to the desktop's pointer
                Cursor.visible = true;
            }
        }
        static IEnumerator Settle(float s)
        {
            for (float t = 0; t < s; t += Time.unscaledDeltaTime) yield return null;
        }
        static void Send(Vector2 d, bool button = false) =>
            InputSystem.QueueStateEvent(UnityEngine.InputSystem.Mouse.current, new MouseState { position = new Vector2(100, 100), delta = d }.WithButton(MouseButton.Left, button));

        // ---- mouse look --------------------------------------------------------------------------------
        IEnumerator Look()
        {
            int n = int.TryParse(Arg("-trials"), out int k) ? k : 40;
            P.LookAt(P.cam.transform.position + Quaternion.Euler(0, P.Yaw, 0) * new Vector3(0, -.25f, 1)); // a little down: the field
            var lag = new List<int>[2] { new List<int>(), new List<int>() };
            var cpu = new List<float>[2] { new List<float>(), new List<float>() };
            var ft = new List<float>();
            for (int t = 0; t < n; t++)
            {
                yield return Settle(.45f + (t * 37 % 11) * .02f);
                // a player that lost focus turns its devices off (switching to IgnoreFocus later doesn't turn them back on)
                foreach (var dev in InputSystem.devices)
                    if (!dev.enabled) InputSystem.EnableDevice(dev);
                if (t < 2)
                    Debug.Log($"BEETS feel state focused {Application.isFocused} paused {G.Paused} menu {G.InMenu} frozen {P.Frozen} cine {Cine.Playing} device {In.Device} bot {In.Bot != null} " +
                              $"mouse {(UnityEngine.InputSystem.Mouse.current?.enabled)} timescale {Time.timeScale} vsync {QualitySettings.vSyncCount} dt {Time.unscaledDeltaTime * 1000:0.0}");
                bool atLate = (t & 1) == 1;
                float dx = ((t >> 1) & 1) == 0 ? 120 : -120; // about 9 degrees, back and forth
                float yaw0 = P.Yaw;
                double at = 0;
                int f0 = 0, got = -1;
                float doneMs = 0;
                bool fired = false;
                void Inject()
                {
                    if (fired) return;
                    fired = true;
                    at = Host();
                    f0 = Time.frameCount;
                    Send(new Vector2(dx, 0));
                }
                mid = () =>
                {
                    if (fired && got < 0 && Mathf.Abs(Mathf.DeltaAngle(P.Yaw, yaw0)) > 1) got = Time.frameCount;
                };
                // the frame that turned the view: inject -> the end of its CPU work (what is left is GPU, queue, compositor)
                late = () =>
                {
                    if (got == Time.frameCount) doneMs = (float)((Host() - at) * 1000);
                    if (atLate) Inject();
                };
                if (!atLate) early = Inject;
                for (int w = 0; w < 30 && (got < 0 || doneMs == 0); w++) yield return null;
                early = mid = late = null;
                Send(Vector2.zero);
                ft.Add(Time.unscaledDeltaTime * 1000);
                int fr = got < 0 ? -1 : got - f0;
                lag[atLate ? 1 : 0].Add(fr);
                cpu[atLate ? 1 : 0].Add(doneMs);
                Debug.Log($"BEETS feel inject {(atLate ? "late" : "early")} host {at:F6} frame {f0} turned {got} (+{fr}) cpu {doneMs:0.0} ms dt {Time.unscaledDeltaTime * 1000:0.0}");
            }
            for (int s = 0; s < 2; s++)
                Debug.Log($"BEETS feel look {(s == 0 ? "early" : "late")}: frames to turn {Med(lag[s])} (all {string.Join(",", lag[s])}); inject -> CPU done med {Med(cpu[s]):0.0} ms; frame {Med(ft):0.0} ms");
        }

        // ---- walking -------------------------------------------------------------------------------------
        IEnumerator Move()
        {
            for (int r = 0; r < 4; r++)
            {
                yield return Settle(.6f);
                Vector3 p0 = P.transform.position;
                int f0 = Time.frameCount, moved = -1;
                double t0 = Host();
                float half = -1, most = -1, top = 4.6f * G.Bonus("speed");
                InputSystem.QueueStateEvent(Keyboard.current, new KeyboardState(Key.W));
                for (double end = Host() + .75; Host() < end;)
                {
                    yield return null;
                    float sp = new Vector2(P.Vel.x, P.Vel.z).magnitude, ms = (float)((Host() - t0) * 1000);
                    if (moved < 0 && (P.transform.position - p0).sqrMagnitude > 1e-6f) moved = Time.frameCount - f0;
                    if (half < 0 && sp > top * .5f) half = ms;
                    if (most < 0 && sp > top * .9f) most = ms;
                }
                InputSystem.QueueStateEvent(Keyboard.current, new KeyboardState());
                int f1 = Time.frameCount, stopped = -1;
                double t1 = Host();
                float slow = -1;
                for (double end = Host() + .6; Host() < end;)
                {
                    yield return null;
                    float sp = new Vector2(P.Vel.x, P.Vel.z).magnitude;
                    if (stopped < 0 && sp < top * .9f) stopped = Time.frameCount - f1;
                    if (slow < 0 && sp < top * .1f) slow = (float)((Host() - t1) * 1000);
                }
                P.Turn(180);
                Debug.Log($"BEETS feel move: W -> moving on frame +{moved}, 50% speed {half:0} ms, 90% {most:0} ms; let go -> slowing on +{stopped}, 10% speed {slow:0} ms");
            }
        }

        // ---- harvest clicks -----------------------------------------------------------------------------
        IEnumerator Click()
        {
            var B = G.Beets;
            foreach (var tool in new[] { "Hand", "Pitchfork", "Rake" })
            {
                if (!G.Tools.Contains(tool)) G.GiveTool(tool);
                P.Equip(G.Tools.IndexOf(tool));
                yield return Settle(.8f);
                for (int r = 0; r < 4; r++)
                {
                    // face the nearest planted beet from 1.6 m
                    int b = B.Nearest(P.transform.position, 40, BeetWorld.OnlyPlanted);
                    if (b < 0)
                    {
                        Debug.Log("BEETS feel click: no beets near");
                        yield break;
                    }
                    Vector3 bp = B.Pos[b], me = P.transform.position, d = me - bp;
                    d.y = 0;
                    P.Place(bp + d.normalized * 1.6f, 0);
                    P.LookAt(bp);
                    yield return Settle(.5f);
                    int f0 = Time.frameCount, posed = -1, moved = -1, popped = -1, strike = -1;
                    var q0 = B.Rot[b];
                    float g0 = B.Grip01(b);
                    int field = B.Field[b], planted0 = B.Planted[field];
                    double t0 = Host();
                    float popMs = -1, strikeMs = -1, far = -9;
                    Send(Vector2.zero, true);
                    var model = F<Transform>(T, "model");
                    bool up = false;
                    for (double end = Host() + .7; Host() < end;)
                    {
                        yield return null;
                        float swing = F<float>(T, "swing"), ms = (float)((Host() - t0) * 1000);
                        if (posed < 0 && swing > 0 && swing < 1) posed = Time.frameCount - f0;
                        if (moved < 0 && (B.Rot[b] != q0 || B.Grip01(b) != g0 || B.State[b] != BeetState.Planted)) moved = Time.frameCount - f0;
                        if (popped < 0 && B.Planted[field] < planted0)
                        {
                            popped = Time.frameCount - f0;
                            popMs = ms;
                        }
                        // the strike: the frame the tool is furthest out in front during the swing
                        if (model && swing > 0 && swing < 1 && model.localPosition.z > far + 1e-4f)
                        {
                            far = model.localPosition.z;
                            strike = Time.frameCount - f0;
                            strikeMs = ms;
                        }
                        if (!up) Send(Vector2.zero, false);
                        up = true;
                    }
                    Debug.Log($"BEETS feel click {tool}: click -> tool leaves its pose on frame +{posed}, beet moves on +{moved}, strike +{strike} ({strikeMs:0} ms), first pop +{popped} ({popMs:0} ms), dt {Time.unscaledDeltaTime * 1000:0.0}");
                    yield return Settle(.8f);
                }
            }
            P.Equip(0);
        }

        // ---- pages -----------------------------------------------------------------------------------------
        IEnumerator Pages()
        {
            var M = Menus.I;
            string[] tabs = F<string[]>(M, "tabs");
            var sw = new Stopwatch();
            paging = true;
            for (int r = 0; r < 3; r++)
            {
                foreach (var tab in tabs)
                {
                    yield return Settle(.4f);
                    sw.Restart();
                    M.OpenMenu(tab);
                    float call = sw.ElapsedTicks * 1000f / Stopwatch.Frequency;
                    var after = new float[4];
                    for (int k = 0; k < after.Length; k++)
                    {
                        yield return null;
                        after[k] = lastFrameMs;
                    }
                    yield return Settle(.5f);
                    sw.Restart();
                    M.CloseMenu();
                    float close = sw.ElapsedTicks * 1000f / Stopwatch.Frequency;
                    var post = new float[3];
                    for (int k = 0; k < post.Length; k++)
                    {
                        yield return null;
                        post[k] = lastFrameMs;
                    }
                    Debug.Log($"BEETS feel page {tab} #{r}: open call {call:0.0} ms, frames {string.Join(" ", Array.ConvertAll(after, x => x.ToString("0.0")))}; close call {close:0.0} ms, frames {string.Join(" ", Array.ConvertAll(post, x => x.ToString("0.0")))}");
                }
                yield return Settle(.4f);
                sw.Restart();
                M.Pause();
                float pc = sw.ElapsedTicks * 1000f / Stopwatch.Frequency;
                yield return null;
                float pf = lastFrameMs;
                yield return Settle(.5f);
                sw.Restart();
                M.SendMessage("Resume");
                float rc = sw.ElapsedTicks * 1000f / Stopwatch.Frequency;
                yield return null;
                paging = r < 2;
                Debug.Log($"BEETS feel page pause #{r}: open call {pc:0.0} ms, frame {pf:0.0}; resume call {rc:0.0} ms, frame {lastFrameMs:0.0}");
            }
        }

        // ---- the HUD's share of a frame --------------------------------------------------------------------
        IEnumerator HudCost()
        {
            var on = new List<float>();
            var off = new List<float>();
            for (int r = 0; r < 8; r++)
            {
                bool show = (r & 1) == 0;
                Hud.I.enabled = show;
                yield return Settle(.3f);
                for (int k = 0; k < 240; k++)
                {
                    yield return null;
                    (show ? on : off).Add(lastFrameMs);
                }
            }
            Hud.I.enabled = true;
            Debug.Log($"BEETS feel hud: frame CPU (main thread, EarlyUpdate..PostLateUpdate) med {Med(on):0.00} ms with the HUD script, {Med(off):0.00} without; p90 {P90(on):0.00} / {P90(off):0.00}");
        }

        static float Med(List<float> l)
        {
            if (l.Count == 0) return -1;
            var c = new List<float>(l);
            c.Sort();
            return c[c.Count / 2];
        }
        static float P90(List<float> l)
        {
            if (l.Count == 0) return -1;
            var c = new List<float>(l);
            c.Sort();
            return c[(int)(c.Count * .9f)];
        }
        static int Med(List<int> l)
        {
            if (l.Count == 0) return -1;
            var c = new List<int>(l);
            c.Sort();
            return c[c.Count / 2];
        }
    }
}
