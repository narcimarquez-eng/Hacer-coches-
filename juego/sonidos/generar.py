"""Todos los sonidos del juego, sintetizados. Uso: python generar.py (necesita numpy y ffmpeg)"""
import numpy as np, wave, subprocess, os
os.chdir(os.path.dirname(os.path.abspath(__file__))); F = 32000; g = np.random.default_rng(3)
t = lambda s: np.arange(int(F * s)) / F
def pb(x, fc):                      # paso bajo de un polo; fc puede variar en el tiempo
    a = 1 - np.exp(-2 * np.pi * np.broadcast_to(fc, x.shape) / F); y = np.zeros_like(x); v = 0.
    for i in range(len(x)): v += a[i] * (x[i] - v); y[i] = v
    return y
def pa(x, fc): return x - pb(x, fc)
R = lambda s: g.uniform(-1, 1, int(F * s)); E = lambda s, k: np.exp(-t(s) * k)
def eco(x, d=.09, k=.3, n=4, cola=.5):
    y = np.r_[x, np.zeros(int(F * cola))]
    for i in range(1, n + 1): o = int(F * d * i * (1 + .13 * i)); m = min(len(x), len(y) - o); y[o:o + m] += pb(x, 1800 / i)[:m] * k ** i
    return y
def bucle(x, s): n = int(F * s); f = np.linspace(0, 1, n); y = x[:-n].copy(); y[:n] = y[:n] * np.sqrt(f) + x[-n:] * np.sqrt(1 - f); return y
def guarda(n, x, v=.85):
    x = np.tanh(x / np.abs(x).max() * 1.3); x = x / np.abs(x).max() * v
    with wave.open(n + '.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(F); w.writeframes((x * 32767).astype('<i2').tobytes())
guarda('pistola', eco(R(.22) * E(.22, 32) + np.sin(2 * np.pi * (170 * t(.22) - 260 * t(.22) ** 2)) * E(.22, 26) * 1.1, .08, .35), .8)
guarda('subfusil', eco(pa(R(.13), 500) * E(.13, 45) + np.sin(2 * np.pi * 210 * t(.13)) * E(.13, 50) * .8, .07, .25, 3, .3), .7)
guarda('escopeta', eco(pb(R(.45), 5200 * E(.45, 9) + 200) * E(.45, 11) * 1.6 + np.sin(2 * np.pi * (95 * t(.45) - 60 * t(.45) ** 2)) * E(.45, 11), .11, .4), .95)
s = 2.4; guarda('explosion', eco(pb(R(s), 4200 * E(s, 4.5) + 90) * E(s, 2.3) * 2 + np.sin(2 * np.pi * (58 * t(s) - 11 * t(s) ** 2)) * E(s, 2.6) * 1.3 + pa(R(s), 2500) * (g.random(int(F * s)) > .997) * E(s, 1.4) * 2, .16, .4, 4, .9), 1)
def clac(f, k): return pa(R(.05), f) * E(.05, k)
x = np.zeros(int(F * 1.15)); 
for a, f, v in ((.05, 1800, .7), (.12, 900, .5), (.55, 1500, .8), (.62, 700, .7), (.95, 2300, 1)): c = clac(f, 90) * v; x[int(F * a):int(F * a) + len(c)] += c
guarda('recarga', x, .6); guarda('vacio', clac(2600, 120), .4)
guarda('impacto', pb(R(.12), 1500) * E(.12, 38) + np.sin(2 * np.pi * 120 * t(.12)) * E(.12, 40), .7); guarda('rebote', np.sin(2 * np.pi * (2900 * t(.25) - 2600 * t(.25) ** 2)) * E(.25, 14) * .4 + pa(R(.25), 3000) * E(.25, 60), .4)
guarda('herido', pb(R(.2), 700) * E(.2, 20) + np.sin(2 * np.pi * 75 * t(.2)) * E(.2, 16) * 1.5, .8); guarda('paso', pb(R(.11), 900) * E(.11, 45), .35)
guarda('coger', np.r_[np.sin(2 * np.pi * 520 * t(.07)) * E(.07, 18), np.sin(2 * np.pi * 780 * t(.18)) * E(.18, 14)], .4); guarda('objetivo', sum(np.sin(2 * np.pi * f * t(1.2)) * E(1.2, 3.4) * np.clip((t(1.2) - d) * 60, 0, 1) for f, d in ((196, 0), (294, .12), (392, .24))), .5)
guarda('radio', pa(R(.16), 1500) * E(.16, 9) * .5 + np.sin(2 * np.pi * 1150 * t(.16)) * (t(.16) < .05) * .5, .3); guarda('mecha', bucle(pa(R(1.2), 3000) * (.5 + .5 * g.random(int(F * 1.2))), .1), .4)
guarda('pitido', np.sin(2 * np.pi * 1480 * t(.09)) * E(.09, 10), .5); guarda('chapa', eco(sum(np.sin(2 * np.pi * f * t(.5)) * E(.5, k) for f, k in ((183, 9), (411, 13), (733, 17), (1310, 26))) + pb(R(.5), 2500) * E(.5, 20) * 1.5, .06, .25, 2, .2), .9)
guarda('porton', eco(pb(R(2.6), 400 + 300 * np.sin(2 * np.pi * 7 * t(2.6))) * np.clip(t(2.6) * 4, 0, 1) * 1.2 + np.sin(2 * np.pi * (62 + 6 * np.sin(2 * np.pi * 3 * t(2.6))) * t(2.6)) * .5, .1, .2, 2, .2), .7)
# Motor V8: 100 Hz en el bucle, el juego cambia el tono
T = t(1.0); fase = 2 * np.pi * 25 * T; mot = sum(np.sin(fase * k + p) * a for k, a, p in ((1, .55, 0), (2, .7, 1), (3, .4, 2), (4, 1, .3), (6, .45, 1.7), (8, .6, .8), (12, .3, 2.2), (16, .25, .1))); mot = np.tanh(mot * 1.4) + np.tile(pb(R(.04), 1400), 25)[:len(T)] * .5; guarda('motor', mot, .7)
guarda('derrape', bucle(pa(pb(R(1.3), 2600), 700) + np.sin(2 * np.pi * (880 + 30 * np.sin(2 * np.pi * 9 * t(1.3))) * t(1.3)) * .25, .15), .4)
v = R(9); guarda('viento', bucle(pb(v, 350 + 260 * np.sin(2 * np.pi * t(9) / 4.5)) * (1 + .5 * np.sin(2 * np.pi * t(9) / 3)), 1), .5)
# Música: dos bucles a 96 y 144 pulsos
def musica(n, bpm, comp, fuerte):
    p = 60 / bpm; L = p * 4 * comp; y = np.zeros(int(F * L) + F * 2)
    def pon(x, s): o = int(F * s); y[o:o + len(x)] += x
    bombo = np.sin(2 * np.pi * (48 * t(.4) + 70 * (1 - E(.4, 30)) / 30)) * E(.4, 9); chapa = pa(R(.25), 1200) * E(.25, 20) + np.sin(2 * np.pi * 320 * t(.25)) * E(.25, 25) * .4; lata = pa(R(.06), 6000) * E(.06, 70)
    for c in range(comp):
        for q in range(16):
            s = (c * 16 + q) * p / 4
            if q in ((0, 6, 8, 14) if fuerte else (0, 10)): pon(bombo * .9, s)
            if fuerte and q in (4, 12): pon(chapa * .5, s)
            if fuerte and q % 2 == 0 or q == 12 and not fuerte: pon(lata * (.25 if q % 4 else .16), s)
        r = (55, 55, 65.4, 49)[c % 4]
        for q in ((0, 3, 6, 8, 11, 14) if fuerte else (0,)):
            d = p * .7 if fuerte else p * 4; x = t(d); f = r * (2 if q in (6, 14) else 1); o = sum(np.sign(np.sin(2 * np.pi * f * k * x)) for k in (1, 1.006)) ; pon(pb(o, 300 + (1500 if fuerte else 350) * np.exp(-x * (9 if fuerte else .8))) * .33 * np.clip(x * 200, 0, 1) * np.clip((d - x) * 30, 0, 1), (c * 4 + q / 4) * p)
        if c % 2: x = t(p * 3); f = r * (6 if c % 4 == 1 else 4.756); pon(pb(np.tanh(3 * np.sin(2 * np.pi * (f + 3 * np.sin(2 * np.pi * 5 * x)) * x)), 1100) * np.clip(x * 4, 0, 1) * np.exp(-x * 1.2) * (.22 if fuerte else .3), c * 4 * p + p)
    k = int(F * L); y[:len(y) - k] += y[k:]; y = y[:k]; guarda(n, y, .7); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', n + '.wav', '-c:a', 'libvorbis', '-q:a', '3', n + '.ogg'], check=True); os.remove(n + '.wav')
musica('musica_calma', 80, 8, False); musica('musica_accion', 138, 16, True)
# Tren de vapor: un golpe de escape (el juego lo repite al ritmo de la rueda), traqueteo y silbato
guarda('escape', pb(pa(R(.42), 180), 2600) * np.minimum(t(.42) * 45, 1) * E(.42, 9) + pb(R(.42), 260) * E(.42, 12) * 1.4, .75)
x = np.zeros(int(F * 1.6)) 
for a, v in ((.02, 1), (.16, .8), (.82, 1), (.96, .8)): c = (np.sin(2 * np.pi * 74 * t(.2)) * E(.2, 26) * 1.2 + pb(R(.2), 900) * E(.2, 40)) * v; x[int(F * a):int(F * a) + len(c)] += c
guarda('traqueteo', x + pb(R(1.6), 320) * .22, .6)
u = t(2.3); sil = sum(np.sin(2 * np.pi * f * (1 + .012 * np.exp(-u * 9)) * u + .5 * np.sin(2 * np.pi * 5.3 * u)) * a for f, a in ((622, 1), (784, .8), (932, .6), (1244, .2))) + pa(R(2.3), 1500) * .5
guarda('silbato', eco(sil * np.clip(u * 9, 0, 1) * np.clip((2.3 - u) * 5, 0, 1), .23, .35, 4, 1.4), .6)
g3 = R(6.0); guarda('rio', bucle(pa(pb(g3, 1500), 250) * (1 + .4 * np.sin(2 * np.pi * t(6.0) / 2)) + pb(R(6.0), 300) * .3, .8), .35)
