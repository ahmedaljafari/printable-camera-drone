"""Builds the C logic with gcc and makes it usable from Python, so tests and simulation run the same code as the boards.
Set RM_GCC to the path of gcc if it is not found."""
import ctypes as C, os, shutil, subprocess, tempfile, hashlib
from pathlib import Path
H = Path(__file__).resolve().parent
GCC = os.environ.get("RM_GCC") or shutil.which("gcc") or "C:/Program Files/Webots/msys64/mingw64/bin/gcc.exe"
def build():
    src = sorted(H.glob("*.c")); key = hashlib.md5(b"".join(p.read_bytes() for p in sorted(H.glob("*.[ch]")))).hexdigest()[:12]
    out = Path(tempfile.gettempdir()) / f"rm_core_{key}{'.dll' if os.name == 'nt' else '.so'}"
    if not out.exists():
        env = dict(os.environ, PATH=str(Path(GCC).parent) + os.pathsep + os.environ["PATH"]); tmp = out.with_suffix(f".{os.getpid()}")
        subprocess.run([GCC, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-missing-braces", "-shared", "-fPIC", "-o", str(tmp), *map(str, src), "-lm"], check=True, env=env); os.replace(tmp, out)
    return C.CDLL(str(out))
u8, u16, u32, f32, i16, dbl = C.c_uint8, C.c_uint16, C.c_uint32, C.c_float, C.c_int16, C.c_double
def S(name, *f): return type(name, (C.Structure,), {"_fields_": [(n, t) for ns, t in f for n in ns.split()]})
Frame = S("Frame", ("id", u32), ("len", u8), ("data", u8 * 64))
Info = S("Info", ("serial", u32), ("type version", u8), ("max_ma vmin_dv vmax_dv", u16))
Profile = S("Profile", ("allowed_types", u8), ("budget_ma", u16))
HostIn = S("HostIn", ("t_ms", u32), ("id_adc", u16), ("v5_fault sw_fault sw_good motor_alive clear", u8), ("bus_ma vbat_dv", u16), ("temp_dc", i16))
HostOut = S("HostOut", ("v5_en chain_en vplus_en motor_allowed send_accept warn", u8))
Host = S("Host", ("p", Profile), ("state error type", u8), ("t_state t_seen t_heart t_last", u32), ("i2", f32), ("info", Info), ("have_info absent_n", u8))
NodeIn = S("NodeIn", ("t_ms", u32), ("enable sens_ok accepted", u8)); NodeOut = S("NodeOut", ("send_hello send_heartbeat sensor_pins_on", u8)); Node = S("Node", ("state", u8), ("t_state t_tx", u32), ("started", u8))
Land = S("Land", ("dist_mm", f32), ("t_dist t_still", u32), ("near_seen landed", u8))
Link = S("Link", ("period_ms lost_ms back_ms", u16), ("quality", f32), ("t_rx t_slot t_good", u32), ("state got", u8))
Limits = S("Limits", ("min_deg max_deg max_dps max_dps2 max_nm max_error_deg", f32))
Reply = S("Reply", ("valid mode fault", u8), ("pos_deg vel_dps torque_nm volts temp_c", f32))
Motor = S("Motor", ("l", Limits), ("state error servo_id seen", u8), ("target pos vel", f32), ("t_last t_reply t_cmd t_follow t_start", u32), ("r", Reply))
Ident = S("Ident", ("a", dbl * 36), ("b", dbl * 6), ("yy", dbl), ("err2 rough w1 w2 peak", f32), ("sum last", f32 * 4), ("n k raw", u32))
lib = build(); P = C.POINTER
for n, a, r in [("rm_hello_pack", [P(Info), P(Frame)], None), ("rm_hello_unpack", [P(Frame), P(Info)], C.c_int), ("rm_id_type", [u16], C.c_int), ("rm_host_init", [P(Host), P(Profile)], None),
                ("rm_host_rx", [P(Host), P(Frame), u32], None), ("rm_host_step", [P(Host), P(HostIn), P(HostOut)], None), ("rm_node_init", [P(Node)], None), ("rm_node_step", [P(Node), P(NodeIn), P(NodeOut)], None),
                ("rm_land_init", [P(Land)], None), ("rm_land_step", [P(Land), u32, C.c_int, f32, f32, f32], C.c_int), ("rm_link_init", [P(Link), u16, u16, u16], None), ("rm_link_rx", [P(Link), u32], None), ("rm_link_step", [P(Link), u32], C.c_int), ("rm_moteus_command", [u8, f32, f32, f32, P(Frame)], None),
                ("rm_moteus_command_limited", [u8, f32, f32, f32, P(Frame)], None), ("rm_moteus_stop", [u8, P(Frame)], None), ("rm_moteus_parse", [P(Frame), u8, P(Reply)], None), ("rm_motor_init", [P(Motor), P(Limits), u8], None),
                ("rm_motor_start", [P(Motor), u32], C.c_int), ("rm_motor_target", [P(Motor), f32, u32], C.c_int), ("rm_motor_stop", [P(Motor)], None), ("rm_motor_rx", [P(Motor), P(Frame), u32], None),
                ("rm_motor_step", [P(Motor), C.c_int, u32, P(Frame)], None), ("rm_ident_init", [P(Ident)], None), ("rm_ident_add", [P(Ident), f32, f32, f32, f32, f32], None), ("rm_ident_features", [P(Ident), P(f32)], C.c_int)]:
    g = getattr(lib, n); g.argtypes = a; g.restype = r
ABSENT, DETECTED, WAKE, POWER, RUN, FAULT = range(6)
E = ["none", "id", "no hello", "type", "version", "power", "voltage", "5 V", "switch", "no power", "lost", "hot", "current", "battery", "changed"]
def reply_frame(servo, mode, pos, vel, tq, volts=22, temp=25, fault=0):
    import struct
    q = lambda x, k: max(-32767, min(32767, round(x / k)))
    d = bytes([0x24, 4, 0]) + struct.pack("<hhhh", mode, q(pos, .036), q(vel, .09), q(tq, .01)) + bytes([0x23, 0x0d]) + struct.pack("<bbB", round(volts * 2), round(temp), fault)
    return frame(servo << 8, d)
def frame(i, d):
    f = Frame(); f.id = i; f.len = len(d); f.data[:len(d)] = list(d); return f
