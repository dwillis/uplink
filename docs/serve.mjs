// Preview the built site locally at the same path it has in production
// (every link starts with /uplink). Usage: npm run dev, or PORT=9000 node serve.mjs
import { createServer } from 'http';
import { readFile } from 'fs/promises';
import { join, dirname, extname, normalize, sep } from 'path';
import { fileURLToPath } from 'url';
import { BASE_PATH } from './src/templates/layout.mjs';

const root = join(dirname(fileURLToPath(import.meta.url)), 'build');
const port = Number(process.env.PORT) || 8000;
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json',
};

createServer(async (req, res) => {
  const { pathname } = new URL(req.url, 'http://localhost');
  if (!pathname.startsWith(`${BASE_PATH}/`)) {
    res.writeHead(302, { Location: `${BASE_PATH}/` }).end();
    return;
  }
  try {
    let path = normalize(decodeURIComponent(pathname.slice(BASE_PATH.length)));
    if (path.endsWith(sep)) path += 'index.html';
    const file = join(root, path);
    if (!file.startsWith(root + sep)) throw new Error('outside the build folder');
    const body = await readFile(file);
    res.writeHead(200, { 'Content-Type': TYPES[extname(file)] || 'application/octet-stream' }).end(body);
  } catch {
    res.writeHead(404, { 'Content-Type': 'text/plain' }).end('Not found');
  }
}).listen(port, '127.0.0.1', () => console.log(`http://localhost:${port}${BASE_PATH}/`));
