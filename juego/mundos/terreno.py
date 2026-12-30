"""Remata el relieve que genera Mundos 2.0 (escenario.json) para el juego: terrazas de mina, carretera allanada y explanadas.
Uso: python terreno.py escenario.json carpeta_salida -> terreno.res.bin (alturas y tonos) y ruta.json"""
import sys, json, base64, numpy as np
d = json.load(open(sys.argv[1])); out = sys.argv[2]; t = d['terreno']; N, L = t['res'], t['tam']; dx = L / (N - 1)
H = np.frombuffer(base64.b64decode(t['alturas']), '<f4').reshape(N, N).astype(float).copy(); X, Z = np.meshgrid(np.linspace(-L / 2, L / 2, N), np.linspace(-L / 2, L / 2, N))
rng = np.random.default_rng(5)
def borroso(a, n):
    for _ in range(n): p = np.pad(a, 1, 'edge'); a = (p[1:-1, 1:-1] * 4 + (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) * 2 + p[:-2, :-2] + p[2:, 2:] + p[:-2, 2:] + p[2:, :-2]) / 16
    return a
suave = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def alt(h, x, z):
    u = np.clip((np.asarray(x) + L / 2) / dx, 0, N - 1.001); v = np.clip((np.asarray(z) + L / 2) / dx, 0, N - 1.001); i = u.astype(int); j = v.astype(int); a, b = u - i, v - j
    return (h[j, i] * (1 - a) + h[j, i + 1] * a) * (1 - b) + (h[j + 1, i] * (1 - a) + h[j + 1, i + 1] * a) * b
# Carretera: Catmull-Rom por los puntos del blueprint, cada 4 m
P = np.array([[p['x'], p['z']] for p in d['caminos'][0]['puntos']], float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); c = []
for i in range(1, len(Q) - 2):
    a, b, e, f = Q[i - 1:i + 3]
    for u in np.arange(0, 1, .01): c.append(.5 * (2 * b + (e - a) * u + (2 * a - 5 * b + 4 * e - f) * u ** 2 + (3 * b - a - 3 * e + f) * u ** 3))
c = np.array(c + [P[-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; S = np.arange(0, s[-1], 4.0); R = np.c_[np.interp(S, s, c[:, 0]), np.interp(S, s, c[:, 1])]
# Terrazas de cinco a ocho metros por encima del llano, con borde irregular
ruido = borroso(rng.normal(size=H.shape), 9); ruido /= ruido.std(); fino = borroso(rng.normal(size=H.shape), 2); fino /= fino.std(); base = 17.0; paso = 8.5
r = H - base + ruido * 1.6; k = np.floor(r / paso); f = r / paso - k; terr = base + (k + suave((f - .55) / .45)) * paso
m = suave((H - 15) / 5); H = H * (1 - m) + terr * m + ruido * .5 + fino * .16
# Perfil de la carretera, sin cuestas bruscas; el río se salva con un puente
y = np.minimum(alt(H, R[:, 0], R[:, 1]), 15.5); rio = (np.abs(R[:, 0] - 32) < 30) & (np.abs(R[:, 1] + 318) < 30); y[rio] = np.interp(S[rio], S[~rio], y[~rio])
for _ in range(60): y = np.r_[y[0], (y[:-2] + 2 * y[1:-1] + y[2:]) / 4, y[-1]]
i0, i1 = np.where(rio)[0][[0, -1]]; n_tr = int(round((S[i1] - S[i0]) / 8))
D = np.full(H.shape, 1e9); Y = np.zeros(H.shape); DP = D.copy()
for i in range(len(R)):
    q = np.hypot(X - R[i, 0], Z - R[i, 1])
    if not (i0 < i < i1): z = q < D; D[z] = q[z]; Y[z] = y[i]
w = 1 - suave((D - 9) / 17); H = H * (1 - w) + (Y - .12) * w
# Cañón abierto: nada de paredes sobre la calzada
def explanada(x, z, rad, borde, alto=None):
    global H
    q = np.hypot(X - x, Z - z); h = float(alt(H, x, z)) if alto is None else alto; v = 1 - suave((q - rad) / borde); H = H * (1 - v) + (h + fino * .05) * v; return h
yr = lambda x, z: float(y[np.argmin(np.hypot(R[:, 0] - x, R[:, 1] - z))])
campo = explanada(-203, 196, 34, 16, yr(-175, 222)); refugio = explanada(352, -394, 44, 26, yr(345, -385)); salida = explanada(-262, 286, 12, 14, yr(-270, 283))
# Borde del mapa: escalones altos para que no se salga nadie
e = L / 2 - np.maximum(np.abs(X), np.abs(Z)); H += suave((34 - e) / 30) * 30 * (np.minimum(D, 40) / 40)
g = np.hypot(*np.gradient(H, dx)); ao = np.clip(1 - (borroso(H, 10) - H) * .055, .35, 1.15); polvo = np.clip(1 - suave((D - 5) / 16), 0, 1); mojado = suave((3.4 - H) / 2)
q = lambda a, m: (np.clip(a / m, 0, 1) * 255).astype('u1'); tono = np.stack([q(ao, 1.15), q(polvo, 1), q(mojado, 1), q(ruido * .22 + .5, 1)], -1)
open(out + '/terreno.bin', 'wb').write(H.astype('<f4').tobytes() + tono.tobytes())
json.dump({'n': N, 'lado': L, 'agua': 2.0, 'ruta': [[round(float(a), 2), round(float(b), 2), round(float(e), 2)] for (a, e), b in zip(R, y)], 'puente': [int(i0), int(i1)], 'campo': [-203, round(campo, 2), 196], 'refugio': [352, round(refugio, 2), -394], 'inicio': [-262, round(salida, 2), 286]}, open(out + '/ruta.json', 'w'))
print('ruta', round(S[-1]), 'm; pendiente máx', round(float(np.max(np.abs(np.diff(y))) / 4), 3), 'alturas', H.min().round(1), H.max().round(1), 'puente', i0, i1, R[i0], R[i1], y[i0], campo, refugio, salida)
lum = np.clip(.55 + (np.gradient(H, dx)[0] + np.gradient(H, dx)[1]) * .35, 0, 1) * 200 * ao; im = np.stack([lum + 40, lum, lum * .7], -1); im[D < 5] = (60, 60, 60); im[H < 2] = (150, 30, 10); open(out + '/../../mapa.ppm', 'wb').write(b'P6 %d %d 255\n' % (N, N) + np.clip(im, 0, 255).astype('u1').tobytes()) if len(sys.argv) > 3 else None
