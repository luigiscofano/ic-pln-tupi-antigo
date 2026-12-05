/**
 * @typedef {{id:string,text:string}} Item
 * @typedef {{id:string, type:'choice'|'order', prompt:string, items:Item[], answer:string[], feedback:string, sourceIds:string[], stimulus?:string, intent?:string}} Exercicio
 * @typedef {{id:string,title:string,objective:string,minutes:number,exercises:Exercicio[], intro?:string}} Licao
 * @typedef {{id:string,title:string,url?:string,note?:string}} Fonte
 * @typedef {{schemaVersion:1,mode:'demo'|'official',version:string,sources:Fonte[],lessons:Licao[]}} Pacote
 */
const registro = valor => valor !== null && typeof valor === 'object' && !Array.isArray(valor);
const texto = valor => typeof valor === 'string' && valor.trim().length > 0;
const idSeguro = valor => texto(valor) && /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(valor);
const lista = (valor, validar) => Array.isArray(valor) && valor.length > 0 && valor.every(validar);
const unicos = (itens, chave = x => x) => new Set(itens.map(chave)).size === itens.length;

function exigir(condicao, mensagem) {
  if (!condicao) throw new Error(mensagem);
}

export function urlHttps(valor) {
  try { return new URL(valor).protocol === 'https:'; } catch { return false; }
}

/** A checagem do navegador evita iniciar aulas com dados antigos ou incompletos. */
export function validarPacote(pacote) {
  exigir(registro(pacote) && pacote.schemaVersion === 1 && ['demo','official'].includes(pacote.mode)
    && texto(pacote.version), 'Versão do pacote didático incompatível.');
  exigir(lista(pacote.sources, f => registro(f) && idSeguro(f.id) && texto(f.title)
    && (f.url === undefined || urlHttps(f.url)) && (f.note === undefined || texto(f.note)))
    && unicos(pacote.sources, f => f.id), 'Fontes ausentes ou inválidas.');
  const fontes = new Set(pacote.sources.map(f => f.id));
  exigir(lista(pacote.lessons, l => registro(l) && idSeguro(l.id) && texto(l.title)
    && texto(l.objective) && Number.isInteger(l.minutes) && l.minutes > 0
    && Array.isArray(l.exercises) && l.exercises.length > 0)
    && unicos(pacote.lessons, l => l.id), 'Lições ausentes ou inválidas.');
  for (const licao of pacote.lessons) {
    exigir(lista(licao.exercises, e => {
      if (!registro(e) || !idSeguro(e.id) || !['choice','order'].includes(e.type)
        || !texto(e.prompt) || !texto(e.feedback)
        || !lista(e.items, i => registro(i) && idSeguro(i.id) && texto(i.text))
        || e.items.length < 2 || !unicos(e.items, i => i.id)
        || !lista(e.answer, a => e.items.some(i => i.id === a))
        || !unicos(e.answer) || !lista(e.sourceIds, id => fontes.has(id))) return false;
      // Cada cartão tem ID próprio, mesmo se duas palavras forem visualmente iguais.
      return e.type === 'order' ? e.answer.length === e.items.length : true;
    }) && unicos(licao.exercises, e => e.id), `Exercícios inválidos na lição ${licao.id}.`);
  }
  return pacote;
}
