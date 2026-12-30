/**
 * Empaqueta three.js y sus complementos y los incrusta en la página (<script id="engine3d">),
 * que así no descarga nada de fuera. Solo hace falta al cambiar de versión o añadir un módulo:
 *     cd vendor/engine && npm install && npm run build
 */
const fs = require('fs');
const path = require('path');
const esbuild = require('esbuild');

const HTML = path.resolve(__dirname, '../../Parametric Car 3D Studio (2).html');
const { outputFiles } = esbuild.buildSync({
  entryPoints: [path.join(__dirname, 'entry.js')],
  bundle: true, minify: true, format: 'iife', globalName: 'ENGINE', target: 'es2020',
  charset: 'utf8', legalComments: 'inline', write: false,
});
const code = outputFiles[0].text;
if (/<\/script/i.test(code)) throw new Error('El motor contiene </script y rompería la página');
const src = fs.readFileSync(HTML, 'utf8');
const open = '<script id="engine3d">', a = src.indexOf(open), b = src.indexOf('</script>', a);
if (a < 0) throw new Error('No se encontró <script id="engine3d"> en la página');
fs.writeFileSync(HTML, src.slice(0, a + open.length) + code.trim() + src.slice(b));
console.log(`Motor 3D incrustado: ${(code.length / 1e6).toFixed(2)} MB`);
