import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {validarPacote} from '../src/conteudo.mjs';
import {CHAVE, gravar, ler, limpar, novo} from '../src/progresso.mjs';

const pacote = () => JSON.parse(readFileSync(new URL('../public/conteudo.json',import.meta.url),'utf8'));
function memoria() {
  const mapa = new Map();
  return {getItem: k => mapa.get(k) ?? null, setItem: (k,v) => mapa.set(k,v), removeItem: k => mapa.delete(k)};
}

test('valida o pacote real gerado pelo pipeline', () => {
  const p = validarPacote(pacote());
  assert.equal(p.mode,'demo');
  assert.ok(p.lessons[0].exercises.length > 1);
});

test('rejeita versões incompatíveis, referências inválidas e URLs inseguras', () => {
  const p = pacote();
  assert.throws(() => validarPacote({...p,schemaVersion:99}),/incompatível/);
  const alterado = pacote();
  alterado.lessons[0].exercises[0].sourceIds = ['outra-fonte'];
  assert.throws(() => validarPacote(alterado),/Exercícios/);
  const inseguro = pacote();
  inseguro.sources[0].url = 'javascript:alert(1)';
  assert.throws(() => validarPacote(inseguro),/Fontes/);
});

test('rejeita cartões com IDs duplicados ou respostas que apontam para IDs ausentes', () => {
  const p = pacote();
  const ex = p.lessons[0].exercises[0];
  ex.answer = ['nao-existe'];
  assert.throws(() => validarPacote(p),/Exercícios/);
  ex.answer = [ex.items[0].id];
  ex.items[1].id = ex.items[0].id;
  assert.throws(() => validarPacote(p),/Exercícios/);
});

test('retoma progresso compatível e rejeita pacote ou representação antigos', () => {
  const p = pacote(), a = memoria(), id = p.lessons[0].id;
  const v = {[id]:{...novo(),indice:2,acertos:1,primeiraPendente:false}};
  assert.equal(gravar(a,p,v),true);
  assert.deepEqual(ler(a,p),v);
  assert.deepEqual(ler(a,{...p,version:'diferente'}),{});
  a.setItem(CHAVE,JSON.stringify({schema:0}));
  assert.deepEqual(ler(a,p),{});
});

test('ignora dados corrompidos, recupera sessão sem armazenamento e limpa apenas sua chave', () => {
  const p = pacote(), a = memoria();
  a.setItem(CHAVE,'dado incompleto');
  a.setItem('outro-site','não apagar');
  assert.deepEqual(ler(a,p),{});
  assert.equal(limpar(a),true);
  assert.equal(a.getItem('outro-site'),'não apagar');
  const quebrado = {getItem() { throw Error(); }, setItem() { throw Error(); }, removeItem() { throw Error(); }};
  assert.deepEqual(ler(quebrado,p),{});
  assert.equal(gravar(quebrado,p,{}),false);
  assert.equal(limpar(quebrado),false);
});
