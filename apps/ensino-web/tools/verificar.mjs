import {readdir, readFile} from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

for (const pasta of ['src','tools','test']) {
  const origem = new URL('../' + pasta + '/', import.meta.url);
  for (const nome of await readdir(origem)) {
    if (!/\.(?:mjs|css)$/.test(nome)) continue;
    const arquivo = new URL(nome, origem);
    const conteudo = await readFile(arquivo, 'utf8');
    if (!conteudo.endsWith('\n') || /[ \t]+$/m.test(conteudo)) {
      console.error('Espaçamento incorreto:', nome);
      process.exitCode = 1;
    }
    if (nome.endsWith('.mjs')) {
      const r = spawnSync(process.execPath, ['--check',fileURLToPath(arquivo)], {stdio:'inherit'});
      if (r.status !== 0) process.exitCode = 1;
    }
  }
}
