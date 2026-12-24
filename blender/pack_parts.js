/**
 * Quantizes blender/car_parts.glb -> blender/car_parts.q.glb offline using vendor/gltfpack.
 * Matches the flags documented in blender/embed_parts.py: -kn -km -kv -vtf
 */
const fs = require('fs');
const path = require('path');
const gltfpack = require('../vendor/gltfpack/library.js');

const ROOT = path.resolve(__dirname, '..');
const IN_FILE = path.join(ROOT, 'blender', 'car_parts.glb');
const OUT_FILE = path.join(ROOT, 'blender', 'car_parts.q.glb');

async function main() {
  const inputBytes = new Uint8Array(fs.readFileSync(IN_FILE));
  let outputBytes = null;
  const log = await gltfpack.pack(
    ['-i', 'in.glb', '-o', 'out.glb', '-kn', '-km', '-kv', '-vtf'],
    {
      read: (p) => {
        if (p !== 'in.glb') throw new Error(`Missing input: ${p}`);
        return inputBytes;
      },
      write: (p, data) => {
        if (p === 'out.glb') outputBytes = Buffer.from(data);
      },
    }
  );
  if (!outputBytes || !outputBytes.length) {
    throw new Error('gltfpack produced no output\n' + log);
  }
  fs.writeFileSync(OUT_FILE, outputBytes);
  const pct = ((1 - outputBytes.length / inputBytes.length) * 100).toFixed(1);
  console.log(
    `Packed ${path.basename(IN_FILE)} (${(inputBytes.length / 1e6).toFixed(2)} MB) -> ` +
    `${path.basename(OUT_FILE)} (${(outputBytes.length / 1e6).toFixed(2)} MB, -${pct}%)`
  );
  if (log.trim()) console.log(log.trim());
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
