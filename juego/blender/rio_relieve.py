"""Valle del río Tinto con la vía minera. Uso: python rio_relieve.py carpeta_salida/  -> rio.bin y rio.json
El río va por X; las filas se aprietan junto al cauce. Vértices: r ocre de la orilla, g monte, b roca cortada, a balasto."""
import sys, json, numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates, gaussian_filter
from scipy.interpolate import LinearNDInterpolator
SAL = sys.argv[1]; g = np.random.default_rng(1875); RU = [gaussian_filter(g.normal(size=(256, 256)), 1.2, mode='wrap') for _ in range(8)]; RU = [r / r.std() * .5 for r in RU]
def ruido(k, x, y): return map_coordinates(RU[k], [np.asarray(x) * 1.0 % 256, np.asarray(y) * 1.0 % 256], order=1, mode='grid-wrap')
def fbm(k, x, y): return ruido(k, x, y) * .55 + ruido(k + 1, x * 2.1 + 7, y * 2.1) * .3 + ruido(k + 2, x * 4.3, y * 4.3 + 3) * .15
def suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
X = np.arange(-340, 341, 2.); XF = np.arange(-345, 345.1, .5)
rz_ = lambda x: 38 * np.sin(x / 47 + .4) + 14 * np.sin(x / 23.5 + 1.7) * suave(340, 100, np.abs(x)); ancho_ = lambda x: 10.5 + 3.2 * np.sin(x / 31 + 2) + 1.8 * np.sin(x / 13)
XB = -40.0                                                 # cruce del puente
# ---------- La vía: por la ladera de un lado, y al otro tras el puente ----------
lado_ = np.tanh((XB - XF) / 34); rl = gaussian_filter1d(rz_(XF), 44); tz = rl + lado_ * 33 + (rz_(XB) - np.interp(XB, XF, rl)) * np.exp(-((XF - XB) / 60) ** 2)
q = suave(24, 70, np.abs(XF - XB)); pend = np.interp(XB + 20, XF, tz) - np.interp(XB - 20, XF, tz); tz = (rz_(XB) + pend / 40 * (XF - XB)) * (1 - q) + tz * q; tz = np.where(np.abs(XF - XB) < 24.5, tz, tz)
tz = gaussian_filter1d(tz, 16) * suave(22, 50, np.abs(XF - XB)) + tz * (1 - suave(22, 50, np.abs(XF - XB)))
VIA = 6.2; v = np.stack([XF, np.full_like(XF, VIA), tz], 1); e = np.r_[0, np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=1))]; via = np.stack([np.interp(np.arange(0, e[-1], 2.), e, v[:, i]) for i in range(3)], 1)
sb = float(np.interp(XB, XF, e)); LP = 24.
def d_via(x, z):
    """Distancia a la vía y tramo más cercano, en metros de recorrido"""
    from scipy.spatial import cKDTree
    f = np.stack([np.interp(np.arange(0, e[-1], .5), e, v[:, i]) for i in (0, 2)], 1); d, i = cKDTree(f).query(np.stack([np.ravel(x), np.ravel(z)], 1)); return d.reshape(np.shape(x)), (i * .5).reshape(np.shape(x))
PATIO = (205., 268.)                                        # explanada de la estación
def altura(x, z):
    r, a = rz_(x), ancho_(x); d = np.abs(z - r); lad = np.sign(z - r); o = d - a + 2.2 * fbm(1, x * .06, z * .06) + 1.1 * ruido(4, x * .21, z * .21)
    playa = 7 + 9 * suave(-.2, .8, fbm(0, x * .012 + lad * 9, lad * 3.)) + 4 * suave(-.6, .6, np.sin(x / 47 + .4 + lad * np.pi / 2))
    y = np.where(o < 0, np.maximum(-1.9, o * .30), .16 * o - .0 + .25 * np.clip(o, 0, 3) / 3)             # cauce y playa de ocre
    y = y + .12 * fbm(2, x * .3, z * .3) * (o > 0)
    m = np.clip(o - playa, 0, None); esc = 2.6 * suave(0, 3.5, m) * (.6 + .6 * suave(-.4, .5, fbm(3, x * .03, z * .03)))
    cresta = 52 + 20 * fbm(5, x * .009, z * .009 + 4) + 12 * np.sin(x / 71 + lad); hondo = 95 + 30 * fbm(0, x * .008, lad * 7.)
    vag = .5 + .5 * np.cos(x / 27 + lad * 1.3 + z * .012 + 1.6 * fbm(1, x * .013, z * .013))
    y = y + esc + cresta * (1 - np.exp(-(np.clip(m, 0, None) / hondo) ** 1.25)) * (.72 + .28 * vag) + 1.5 * fbm(2, x * .07, z * .07) * suave(2, 20, m) + .5 * ruido(6, x * .3, z * .3) * suave(2, 9, m)
    y = y + 34 * suave(215, 340, np.abs(x)) * suave(0, 60, m) + 26 * suave(300, 340, np.abs(x))           # el valle se cierra tras las curvas
    dv, sv = d_via(x, z); pu = suave(LP - 1, LP + 2, np.abs(sv - sb)); an = 2.7 + 11 * suave(PATIO[0] - 25, PATIO[0], x) * suave(PATIO[1] + 25, PATIO[1], x)
    k = suave(an + 6 + np.abs(y - VIA) * .55, an, dv) * pu; corte = k * suave(1, 4, y - VIA)
    return y + (VIA - .19 - y) * k, o, m, dv, corte, k
D = np.r_[np.linspace(0, 9, 5), np.arange(10.5, 27, 1.5), np.arange(28.5, 62, 2.2), np.linspace(65, 120, 17), np.linspace(128, 260, 13)]; D = np.r_[-D[:0:-1], D]
xx = np.repeat(X[:, None], len(D), 1); zz = rz_(X)[:, None] + D[None]
# junto a la vía las filas se le acercan para que el talud no salga dentado
y, o, m, dv, corte, k = altura(xx, zz); pos = np.stack([xx, y, zz], -1)
a, b = np.gradient(pos, axis=0), np.gradient(pos, axis=1); nor = np.cross(b, a); nor /= np.linalg.norm(nor, axis=-1, keepdims=True)
if nor[..., 1].mean() < 0: nor = -nor
incl = 1 - nor[..., 1]; claro = fbm(4, xx * .045, zz * .045)
ocre = np.clip(1.15 - m / 5, 0, 1) * (o > -30); monte = suave(1.5, 9, m) * np.clip(1.0 - np.clip(claro - .22, 0, 1) * 2.2, .15, 1) * (1 - k * .9)
roca = np.clip(corte * 1.3 + suave(.16, .34, incl) * .9 * (1 - ocre * .6), 0, 1); bal = suave(3.0, 1.7, dv) * (np.abs(np.interp(xx, XF, e) - sb) > LP - 2) + .75 * k * suave(PATIO[0] - 25, PATIO[0], xx) * suave(PATIO[1] + 25, PATIO[1], xx) * (dv < 14)
rgba = np.clip(np.stack([ocre, monte * (1 - roca * .8), roca, bal], -1), 0, 1)
n = 351; L = 700.; h = np.linspace(-L / 2, L / 2, n); gx, gz = np.meshgrid(h, h); alt = altura(np.clip(gx, -340, 340), gz)[0]
# lámina de agua con su hondura en cada vértice, más fina que el suelo
XA = np.arange(-340, 341, 1.); DA = np.linspace(-21, 21, 43); ax = np.repeat(XA[:, None], len(DA), 1); az = rz_(XA)[:, None] + DA[None]; ay = altura(ax, az)[0]
# ---------- Plantas: clase, x, y, z, tamaño ----------
def siembra(k, cuantas, e0, e1, lejos):
    r = np.random.default_rng(40 + k); x = r.uniform(-325, 325, cuantas * 6); q = r.uniform(-1, 1, len(x)); z = rz_(x) + np.sign(q) * (lejos + np.abs(q) ** 1.5 * 170); y, o, m, dv, corte, kk = altura(x, z)
    ok = (np.abs(z) < 330) & (y > 1.9) & (m > .5) & (fbm(4, x * .045, z * .045) < .22 + r.random(len(x)) * .5) & (dv > (6 if e0 > 3 else 3.9)) & ~((x > PATIO[0] - 20) & (x < PATIO[1] + 12) & (dv < 17)) & (corte < .5)
    i = np.flatnonzero(ok)[:cuantas]; return np.stack([np.full(len(i), k), x[i], y[i], z[i], r.uniform(e0, e1, len(i))], 1)
PL = np.concatenate([siembra(k, *q) for k, q in enumerate(((620, 4.5, 11., 14), (420, 4., 7.5, 16), (1500, 1.4, 3.6, 11), (3600, 1.8, 4.2, 12), (2600, 1., 2.6, 11)))]).astype('<f4')
with open(SAL + 'rio.bin', 'wb') as f:
    f.write(pos.astype('<f4').tobytes()); f.write(nor.astype('<f4').tobytes()); f.write((rgba * 255).astype('u1').tobytes()); f.write(alt.astype('<f4').tobytes()); f.write(np.stack([ax, np.zeros_like(ax), az], -1).astype('<f4').tobytes()); f.write((np.clip(-ay / 2, 0, 1) * 255).astype('u1').tobytes()); f.write(PL.tobytes())
ib = int(round(sb / 2)); rb = via[ib + 5] - via[ib - 5]
json.dump({'columnas': len(X), 'filas': len(D), 'n': n, 'lado': L, 'agua_c': len(XA), 'agua_f': len(DA), 'via': np.round(via, 3).tolist(), 'puente': [XB, VIA, float(np.interp(XB, XF, tz)), float(np.arctan2(rb[0], rb[2]))], 'puente_i': ib, 'patio': PATIO, 'plantas': len(PL)}, open(SAL + 'rio.json', 'w'))
t = np.diff(via, axis=0); a = np.unwrap(np.arctan2(t[:, 2], t[:, 0])); print('OK tris', 2 * (len(X) - 1) * (len(D) - 1), 'vía', len(via) * 2, 'm, radio mín', round(float(2 / np.abs(np.diff(a)).max())), 'agua bajo el puente', round(float(altura(np.array([XB]), np.array([rz_(XB)]))[0][0]), 2), 'alto', y.max().round())
