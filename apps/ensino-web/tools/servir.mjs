import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {extname} from 'node:path';

const args = process.argv.slice(2);
const raiz = new URL(args.includes('--dist') ? '../dist/' : '../', import.meta.url);
const argumento = (nome, padrao) => args.includes(nome) ? args[args.indexOf(nome) + 1] : padrao;
const host = argumento('--host', '127.0.0.1');
const porta = Number(argumento('--port', '4173'));
const mime = {'.html':'text/html', '.mjs':'text/javascript', '.css':'text/css', '.json':'application/json', '.svg':'image/svg+xml'};
const servidor = createServer(async (req, res) => {
  try {
    const partes = new URL(req.url, 'http://localhost').pathname.split('/').filter(Boolean).map(decodeURIComponent);
    // Sirva somente os artefatos do navegador, inclusive no servidor local.
    if (!partes.length) partes.push('index.html');
    if (partes.some(p => !/^[\w.-]+$/.test(p) || p === '.' || p === '..')
        || !['index.html', 'src', 'public'].includes(partes[0])) throw new Error('Caminho inválido');
    const caminho = partes.join('/');
    const tipo = mime[extname(caminho)];
    if (!tipo || (partes[0] === 'public' && !['public/conteudo.json','public/marca.svg'].includes(caminho))) throw new Error('Arquivo não público');
    const corpo = await readFile(new URL(caminho, raiz));
    res.writeHead(200, {'Content-Type': tipo + '; charset=utf-8', 'Cache-Control':'no-store', 'X-Content-Type-Options':'nosniff'}).end(corpo);
  } catch {
    res.writeHead(404, {'Content-Type':'text/plain; charset=utf-8'}).end('Arquivo não encontrado.');
  }
});
servidor.listen(porta, host, () => console.log(`Prévia: http://${host}:${porta}/`));
