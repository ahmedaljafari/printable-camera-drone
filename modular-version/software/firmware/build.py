"""Builds the two programs: python build.py. Needs arm-none-eabi-gcc (the one from the Arduino IDE is found by itself), or set ARM_GCC."""
import os, shutil, subprocess; from pathlib import Path
H = Path(__file__).resolve().parent; OUT = H / "output"
def gcc():
    found = os.environ.get("ARM_GCC") or shutil.which("arm-none-eabi-gcc")
    if not found: found = next((str(p) for p in sorted((Path(os.environ.get("LOCALAPPDATA", "")) / "Arduino15/packages").glob("*/tools/arm-none-eabi-gcc/*/bin/arm-none-eabi-gcc*")) if p.stem == "arm-none-eabi-gcc"), None)
    return found
BOARDS = {"power": ("MODULE_P", "-mcpu=cortex-m4 -mfpu=fpv4-sp-d16", 128, 32), "sensor": ("MODULE_S", "-mcpu=cortex-m33 -mfpu=fpv5-sp-d16", 2048, 640)}
def build(name):
    g = gcc(); d, cpu, flash, ram = BOARDS[name]; OUT.mkdir(exist_ok=True); elf = OUT / f"{name}.elf"
    if not g: raise SystemExit("arm-none-eabi-gcc not found")
    script = OUT / f"{name}.ld"; script.write_text((H / "link.ld").read_text().replace("FLASH_SIZE", f"{flash}K").replace("RAM_SIZE", f"{ram}K"))
    subprocess.run([g, f"-D{d}", *cpu.split(), "-mthumb", "-mfloat-abi=hard", "-std=c99", "-Os", "-g", "-Wall", "-Wextra", "-Werror", "-Wno-missing-braces", "-ffunction-sections", "-fdata-sections", "-Wl,--gc-sections",
                    "-nostartfiles", "--specs=nano.specs", "--specs=nosys.specs", "-T", str(script), *(str(H / f) for f in ("start.c", "chip.c", f"{name}.c", "../core/rm_core.c")), "-lm", "-o", str(elf)], check=True)
    script.unlink(); tool = lambda t: str(Path(g).with_name(Path(g).name.replace("gcc", t)))
    subprocess.run([tool("objcopy"), "-O", "ihex", str(elf), str(elf.with_suffix(".hex"))], check=True)
    t, da, b = map(int, subprocess.run([tool("size"), str(elf)], check=True, capture_output=True, text=True).stdout.splitlines()[1].split()[:3])
    return dict(program=t + da, flash=flash * 1024, memory=da + b, ram=ram * 1024)
if __name__ == "__main__":
    for n in BOARDS: r = build(n); print(f"{n}: program {r['program']} of {r['flash']} bytes, memory {r['memory']} of {r['ram']} bytes")
