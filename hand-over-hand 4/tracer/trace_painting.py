"""
trace_painting.py — trace the visible brush marks of a painting from a photograph.

Hand Over Hand (Rui Ma and Jingyi Mao, MoMA x Anthropic Creative Sprint, December 2026).
Code written with Claude for the project. Image analysis only: it reads a photograph of a
painting and nothing else.

How it works
  1. The image is converted to CIELAB colour and lightly blurred.
  2. Orientation field: in every small neighbourhood the structure tensor gives the direction
     in which brightness changes least. That is taken as the direction the paint runs.
  3. Streamline tracing: from seed points (most clearly oriented first), the program walks
     along that direction both ways. It stops when the colour differs from the colour it
     started with by more than a threshold (a "colour jump"), or when it runs into a mark
     already traced. One walk = one mark.
  4. Marks shorter than about 3.5 mm (scaled by mark width) are dropped.
  5. Each mark keeps its path (in cm), its width (cm) and its median colour.

Two numbers change per painting:
  colour_step  how much the colour (CIELAB delta E) must change before a mark ends.
               The tracer stops at half of this value.
  mark_width   the painting's typical mark width in mm. Every length in the tracer
               is scaled by mark_width / 3.0.

Values used on handoverhand.awisehorse.com ("One algorithm, thirteen paintings"):
  The Starry Night 11.9 / 3.0      The Olive Trees 11.4 / 4.3
  Water Lilies 4.8 / 4.7           Agapanthus 5.9 / 4.4
  Grandcamp, Evening 5.5 / 2.0     Opus 217 (Feneon) 14.8 / 3.1
  Les Demoiselles 5.2 / 20.3       The Red Studio 2.3 / 7.5
  The Piano Lesson 1.8 / 6.6       The City Rises 7.7 / 5.8
  Hope, II 6.0 / 1.8               The Sleeping Gypsy 3.0 / 19.7
  Composition with Red and Blue 0.8 / 5.8

pixels_per_cm = image width in pixels / painting width in cm
(The Starry Night is 92.1 cm wide; the painting sizes are on moma.org.)

Usage
  pip install numpy scipy pillow
  python3 trace_painting.py IMAGE PIXELS_PER_CM COLOUR_STEP MARK_WIDTH_MM [OUT_PREFIX]

  e.g. python3 trace_painting.py starry.jpg 13.9 11.9 3.0 starry

Output
  OUT_PREFIX_marks.json   every mark: points (cm), width (cm), length (cm), colour (RGB)
  OUT_PREFIX_marks.png    the marks redrawn on a dark ground, each in its own colour and width

Note: on a low-resolution photograph the finest marks are lost, and where paint is laid in
overlapping layers the tracer finds the visible pieces of strokes, not whole strokes.
"""
import sys, math, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

Image.MAX_IMAGE_PIXELS = None
TILE_PX = 820  # tile size in pixels; tiles overlap so marks are not cut at the edges


def rgb_to_lab(rgb):
    a = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]], np.float32)
    x = a @ m.T / np.array([0.9505, 1, 1.089], np.float32)
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1).astype(np.float32)


def resample(path, step):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
    n = max(2, int(d[-1] / step) + 1)
    u = np.linspace(0, d[-1], n)
    return np.c_[np.interp(u, d, path[:, 0]), np.interp(u, d, path[:, 1])]


def trace_tile(rgb_full, x0cm, y0cm, px, colour_step, f):
    """Trace the marks whose middle falls inside one tile (x0cm, y0cm, tile size)."""
    tile_cm = TILE_PX / px
    margin = 1.5 * f
    hf, wf, _ = rgb_full.shape
    x0 = max(0, int((x0cm - margin) * px)); y0 = max(0, int((y0cm - margin) * px))
    x1 = min(wf, int((x0cm + tile_cm + margin) * px)); y1 = min(hf, int((y0cm + tile_cm + margin) * px))
    ox, oy = x0 / px, y0 / px
    rgb = rgb_full[y0:y1, x0:x1]
    h, w, _ = rgb.shape

    # 1. colour, lightly blurred
    lab = rgb_to_lab(rgb.astype(np.float32) / 255)
    for c in range(3):
        lab[..., c] = ndi.gaussian_filter(lab[..., c], 0.06 * f * px)

    # 2. orientation field (structure tensor on lightness)
    gx = ndi.sobel(lab[..., 0], 1); gy = ndi.sobel(lab[..., 0], 0)
    s = 0.15 * f * px
    jxx = ndi.gaussian_filter(gx * gx, s); jxy = ndi.gaussian_filter(gx * gy, s); jyy = ndi.gaussian_filter(gy * gy, s)
    theta = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2
    clarity = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / (jxx + jyy + 1e-9)
    cos2, sin2 = np.cos(2 * theta), np.sin(2 * theta)

    stop_at = 0.5 * colour_step
    patience = max(2, int(round(0.15 * f * px)))   # steps over the threshold before stopping
    adapt = 1.0 / max(1.0, 0.4 * f * px)            # reference colour slowly follows the mark

    def at(a, x, y):
        return a[min(max(int(round(y)), 0), h - 1), min(max(int(round(x)), 0), w - 1)]

    def direction(x, y):
        return 0.5 * math.atan2(at(sin2, x, y), at(cos2, x, y))

    covered = np.zeros((h, w), bool)

    # 3. walk one way from a seed
    def walk(x, y, sign):
        t = direction(x, y)
        vx, vy = sign * math.cos(t), sign * math.sin(t)
        ref = lab[int(y), int(x)].astype(float).copy()
        pts, over, hit, last = [], 0, 0, 0
        for _ in range(int(30 * f * px)):
            x += vx; y += vy
            if not (1 <= x < w - 2 and 1 <= y < h - 2):
                break
            t = direction(x, y); nx, ny = math.cos(t), math.sin(t)
            if nx * vx + ny * vy < 0:
                nx, ny = -nx, -ny
            vx, vy = 0.5 * vx + 0.5 * nx, 0.5 * vy + 0.5 * ny
            n = math.hypot(vx, vy); vx /= n; vy /= n
            c = lab[int(round(y)), int(round(x))]
            pts.append((x, y))
            if float(np.linalg.norm(c - ref)) > stop_at:
                over += 1
            else:
                over = 0; ref = (1 - adapt) * ref + adapt * c; last = len(pts)
            hit = hit + 1 if covered[int(round(y)), int(round(x))] else 0
            if over >= patience or hit >= patience:
                break
        end = last - hit if hit >= patience and last - hit > 0 else last
        return pts[:end]

    def width_at(x, y, t):
        nx, ny = -math.sin(t), math.cos(t)
        ref = lab[int(round(y)), int(round(x))]; total = 0
        for sign in (1, -1):
            d = 1
            for d in range(1, max(2, int(0.6 * f * px))):
                xx, yy = x + sign * d * nx, y + sign * d * ny
                if not (0 <= xx < w - 1 and 0 <= yy < h - 1) or np.linalg.norm(lab[int(round(yy)), int(round(xx))] - ref) > stop_at:
                    break
            total += d
        return total / px

    rng = np.random.default_rng(3)
    g = max(2, int(0.12 * f * px))
    seeds = [(min(w - 1, max(0, xx + rng.integers(-1, 2))), min(h - 1, max(0, yy + rng.integers(-1, 2))))
             for yy in range(g, h - g, g) for xx in range(g, w - g, g)]
    seeds.sort(key=lambda p: -clarity[p[1], p[0]])
    yy_, xx_ = np.mgrid[0:h, 0:w]
    marks = []
    for sx, sy in seeds:
        if covered[sy, sx]:
            continue
        path = np.array(walk(float(sx), float(sy), -1)[::-1] + [(sx, sy)] + walk(float(sx), float(sy), 1), float)
        length = float(np.sum(np.hypot(*np.diff(path, axis=0).T))) / px if len(path) > 1 else 0
        ks = np.linspace(0, len(path) - 1, min(7, len(path))).astype(int)[1:-1] if len(path) > 4 else [len(path) // 2]
        wd = float(np.clip(np.median([width_at(path[k, 0], path[k, 1], direction(path[k, 0], path[k, 1])) for k in ks]), 0.18 * f, 0.9 * f))
        r = max(2, int(0.5 * wd * px * 0.95))
        for k in range(0, len(path), max(1, r // 2)):
            cx, cy = int(path[k, 0]), int(path[k, 1])
            ya, yb, xa, xb = max(0, cy - r), min(h, cy + r + 1), max(0, cx - r), min(w, cx + r + 1)
            covered[ya:yb, xa:xb] |= ((xx_[ya:yb, xa:xb] - cx) ** 2 + (yy_[ya:yb, xa:xb] - cy) ** 2) <= r * r
        mx, my = path[len(path) // 2] / px + np.array([ox, oy])
        inside = x0cm <= mx < x0cm + tile_cm and y0cm <= my < y0cm + tile_cm
        if length < 0.35 * f or not inside:   # 4. drop very short runs
            continue
        q = resample(path / px + np.array([ox, oy]), 0.08 * f)
        if len(q) >= 5:
            k5 = np.ones(5) / 5
            q[2:-2, 0] = np.convolve(q[:, 0], k5, 'valid'); q[2:-2, 1] = np.convolve(q[:, 1], k5, 'valid')
        pix = np.clip(((q - np.array([ox, oy])) * px).astype(int), 0, [w - 1, h - 1])
        colour = np.median(rgb[pix[:, 1], pix[:, 0]], axis=0)
        marks.append(dict(points=np.round(q, 3).tolist(), width=round(wd, 4),
                          length=round(float(np.sum(np.hypot(*np.diff(q, axis=0).T))), 3),
                          colour=[int(v) for v in colour]))
    return marks


def render(marks, w_cm, h_cm, out_png, scale=40):
    img = Image.new('RGB', (int(w_cm * scale), int(h_cm * scale)), (12, 12, 16))
    d = ImageDraw.Draw(img)
    for m in marks:
        pts = [(x * scale, y * scale) for x, y in m['points']]
        d.line(pts, fill=tuple(m['colour']), width=max(1, int(m['width'] * scale)))
    img.save(out_png)


if __name__ == '__main__':
    if len(sys.argv) < 5:
        print(__doc__); sys.exit(1)
    image, px, colour_step, mark_width = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    prefix = sys.argv[5] if len(sys.argv) > 5 else 'painting'
    f = mark_width / 3.0
    rgb = np.asarray(Image.open(image).convert('RGB'))
    h_px, w_px, _ = rgb.shape
    w_cm, h_cm = w_px / px, h_px / px
    tile_cm = TILE_PX / px
    tiles = [(i * tile_cm, j * tile_cm) for j in range(math.ceil(h_cm / tile_cm)) for i in range(math.ceil(w_cm / tile_cm))]
    print(f'{w_px}x{h_px} px = {w_cm:.1f} x {h_cm:.1f} cm, {len(tiles)} tiles')
    marks = []
    for n, (x0, y0) in enumerate(tiles, 1):
        marks += trace_tile(rgb, x0, y0, px, colour_step, f)
        print(f'  tile {n}/{len(tiles)}: {len(marks)} marks so far', flush=True)
    json.dump(dict(image=image, pixels_per_cm=px, colour_step=colour_step, mark_width_mm=mark_width,
                   width_cm=w_cm, height_cm=h_cm, marks=marks), open(prefix + '_marks.json', 'w'))
    render(marks, w_cm, h_cm, prefix + '_marks.png')
    print(f'done: {len(marks)} marks -> {prefix}_marks.json, {prefix}_marks.png')
