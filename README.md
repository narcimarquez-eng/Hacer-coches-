# Hacer coches

Fábrica de coches 3D aleatorios y flipantes. Un clic, un coche nuevo.

## Arrancar

```bash
npm install
npm start        # http://localhost:3000
```

También puedes abrir directamente `Parametric Car 3D Studio (2).html` en el navegador. Funciona sin conexión: el motor 3D y los modelos van dentro del archivo.

## Qué se puede hacer

- **Fabricar** con diez temas (Realista, Estrambótico, Cyberpunk, Retrowave, Apocalipsis, Rally, Hypercar, Chuchería, Sigilo y Lowrider) o dejar que **Sorpresa** elija. El *nivel de locura* acerca o aleja las proporciones de las de serie, siempre dentro de medidas conducibles (`DRIVABLE`).
- **Tanda de 6**: seis coches de golpe para quedarte con uno.
- **Mutar** el coche actual o **cruzarlo** con otro de tu garaje.
- **Candados**: fija lo que te guste y los aleatorios lo respetan.
- **Garaje**: tus favoritos se guardan en este navegador.
- **Compartir**: enlace al coche exacto, retoques incluidos, o un cromo en PNG con su ficha y su rareza.
- **Carretera**, siete ambientes de luz, showroom y exportación a GLB.
- **Para Godot 4**: un zip con el coche de pantalla listo para conducir en un juego de móvil: versión de jugador (40.000 a 80.000 triángulos), versión ligera para rivales, `VehicleBody3D` con la física de su ficha, mandos táctiles, piloto automático y pista de prueba.
- **Garaje para Godot**: lo mismo con todos los coches guardados, en un solo zip con `flota.gd` para elegir uno o sacarlo al azar.

| Tecla | Acción | Tecla | Acción |
|---|---|---|---|
| Espacio | Fabricar otro | G | Guardar en el garaje |
| M | Mutar | F | Guardar cromo |
| T | Tanda de 6 | E | Compartir enlace |
| ← → | Historial | C | Carretera |

## Códigos

`CYB6T-7K2QX9` = tema `CYB`, locura 6 (de 1 a 9), vehículos `T` (todos), `C` (coches) o `M` (motos), y semilla. El mismo código da siempre el mismo coche mientras no cambie el generador: si modificas `THEMES`, `rollReal` o `rollWild`, los códigos antiguos darán coches distintos. Los enlaces largos (`#c=…`) guardan el coche completo y no dependen de eso.

## Añadir un tema

Añade una entrada a `THEMES`: carrocerías (`models`), ambientes (`envs`), nombres y una función `tweak` que retoca `CONFIG`. Usa `rRnd`, `rPick` y `rChance` en lugar de `Math.random()` para que los códigos sigan siendo repetibles.

## Archivos

- `Parametric Car 3D Studio (2).html`: la aplicación, con los modelos de Blender incrustados.
- `parametric_car.html`: versión antigua.
- `blender/`: scripts que generan las piezas. `detail_parts.py` hace el compresor V8, los retrovisores y las ópticas, y `wheel_parts.py` las llantas y los frenos; para rehacer unas u otras (con Blender o con `pip install bpy`):

  ```bash
  python blender/detail_parts.py
  node blender/pack_parts.js detail_parts
  python3 blender/embed_parts.py

  # carrocerías con carácter (compacto, berlina, todoterreno y clásico)
  python blender/car_bodies.py
  python3 blender/embed_bodies.py
  ```

- `vendor/engine/`: empaqueta three.js dentro de la página (`npm install && npm run build`).
- `vendor/gltfpack/`: compresor de GLB.

## Ceniza Roja, el juego

En `juego/` hay un juego de Godot 4.8 hecho con estos coches: acción postapocalíptica en las minas de Riotinto. Ver `juego/README.md`.
