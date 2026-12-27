"""The programs of both boards, unchanged, on strict virtual chips."""
import sys, random, unittest; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / p) for p in ("simulation", "core", "firmware")]
import rm, build as arm; from boards import Pair, Power, Sensor, pin
class Boards(unittest.TestCase):
    def clean(s, b): s.assertEqual((b.p.errors, b.s.errors), ([], []))
    def test_start_to_working(s):
        b = Pair(); b.s.acc = (120, -340, 960); b.s.gyro = (12, -200, 3.5); b.s.temp = 41; b.step(500); s.clean(b); s.assertEqual((b.state, b.error, b.vplus), (rm.RUN, "none", 1)); s.assertEqual([x[1] for x in b.log][-4:], [1, 2, 3, 4])
        v = b.values(); s.assertEqual((v["flags"], v["temp"]), (15, 41)); [s.assertAlmostEqual(x, y, delta=1.1) for x, y in zip(v["acc"] + v["gyro"], (120, -340, 960, 120, -2000, 35))]
        ids = [f[1] for f in b.frames if f[0] > 300]; n = (500 - 300) / 20; s.assertEqual(set(ids), {0x211, 0x212, 0x213}); [s.assertAlmostEqual(ids.count(i), n, delta=2) for i in (0x211, 0x212, 0x213)]
        print("  working after", [t for t, x in b.log if x == 4][0], "ms")
    def test_measured_values(s):
        b = Pair(); b.amps = 2.5; b.vbat = 23.7; b.temp = 61; b.step(500); i = [b.p.lib.test_in(k) for k in range(3)]; s.assertAlmostEqual(i[0], 2500, delta=15); s.assertAlmostEqual(i[1], 237, delta=1); s.assertAlmostEqual(i[2], 610, delta=5); s.clean(b)
    def test_removal(s):
        b = Pair().step(400); b.remove(); b.step(2); s.assertEqual((b.vplus, b.state), (0, rm.ABSENT)); b.step(300); s.assertEqual(b.hot, 0); b.plugged = True; b.step(500); s.assertEqual(b.state, rm.RUN); s.clean(b)
    def test_nothing_plugged_in(s):
        b = Pair(sensor=False)
        for _ in range(500): b.step(); s.assertFalse(b.vplus or b.p.out(pin("A8")) or b.p.out(pin("A10")))
        s.clean(b)
    def test_motor_module_refused_on_the_drone(s): b = Pair(r_id=22e3).step(600); s.assertEqual((b.error, b.vplus), ("type", 0)); s.clean(b)
    def test_faults(s):
        for name, v, e in (("sw_fault", 1, "switch"), ("flag_only", 1, "switch"), ("v5_fault", 1, "5 V"), ("cut", True, "lost"), ("temp", 97, "hot"), ("vbat", 16.9, "battery"), ("vbat", 16.0, "switch"), ("no_power", True, "switch"), ("r_id", 0, "changed")):
            b = Pair().step(400); s.assertEqual(b.state, rm.RUN); setattr(b, name, v); b.step(130); s.assertEqual((b.error, b.vplus, b.p.out(pin("A8"))), (e, 0, 0), name); b.step(1500); s.assertEqual(b.vplus, 0); s.clean(b)
    def test_broken_parts_on_the_board(s):
        b = Pair(); b.p.adc_dead = True; b.step(400); s.assertEqual((b.state, b.vplus), (rm.ABSENT, 0)); b = Pair().step(400); b.p.adc_dead = True; b.step(2); s.assertEqual(b.vplus, 0)
        for C in (Power, Sensor): c = C(); c.crystal = False; s.assertEqual(c.lib.board_init(), 0); s.assertTrue(all(c.md(x) != 1 for x in range(32)))
    def test_missing_sensors_are_reported(s):
        for part, bit in (("camera", 2), ("distance", 4), ("motion", 1)): b = Pair(); setattr(b.s, part, False); b.step(500); s.assertEqual((b.state, b.values()["flags"]), (rm.RUN, 15 - bit), part); s.clean(b)
    def test_sensor_supply_drops(s):
        b = Pair().step(400); s.assertNotEqual(b.s.md(pin("C3")), 3); b.vbat = 15; b.step(3); s.assertTrue(all(b.s.md(x) == 3 for x in b.s.LATE)); s.clean(b)
    def test_bus_off_recovers(s): b = Pair().step(400); b.p.m["busoff"] = 1; b.step(1); s.assertEqual(b.p.m["busoff"], 0); b.step(200); s.assertEqual(b.state, rm.RUN)
    def test_foreign_and_broken_frames(s):
        b = Pair().step(400); rnd = random.Random(2)
        for _ in range(800): b.p.receive((rnd.randrange(0x210, 0x214), rnd.randbytes(rnd.choice([0, 1, 4, 8, 16, 64])))); b.s.receive((0x211, rnd.randbytes(4))); b.step()
        s.assertEqual(b.state, rm.RUN); s.clean(b)
    def test_stranger_is_not_accepted(s): b = Pair(); b.s.reset(); b.s.sens = 1; b.s.level.update({pin("A1"): 1, pin("A2"): 1}); b.s.lib.board_init(); [(b.s.receive((0x211, b"\1\2\3\4")), b.s.waiting.clear(), b.s.step(t)) for t in range(1, 400)]; s.assertEqual(b.s.lib.test_state(), 0)
    def test_random_events(s):
        rnd = random.Random(5); b = Pair(); seen = set()
        for _ in range(140):
            e = rnd.randrange(9)
            if e < 3: (b.remove() if b.plugged else setattr(b, "plugged", True)); b.r_id = rnd.choice([10e3, 10e3, 10e3, 22e3, 0])
            elif e == 3: b.sw_fault = rnd.random() < .4
            elif e == 4: b.v5_fault = rnd.random() < .3
            elif e == 5: b.cut = rnd.random() < .4
            elif e == 6: b.vbat = rnd.choice([22.2, 22.2, 15.5, 25.2])
            elif e == 7: b.temp = rnd.choice([30, 30, 99])
            else: b.sw_fault = b.v5_fault = b.cut = False
            for _ in range(rnd.choice([1, 5, 60, 350])):
                b.step(); st = b.state; seen.add(st)
                if b.vplus: s.assertIn(st, (3, 4))
                if st in (0, 1, 5): s.assertFalse(b.p.out(pin("A8")) or b.p.out(pin("A10")))
        s.assertEqual(b.hot, 0); s.assertEqual(seen, set(range(6))); s.clean(b)
    def test_builds_for_the_real_chips(s):
        if not arm.gcc(): s.skipTest("no arm-none-eabi-gcc")
        for n in arm.BOARDS: r = arm.build(n); s.assertLess(r["program"], r["flash"] / 2); s.assertLess(r["memory"], r["ram"] / 2)
if __name__ == "__main__": unittest.main()
