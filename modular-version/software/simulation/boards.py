"""Virtual copies of boards P and S. The real program of each board runs here unchanged; only the register accesses go to these models.
The models are strict: a part used before its clock is on, or in a wrong order, is recorded as an error."""
import ctypes as C, hashlib, os, subprocess, tempfile; from pathlib import Path; import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core")); import rm
F = Path(__file__).resolve().parents[1] / "firmware"
RD, WR = C.CFUNCTYPE(C.c_uint32, C.c_uint32), C.CFUNCTYPE(None, C.c_uint32, C.c_uint32)
LEN = [0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 20, 24, 32, 48, 64]; pin = lambda s: (ord(s[0]) - 65) * 16 + int(s[1:])
def build(name, copy):
    files = [F / "chip.c", F / f"{name}.c", F / "../core/rm_core.c"]; key = hashlib.md5(b"".join(p.read_bytes() for p in files + [F / "chip.h", F / "../core/rm_core.h", F / "../core/rm_board.h"])).hexdigest()[:10]
    out = Path(tempfile.gettempdir()) / f"rm_{name}_{key}_{copy}{'.dll' if os.name == 'nt' else '.so'}"          # one file per virtual board: each needs its own memory
    if not out.exists():
        env = dict(os.environ, PATH=str(Path(rm.GCC).parent) + os.pathsep + os.environ["PATH"]); tmp = out.with_suffix(f".{os.getpid()}")
        subprocess.run([rm.GCC, "-DHOST_TEST", "-DMODULE_P" if name == "power" else "-DMODULE_S", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-missing-braces", "-shared", "-fPIC", *(["-Wl,--export-all-symbols"] if os.name == "nt" else []), "-o", str(tmp), *map(str, files), "-lm"], check=True, env=env); os.replace(tmp, out)
    return C.CDLL(str(out))
class Chip:
    P = name = None
    def __init__(s, copy=0):
        s.lib = build(s.name, copy); s.errors = []; s.crystal = True; s.sent = []; s.reset()
        s._r, s._w = RD(s.rd), WR(s.wr); s.lib.board_step.argtypes = [C.c_uint32]
        C.c_void_p.in_dll(s.lib, "sim_rd").value = C.cast(s._r, C.c_void_p).value; C.c_void_p.in_dll(s.lib, "sim_wr").value = C.cast(s._w, C.c_void_p).value
    def bad(s, t):
        if t not in s.errors: s.errors.append(t)
    def reset(s):
        s.m = {}; s.fifo = []; s.waiting = []; s.level = {}; s.feeds = 0; s.odr = [0] * 3; s.mode = [0xABFFFFFF if s.name == "power" else 0xFFFFFFFF, 0xFFFFFEBF, 0xFFFFFFFF]; s.adc = {}
    # what the outside sees
    def md(s, p): return s.mode[p >> 4] >> 2 * (p & 15) & 3
    def out(s, p, idle=0): return s.odr[p >> 4] >> (p & 15) & 1 if s.md(p) == 1 else idle
    def rd(s, a):
        try: return s.read(a) & 0xFFFFFFFF
        except Exception as e: s.bad(repr(e)); return 0
    def wr(s, a, v):
        try: s.write(a, v)
        except Exception as e: s.bad(repr(e))
    def clocked(s, reg, bit, what):
        if not s.m.get(s.RCC + reg, 0) >> bit & 1: s.bad(f"{what} used without its clock")
    def port(s, a):
        i, r = divmod(a - s.GPIO, 0x400); s.clocked(s.EN_GPIO, i, f"port {'ABC'[i]}"); return i, r
    def read(s, a):
        if s.GPIO <= a < s.GPIO + 0xC00:
            i, r = s.port(a)
            if r == 0: return s.mode[i]
            if r == 0x10: return sum((s.out(i * 16 + b) if s.md(i * 16 + b) == 1 and not s.m.get(s.GPIO + 0x400 * i + 4, 0) >> b & 1 else s.level.get(i * 16 + b, 0) if s.md(i * 16 + b) != 3 else 0) << b for b in range(16))
            return s.m.get(a, 0)
        if a == s.RCC: v = s.m.get(a, 0); return v | (1 << 17 if v >> 16 & 1 and s.crystal else 0)
        if a == s.CFGR: v = s.m.get(a, 0); return v | (v & 3) << s.SWS
        if s.CAN <= a < s.CAN + 0x400:
            s.clocked(s.EN_CAN, s.CANBIT, "CAN"); r = a - s.CAN
            if r == 0x90: return len(s.fifo) | s.m.get("get", 0) << 8
            if r == 0xC4: return (1 << 21 if len(s.waiting) == 3 else 0) | s.m.get("put", 0) << 16
            if r == 0x44: return s.m.get("busoff", 0) << 7
        if s.UID <= a < s.UID + 12: return 0x12340000 + a - s.UID + s.serial
        return s.special_read(a)
    def special_read(s, a): return s.m.get(a, 0)
    def write(s, a, v):
        if s.GPIO <= a < s.GPIO + 0xC00:
            i, r = s.port(a)
            if r == 0: s.mode[i] = v
            elif r == 0x18: s.odr[i] = (s.odr[i] | v & 0xFFFF) & ~(v >> 16 & ~v & 0xFFFF); s.edge()
            else: s.m[a] = v
            return
        if a == 0x40003000: s.feeds += v == 0xAAAA; return
        if s.CAN <= a < s.CAN + 0x400:
            s.clocked(s.EN_CAN, s.CANBIT, "CAN"); r = a - s.CAN; init = s.m.get(s.CAN + 0x18, 1)
            if r in (0x0C, 0x1C, 0x80) and init & 3 != 3: s.bad("CAN settings changed outside configuration mode")
            if r == 0x18:
                if v & 0x300 and not (v & 2 or init & 2): s.bad("CAN FD bit set too early")
                if not v & 1: s.m["busoff"] = 0; v &= ~2
            if r == 0x94: s.fifo.pop(0); s.m["get"] = (s.m.get("get", 0) + 1) % 3; return
            if r == 0xCC: i = v.bit_length() - 1; s.waiting.append(s.element(i)); s.m["put"] = (i + 1) % 3; return
            if r == 0xD0: s.waiting.clear(); return
        s.m[a] = v
    def element(s, i):
        b = s.RAM + 0x278 + 72 * i; w0, w1 = s.m[b], s.m[b + 4]; n = LEN[w1 >> 16 & 15]
        if not w1 >> 21 & 1 and n > 8: s.bad("long frame without the FD mark")
        return w0 >> 18 & 0x7FF, b"".join(s.m[b + 8 + k].to_bytes(4, "little") for k in range(0, n, 4))[:n]
    def receive(s, f):
        ccr, bit, dbit = (s.m.get(s.CAN + r, 0) for r in (0x18, 0x1C, 0x0C))
        clocks = lambda x, a, b: 1 + (x >> 8 & a) + 1 + (x & b if b == 127 else x >> 4 & 15) + 1
        if ccr & 1 or not ccr >> 8 & 1 or clocks(bit, 255, 127) != 16 or clocks(dbit, 31, 15) != 16: s.bad("CAN is not set to 1 Mbit/s FD"); return
        if len(s.fifo) == 3: return
        i = (s.m.get("get", 0) + len(s.fifo)) % 3; b = s.RAM + 0xB0 + 72 * i; d = f[1].ljust(64, b"\0"); s.m[b] = f[0] << 18; s.m[b + 4] = LEN.index(len(f[1])) << 16 | 1 << 21; s.fifo.append(i)
        for k in range(0, 64, 4): s.m[b + 8 + k] = int.from_bytes(d[k:k + 4], "little")
    def edge(s): pass
    def step(s, t): s.lib.board_step(t & 0xFFFFFFFF)
class Power(Chip):
    name = "power"; RCC, CFGR, SWS, GPIO, CAN, RAM, UID, EN_GPIO, EN_CAN, CANBIT, serial = 0x40021000, 0x40021008, 2, 0x48000000, 0x40006400, 0x4000A400, 0x1FFF7590, 0x4C, 0x58, 25, 0
    volts = None; adc_dead = False
    def write(s, a, v):
        if 0x50000000 <= a < 0x50000200:
            s.clocked(0x4C, 13, "ADC"); b, r = a & ~0xFF, a & 0xFF; q = s.adc.setdefault(b, dict(reg=0, cal=0, on=0, ready=0))
            if r == 8:
                q["reg"] = v >> 28 & 1 and not v >> 29 & 1
                if v >> 31: q["cal"] = q["reg"] or s.bad("ADC calibrated without its regulator")
                if v & 1: q["on"] = q["cal"] or s.bad("ADC switched on without calibration")
                if v & 4:
                    if not (q["on"] and q["reg"]): s.bad("ADC started while off")
                    ch = s.m.get(b + 0x30, 0) >> 6 & 31; key = {(0, k): k - 1 for k in (1, 2, 3, 4)}.get((b & 0x100, ch), 4 if (b & 0x100, ch) == (0x100, 17) else None)
                    if key is None: s.bad("wrong analog input"); return
                    if s.md(key) != 3: s.bad("analog pin not set to analog")
                    smp = s.m.get(b + 0x14, 0) >> 3 * ch & 7 if ch < 10 else s.m.get(b + 0x18, 0) >> 3 * (ch - 10) & 7
                    if smp < 4: s.bad("sampling time too short")
                    s.m[b + 0x40] = max(0, min(4095, round(s.volts[key] / 3.3 * 4095))); q["ready"] = not s.adc_dead
                return
            if r == 0: q["ready"] = 0 if v & 4 else q["ready"]; return
        s.m[a] = v if a in (0x50000308,) or a >= 0x50000200 or a < 0x50000000 or a & 0xFF != 0 else 0
        if not 0x50000000 <= a < 0x50000400: super().write(a, v)
    def special_read(s, a):
        if 0x50000000 <= a < 0x50000200:
            q = s.adc.get(a & ~0xFF, {})
            if a & 0xFF == 0: return (1 if q.get("on") else 0) | (4 if q.get("ready") else 0)
            if a & 0xFF == 8: return s.m.get(a, 0) & ~(1 << 31)
        return s.m.get(a, 0)
class Sensor(Chip):
    name = "sensor"; RCC, CFGR, SWS, GPIO, CAN, RAM, UID, EN_GPIO, EN_CAN, CANBIT, serial = 0x44020C00, 0x44020C1C, 3, 0x42020000, 0x4000A400, 0x4000AC00, 0x08FFF800, 0x8C, 0xA0, 9, 0
    CS, SCK, MISO, MOSI, SCL, SDA = map(pin, ("B1", "B13", "B14", "B15", "B10", "B12")); camera = distance = motion = True; acc, gyro, temp = (0, 0, 1000), (0, 0, 0), 25   # 0.001 g, degrees per second
    LATE = [pin(x) for x in "A0 C0 C1 C2 C3 A4 A6 B7 A8 C6 C7 C8 C9 C11 B6 B8 B4 B10 B12".split()]
    def reset(s): super().reset(); s.sp = dict(k=1, cs=1, n=0, sh=0, reg=None, out=0); s.r = {0x0F: 0x6C}; s.ic = dict(c=1, d=1, st=None, n=0, sh=0, dev=None, drive=1, got=[], reg={}); s.sens = 0
    def imu(s, r):
        if r in s.r and r < 0x20: return s.r[r]
        if not 0x20 <= r < 0x2E: return 0
        fs, on = s.r.get(0x10, 0), s.r.get(0x11, 0)
        v = [(s.temp - 25) * 256, *(round(x / .035) for x in s.gyro), *(round(x / .244) for x in s.acc)] if fs == 0x4C and on == 0x48 else [0] * 7
        return (max(-32768, min(32767, int(v[(r - 0x20) >> 1]))) & 0xFFFF) >> 8 * (r & 1) & 255
    def edge(s):
        q = s.sp; k, cs = s.out(s.SCK, 1), s.out(s.CS, 1)
        if cs: q.update(n=0, reg=None, cs=1, k=k); s.level[s.MISO] = 0
        elif s.motion:
            if q["cs"]: q.update(cs=0, n=0, sh=0, reg=None); q["k"] = k if not k else 1
            if q["k"] and not k and q["reg"] is not None and q["reg"] & 128:
                b = q["n"] % 8; s.level[s.MISO] = s.imu((q["reg"] & 127) + q["n"] // 8 - 1) >> 7 - b & 1
            if not q["k"] and k:
                q["sh"] = (q["sh"] << 1 | s.out(s.MOSI)) & 255; q["n"] += 1
                if q["n"] == 8: q["reg"] = q["sh"]
                elif q["n"] % 8 == 0 and not q["reg"] & 128: s.r[(q["reg"] & 127) + q["n"] // 8 - 2] = q["sh"]
            q["k"] = k
        s.i2c()
    def i2c(s):                                    # both answer on one bus; pulled up only when the sensors have supply
        q = s.ic; up = 1 if s.sens else 0; c, d = s.out(s.SCL, 1) & up, s.out(s.SDA, 1) & up
        if (s.md(s.SCL) == 1 and not s.m.get(s.GPIO + 0x404, 0) >> 10 & 1) or (s.md(s.SDA) == 1 and not s.m.get(s.GPIO + 0x404, 0) >> 12 & 1): s.bad("bus pins must be open drain")
        if c and q["c"] and q["d"] and not d: q.update(st="adr", n=0, sh=0, drive=1, got=[])
        elif c and q["c"] and not q["d"] and d: q.update(st=None, drive=1)
        elif c and not q["c"] and q["st"]:
            q["n"] += 1
            if q["n"] <= 8 and q["st"] != "read": q["sh"] = (q["sh"] << 1 | d) & 255
        elif not c and q["c"] and q["st"]:
            if q["n"] == 8 and q["st"] != "read":
                v = q["sh"]
                if q["st"] == "adr": q["dev"] = v >> 1; here = {0x30: s.camera and s.md(pin("A8")) == 2 and s.m.get(s.RCC + 0x1C, 0) >> 18 == 1 | 2 << 4, 0x29: s.distance}.get(v >> 1, False); q["next"] = ("read" if v & 1 else "data") if here else None
                else: q["got"].append(v); q["next"] = "data"
                q["drive"] = 0 if q["next"] else 1
            elif q["n"] == 9: q["st"], q["n"], q["sh"] = q["next"], 0, 0; q["drive"] = 1; q["got"] and q["reg"].__setitem__(q["dev"], list(q["got"]))
            if q["st"] == "read":
                g = q["reg"].get(q["dev"], []); val = 0x26 if q["dev"] == 0x30 and g == [0x0A] else 0xF0 if q["dev"] == 0x29 and g == [0, 0] else 0; q["next"] = None; q["drive"] = val >> 7 - q["n"] & 1 if q["n"] < 8 else 1
        q["c"], q["d"] = c, d; s.level[s.SDA] = d & q["drive"] & up
class Pair:
    """Both boards, the plug between them and the supplies."""
    def __init__(s, sensor=True, r_id=10e3, copy=0):
        s.p, s.s = Power(copy), Sensor(copy); s.t = 0; s.plugged = sensor; s.r_id = r_id; s.vbat = 22.2; s.vout = 0.; s.amps = .1; s.temp = 30.; s.sw_fault = s.v5_fault = s.no_power = s.flag_only = False; s.cut = False; s.sensor_on = False; s.up = 0; s.log = []; s.hot = 0; s.frames = []; s.powered()
        s.ok = s.p.lib.board_init()
    def powered(s):
        import math
        i = s.amps if s.vout > 1 else 0; ntc = 10e3 * math.exp(3380 * (1 / (s.temp + 273.15) - 1 / 298.15)); r = s.r_id if s.plugged else 1e12
        s.p.volts = [i * 27.9e-6 * 8060, s.vbat / 11, s.vout / 11, 3.3 * r / (r + 1e4), 3.3 * ntc / (ntc + 1e4)]
        s.p.level.update({pin("A7"): 0 if s.sw_fault or s.flag_only else 1, pin("B0"): 1 if s.vout > 16.8 else 0, pin("A9"): 0 if s.v5_fault else 1})
    def step(s, n=1):
        P = lambda x: s.p.out(pin(x))
        for _ in range(n):
            s.t += 1; vp = P("A6") and not s.sw_fault and not s.no_power; s.vout = min(s.vbat, s.vout + s.vbat / 52) if vp else 0.       # 52 ms soft start
            v5 = P("A8") and not s.v5_fault and s.plugged; s.powered(); s.p.step(s.t)
            if not s.plugged and s.t - getattr(s, "gone", s.t) > 2 and s.vout: s.hot += 1
            if v5 and not s.sensor_on: s.sensor_on = True; s.s.reset(); s.s.lib.board_init()
            if not v5: s.sensor_on = False; s.s.waiting.clear(); s.s.fifo.clear()
            if s.sensor_on:
                s.s.sens = 1 if s.vout > 15.1 else 0; s.s.level.update({pin("A1"): P("A10"), pin("A2"): s.s.sens}); s.s.step(s.t)
                if not s.s.sens and any(s.s.md(x) != 3 for x in s.s.LATE): s.s.bad("sensor pin driven without sensor supply")
            joined = s.sensor_on and s.plugged and not s.cut                      # a frame leaves only if somebody confirms it
            for a, b in ((s.p, s.s), (s.s, s.p)):
                if joined:
                    for f in a.waiting: b.receive(f); s.frames.append((s.t, *f))
                    a.waiting.clear()
            st = s.p.lib.test_state()
            if not s.log or s.log[-1][1] != st: s.log.append((s.t, st))
        return s
    def remove(s): s.plugged = False; s.gone = s.t
    state = property(lambda s: s.p.lib.test_state()); error = property(lambda s: rm.E[s.p.lib.test_error()]); vplus = property(lambda s: s.p.out(pin("A6")))
    def values(s):
        import struct; b = (C.c_uint8 * 16)(); s.p.lib.test_sensor(b); f, t, _, *v = struct.unpack("<Bbh6h", bytes(b)); return dict(flags=f, temp=t, acc=v[:3], gyro=v[3:])
