export const CHAVE = 'ic-tupi:ensino:progresso';
const VERSAO = 1;
export const novo = () => ({indice: 0, acertos: 0, revisados: 0, concluiu: false});
const contador = (v, maximo) => Number.isInteger(v) && v >= 0 && v <= maximo;

/** Não persista escolhas de tokens, texto livre nem um histórico de ações. */
export function ler(armazenamento, pacote) {
  try {
    const bruto = JSON.parse(armazenamento?.getItem(CHAVE) ?? 'null');
    if (bruto?.schema !== VERSAO || bruto.pacote !== pacote.version
      || bruto.modo !== pacote.mode || !bruto.licoes || typeof bruto.licoes !== 'object') return {};
    return Object.fromEntries(pacote.lessons.flatMap(licao => {
      const p = Object.hasOwn(bruto.licoes, licao.id) ? bruto.licoes[licao.id] : null;
      const total = licao.exercises.length;
      return p && typeof p.concluiu === 'boolean' && contador(p.indice, total)
        && p.concluiu === (p.indice === total)
        && contador(p.acertos, p.indice) && contador(p.revisados, p.indice)
        && (p.primeiraPendente === undefined || (!p.concluiu && typeof p.primeiraPendente === 'boolean'))
        ? [[licao.id, p]] : [];
    }));
  } catch { return {}; }
}

export function gravar(armazenamento, pacote, licoes) {
  try {
    if (!armazenamento) return false;
    armazenamento.setItem(CHAVE, JSON.stringify({schema: VERSAO, modo: pacote.mode, pacote: pacote.version, licoes}));
    return true;
  } catch { return false; }
}

export function limpar(armazenamento) {
  try {
    if (!armazenamento) return false;
    armazenamento.removeItem(CHAVE);
    return true;
  } catch { return false; }
}
