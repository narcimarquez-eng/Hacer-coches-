const express = require('express');
const path = require('path');

const app = express();
const PORT = Number(process.env.PORT) || 3000;
const HOST = '0.0.0.0';
const ROOT = __dirname;
const MAIN_HTML = path.join(ROOT, 'Parametric Car 3D Studio (2).html');

app.use((req, res, next) => {
  if (req.path === '/' || req.path === '/index.html' || req.path.endsWith('.html')) {
    res.setHeader('Cache-Control', 'no-store');
  }
  next();
});

app.get(['/', '/index.html'], (req, res) => {
  res.sendFile(MAIN_HTML);
});

app.use(express.static(ROOT, {
  index: false,
  extensions: ['html'],
}));

app.listen(PORT, HOST, () => {
  console.log(`Parametric Car 3D Studio running at http://${HOST}:${PORT}`);
});
