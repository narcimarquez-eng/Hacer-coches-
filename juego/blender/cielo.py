"""Atardecer de Poly Haven (belfast_sunset_puresky, CC0) a una franja LDR de medio cielo.
Uso: python cielo.py cielo_4k.hdr salida.png [dia]   (luego se pasa a webp)"""
import bpy, sys, numpy as np
im = bpy.data.images.load(sys.argv[1]); w, h = im.size
a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[h // 2:, :, :3]      # fila 0 = horizonte
DIA = 'dia' in sys.argv[3:]
a = a * (np.array([.62, .66, .74]) * .8 if DIA else np.array([1.12, .8, .62]) * .34)          # polvo de mineral, o cielo limpio de antes
a = np.maximum(a, 0); l = a @ np.array([.21, .72, .07]); t = l * (1 + l / 9) / (1 + l); a = a / np.maximum(l, 1e-5)[..., None] * t[..., None]
g = np.linspace(0, 1, a.shape[0])[:, None, None]; velo = np.exp(-g * 11) * (.35 if DIA else .62); a = a * (1 - velo) + (np.array([.55, .66, .8]) if DIA else np.array([.62, .3, .16])) * velo
a = np.clip(a, 0, 1); a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
o = bpy.data.images.new('c', w, a.shape[0]); p = np.ones((a.shape[0], w, 4), np.float32); p[..., :3] = a; o.colorspace_settings.name = 'Non-Color'; o.pixels.foreach_set(p.ravel()); o.filepath_raw = sys.argv[2]; o.file_format = 'PNG'; o.save()
