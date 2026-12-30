"""Reescribe un .pck de Godot 4 (formato 4, sin cifrar) para que los archivos idénticos compartan los mismos bytes.
Uso: python3 aligera_pck.py juego.pck"""
import struct, sys
f = sys.argv[1]; b = open(f, 'rb').read(); mag, ver = struct.unpack_from('<II', b); flags, base, dir_ = struct.unpack_from('<IQQ', b, 20)
assert mag == 0x43504447 and ver == 4 and flags == 2, (hex(mag), ver, flags)
n, = struct.unpack_from('<I', b, dir_); p = dir_ + 4; sale = bytearray(b[:base]); indice = bytearray(struct.pack('<I', n)); vistos = {}; ahorro = 0
for _ in range(n):
    l, = struct.unpack_from('<I', b, p); ruta = b[p + 4:p + 4 + l]; q = p + 4 + l; off, tam = struct.unpack_from('<QQ', b, q); cola = b[q + 16:q + 36]; p = q + 36
    d = b[base + off:base + off + tam]; assert len(d) == tam
    if d not in vistos:
        while (len(sale) - base) % 32: sale.append(0)
        vistos[d] = len(sale) - base; sale += d
    else: ahorro += tam
    indice += struct.pack('<I', l) + ruta + struct.pack('<QQ', vistos[d], tam) + cola
while len(sale) % 32: sale.append(0)
struct.pack_into('<Q', sale, 32, len(sale)); open(f, 'wb').write(bytes(sale) + bytes(indice)); print(f'{n} archivos, {ahorro / 1e6:.2f} MB repetidos menos')
