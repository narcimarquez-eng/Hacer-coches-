"""Relieve de Corta Atalaya para el juego. Uso: python corta_relieve.py escenario/
La real mide unos 1200 x 900 m y 350 m de hondo; aquí, 500 x 380 x 110 m para que la bajada dure un minuto largo.
La malla va por columnas (alrededor) y filas (del borde al lago): cada fila cae justo en una arista de bancal.
La rampa es un bancal más que va bajando y cambia de sitio en los descansillos. Escribe corta.bin y corta.json."""
import sys, json, numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter1d, map_coordinates
SAL = sys.argv[1]; rng = np.random.default_rng(1907)
A, B, H, NB, Y0, TALUD, BANCO, RAMPA = 250., 190., 11., 10, 6., .38, 6.5, 12.
N = 480
# ---------- Borde: elipse algo torcida, a pasos iguales ----------
t = np.linspace(0, 2 * np.pi, 20001); r = 1 + .022 * np.sin(2 * t + .7) + .016 * np.sin(3 * t + 2) + .009 * np.sin(5 * t)
X, Z = A * np.cos(t) * r, B * np.sin(t) * r; s = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]; L = s[-1]
N1 = N; u = np.arange(N) / N; px, pz = np.interp(u * L, s, X), np.interp(u * L, s, Z)
tx, tz = [gaussian_filter1d(np.roll(q, -1) - np.roll(q, 1), 4, mode='wrap') for q in (px, pz)]; m = np.hypot(tx, tz); tx, tz = tx / m, tz / m
nx, nz = -tz, tx                                          # hacia dentro
if (nx * -px + nz * -pz).mean() < 0: nx, nz = -nx, -nz
up = np.argmax(pz) / N                                    # la explanada, en el lado largo
fin = up - .045; ini = fin - .90; # La rampa pasa del fondo al borde donde mide cero: las columnas empiezan ahí, y la primera se repite al final con el otro orden de filas
ordn = np.argsort((u - ini - .95) % 1, kind='stable'); px, pz, nx, nz, u = [np.r_[q[ordn], q[ordn[0]]] for q in (px, pz, nx, nz, u)]; dist = lambda a, b: (a - b + .5) % 1 - .5


# Más abajo la vuelta es más corta: el avance se mide en metros de rampa, no en ángulo, para que la cuesta sea pareja
giro_ = (u - ini) % 1; giro_[-1] = .95; av = np.clip(giro_ / .90, 0, 1); enr = np.where(giro_ <= .90)[0]; enr = enr[np.argsort(giro_[enr])]
for _ in range(6):
    d_ = 8 + 105 * av[enr]; q_ = np.hypot(np.diff(px[enr] + nx[enr] * d_), np.diff(pz[enr] + nz[enr] * d_)); q_ = np.r_[0, np.cumsum(q_)]; av[enr] = q_ / q_[-1]


def rampa(c):
    """Altura y ancho de la rampa en la columna c."""
    if c == 0: return Y0 + H * NB, 0, 0
    a = .95 if c == N else (u[c] - ini) % 1
    if a > .95: return Y0 + H * NB, RAMPA * max(0, (a - .95) / .05), 0
    if a > .90: return Y0, RAMPA * max(0, 1 - (a - .90) / .05), 0
    k = min(av[c], .99999) * (NB * 100 + (NB - 1) * 24); j = int(k // 124); f = k - j * 124; q = min(1, f / 100)
    q = q + .02 * np.sin(2 * np.pi * q) * -1             # entra y sale suave
    return Y0 + H * NB - H * (j + q), RAMPA, np.clip(min(f, 100 - f) / 9, 0, 1)


hb = Y0 + H * (NB - np.arange(NB + 1)); hoja = 24 + 0 * u
costa = 9 + 40 * np.exp(-(dist(u, up + .012) / .045) ** 4)
# ---------- Ruido ----------
G = rng.random((9, 96, 96))
# Ruido sobre el plano, no sobre el ángulo: así no hay costura al cerrar la vuelta
def ruido(k, x, y): return map_coordinates(G[k], np.broadcast_arrays(np.atleast_1d(x) % 96, np.atleast_1d(y) % 96), order=1, mode='grid-wrap').squeeze() * 2 - 1
def fbm(k, x, y): return ruido(k, x, y) * .55 + ruido(k + 1, x * 2.1 + 7, y * 2.1) * .3 + ruido(k + 2, x * 4.3, y * 4.3 + 3) * .15
filas, tonos = [], []; via = np.zeros((N + 1, 3)); borde = []
for c in range(N + 1):
    ax, az = px[c] * .0686, pz[c] * .0686
    P, C = [], []                                         # (metido, altura, tipo)
    for d, k in ((-430, 1.), (-330, .8), (-240, .55), (-160, .3), (-95, .12), (-50, .04), (-26, 0), (-12, 0)):
        y = hb[0] + k * (46 + 40 * fbm(0, ax * .35 - nx[c] * d * .024, az * .35 - nz[c] * d * .024)) + (k > .1) * 3 * fbm(3, ax - nx[c] * d * .06, az - nz[c] * d * .06); P.append((d, y, 0.)); C.append(0)
    zr, w, lomo = rampa(c); F = [(hb[b], BANCO if b < NB else costa[c], 0) for b in range(1, NB + 1)]
    i = sum(1 for f in F if f[0] < zr - 1e-6 or False); i = next((k for k, f in enumerate(F) if zr >= f[0] - 1e-6), NB - 1)
    F.insert(i, (zr, w, 1)); d, y = 0., hb[0]; P.append((0, y, 0.)); C.append(0)
    for k, (h, an, es) in enumerate(F):
        dy = y - h; run = dy * TALUD; fz = min(1, dy / 5)
        for q in (.12, .38, .64, .88):
            yy = y - dy * q; g = np.sin(np.pi * min(1, q + .1)) * fz; o = (1.5 * fbm(1, ax * 3.1, az * 3.1 + yy * .13) + 1.1 * ruido(5, ax * 5.7, az * 5.7 + yy * .05) + .5 * ruido(6, ax * 1.3 + yy * .1, az * 1.3 + yy * .5)) * g
            P.append((d + run * q ** .8 + o, yy, 1.)); C.append(1)
        P.append((d + run + .4 * fz, h, .5)); C.append(2); d += run + .4 * fz
        for q, z in (((.35, 0), (.80, 0), (.90, 1.15 * lomo), (1, .1 * lomo)) if es else ((.3, .05), (.6, .02), (.85, 0), (1, -.15))):
            j = 0 if es or k == len(F) - 1 else .9 * ruido(7, ax * 4.9, az * 4.9 + h) * (q == 1) * min(1, an / 5); P.append((d + an * q + j, h + z, 0.)); C.append(3 if es and q < .85 and w > 3 else 2)
        if es: via[c] = (d + an * .40, h, w)
        d += an; y = h
    borde.append(d)
    for q, h in ((3.5, 3.4), (9, .4), (17, -3)): P.append((d + q, h, 0.)); C.append(4)
    filas.append(P); tonos.append(C)
P = np.array(filas); C = np.array(tonos); R = P.shape[1]
pos = np.stack([px[:, None] + nx[:, None] * P[..., 0], P[..., 1], pz[:, None] + nz[:, None] * P[..., 0]], -1)
# la costura: filas de la rampa cambian de sitio entre estas dos columnas; allí la rampa mide cero, así que casan
# ---------- Color: franjas de las fotos de la corta ----------
ax, az = pos[..., 0] * .0686, pos[..., 2] * .0686; y = pos[..., 1]; al = (y - Y0) / (H * NB)
col = lambda *q: np.array(q)
def mez(a, b, k): return a + (b - a) * np.clip(k, 0, 1)[..., None]
f1, f2, f3 = fbm(0, ax, az + y * .05), fbm(3, ax * 1.3 + y * .05, az * 1.3 + y * .02), fbm(5, ax * 2.2, az * 2.2 + y * .16)
k = mez(np.ones((N + 1, R, 3)) * col(.70, .47, .23), col(.80, .62, .36), f3 * 1.2 + .4)          # ocre dorado
k = mez(k, col(.72, .33, .17), (al - .80 + f1 * .22) * 7)                                     # montera roja de gossan
k = mez(k, col(.80, .66, .56), np.clip(1 - np.abs(al - .84 + f2 * .1) * 14, 0, 1) * (f1 > -.1) * .8)     # vetas claras
k = mez(k, col(.44, .27, .27), np.clip(1 - np.abs(f2 * 1.1 + .28) * 3.6, 0, 1) * (al > .25) * .9)          # morados
k = mez(k, col(.44, .43, .44), np.clip((f1 + f2 * .7 - .12) * 2.4, 0, 1) * np.clip(1.35 - al * 1.1, 0, 1))        # pizarra y sulfuros grises
k = mez(k, col(.78, .38, .10), np.clip((.10 - al + f3 * .05) * 14, 0, 1) * .5)                # orilla de ocre ácido
llano = (C == 2) | (C == 0); k = np.where(llano[..., None], mez(k, col(.62, .47, .34), .45 + 0 * al), k)
k = np.where((C == 3)[..., None], mez(k, col(.55, .47, .40), .75 + 0 * al), k)
lejos = P[..., 0] < -30; k = np.where(lejos[..., None], mez(k, col(.50, .42, .27) * (.8 + .35 * f2)[..., None], .85 + 0 * al), k)
k = k * (.86 + .22 * fbm(2, ax * 3, az * 3 + y * .3))[..., None]
rgba = np.concatenate([np.clip(k, 0, 1), (C == 3)[..., None] * 1.], -1)
# ---------- Altura por cuadrícula, para colocar cosas ----------
n = 513; lado = 640.; g = np.linspace(-lado / 2, lado / 2, n); gx, gz = np.meshgrid(g, g); q = P[..., 0] > -420
alt = LinearNDInterpolator(np.c_[pos[q][:, 0], pos[q][:, 2]], pos[q][:, 1])(gx, gz); alt = np.where(np.isnan(alt), -3, alt)
# ---------- Ruta: del borde a la explanada, cada 4 m ----------
c0 = int(round(.05 * N)) + 1; cs = [c0 + i for i in range(int(.90 * N))]
an = [(c0 - i) % N for i in range(30, 0, -1)]                       # llega por el llano del borde
dd = np.r_[np.interp(np.arange(len(an)), [len(an) - 16, len(an) - 3], [-9., 4.8]), [via[c][0] for c in cs]]; hh = np.r_[[hb[0]] * len(an), [via[c][1] for c in cs]]; cc = an + cs
dd = gaussian_filter1d(dd, 2.6); pr = np.array([(px[c] + nx[c] * d, h, pz[c] + nz[c] * d) for c, d, h in zip(cc, dd, hh)])
cp = int(np.argmin(np.abs(dist(u, up)))); mw = (nx[cp], nz[cp]); D = (borde[cp] - costa[cp])
pl = np.array([px[cp] + nx[cp] * (D + 20), Y0, pz[cp] + nz[cp] * (D + 20)]); pr = np.vstack([pr, pl])
e = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]; q = np.arange(0, e[-1], 4); ruta = np.stack([np.interp(q, e, pr[:, i]) for i in range(3)], 1)
cd = int(np.argmin(np.abs(dist(u, up + .02)))); dg = borde[cd] - costa[cd]; boca = (px[cd] + nx[cd] * dg, Y0, pz[cd] + nz[cd] * dg, float(np.arctan2(nx[cd], nz[cd])))
a, b = np.gradient(pos, axis=0), np.gradient(pos, axis=1); nor = np.cross(a, b); nor /= np.maximum(np.linalg.norm(nor, axis=-1, keepdims=True), 1e-9)
if nor[..., 1].mean() < 0: nor = -nor
nor = np.where((np.abs(nor).sum(-1) < .5)[..., None], np.array([0, 1., 0]), nor)
with open(SAL + 'corta.bin', 'wb') as f: f.write(pos.astype('<f4').tobytes()); f.write(nor.astype('<f4').tobytes()); f.write((rgba * 255).astype('u1').tobytes()); f.write(alt.astype('<f4').tobytes())
json.dump({'columnas': N + 1, 'filas': R, 'n': n, 'lado': lado, 'agua': 4.2, 'ruta': np.round(ruta, 2).tolist(), 'plaza': np.round(pl, 2).tolist(), 'frente': [float(mw[0]), float(mw[1])], 'boca': np.round(boca, 3).tolist(), 'alto': hb[0], 'inicio_rampa': len(an)}, open(SAL + 'corta.json', 'w'))
pend = np.abs(np.diff(ruta[:, 1])) / 4; print('OK filas', R, 'tris', 2 * N * (R - 1), 'ruta', len(ruta) * 4, 'm, pendiente máx %.2f' % pend.max(), 'fondo', round(max(borde)), 'plaza', pl, 'boca', boca)
