"""Virtual test bench: the power module's logic, a sensor or actuation module below it, supply switches and the CAN bus."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
import rm; from rm import lib
from ctypes import byref
ADC = {None: 4095, "sensor": 2048, "actuation": 2815}
class Bench:
    def __init__(s, allowed=0b110, budget=4900, module=None, vbat=222, info=None):
        s.p = rm.Profile(allowed, budget); s.h = rm.Host(); lib.rm_host_init(byref(s.h), byref(s.p)); s.t = 0; s.module = module; s.vbat = vbat
        s.info = info or rm.Info(serial=1, type=1, version=1, max_ma=150, vmin_dv=150, vmax_dv=260); s.node = rm.Node(); lib.rm_node_init(byref(s.node))
        s.out = rm.HostOut(); s.adc = None; s.dead = False; s.sw_fault = s.v5_fault = 0; s.no_power = False; s.load = 100; s.temp = 300; s.clear = 0; s.vp = 0; s.accepted = 0; s.t_acc = -999; s.log = []; s.nout = rm.NodeOut()
        s.lim = rm.Limits(-20, 200, 90, 360, .17, 15); s.m = rm.Motor(); lib.rm_motor_init(byref(s.m), byref(s.lim), 1); s.pos = 10.; s.mode = 0; s.jam = False; s.mfault = 0; s.tx = rm.Frame(); s.mute = False
    def step(s, n=1):
        for _ in range(n):
            s.t += 1; o = s.out; v5 = o.v5_en and not s.v5_fault and s.module
            s.vp = min(s.vp + 1, 20) if o.vplus_en and not s.sw_fault and not s.no_power else 0; good = s.vp >= 10
            if s.module == "sensor":
                i = rm.NodeIn(s.t, 1 if v5 and o.chain_en and not s.dead else 0, 1 if good else 0, 1 if s.t - s.t_acc < 200 else 0); lib.rm_node_step(byref(s.node), byref(i), byref(s.nout))
                if s.nout.send_hello: f = rm.Frame(); lib.rm_hello_pack(byref(s.info), byref(f)); lib.rm_host_rx(byref(s.h), byref(f), s.t)
                if s.nout.send_heartbeat: lib.rm_host_rx(byref(s.h), byref(rm.frame(0x212, b"\0")), s.t)
            else: lib.rm_node_init(byref(s.node)); s.nout = rm.NodeOut()
            alive = s.module == "actuation" and s.vp >= 15 and not s.dead and not s.mute
            if not alive and s.vp < 15: s.mode = 0
            if s.t % 20 == 0:
                lib.rm_motor_step(byref(s.m), o.motor_allowed, s.t, byref(s.tx)); d = bytes(s.tx.data[:s.tx.len])
                if alive:
                    s.mode = d[2]
                    if s.mode == 10 and not s.jam: s.pos = int.from_bytes(d[5:7], "little", signed=True) * .036
                    lib.rm_motor_rx(byref(s.m), byref(rm.reply_frame(1, s.mode, s.pos, 0, 0, fault=s.mfault)), s.t)
            i = rm.HostIn(s.t, s.adc if s.adc is not None else ADC[s.module], s.v5_fault, s.sw_fault, 1 if good else 0, 1 if alive else 0, s.clear, s.load if o.vplus_en else 0, s.vbat, s.temp)
            lib.rm_host_step(byref(s.h), byref(i), byref(s.out)); s.clear = 0
            if s.out.send_accept: s.t_acc = s.t
            if not s.log or s.log[-1][1] != s.h.state: s.log.append((s.t, s.h.state))
        return s
    @property
    def state(s): return s.h.state
    @property
    def error(s): return rm.E[s.h.error]
