"""Colour pattern for a fabric cover on ground equipment (the base of the antenna turntable), made from a photo of the place.
Passive printed fabric only. Finds the main colours with k-means and fills a seamless tile with them in the same shares.
Run: python software/camouflage/pattern.py photo.jpg        without a photo it uses an artificial test scene"""
import sys, json, numpy as np; from pathlib import Path
from PIL import Image; from sklearn.cluster import KMeans
H = Path(__file__).resolve().parent; OUT = H / "output"
M = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]]); WP = M.sum(1)
def lab(rgb):
    c = np.asarray(rgb, float) / 255; c = np.where(c > .04045, ((c + .055) / 1.055)**2.4, c / 12.92) @ M.T / WP; f = np.where(c > .008856, np.cbrt(c), 7.787 * c + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
def noise(rng, n, size):                                    # smooth random field without seams
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))); z = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-(k * size)**2 * 4)).real; return (z - z.mean()) / z.std()
def scene(rng, n=400):                                       # artificial grass, soil and shade
    a, b = noise(rng, n, 40), noise(rng, n, 5); c = np.array([[86, 98, 52], [122, 126, 74], [104, 86, 60], [48, 56, 36]], float); i = np.where(a > .8, 2, np.where(b > .7, 1, np.where(b < -.9, 3, 0))); return np.clip(c[i] + rng.normal(0, 9, (n, n, 1)), 0, 255).astype(np.uint8)
def make(img, k=5, n=600, seed=0):
    rng = np.random.default_rng(seed); px = img.reshape(-1, 3); px = px[rng.choice(len(px), min(20000, len(px)), False)]; L = lab(px); km = KMeans(k, n_init=4, random_state=0).fit(L)
    pal = np.array([np.median(px[km.labels_ == i], 0) for i in range(k)]); share = np.bincount(km.labels_, minlength=k) / len(px); o = np.argsort(-share); pal, share = pal[o], share[o]
    tile = np.zeros((n, n), int); free = np.ones((n, n), bool)
    for i in range(k - 1, 0, -1):                           # rare colours first, large and small shapes mixed
        z = noise(rng, n, n / 9) + .7 * noise(rng, n, n / 28); lim = np.quantile(z[free], 1 - share[i] / share[:i + 1].sum()); m = free & (z > lim); tile[m] = i; free &= ~m
    return pal, share, pal[tile].astype(np.uint8)
def distance(a, b, seed=1):                                  # difference between two sets of colours (sliced, in Lab units)
    rng = np.random.default_rng(seed); d = rng.normal(size=(64, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); f = lambda x: np.quantile(lab(x.reshape(-1, 3)) @ d.T, np.linspace(.01, .99, 99), axis=0); return float(np.abs(f(a) - f(b)).mean())
def cover():                                                 # cut drawing: box cover 166 x 96 x 45 mm, 75 mm opening for the motor, vent slots, cable notch at the lower edge of one end
    w, l, h = 166, 96, 45; e = f'<path d="M{h} 0h{w}v{h}h{h}v{l}h-{h}v{h}h-{w}v-{h}h-{h}v-{l}h{h}z"/><circle cx="{h + 3 + 117}" cy="{h + l / 2}" r="37.5"/><rect x="0" y="{h + l / 2 - 10}" width="10" height="20"/>'
    v = "".join(f'<rect x="{h + 20 + 14 * i}" y="{y}" width="8" height="3" rx="1.5"/>' for i in range(10) for y in (h - 30, h - 20, h + l + 17, h + l + 27)); return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w + 2 * h}mm" height="{l + 2 * h}mm" viewBox="-1 -1 {w + 2 * h + 2} {l + 2 * h + 2}"><g fill="none" stroke="#000" stroke-width=".4">{e}<g stroke-dasharray="3 2"><rect x="{h}" y="{h}" width="{w}" height="{l}"/></g>{v}</g></svg>'
if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); photo = len(sys.argv) > 1; img = np.asarray(Image.open(sys.argv[1]).convert("RGB").resize((400, 400))) if photo else scene(np.random.default_rng(3))
    pal, share, tile = make(img); Image.fromarray(tile).save(OUT / "pattern_300mm.png", dpi=(50.8, 50.8)); (OUT / "cover_cut.svg").write_text(cover()); plain = np.full((50, 50, 3), 128, np.uint8)
    r = {"scene": "photo" if photo else "artificial test scene, no real photo", "colours": [{"rgb": p.astype(int).tolist(), "share": round(float(s), 2)} for p, s in zip(pal, share)], "colour_difference": {"plain grey": round(distance(img, plain), 1), "pattern": round(distance(img, tile), 1)},
         "seam_check": round(float(np.abs(tile[0].astype(int) - tile[-1]).mean() / max(1e-9, np.abs(np.diff(tile.astype(int), axis=0)).mean())), 1)}
    (OUT / "result.json").write_text(json.dumps(r, indent=1) + "\n"); print(json.dumps(r)); o = Image.new("RGB", (1240, 600), "white"); o.paste(Image.fromarray(img).resize((600, 600)), (0, 0)); o.paste(Image.fromarray(tile), (640, 0)); o.save(OUT / "scene_and_pattern.png")
