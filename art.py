#!/usr/bin/env python3
"""
art.py - a rose that draws itself out of glyphs, blooms and sways, while its own
source code types along underneath.  Renders a 720x1280 (9:16) video.

    python art.py                         # -> rose.mp4   (20 s, 30 fps)
    python art.py --out clip.mp4 --seconds 8
    python art.py --frame 12.5            # -> frame_12.50.png (one still)

Needs numpy, pillow, and ffmpeg on the PATH (mp4 output only).

Provenance
  * The block between the two "transcribed from the video" banners is the part
    that was visible on screen (lines 104-183 of the original).  Where the
    screen cut a line off, the ending is marked "# [guess]".
  * Everything else is rebuilt to fill the gaps.
"""
import argparse
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TAU = 2 * np.pi
W, H, FPS, DURATION = 720, 1280, 30, 20.0

# ---------------------------------------------------------------- layout ----
SCENE_H = 690                       # glyph scene lives in the top 690 px
GROUND_Y = 672                      # screen y of the stem's foot
CELL_W, CELL_H = 6, 10              # one glyph cell
COLS, ROWS = W // CELL_W, SCENE_H // CELL_H
SC = 360.0                          # world unit -> pixels
CAM_D = 4.5                         # camera distance (perspective)
TILT = 0.42                         # look down into the bloom
BASE_YAW = 0.35
BG = np.array([6, 6, 9], np.float32)

HEAD_Y = 1.0                        # height of the flower head
ROSE_S = 0.30                       # scale of the open rose surface


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------- petal parameter grid
NTH, NXX = 420, 44
TH, XX = np.meshgrid(np.linspace(0, 15 * np.pi, NTH),
                     np.linspace(0, 1, NXX), indexing="ij")
THN = TH / TH.max()                                  # 0..1 along the spiral
PETAL_ID = np.floor(3.6 * TH / TAU).astype(int)      # which petal a point is on


# ------------------------------------------------------------ helper shapes --
def centerline(s):
    """Stem centre line, s in 0..1 from ground to flower head."""
    s = np.asarray(s, float)
    x = 0.06 * np.sin(np.pi * s) * (1 - 0.5 * s)
    z = 0.04 * np.sin(TAU * s)
    return np.stack([x, s * HEAD_Y, z], -1)


def surface_normals(P, toward):
    """Normals of a (nu, nv, 3) grid, flipped to face `toward`."""
    du = np.gradient(P, axis=0)
    dv = np.gradient(P, axis=1)
    n = np.cross(du, dv)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    n *= np.sign((n * toward).sum(-1, keepdims=True) + 1e-9)
    return n


# ------------------------------------------------------------------- stem ---
def build_stem(rows=260, ring=6):
    s = np.linspace(0, 1, rows)
    c = centerline(s)
    rad = 0.020 - 0.008 * s
    a = np.linspace(0, TAU, ring, endpoint=False) + 0.4
    off = np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], -1)
    P = c[:, None, :] + rad[:, None, None] * off[None]
    N = np.broadcast_to(off[None], P.shape)
    S = np.broadcast_to(s[:, None], (rows, ring))
    return P.reshape(-1, 3), N.reshape(-1, 3).copy(), S.reshape(-1).copy()


STEM_P, STEM_N, STEM_S = build_stem()

# ----------------------------------------------------------------- leaves ---
LEAF_AT = [0.22, 0.34, 0.47, 0.60, 0.72]               # where on the stem
LEAVES = [(0.40, 0.34, 1.00),                          # (azimuth, length, size)
          (3.60, 0.31, 0.90),
          (1.90, 0.27, 0.75),
          (5.00, 0.22, 0.60),
          (2.90, 0.17, 0.45)]


def build_leaf(k, nu=18, nv=9):
    az, length, size = LEAVES[k]
    base = centerline(LEAF_AT[k])
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
    d = np.array([np.cos(az), 0.0, np.sin(az)])
    side = np.array([-np.sin(az), 0.0, np.cos(az)])
    up = np.array([0.0, 1.0, 0.0])
    half = 0.36 * length * np.sin(np.pi * u ** 0.8) * (1 - 0.2 * u)
    rise = length * (0.55 * u - 0.75 * u ** 2)           # arches up, then droops
    fold = 0.35 * half * np.abs(v)                       # V-shaped fold at the rib
    P = (base + (length * u)[..., None] * d + (half * v)[..., None] * side
         + (rise + fold)[..., None] * up)
    N = surface_normals(P, up)
    return P.reshape(-1, 3), N.reshape(-1, 3), u.reshape(-1), v.reshape(-1)


_leaf = [build_leaf(k) for k in range(len(LEAVES))]
LEAF_P = np.concatenate([a[0] for a in _leaf])
LEAF_N = np.concatenate([a[1] for a in _leaf])
LEAF_U = np.concatenate([a[2] for a in _leaf])
LEAF_V = np.concatenate([a[3] for a in _leaf])
LEAF_K = np.concatenate([np.full(len(a[0]), k) for k, a in enumerate(_leaf)])


# ----------------------------------------------------------------- sepals ---
N_SEP = 5


def build_sepals(nu=12, nv=5):
    Ps, Ns, Ss = [], [], []
    up = np.array([0.0, 1.0, 0.0])
    for k in range(N_SEP):
        az = TAU * k / N_SEP + 0.3
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
        d = np.array([np.cos(az), 0.0, np.sin(az)])
        side = np.array([-np.sin(az), 0.0, np.cos(az)])
        rr = 0.05 + 0.20 * u ** 0.9
        y = HEAD_Y + 0.02 + 0.13 * u - 0.30 * u ** 2
        w = 0.042 * np.sqrt(np.clip(u * (1 - u) * 4, 0, 1)) * (1 - 0.5 * u)
        P = rr[..., None] * d + (w * v)[..., None] * side + y[..., None] * up
        Ps.append(P.reshape(-1, 3))
        Ns.append(surface_normals(P, d + up).reshape(-1, 3))
        Ss.append(u.reshape(-1))
    return np.concatenate(Ps), np.concatenate(Ns), np.concatenate(Ss)


SEPAL_P, SEPAL_N, SEP_S = build_sepals()


# =============================================================================
# ======================== transcribed from the video ========================
# =============================================================================
def petals(open_):
    A = 1.60 + 4.00 * open_
    phi = (np.pi / 2) * np.exp(-TH / (A * np.pi))
    X = 1 - 0.5 * (1.25 * (1 - np.mod(3.6 * TH, TAU) / np.pi) ** 2 - 0.25) ** 2
    yy = 1.95653 * XX ** 2 * (1.27689 * XX - 1) ** 2 * np.sin(phi)
    r = X * (XX * np.sin(phi) + yy * np.cos(phi))
    p = np.stack([r * np.sin(TH), X * (XX * np.cos(phi) - yy * np.sin(phi)), r * np.cos(TH)], -1)  # [guess] tail
    p[..., 1] *= 0.84 + 0.16 * open_      # a tall, tulip-like profile when closed  [guess] comment
    p[..., [0, 2]] *= 1.05 - 0.05 * open_
    p *= ROSE_S                           # [added] bring the open rose down to scene scale
    p[..., 1] += HEAD_Y
    # the closed bud: an egg, narrow at the base, plump in the middle, flaring a touch at the top [guess] comment
    # each petal wraps the one inside it, so the layers nest
    h = XX
    r = 0.170 * h ** 0.70 * (1 - h) ** 0.75 / 0.367 * (1 - 0.30 * THN) * (1 + 0.04 * np.sin(3.6 * TH))  # [guess] tail
    bud = np.stack([r * np.sin(TH), HEAD_Y + 0.03 + 0.52 * h * (1 - 0.08 * THN), r * np.cos(TH)], -1)  # [guess] tail
    w = smooth(open_ / 0.6)
    p = bud * (1 - w) + p * w
    du = np.gradient(p, axis=1)
    dv = np.gradient(p, axis=0)
    n = np.cross(du, dv)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    out = np.stack([np.sin(TH), np.zeros_like(TH) + 0.2, np.cos(TH)], -1)
    n *= np.sign((n * out).sum(-1, keepdims=True) + 1e-9)
    edge = XX > 0.93
    return p.reshape(-1, 3), n.reshape(-1, 3), edge.reshape(-1)


PETAL_J = PETAL_ID.reshape(-1) - PETAL_ID.min()
PETAL_SJ = 1 - THN.reshape(-1)     # a heart ... [guess] comment: 1 = outermost petal, 0 = heart
PETAL_V = XX.reshape(-1)


def bloom(t):
    """0 = tight bud, 1 = full rose; the petals unfold slowly, easing in and out"""
    u = np.clip((t - 5.5) / 9.0, 0, 1)      # the bud is first held closed, then opens
    return u * (2 - u) * 0.55 + u * u * (3 - 2 * u) * 0.45    # moves fast, then settles


# order of appearance: the stem grows up, leaves unfold, then the bud fills in

def draw_order():
    stem_o = STEM_S
    leaf_o = [LEAF_AT[k] + 0.05 + LEAVES[k][2] * 0.25 for k in range(len(LEAVES))]  # [guess] range
    sepal_o = 1.0 + 0.10 * SEP_S.repeat(1)[np.arange(len(SEPAL_P)) % len(SEP_S)]
    petal_o = 1.10 + PETAL_V * 0.42 + PETAL_SJ * 0.10
    return stem_o, leaf_o, sepal_o, petal_o


O_STEM, O_LEAF, O_SEPAL, O_PETAL = draw_order()
O_MAX = 1.66
DRAW = (0.3, 5.4)


def reveal(order, t):
    head = (t - DRAW[0]) / (DRAW[1] - DRAW[0]) * O_MAX
    soft = np.where(order >= 1.0, 0.09, 0.05)    # the bud comes in softer than the stem
    return smooth((head - order) / soft), (np.abs(head - order) < 0.03)


def head_y(t):
    """height of the drawing light, for the sparks"""
    return (t - DRAW[0]) / (DRAW[1] - DRAW[0]) * O_MAX


# light and motion

def lights(t):
    key = np.array([-0.35, 0.85, 0.65])
    rim = np.array([np.cos(t * 0.8), 0.4, np.sin(t * 0.8)])
    return key / np.linalg.norm(key), rim / np.linalg.norm(rim)


def sway(t):
    return 0.22 * np.sin(max(t - 7.0, 0) * 0.35) * smooth((t - 7.0) / 4.0)   # [guess] divisor


def rot_y(p, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([c * p[:, 0] + s * p[:, 2], p[:, 1], -s * p[:, 0] + c * p[:, 2]], -1)  # [guess] tail


# diamond dust: sparks off the growing stem, glitter all around
# =============================================================================
# ===================== end of the part transcribed from video ================
# =============================================================================


def rot_x(p, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([p[:, 0], c * p[:, 1] - s * p[:, 2], s * p[:, 1] + c * p[:, 2]], -1)


# per-point draw order for the leaves: each leaf unfolds from base to tip
LEAF_ORD = np.array(O_LEAF)[LEAF_K] + 0.16 * LEAF_U

# ----------------------------------------------------------- glyph atlas ----
CHARS = " .,:;-=+*#%@|/\\()xXoO08JINjin_2E"
CH2I = {c: i for i, c in enumerate(CHARS)}
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "C:/Windows/Fonts/consola.ttf",
]


def load_font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def build_atlas():
    font = load_font(10)
    atlas = np.zeros((len(CHARS), CELL_H, CELL_W), np.float32)
    for i, c in enumerate(CHARS):
        im = Image.new("L", (CELL_W, CELL_H), 0)
        d = ImageDraw.Draw(im)
        try:
            d.text((0, 8), c, font=font, fill=255, anchor="ls")
        except (ValueError, TypeError):
            d.text((0, 0), c, font=font, fill=255)
        atlas[i] = np.asarray(im, np.float32) / 255
    return atlas


ATLAS = build_atlas()

# brightness ramps (10 steps) for stem / leaf / sepal / petal
RAMPS = [".:::||||||", ".:-=+x*xX#", ".-=+*+*#%@", ".,:;+*o0#@"]
RAMP_IDX = np.array([[CH2I[c] for c in s] for s in RAMPS])
STAR = CH2I["*"]
LETTER_IDX = np.array([CH2I[c] for c in "JINjin_2E@"])
DIAMOND_IDX = np.array([CH2I[c] for c in "+*.+"])

# ------------------------------------------------------- static geometry ----
N_PET = NTH * NXX
GEO_KIND = np.concatenate([np.zeros(len(STEM_P), int), np.ones(len(LEAF_P), int),
                           np.full(len(SEPAL_P), 2), np.full(N_PET, 3)])
GEO_ORD = np.concatenate([O_STEM, LEAF_ORD, O_SEPAL, O_PETAL])


def _lerp(a, b, k):
    return np.array(a, np.float32) * (1 - k[..., None]) + np.array(b, np.float32) * k[..., None]


_petal_col = _lerp((105, 8, 30), (230, 34, 74), PETAL_V ** 0.8)
_petal_col = _lerp(_petal_col, (255, 165, 190), np.where(PETAL_V > 0.93, 0.55, 0.0))
_petal_col *= (1 + 0.07 * np.sin(PETAL_J * 1.7))[:, None]
_leaf_col = np.array([38, 150, 72], np.float32) * (1 + 0.6 * np.exp(-(LEAF_V / 0.14) ** 2))[:, None]
GEO_COL = np.concatenate([
    np.tile(np.array([70, 160, 64], np.float32), (len(STEM_P), 1)),
    _leaf_col,
    np.tile(np.array([60, 135, 60], np.float32), (len(SEPAL_P), 1)),
    _petal_col,
]) / 255.0
_ao = (0.35 + 0.65 * PETAL_V ** 0.6) * (0.7 + 0.3 * PETAL_SJ)      # darker toward the heart
GEO_AO = np.concatenate([np.ones(len(STEM_P) + len(LEAF_P) + len(SEPAL_P)), _ao])

# ------------------------------------------------------------------ dust ----
rng = np.random.default_rng(22)


def order_to_point(o):
    """World position of the drawing light when it is at draw-order `o`."""
    o = np.asarray(o, float)
    c = centerline(np.clip(o, 0, 1))
    c[..., 1] += np.where(o > 1, 0.83 * (o - 1) * HEAD_Y, 0.0)
    return c


N_SPARK = 260
SP_T = rng.uniform(DRAW[0], DRAW[1], N_SPARK)
SP_O0 = order_to_point(head_y(SP_T))
SP_V = rng.normal(size=(N_SPARK, 3))
SP_V /= np.linalg.norm(SP_V, axis=1, keepdims=True)
SP_V *= rng.uniform(0.12, 0.45, (N_SPARK, 1))
SP_V[:, 1] += 0.10
SP_LIFE = rng.uniform(0.9, 1.8, N_SPARK)
SP_LET = rng.random(N_SPARK) < 0.55
SP_GLY = np.where(SP_LET, LETTER_IDX[rng.integers(0, len(LETTER_IDX), N_SPARK)],
                  DIAMOND_IDX[rng.integers(0, len(DIAMOND_IDX), N_SPARK)])

N_GL = 170
GL_P = np.stack([rng.normal(0, 0.40, N_GL), rng.uniform(0.10, 1.65, N_GL),
                 rng.normal(0, 0.30, N_GL)], -1)
GL_PH = rng.uniform(0, TAU, N_GL)
GL_F = rng.uniform(0.15, 0.45, N_GL)
GL_T0 = DRAW[0] + 0.4 + GL_P[:, 1] / 1.65 * (DRAW[1] - DRAW[0])
GL_LET = rng.random(N_GL) < 0.35
GL_GLY = np.where(GL_LET, LETTER_IDX[rng.integers(0, len(LETTER_IDX), N_GL)],
                  DIAMOND_IDX[rng.integers(0, len(DIAMOND_IDX), N_GL)])

PINK = np.array([255, 140, 175], np.float32) / 255
ICE = np.array([205, 225, 255], np.float32) / 255


def dust(t):
    P, C, G, L = [], [], [], []
    age = t - SP_T
    live = (age >= 0) & (age < SP_LIFE)
    if live.any():
        a = age[live][:, None]
        pos = SP_O0[live] + SP_V[live] * a + 0.5 * np.array([0, -0.30, 0.0]) * a * a
        k = (1 - age[live] / SP_LIFE[live]) ** 1.5
        col = np.where(SP_LET[live][:, None], PINK, ICE) * k[:, None]
        P.append(pos); C.append(col); G.append(SP_GLY[live]); L.append(SP_LET[live])
    tw = np.clip(np.sin(TAU * GL_F * t + GL_PH), 0, 1) ** 6 * smooth((t - GL_T0) / 0.6)
    vis = tw > 0.05
    if vis.any():
        pos = GL_P[vis] + 0.015 * np.sin(t + GL_PH[vis])[:, None]
        col = np.where(GL_LET[vis][:, None], PINK, ICE) * tw[vis][:, None]
        P.append(pos); C.append(col); G.append(GL_GLY[vis]); L.append(GL_LET[vis])
    if not P:
        return (np.zeros((0, 3)), np.zeros((0, 3), np.float32), np.zeros(0, int), np.zeros(0, bool))
    return np.concatenate(P), np.concatenate(C).astype(np.float32), np.concatenate(G), np.concatenate(L)


# ------------------------------------------------------------- the scene ----
def render_scene(t):
    bl = float(bloom(t))
    pp, pn, _ = petals(bl)
    P = np.concatenate([STEM_P, LEAF_P, SEPAL_P, pp])
    Nr = np.concatenate([STEM_N, LEAF_N, SEPAL_N, pn])
    n_geo = len(P)

    yaw = BASE_YAW + sway(t)
    P = rot_x(rot_y(P, yaw), TILT)
    Nr = rot_x(rot_y(Nr, yaw), TILT)

    alpha, flash = reveal(GEO_ORD, t)
    key, rim = lights(t)
    lum = 0.20 + 0.80 * np.abs(Nr @ key) + 0.50 * np.abs(Nr @ rim) ** 3
    bins = np.clip((lum / 1.05 * 9.99).astype(int), 0, 9)
    gly = RAMP_IDX[GEO_KIND, bins]
    col = GEO_COL * np.clip(lum * GEO_AO, 0, 1.25)[:, None] * alpha[:, None]
    col = _lerp(col, (1.0, 0.96, 0.80), np.where(flash, 0.85, 0.0))
    gly = np.where(flash, STAR, gly)
    vis = alpha > 0.04

    dp, dc, dg, dl = dust(t)
    if len(dp):
        dp = rot_x(rot_y(dp, yaw), TILT)
    pos = np.concatenate([P, dp])
    COL = np.concatenate([col, dc]).astype(np.float32)
    GLY = np.concatenate([gly, dg])
    LET = np.concatenate([np.zeros(n_geo, bool), dl])
    vis = np.concatenate([vis, np.ones(len(dp), bool)])

    persp = CAM_D / (CAM_D - pos[:, 2])
    sx = W / 2 + SC * pos[:, 0] * persp
    sy = GROUND_Y - SC * pos[:, 1] * persp
    cx = np.floor(sx / CELL_W).astype(int)
    cy = np.floor(sy / CELL_H).astype(int)
    ok = vis & (cx >= 0) & (cx < COLS) & (cy >= 0) & (cy < ROWS)
    ids = np.nonzero(ok)[0]
    near_last = np.argsort(pos[ids, 2])                 # nearest point is written last
    sel = np.full(ROWS * COLS, -1, np.int64)
    sel[(cy * COLS + cx)[ids[near_last]]] = ids[near_last]
    occ = sel >= 0
    s2 = np.where(occ, sel, 0)
    gi = np.where(occ, GLY[s2], 0).reshape(ROWS, COLS)
    cc = (COL[s2] * occ[:, None]).reshape(ROWS, COLS, 3)

    img = ATLAS[gi].transpose(0, 2, 1, 3).reshape(ROWS * CELL_H, COLS * CELL_W)
    colf = np.repeat(np.repeat(cc, CELL_H, axis=0), CELL_W, axis=1)
    scene = img[..., None] * colf * 255.0
    n_letters = int(LET[sel[occ]].sum())
    return scene, bl, n_letters


# --------------------------------------------- HUD and self-typing source ----
F_HUD = load_font(11)
F_CODE = load_font(14)
PINK_T = (255, 125, 150)
GREY = (120, 120, 132)
DIM = (80, 80, 90)
LINE_H = 22.5
PANEL_Y0 = 812
N_VIS = 5
PANEL_LINES = 80

SYN = re.compile(
    r'(?P<com>#.*$)|(?P<str>""".*?(?:"""|$))|(?P<num>(?<![\w.])\d+\.?\d*(?!\w))'
    r'|(?P<npm>\bnp\b)|(?P<kw>\b(?:def|return|for|in|if|else|import|from|as)\b)')
SYN_COL = {"com": (105, 105, 118), "str": (140, 200, 140), "num": (245, 190, 95),
           "npm": (170, 170, 255), "kw": (255, 130, 165), "txt": (232, 232, 238)}


def segments(line):
    out, pos = [], 0
    for m in SYN.finditer(line):
        if m.start() > pos:
            out.append((line[pos:m.start()], "txt"))
        out.append((m.group(), m.lastgroup))
        pos = m.end()
    if pos < len(line):
        out.append((line[pos:], "txt"))
    return out


def load_panel():
    src = open(os.path.abspath(__file__), encoding="utf-8").read().splitlines()
    start = next(i for i, l in enumerate(src) if "A = 1.60 + 4.00" in l)
    rows = [(i + 1, src[i]) for i in range(start, min(len(src), start + PANEL_LINES))]
    lens = np.array([len(s) + 1 for _, s in rows])
    return rows, np.cumsum(lens), int(lens.sum())


PANEL, PANEL_CUM, PANEL_TOTAL = load_panel()
PANEL_CPS = PANEL_TOTAL / (DURATION - 1.0)
PANEL_HEAD = int(PANEL_CUM[1])                 # start with two lines already typed


def fade(c, a):
    return tuple(int(c[i] * a + BG[i] * (1 - a)) for i in range(3))


def draw_overlay(im, t, bl, n_letters):
    d = ImageDraw.Draw(im)
    d.text((677, 152), f"t {t:05.2f}s", font=F_HUD, fill=PINK_T, anchor="rm")
    d.ellipse((612, 149, 618, 155), fill=PINK_T)
    d.text((42, 708), "@jin_22ee · 2026", font=F_HUD, fill=GREY, anchor="lm")
    d.text((42, 725), f"bloom {bl * 100:5.1f}%   sway {np.degrees(abs(sway(t))):06.2f}°",
           font=F_HUD, fill=GREY, anchor="lm")
    d.text((42, 743), f"letters {n_letters:05,d}", font=F_HUD, fill=GREY, anchor="lm")
    d.text((24, 768), "$ py art.py", font=F_HUD, fill=GREY, anchor="lm")
    d.text((696, 768), f"running · {FPS} fps", font=F_HUD, fill=GREY, anchor="rm")
    d.line((24, 782, 232, 782), fill=(38, 38, 46), width=1)

    typed = min(PANEL_TOTAL - 1, PANEL_HEAD + int(max(t - 0.1, 0) * PANEL_CPS))
    li = int(np.searchsorted(PANEL_CUM, typed, side="right"))
    li = min(li, len(PANEL) - 1)
    line_start = int(PANEL_CUM[li - 1]) if li > 0 else 0
    col = typed - line_start
    age = (typed - line_start) / PANEL_CPS
    top = li - (N_VIS - 1)
    slide = (1 - smooth(age / 0.12)) if top > 0 else 0.0
    for j in range(max(0, li - N_VIS), li + 1):
        num, text = PANEL[j]
        part = text if j < li else text[:col]
        row = j - top + slide if top > 0 else j
        if row < -0.5:
            continue
        a = float(np.clip(0.25 + row * 0.35, 0.0, 1.0))
        y = PANEL_Y0 + row * LINE_H
        d.text((33, y), str(num), font=F_CODE, fill=fade(DIM, a), anchor="lm")
        x = 110.0
        for seg, kind in segments(part):
            d.text((x, y), seg, font=F_CODE, fill=fade(SYN_COL[kind], a), anchor="lm")
            x += F_CODE.getlength(seg)
        if j == li:
            d.rectangle((x + 1, y - 9, x + 9, y + 8), fill=(255, 130, 170))


def make_frame(t):
    scene, bl, n_letters = render_scene(t)
    frame = np.tile(BG, (H, W, 1))
    frame[:SCENE_H] += scene
    im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8))
    draw_overlay(im, t, bl, n_letters)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="rose.mp4")
    ap.add_argument("--seconds", type=float, default=DURATION)
    ap.add_argument("--frame", type=float, default=None, help="render one PNG at this time")
    a = ap.parse_args()

    if a.frame is not None:
        make_frame(a.frame).save(f"frame_{a.frame:05.2f}.png")
        print(f"wrote frame_{a.frame:05.2f}.png")
        return

    n = int(a.seconds * FPS)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", "18", a.out], stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(make_frame(i / FPS).tobytes())
        if i % 30 == 0:
            print(f"\r{i}/{n}", end="", file=sys.stderr)
    ff.stdin.close()
    ff.wait()
    print(f"\nwrote {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
