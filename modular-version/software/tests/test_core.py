"""Run: python -m unittest discover software/tests"""
import sys, random, unittest, math; from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / p) for p in ("simulation", "core")]
import rm; from rm import lib; from ctypes import byref; from bench import Bench
hx = lambda f: bytes(f.data[:f.len]).hex()
class Messages(unittest.TestCase):
    def test_maker_example_command(s):            # worked example on the moteus CAN page
        f = rm.Frame(); lib.rm_moteus_command(1, 3.456, 25.92, -1.76, byref(f)); s.assertEqual((f.id, hx(f)), (0x8001, "01000a07206000200150ff140400130d"))
    def test_maker_example_reply(s):
        r = rm.Reply(); lib.rm_moteus_parse(byref(rm.frame(0x100, bytes.fromhex("2404000a005000000170ff230d181400"))), 1, byref(r))
        s.assertEqual((r.valid, r.mode, r.fault), (1, 10, 0)); [s.assertAlmostEqual(a, b, 3) for a, b in ((r.pos_deg, 2.88), (r.vel_dps, 23.04), (r.torque_nm, -1.44), (r.volts, 12), (r.temp_c, 20))]
    def test_limited_command_length(s):
        f = rm.Frame(); lib.rm_moteus_command_limited(1, 0, 0, .17, byref(f)); s.assertEqual(f.len, 20); s.assertIn("05251100", hx(f)); lib.rm_moteus_stop(1, byref(f)); s.assertEqual(hx(f), "010000140400130d")
    def test_hello(s):
        a = rm.Info(0x12345678, 1, 1, 150, 150, 260); f = rm.Frame(); b = rm.Info(); lib.rm_hello_pack(byref(a), byref(f)); s.assertEqual(lib.rm_hello_unpack(byref(f), byref(b)), 1); s.assertEqual((b.serial, b.max_ma, b.vmax_dv), (0x12345678, 150, 260))
        f.data[0] = 0; s.assertEqual(lib.rm_hello_unpack(byref(f), byref(b)), 0)
    def test_id_with_1_percent_parts(s):
        for r, want in ((10e3, 1), (22e3, 2)):
            for a in (.99, 1.01):
                for b in (.99, 1.01): s.assertEqual(lib.rm_id_type(round(4095 * r * a / (r * a + 10e3 * b))), want)
        s.assertEqual([lib.rm_id_type(x) for x in (4095, 0, 2450)], [0, -1, -1])
class Recognition(unittest.TestCase):
    def test_sensor(s):
        b = Bench(module="sensor").step(400); s.assertEqual((b.state, b.error), (rm.RUN, "none")); s.assertTrue(b.nout.sensor_pins_on); s.assertEqual([x[1] for x in b.log], [0, 1, 2, 3, 4] if b.log[0][1] == 0 else [1, 2, 3, 4])
    def test_actuation_does_not_move_by_itself(s):
        b = Bench(module="actuation").step(3000); s.assertEqual(b.state, rm.RUN); s.assertEqual((b.pos, b.mode, b.m.state), (10., 0, 0))
    def test_wrong_modules(s):
        I = lambda **k: rm.Info(**{**dict(serial=1, type=1, version=1, max_ma=150, vmin_dv=150, vmax_dv=260), **k})
        for kw, e in ((dict(info=I(type=2)), "type"), (dict(info=I(version=9)), "version"), (dict(info=I(max_ma=6000)), "power"), (dict(info=I(vmax_dv=120)), "voltage"), (dict(allowed=0b100), "type")):
            b = Bench(module="sensor", **kw)
            for _ in range(2000): b.step(); s.assertFalse(b.out.vplus_en)
            s.assertEqual((b.state, b.error), (rm.FAULT, e))
    def test_shorted_id(s):
        b = Bench(module="sensor"); b.adc = 0; b.step(300); s.assertEqual(b.error, "id"); s.assertFalse(b.out.v5_en)
    def test_silent_module(s):
        b = Bench(module="sensor"); b.dead = True; b.step(2000); s.assertEqual(b.error, "no hello"); b = Bench(module="actuation"); b.dead = True; b.step(3000); s.assertEqual(b.error, "no hello"); s.assertFalse(b.out.vplus_en)
    def test_faults_switch_off_and_stay_off(s):
        for name, v, e in (("dead", True, "lost"), ("sw_fault", 1, "switch"), ("v5_fault", 1, "5 V"), ("temp", 960, "hot"), ("vbat", 160, "battery"), ("adc", 2815, "changed")):
            b = Bench(module="sensor").step(400); setattr(b, name, v); b.step(130); s.assertEqual(b.error, e, name); s.assertFalse(b.out.vplus_en); setattr(b, name, {"adc": None, "temp": 300, "vbat": 222}.get(name, 0)); b.step(3000); s.assertEqual(b.state, rm.FAULT); b.clear = 1; b.step(500); s.assertEqual(b.state, rm.RUN, name)
    def test_removal_within_2_ms(s):
        b = Bench(module="actuation").step(500); b.module = None; b.step(1); s.assertFalse(b.out.vplus_en or b.out.motor_allowed); b.step(1); s.assertEqual(b.state, rm.ABSENT)
    def test_long_current(s):
        b = Bench(module="actuation", ).step(500); b.load = 3500; b.step(200000); s.assertEqual(b.state, rm.RUN); b.load = 4800; b.step(200000); s.assertEqual(b.error, "current")
    def test_clock_overflow(s):
        b = Bench(module="actuation"); b.t = 2**32 - 300
        lib.rm_host_init(byref(b.h), byref(b.p)); b.h.t_last = b.t
        for _ in range(299): b.step()
        b.t = -1; b.step(2000); s.assertEqual(b.state, rm.RUN)
class Motor(unittest.TestCase):
    def ready(s): b = Bench(module="actuation").step(500); s.assertEqual(lib.rm_motor_start(byref(b.m), b.t), 1); return b
    def drive(s, b, deg, ms):
        tr = []
        for _ in range(ms // 100): lib.rm_motor_target(byref(b.m), deg, b.t); [tr.append((b.step(20), b.m.pos, b.m.vel)[1:]) for _ in range(5)]
        return tr
    def test_move_and_limits(s):
        b = s.ready(); tr = s.drive(b, 120, 3000); s.assertAlmostEqual(b.pos, 120, 1); s.assertLessEqual(max(v for _, v in tr), 90.01); s.assertLess(max(p for p, _ in tr), 120.05)
        acc = max(abs(y[1] - x[1]) / .02 for x, y in zip(tr, tr[1:])); s.assertLessEqual(acc, 361)
        for bad in (300, -50, math.nan, math.inf): s.assertEqual(lib.rm_motor_target(byref(b.m), bad, b.t), 0)
    def test_no_fresh_command_stops_inside_limits(s):
        b = s.ready(); lib.rm_motor_target(byref(b.m), 200, b.t); b.step(1500); p = b.pos; b.step(500); s.assertEqual(b.pos, p); s.assertLess(p, 120)
    def test_faults(s):
        for name, e in (("mfault", 2), ("jam", 5)):
            b = s.ready(); lib.rm_motor_target(byref(b.m), 100, b.t); setattr(b, name, 1)
            for _ in range(8): lib.rm_motor_target(byref(b.m), 100, b.t); b.step(100)
            s.assertEqual((b.m.state, b.m.error), (3, e), name); s.assertEqual(b.tx.data[2], 0)
    def test_silent_motor(s):                      # the power module notices first and removes the supply
        b = s.ready(); b.mute = True; b.step(120); s.assertEqual((b.error, b.m.state), ("lost", 0)); s.assertFalse(b.out.vplus_en)
    def test_silent_motor_without_power_module(s):
        b = s.ready()
        for _ in range(7): b.t += 20; lib.rm_motor_step(byref(b.m), 1, b.t, byref(b.tx))
        s.assertEqual((b.m.state, b.m.error), (3, 1))
    def test_start_outside_limits_refused(s):
        b = Bench(module="actuation"); b.pos = 250; b.step(500); s.assertEqual(lib.rm_motor_start(byref(b.m), b.t), 0); s.assertEqual(b.m.error, 3)
class Landing(unittest.TestCase):
    def run_(s, seq):
        l = rm.Land(); lib.rm_land_init(byref(l)); t = 0; out = []
        for ms, valid, mm, g, dps in seq:
            for _ in range(ms // 10): t += 10; out.append(lib.rm_land_step(byref(l), t, valid, mm, g, dps))
        return out
    def test_landing_flight_and_bump(s):
        s.assertTrue(s.run_([(1000, 1, 500, 1.1, 20), (300, 1, 60, 1.05, 10), (50, 1, 25, 2.5, 60), (800, 0, 0, 1.0, .5)])[-1])
        s.assertFalse(any(s.run_([(3000, 1, 300, 1.0, 1)]))); s.assertFalse(any(s.run_([(3000, 1, 60, 1.0, 1)]))); s.assertFalse(any(s.run_([(3000, 0, 0, 1.0, .5)])))
        s.assertFalse(s.run_([(300, 1, 60, 1, 10), (800, 0, 0, 1, .5), (200, 1, 400, 1.2, 10)])[-1])
class LinkWatch(unittest.TestCase):
    def test_ok_weak_lost_back(s):
        rnd = random.Random(3); l = rm.Link(); lib.rm_link_init(byref(l), 20, 500, 1000); t = 0; s.assertEqual(lib.rm_link_step(byref(l), 5000), 0); t = 5000
        def run(ms, p):
            nonlocal t; seen = set()
            for _ in range(ms):
                t += 1
                if t % 20 == 0 and rnd.random() < p: lib.rm_link_rx(byref(l), t)
                seen.add(lib.rm_link_step(byref(l), t))
            return seen
        run(20, 1); s.assertEqual(run(3000, 1), {1}); s.assertNotIn(3, run(5000, .95)); s.assertIn(2, run(4000, .4)); run(499, 0); run(30, 0); s.assertEqual(l.state, 3)
        s.assertEqual(run(900, 1), {3}); run(2500, 1); s.assertEqual(l.state, 1)
class RandomEvents(unittest.TestCase):
    def test_rules_never_broken(s):
        rnd = random.Random(7); runs = 0; seen = set()
        for k in range(150):
            b = Bench(module=rnd.choice([None, "sensor", "actuation"]), allowed=rnd.choice([0b110, 0b010, 0b100]))
            for _ in range(60):
                e = rnd.randrange(12)
                if e < 3: b.module = rnd.choice([None, "sensor", "actuation"]); b.adc = None; b.dead = False
                elif e == 3: b.adc = rnd.choice([None, rnd.randrange(4096)])
                elif e == 4: b.dead = rnd.random() < .5
                elif e == 5: b.sw_fault = rnd.random() < .5
                elif e == 6: b.v5_fault = rnd.random() < .3
                elif e == 7: b.temp = rnd.choice([300, 300, 990]); b.vbat = rnd.choice([222, 222, 150])
                elif e == 8: b.clear = 1
                elif e == 9: lib.rm_motor_start(byref(b.m), b.t)
                else: lib.rm_motor_target(byref(b.m), rnd.uniform(-90, 300), b.t)
                for _ in range(rnd.choice([1, 3, 40, 150])):
                    b.step(); runs += 1; o, h = b.out, b.h; seen.add(h.state); adc = b.adc if b.adc is not None else {None: 4095, "sensor": 2048, "actuation": 2815}[b.module]
                    if o.vplus_en: s.assertIn(h.state, (rm.POWER, rm.RUN)); s.assertLess(adc, 3809); s.assertTrue(b.p.allowed_types >> h.type & 1); s.assertTrue(h.type == 2 or h.have_info)
                    if o.motor_allowed: s.assertEqual((h.state, h.type), (rm.RUN, 2))
                    if h.state in (rm.FAULT, rm.ABSENT, rm.DETECTED): s.assertFalse(o.vplus_en or o.v5_en or o.chain_en)
                    if b.nout.sensor_pins_on: s.assertGreaterEqual(b.vp, 9)
                    if b.t % 20 == 0 and not o.motor_allowed and b.t % 40 == 0: pass
                    if b.m.state in (1, 2): s.assertTrue(-20 <= b.m.pos <= 200)
        s.assertGreater(runs, 300000); s.assertEqual(seen, set(range(6)))
if __name__ == "__main__": unittest.main()
