import {cp, mkdir, readFile, rm} from 'node:fs/promises';
import {validarPacote} from '../src/conteudo.mjs';

const base = new URL('../', import.meta.url);
const destino = new URL('dist/', base);
validarPacote(JSON.parse(await readFile(new URL('public/conteudo.json', base), 'utf8')));
await rm(destino, {recursive: true, force: true});
await mkdir(destino, {recursive: true});
for (const entrada of ['index.html', 'src', 'public']) {
  await cp(new URL(entrada, base), new URL(entrada, destino), {recursive: true});
}
console.log('Build validado em dist/.');
