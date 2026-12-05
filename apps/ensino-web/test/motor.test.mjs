import assert from 'node:assert/strict';
import {test} from 'node:test';
import {corrigir, estadoInicial, mover, ordenarOpcoes, tentarNovamente, trocarSelecao} from '../src/motor.mjs';

const itens = [{id:'a',text:'rio'},{id:'b',text:'ao'},{id:'c',text:'rio'}];
const ordem = {type:'order',items:itens,answer:['a','b','c']};
const escolha = {...ordem,type:'choice',answer:['a','c']};
const marcar = (exercicio, ids) => ids.reduce((s,id) => trocarSelecao(exercicio,s,id),estadoInicial());

test('lista embaralhada é estável, não altera sua entrada e não antecipa a solução', () => {
  const lista = ordenarOpcoes(itens,'ensaio',ordem.answer);
  assert.deepEqual(lista, ordenarOpcoes(itens,'ensaio',ordem.answer));
  assert.deepEqual(itens.map(x => x.id), ['a','b','c']);
  assert.deepEqual(lista.map(x => x.id).sort(), ['a','b','c']);
  assert.notDeepEqual(lista.map(x => x.text), itens.map(x => x.text));
});

test('selecione uma opção por vez, aceite várias alternativas aprovadas e não envie duas vezes', () => {
  const s = marcar(escolha,['b','c']);
  assert.deepEqual(s.selecao,['c']);
  const resultado = corrigir(escolha,s);
  assert.equal(resultado.primeira,true);
  assert.equal(corrigir(escolha,resultado),resultado);
  assert.equal(trocarSelecao(escolha,resultado,'b'),resultado);
});

test('uma seleção incompleta ou inexistente não é corrigida', () => {
  const s = marcar(ordem,['a','inexistente']);
  assert.equal(s.fase,'nao-respondido');
  assert.equal(corrigir(ordem,s),s);
});

test('tokens repetidos ficam independentes e podem ser trocados sem erro artificial', () => {
  const errado = corrigir(ordem,marcar(ordem,['a','c','b']));
  assert.equal(errado.correto,false);
  const repetido = marcar(ordem,['c','a','b']);
  assert.equal(repetido.fase,'pronto');
  assert.deepEqual(mover(repetido,'a',1).selecao,['c','b','a']);
  assert.equal(corrigir(ordem,mover(repetido,'a',1)).correto,true);
});

test('primeira tentativa errada continua registrada após uma resposta correta', () => {
  const erro = corrigir(escolha,marcar(escolha,['b']));
  const depois = tentarNovamente(erro);
  assert.equal(depois.primeira,false);
  assert.equal(depois.revisado,true);
  const acerto = corrigir(escolha,trocarSelecao(escolha,depois,'a'));
  assert.equal(acerto.correto,true);
  assert.equal(acerto.primeira,false);
});
