/** Embaralhamento reproduzível: recarregar não muda as opções no exercício ativo. */
export function ordenarOpcoes(itens, semente, resposta = []) {
  const copia = [...itens];
  let hash = 2166136261;
  for (const c of semente) hash = Math.imul(hash ^ c.codePointAt(0), 16777619) >>> 0;
  for (let i = copia.length - 1; i > 0; i -= 1) {
    hash = (Math.imul(hash, 1664525) + 1013904223) >>> 0;
    const j = hash % (i + 1);
    [copia[i], copia[j]] = [copia[j], copia[i]];
  }
  // Se o acaso antecipar a solução de um exercício de ordem, troque dois rótulos diferentes.
  const porId = new Map(itens.map(item => [item.id, item.text]));
  if (resposta.length === copia.length && resposta.every((id, i) => porId.get(id) === copia[i].text)) {
    const distinto = copia.findIndex(item => item.text !== copia[0].text);
    if (distinto > 0) [copia[0], copia[distinto]] = [copia[distinto], copia[0]];
  }
  return copia;
}

export function estadoInicial() {
  return {selecao: [], fase: 'nao-respondido', revisado: false, primeira: null, correto: null};
}

export function trocarSelecao(exercicio, estado, id) {
  if (estado.fase === 'corrigido' || !exercicio.items.some(item => item.id === id)) return estado;
  const existe = estado.selecao.includes(id);
  const selecao = existe ? estado.selecao.filter(x => x !== id)
    : exercicio.type === 'choice' ? [id] : [...estado.selecao, id];
  const pronto = exercicio.type === 'choice' ? selecao.length === 1 : selecao.length === exercicio.answer.length;
  return {...estado, selecao, fase: pronto ? 'pronto' : 'nao-respondido'};
}

export function mover(estado, id, sentido) {
  if (estado.fase === 'corrigido' || ![-1,1].includes(sentido)) return estado;
  const pos = estado.selecao.indexOf(id);
  const prox = pos + sentido;
  if (pos < 0 || prox < 0 || prox >= estado.selecao.length) return estado;
  const selecao = [...estado.selecao];
  [selecao[pos], selecao[prox]] = [selecao[prox], selecao[pos]];
  return {...estado, selecao};
}

export function corrigir(exercicio, estado) {
  if (estado.fase !== 'pronto') return estado;
  const porId = new Map(exercicio.items.map(item => [item.id, item.text]));
  const correto = exercicio.type === 'choice' ? exercicio.answer.includes(estado.selecao[0])
    // As duas ocorrências continuam independentes; trocar palavras idênticas não altera a resposta visível.
    : exercicio.answer.every((id, i) => porId.get(estado.selecao[i]) === porId.get(id));
  return {...estado, fase: 'corrigido', revisado: true, primeira: estado.primeira ?? correto, correto};
}

export function tentarNovamente(estado) {
  if (estado.fase !== 'corrigido' || estado.correto) return estado;
  return {...estadoInicial(), revisado: true, primeira: estado.primeira};
}
