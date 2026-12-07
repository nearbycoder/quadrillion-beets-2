using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Beets
{
    /// <summary>The sequel's twelve tools. The first game's eight live in ToolBelt.cs and are unchanged.</summary>
    public partial class ToolBelt
    {
        readonly List<int> hit2 = new List<int>(512), spinHit = new List<int>(512);
        static readonly WaitForSeconds tick = new WaitForSeconds(.028f), beat = new WaitForSeconds(.05f),
                                       chop = new WaitForSeconds(.12f);
        float zE = -1, tE = -1, magUp, magCarry, rodUp, rodHold, spinA = 1, twirl, pogoSquash, pogoFall, coinT, splashT, floodT,
              fanSellT;
        int magCount, soaked, fanN;
        int[] fanBag;
        Vector3 fanAt;
        bool pogoAir, soakedDone;
        CoinPile[] coins;
        WaterJet jet;

        /// <summary>A Battery Pack or a lightning beet: fill the Zap Hoe and the Thunder Rod.</summary>
        public void Fill()
        {
            zE = G.Stat("zcells");
            tE = G.Stat("tdcells");
            if (Tool == "ZapHoe" || Tool == "ThunderRod")
            {
                Fx.Sparkle(P.cam.transform.position + P.cam.transform.forward * .8f, ZapChain.Blue, 14, 1.4f);
                Sfx.Play("zap", .6f);
            }
        }
        public static void DugHere(Vector3 p, float r) => DigAt(p, r);

        void OnEquip()
        {
            spinA = 1;
            magUp = rodUp = rodHold = twirl = pogoSquash = 0;
            pogoAir = false;
            if (jet) jet.Off();
            if (Tool == "Tractor" && !Tractor.I) Tractor.Summon(P, false);
            if (G.Flags.Add("tip_" + Tool) && tips.TryGetValue(Tool, out var tip)) Hud.I.Toast(tip);
        }
        static readonly Dictionary<string, string> tips = new Dictionary<string, string> {
            { "ZapHoe", "Swing at a beet and the lightning jumps along the row. It recharges by itself" },
            { "GustFan", "Hold [LMB] to blow loose beets into a pile, or aim at a chute to blow them straight in" },
            { "Scythe", "[LMB] spins a full circle and loosens everything round you" },
            { "Lasso", "Aim at a row and [LMB]: the loop yanks the whole row out. It catches Mandrakes too" },
            { "Magnet", "Hold [LMB] to pull every loose beet and coin round you into your bag" },
            { "WaterCannon", "Hold [LMB] to soak the soil; the beets float up out of it" },
            { "MoleBot", "[LMB] sends a mole burrowing ahead, popping up everything it passes" },
            { "BoomBox", "[LMB] puts it down. Stand back for the drop" },
            { "TornadoJar", "[LMB] uncorks a tornado. It eats loose beets and spits them into the nearest chute" },
            { "Pogo", "Hold [LMB] to bounce. Every landing is a ground pound; higher bounces hit harder" },
            { "Tractor", "[LMB] or [E] to get on, steer with [WASD], [E] to get off. [LMB] calls it over when it's far away" },
            { "ThunderRod", "[LMB] calls lightning down in a line across the field" },
        };

        void Charge(float dt)
        {
            float zm = G.Stat("zcells"), tm = G.Stat("tdcells");
            if (zE < 0) zE = zm;
            if (tE < 0) tE = tm;
            zE = Mathf.Min(zm, zE + dt / 1.5f);
            tE = Mathf.Min(tm, tE + dt / 9);
        }
        /// <summary>For the tool bar: how empty a charged tool is, or that the jar is still out.</summary>
        float Empty01 => Tool == "ZapHoe"       ? 1 - zE / G.Stat("zcells")
                         : Tool == "ThunderRod" ? 1 - tE / G.Stat("tdcells")
                         : Tool == "TornadoJar" ? (Tornado.Active > 0 ? 1 : 0)
                                                : 0;

        /// <summary>Things that run whatever the player is doing: Lodestone, the fan's chute sales, decay of poses.</summary>
        void Passive(float dt, bool show)
        {
            if (jet && (Tool != "WaterCannon" || !show || !In.Fire)) jet.Off();
            if (fanN > 0 && (fanSellT -= dt) < 0)
            {
                fanSellT = .3f;
                G.Sell(fanBag, fanAt);
                System.Array.Clear(fanBag, 0, fanBag.Length);
                fanN = 0;
                G.Achieve("t_fan");
            }
            rodUp = Mathf.MoveTowards(rodUp, rodHold, dt * 5);
            twirl = Mathf.MoveTowards(twirl, 0, dt * 2.5f);
            pogoSquash = Mathf.MoveTowards(pogoSquash, 0, dt * 5);
            if (Tool != "Magnet") magUp = Mathf.MoveTowards(magUp, 0, dt * 5);
            if (Tool != "GustFan") fanSpin = Mathf.MoveTowards(fanSpin, 0, dt * 3);
            if (show && Tool != "Magnet" && G.Ability("Magnet") && G.Tools.Contains("Magnet")) Magnetize(dt, .5f);
        }

        /// <summary>Tools that work while the button is held. True when they used the input this frame.</summary>
        bool Held(float dt)
        {
            switch (Tool)
            {
            case "GustFan":
            {
                bool push = In.Fire, pull = In.Alt && G.Ability("GustFan");
                fanSpin = Mathf.MoveTowards(fanSpin, push || pull ? 1 : 0, dt * 3);
                Sfx.Loop("fan", fanSpin * .45f, .7f + fanSpin * .5f);
                if (!push && !pull) return false;
                Fan(dt, push ? 1 : -1);
                return true;
            }
            case "Magnet":
                magUp = Mathf.MoveTowards(magUp, In.Fire ? 1 : 0, dt * 5);
                if (!In.Fire)
                {
                    magCount = 0;
                    return false;
                }
                Sfx.Loop("magnet", .45f, 1);
                Magnetize(dt, 1);
                return true;
            case "WaterCannon":
                if (!In.Fire)
                {
                    soaked = 0;
                    soakedDone = false;
                    return false;
                }
                Squirt(dt);
                return true;
            case "Pogo":
                Pogo(dt);
                return In.Fire;
            }
            return false;
        }

        void FireNew()
        {
            switch (Tool)
            {
            case "ZapHoe":
                ZapSwing();
                break;
            case "Scythe":
                Wait(1 / (G.Stat("syspeed") * Harvest * (G.Ability("Scythe") ? 1.35f : 1)));
                spinA = 0;
                Sfx.Play("scythe", .8f);
                StartCoroutine(Spin());
                break;
            case "Lasso":
                Wait(G.Stat("lsspeed"));
                twirl = 1;
                Sfx.Play("lasso_throw", .8f);
                Lasso.Throw(P, P.GroundAim(G.Stat("lsrange")), G.Stat("lsrow"), G.Stat("lspower") * Power, G.Ability("Lasso"));
                break;
            case "MoleBot":
            {
                Wait(1.4f / Harvest);
                kick = 1;
                P.Shake(.1f);
                if (!Feel.Old) P.Kick(-.7f);
                Vector3 f = P.transform.forward;
                int n = G.Ability("MoleBot") ? 3 : 1;
                for (int k = 0; k < n; k++)
                {
                    var d = Quaternion.Euler(0, (k - (n - 1) * .5f) * 28, 0) * f;
                    Mole.Release(P.transform.position + d * 1.4f, d, G.Stat("mllen"), G.Stat("mlwidth"), G.Stat("mlspeed") * Harvest,
                                 G.Stat("mlpower") * Power);
                }
                break;
            }
            case "BoomBox":
            {
                Wait(G.Stat("bxcool"));
                Vector3 me = P.transform.position, a = P.GroundAim(4.5f);
                if ((a - me).magnitude < 1.2f || G.W.Blocked(a.x, a.z) || Mathf.Abs(a.y - me.y) > 2) a = me + P.transform.forward * 2;
                a.y = G.W.Height(a.x, a.z);
                BoomBox.Drop(a, P.Yaw + 180, G.Stat("bxrad"), G.Stat("bxpower") * Power, G.Ability("BoomBox"));
                raise = 1;
                break;
            }
            case "TornadoJar":
                if (Tornado.Active > 0)
                {
                    Hud.I.Toast("Wait for the tornado to blow itself out");
                    Wait(.6f);
                    return;
                }
                Wait(2);
                kick = 1;
                Sfx.Play("uncork");
                if (!Feel.Old) P.Kick(-.6f, .3f);
                Fx.Dust(P.cam.transform.position + P.cam.transform.forward * .8f, 3, .4f);
                for (int k = 0, n = G.Ability("TornadoJar") ? 2 : 1; k < n; k++)
                    Tornado.Spawn(P.transform.position + P.transform.forward * 3.5f + P.transform.right * ((k - (n - 1) * .5f) * 3.5f),
                                  Quaternion.Euler(0, (k - (n - 1) * .5f) * 40, 0) * P.transform.forward);
                break;
            case "Tractor":
                Wait(.6f);
                kick = 1;
                Tractor.Summon(P, true);
                break;
            case "ThunderRod":
                if (tE < 1)
                {
                    Hud.I.Toast("The Thunder Rod is still charging");
                    Sfx.Play("deny", .4f);
                    Wait(.5f);
                    return;
                }
                tE -= 1;
                Wait(1.2f / Harvest);
                StartCoroutine(Thunder());
                break;
            }
        }

        void AnimateNew(ref Vector3 p, ref Vector3 r, float k, float dt)
        {
            float t = Time.time;
            switch (Tool)
            {
            case "ZapHoe":
            {
                float a = Motion.Strike(swing, Peak(.3f, .1f));
                p += new Vector3(-.10f * a, .06f * a, .5f * a);
                r += new Vector3(55 * a, 0, 0);
                break;
            }
            case "Scythe":
                spinA = Mathf.MoveTowards(spinA, 1, dt / .3f);
                if (spinA < 1)
                {
                    float s = Mathf.Sin(spinA * Mathf.PI);
                    p += new Vector3(.1f - .8f * spinA, .08f * s, .25f * s);
                    r += new Vector3(-30 * s, 20 - 200 * spinA, 40 * s);
                }
                break;
            case "Lasso":
                p += new Vector3(-.1f, .3f, -.05f) * twirl;
                r += new Vector3(-60 * k, Mathf.Sin(t * 22) * 40 * twirl, 0);
                break;
            case "Magnet":
                p += new Vector3(-.06f, .14f, .08f) * magUp + Random.insideUnitSphere * .004f * magUp;
                r.x -= 25 * magUp;
                break;
            case "GustFan":
            case "WaterCannon":
                if (Tool == "GustFan" && fanSpin > .1f || Tool == "WaterCannon" && In.Fire)
                    kick = Mathf.Max(kick, .1f + Mathf.PerlinNoise(t * 20, 0) * .08f);
                break;
            case "BoomBox":
                p += new Vector3(0, -.35f, .25f) * k;
                break;
            case "TornadoJar":
                p.y += .1f * k;
                r.z += 50 * k;
                break;
            case "Pogo":
                p.y += -pogoSquash * .12f + (pogoAir ? .04f : 0);
                break;
            case "Tractor":
                p.z += .08f * k;
                r.x -= 20 * k;
                break;
            case "ThunderRod":
                p += new Vector3(-.12f, .42f, .12f) * rodUp + Random.insideUnitSphere * .006f * rodHold;
                r.x -= 45 * rodUp;
                break;
            }
        }

        // ---- zap hoe ----------------------------------------------------------------------
        void ZapSwing()
        {
            if (zE < 1)
            {
                Wait(.35f);
                Sfx.Play("deny", .4f);
                Hud.I.Toast("The Zap Hoe is out of charge");
                return;
            }
            zE -= 1;
            Wait(.5f / Harvest);
            Sfx.Play("zaphoe_swing", .7f);
            if (Feel.Old)
                StartCoroutine(ZapLand(chop));
            else
                Pend(3, Peak(.3f, .1f));
        }
        /// <summary>The bolt leaves the blade on the frame the swing strikes (lane U: it was a fixed 0.12 s, while the
        /// swing struck at 0.14 s).</summary>
        IEnumerator ZapLand(WaitForSeconds wait)
        {
            if (wait != null) yield return wait;
            var c = P.cam.transform;
            Vector3 a = P.GroundAim(3.4f), tip = c.position + c.forward * 1.1f - c.up * .25f;
            int s = B.Nearest(a, 1.8f, BeetWorld.OnlyPlanted);
            P.Shake(.1f);
            if (s < 0)
            {
                Arcs.Bolt(tip, a, ZapChain.Blue, .15f, .05f);
                Fx.Zap(a, ZapChain.Blue);
                Fx.Sparkle(a, ZapChain.Blue, 6);
                Fx.Dirt(a, 4);
                Sfx.Play("zap", .35f);
                Punch(0, .6f);
                yield break;
            }
            int n = ZapChain.Run(tip, s, G.Count("zjumps"), G.Stat("zrange"), G.Stat("zpower") * Power, G.Ability("ZapHoe"));
            if (n >= 25) G.Achieve("t_zap");
            P.Shake(.14f + Mathf.Min(n, 40) * .004f);
            Punch(Mathf.Max(n, 1), .8f);
        }

        // ---- gust fan ---------------------------------------------------------------------
        void Fan(float dt, int sgn)
        {
            float L = G.Stat("frange"), half = G.Stat("fwidth") * .5f, F = G.Stat("fforce") * Harvest;
            Vector3 me = P.transform.position, f = P.cam.transform.forward;
            f.y = 0;
            f.Normalize();
            float cosH = Mathf.Cos(half * Mathf.Deg2Rad);
            SellChute ch = null;
            if (sgn > 0)
            {
                float bd = (L + 6) * (L + 6);
                foreach (var c in SellChute.All)
                {
                    if (!c.Open) continue;
                    Vector3 d = c.transform.position - me;
                    d.y = 0;
                    float m2 = d.sqrMagnitude;
                    if (m2 < bd && m2 > .01f && Vector3.Dot(d / Mathf.Sqrt(m2), f) > cosH - .15f)
                    {
                        bd = m2;
                        ch = c;
                    }
                }
            }
            if (fanBag == null || fanBag.Length != G.Bag.Length) fanBag = new int[G.Bag.Length];
            B.Query(me + f * L * .5f, L * .5f + 1.2f, BeetWorld.AnyLoose, hit, 300);
            int frame = Time.frameCount;
            bool room = G.Room > 0;
            foreach (int i in hit)
            {
                if (B.IsHoming(i)) continue;
                Vector3 d = B.Pos[i] - me;
                d.y = 0;
                float dist = d.magnitude;
                if (dist > L || dist < .2f || Vector3.Dot(d / dist, f) < cosH) continue;
                Vector3 o = d / dist;
                if (sgn < 0) // Gale: suck them in
                {
                    if (dist < 1.9f && room)
                    {
                        room = G.Take(i, P.bag);
                        continue;
                    }
                    if ((i + frame) % 3 == 0) B.Shove(i, -o * F * .6f + Vector3.up * 1.4f);
                    continue;
                }
                if (ch)
                {
                    Vector3 to = ch.transform.position - B.Pos[i];
                    to.y = 0;
                    float td = to.magnitude;
                    if (td < 2.2f)
                    {
                        fanBag[B.Field[i]]++;
                        fanN++;
                        fanAt = ch.transform.position + Vector3.up * 1.1f;
                        B.Home(i, ch.transform);
                        continue;
                    }
                    if ((i + frame) % 3 == 0) B.Shove(i, to / td * Mathf.Min(F, td * 3) + Vector3.up * (1.2f + td * .12f));
                    continue;
                }
                if ((i + frame) % 3 == 0) B.Shove(i, (o * .8f + f * .4f) * F * (1 - dist / L * .6f) + Vector3.up * 1.3f);
            }
            if (Random.value < dt * 45)
            {
                Vector3 q = me + Vector3.up * .7f + Quaternion.Euler(0, Random.Range(-half, half), 0) * f * (sgn > 0 ? Random.value * L : L * (1 - Random.value * .5f));
                Fx.Swirl(q, new Color(1, 1, 1, .3f));
                Fx.Gust(q, (f * sgn + Random.insideUnitSphere * .15f) * 9);
            }
            if (Random.value < dt * 14)
            {
                Vector3 q = me + Quaternion.Euler(0, Random.Range(-half, half), 0) * f * Random.Range(1, L);
                q.y = G.W.Height(q.x, q.z);
                Fx.Dust(q, 1, .45f);
            }
        }

        // ---- scythe -------------------------------------------------------------------------
        IEnumerator Spin()
        {
            float R = G.Stat("syrad"), pw = G.Stat("sypower") * Power;
            Vector3 me = P.transform.position;
            B.Query(me, R + .3f, BeetWorld.OnlyPlanted | BeetWorld.AnyLoose, spinHit, 1500);
            float start = P.Yaw + 70; // from the right, round behind, back to the front: the way the blade travels
            int n = 0;
            var W = G.W;
            for (int st = 0; st < 8; st++)
            {
                yield return tick;
                me = P.transform.position;
                float a0 = st * 45, a1 = a0 + 45;
                foreach (int i in spinHit)
                {
                    if (B.State[i] == BeetState.Gone || B.IsHoming(i)) continue;
                    Vector3 d = B.Pos[i] - me;
                    d.y = 0;
                    float dist = d.magnitude;
                    if (dist > R + .3f) continue;
                    float rel = Mathf.Repeat(start - Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, 360);
                    if (rel < a0 || rel >= a1) continue;
                    Vector3 o = dist > .01f ? d / dist : P.transform.forward, side = new Vector3(-o.z, 0, o.x);
                    var v = o * 2.2f + side * 1.5f + Vector3.up * Random.Range(3.2f, 4.4f);
                    if (B.State[i] == BeetState.Planted)
                    {
                        if (B.Pull(i, pw, v)) n++;
                    }
                    else
                        B.Shove(i, v);
                }
                if (st == 0) Punch(n, .3f, -.8f); // the blade bites as it sets off round
                for (int k = 0; k < 3; k++)
                {
                    Vector3 q = me + Quaternion.Euler(0, start - (a0 + k * 15), 0) * Vector3.forward * (R * .85f);
                    q.y = W.Height(q.x, q.z);
                    Fx.Swirl(q + Vector3.up * .45f, new Color(1, 1, 1, .55f));
                    if (k == 1) Fx.Dirt(q, 3);
                    Fx.Clippings(q + Vector3.up * .3f, 2);
                }
            }
            DigAt(me, R);
            if (n > 0)
            {
                P.Shake(.1f + Mathf.Min(n, 60) * .004f);
                Sfx.Play("pop", .7f);
            }
            if (n >= 60) G.Achieve("t_scythe");
        }

        // ---- magnet ---------------------------------------------------------------------------
        void Magnetize(float dt, float k)
        {
            float R = G.Stat("mgrad") * (k < 1 ? .6f : 1), F = G.Stat("mgforce");
            Vector3 me = P.transform.position;
            B.Query(me, R, BeetWorld.AnyLoose, hit2, 400);
            magCarry = Mathf.Min(magCarry + G.Stat("mgrate") * k * Harvest * dt, 25);
            bool room = G.Room > 0 || G.Ability("Body");
            int frame = Time.frameCount;
            foreach (int i in hit2)
            {
                if (B.IsHoming(i)) continue;
                Vector3 d = me - B.Pos[i];
                d.y = 0;
                float dist = d.magnitude;
                if (dist < 2.3f)
                {
                    if (room && magCarry >= 1)
                    {
                        if (G.Take(i, P.bag))
                        {
                            magCarry--;
                            magCount++;
                        }
                        else
                            room = false;
                    }
                    continue;
                }
                if (((i + frame) & 7) != 0) continue; // each beet hops towards you a few times a second
                B.Shove(i, d / dist * Mathf.Min(F, dist * 2.5f) + Vector3.up * 2.6f);
                if (k >= 1 && Random.value < .04f) Fx.Sparkle(B.Pos[i] + Vector3.up * .2f, new Color(.6f, .7f, 1), 1, .4f);
            }
            if (k >= 1 && Random.value < dt * 2.5f) Fx.Ring(me + Vector3.up * .1f, Random.value < .5f ? new Color(1, .4f, .4f, .3f) : new Color(.45f, .6f, 1, .3f), R * .4f);
            if (magCount >= 300) G.Achieve("t_magnet");
            // coin piles slide over too
            if ((coinT -= dt) < 0)
            {
                coinT = 3;
                coins = FindObjectsByType<CoinPile>(FindObjectsSortMode.None);
            }
            if (coins != null)
                foreach (var c in coins)
                {
                    if (!c || !c.gameObject.activeSelf) continue;
                    Vector3 to = me - c.transform.position;
                    if (to.sqrMagnitude < R * R) c.transform.position += to.normalized * F * dt;
                }
            if (k >= 1 && Random.value < dt * 20)
            {
                var c = P.cam.transform;
                Fx.Sparkle(c.position + c.forward * .75f + c.right * .2f, Random.value < .5f ? new Color(1, .35f, .35f) : new Color(.4f, .6f, 1), 1, .6f);
            }
        }

        // ---- water cannon ---------------------------------------------------------------------
        void Squirt(float dt)
        {
            float L = G.Stat("wcrange"), W = G.Stat("wcwidth"), pw = G.Stat("wcpower") * Power * Harvest;
            Vector3 a = P.GroundAim(L), me = P.transform.position;
            Vector3 f = a - me;
            f.y = 0;
            float dist = f.magnitude;
            if (dist < .5f)
            {
                f = P.transform.forward;
                dist = .5f;
            }
            else
                f /= dist;
            Vector3 r = new Vector3(f.z, 0, -f.x);
            float back = Mathf.Min(3.2f, dist * .6f), half = (back + .7f) * .5f;
            Vector3 c = a + f * ((.7f - back) * .5f);
            B.Query(c, half + W * .5f, BeetWorld.OnlyPlanted | BeetWorld.AnyLoose, hit2, 220);
            int frame = Time.frameCount;
            foreach (int i in hit2)
            {
                if (B.IsHoming(i)) continue;
                Vector3 d = B.Pos[i] - c;
                if (Mathf.Abs(Vector3.Dot(d, f)) > half || Mathf.Abs(Vector3.Dot(d, r)) > W * .5f) continue;
                if (B.State[i] == BeetState.Planted)
                {
                    if (B.Pull(i, pw * dt, Vector3.up * Random.Range(3.8f, 5.2f) + f * 1.2f))
                    {
                        soaked++;
                        if (Random.value < .35f) Fx.Splash(B.Pos[i]);
                    }
                }
                else if ((i + frame) % 4 == 0)
                    B.Shove(i, f * 3 + Vector3.up * 2.2f);
            }
            var cam = P.cam.transform;
            if (!jet) jet = WaterJet.Make();
            jet.Draw(cam.position + cam.forward * .75f + cam.right * .2f - cam.up * .17f, a + Vector3.up * .05f, Mathf.Clamp01(W / 2));
            if ((splashT -= dt) < 0)
            {
                splashT = .05f;
                Fx.Splash(a + Vector3.up * .1f);
                if (Random.value < .4f) Fx.Dirt(a, 2);
            }
            Sfx.Loop("water_cannon", .5f, 1);
            if (G.Ability("WaterCannon") && (floodT -= dt) < 0)
            {
                floodT = 1.1f;
                Puddle.Make(a, 1.3f + W * .5f, pw);
            }
            if (soaked >= 100 && !soakedDone)
            {
                soakedDone = true;
                G.Achieve("t_water");
            }
        }

        // ---- pogo stick ---------------------------------------------------------------------------
        void Pogo(float dt)
        {
            if (!P.Grounded)
            {
                pogoAir = true;
                pogoFall = Mathf.Min(pogoFall, P.Vy);
                if (G.Ability("Pogo") && In.Fire && P.Vy < -2.4f) P.Vy = -2.4f; // Moon Bounce
                return;
            }
            if (pogoAir)
            {
                pogoAir = false;
                Pound(-pogoFall);
                pogoFall = 0;
                pogoSquash = 1;
            }
            if (In.Fire && cd <= 0)
            {
                float v = Mathf.Sqrt(2 * 21 * G.Stat("pgheight"));
                Vector3 h = P.transform.TransformDirection(new Vector3(In.Move.x, 0, In.Move.y)) * 3.5f;
                P.Knock(h + Vector3.up * v);
                Sfx.Play("pogo", .8f);
                Fx.Dust(P.transform.position, 3, .5f);
                pogoSquash = 1;
                cd = cdMax = .2f;
            }
        }
        void Pound(float speed)
        {
            Vector3 c = P.transform.position;
            if (speed < 7)
            {
                Fx.Dust(c, 2, .4f);
                return;
            }
            float k = Mathf.Clamp01((speed - 7) / 16), R = G.Stat("pgrad") * (.65f + .5f * k), pw = G.Stat("pgpower") * Power * (.6f + .7f * k);
            B.Query(c, R, BeetWorld.OnlyPlanted | BeetWorld.AnyLoose, hit2, 400);
            int n = 0;
            foreach (int i in hit2)
            {
                if (B.IsHoming(i)) continue;
                Vector3 d = B.Pos[i] - c;
                d.y = 0;
                float m = d.magnitude, near = 1 - m / R;
                Vector3 o = m > .01f ? d / m : P.transform.forward;
                var v = o * (1 + 2.5f * near) + Vector3.up * Random.Range(4f, 6f) * (.6f + .6f * near);
                if (B.State[i] == BeetState.Planted)
                {
                    if (B.Pull(i, pw, v)) n++;
                }
                else
                    B.Shove(i, v);
            }
            var W = G.W;
            for (int a = 0; a < 12; a++)
            {
                Vector3 q = c + Quaternion.Euler(0, a * 30, 0) * Vector3.forward * R * .8f;
                q.y = W.Height(q.x, q.z);
                Fx.Dust(q, 1, .5f + k * .4f);
            }
            Fx.Dirt(c, 8 + (int)(k * 14));
            Fx.Land(c, k);
            Fx.Ring(c + Vector3.up * .1f, new Color(1, .85f, .55f, .5f), R * .8f);
            Sfx.Play("land", .6f + k * .4f);
            if (n > 0) Sfx.Play("pop", .7f, c);
            P.Shake(.15f + .35f * k);
            if (!Feel.Old) P.Kick(1.2f + 2.2f * k); // the landing slams the view down
            if (n >= 30) G.Achieve("t_pogo");
        }

        // ---- thunder rod --------------------------------------------------------------------------
        IEnumerator Thunder()
        {
            rodHold = 1;
            Sfx.Play("zap", .6f);
            var c = P.cam.transform;
            for (int k = 0; k < 6; k++)
            {
                Vector3 tip = c.position + c.up * .35f + c.forward * .7f + c.right * .2f;
                Arcs.Bolt(tip, tip + Vector3.up * 3 + Random.insideUnitSphere * 1.2f, ZapChain.Hot, .08f, .04f, .12f);
                yield return beat;
            }
            rodHold = 0;
            float L = G.Stat("tdlen"), Wd = G.Stat("tdwidth"), pw = G.Stat("tdpower") * Power, step = Mathf.Max(Wd * .8f, 1.1f);
            Vector3 me = P.transform.position, f = P.transform.forward;
            int lines = G.Ability("ThunderRod") ? 3 : 1, n = 0, s = 0;
            var W = G.W;
            Sfx.Play("thunder_rod", 1);
            P.Shake(.4f);
            if (!Feel.Old) P.Kick(-1.6f);
            Hud.I.Flash(new Color(.85f, .92f, 1, .22f), .03f);
            for (float d = 2.5f; d < 2.5f + L; d += step, s++)
            {
                if (s == 2) Hud.I.Flash(new Color(.85f, .92f, 1, 0), 0);
                for (int l = 0; l < lines; l++)
                {
                    Vector3 q = me + Quaternion.Euler(0, (l - (lines - 1) * .5f) * 14, 0) * f * d;
                    if (W.Blocked(q.x, q.z)) continue;
                    q.y = W.Height(q.x, q.z);
                    Vector3 top = q + Vector3.up * 26 + Random.insideUnitSphere * 3;
                    Arcs.Bolt(top, q, (s & 1) == 0 ? ZapChain.Blue : ZapChain.Hot, .3f, .32f, .07f);
                    if ((s & 1) == 0) Arcs.Bolt(top, q + Random.insideUnitSphere * Wd * .5f, ZapChain.Hot, .2f, .12f, .1f);
                    n += Blast(q, Wd * .5f + .3f, pw);
                    Fx.Sparkle(q + Vector3.up * .3f, ZapChain.Blue, 5, 2);
                    Fx.Zap(q + Vector3.up * .2f, ZapChain.Blue);
                    Fx.Dirt(q, 5);
                    if ((s & 1) == 0) Fx.Dust(q, 2, 1);
                    if (l == 0) Sfx.Play("zap", .5f, q);
                }
                yield return tick;
            }
            if (s < 3) Hud.I.Flash(new Color(.85f, .92f, 1, 0), 0);
            if (n >= 120) G.Achieve("t_thunder");
        }
        int Blast(Vector3 c, float r, float pw)
        {
            B.Query(c, r, BeetWorld.OnlyPlanted | BeetWorld.AnyLoose, hit, 200);
            int n = 0;
            foreach (int i in hit)
            {
                if (B.IsHoming(i)) continue;
                Vector3 d = B.Pos[i] - c;
                d.y = 0;
                var v = d.normalized * 1.6f + Vector3.up * Random.Range(4f, 6.2f);
                if (B.State[i] == BeetState.Planted)
                {
                    if (B.Pull(i, pw, v)) n++;
                }
                else
                    B.Shove(i, v);
            }
            return n;
        }

        /// <summary>Every new tool's soul ability bought: an achievement.</summary>
        void SoulCheck()
        {
            if (G.Ach.Contains("t_souls")) return;
            for (int i = 8; i < All.Length; i++)
                if (!G.Ability(All[i])) return;
            G.Achieve("t_souls");
        }
    }
}
