import {validarPacote} from './conteudo.mjs';
import {corrigir, estadoInicial, mover, ordenarOpcoes, tentarNovamente, trocarSelecao} from './motor.mjs';
import {gravar, ler, limpar, novo} from './progresso.mjs';

const raiz = document.querySelector('#app');
const anuncio = document.querySelector('#anuncio');
const e = valor => String(valor ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const marcacao = (texto, atributo, extra = '') => `<span class="micro ${extra}" ${atributo}>${e(texto)}</span>`;
const botao = (texto, acao, classe = 'botao', atributos = '') =>
  `<button class="${classe}" type="button" data-acao="${acao}" ${atributos}>${e(texto)}</button>`;
const link = (texto, href, classe = 'botao') => `<a class="${classe}" href="${href}">${e(texto)}</a>`;
const caminho = (nome, id) => `#/${nome}${id ? '/' + id : ''}`;
const marcaGrafica = `<svg aria-hidden="true" viewBox="0 0 48 48" fill="none"><path d="M8 14c5 0 7-6 13-6s8 6 13 6c2 0 4-1 6-3M16 23h16m-8 0v17" stroke="currentColor" stroke-width="3.5" stroke-linecap="square"/></svg>`;
const armazenamento = (() => { try { return window.localStorage; } catch { return null; } })();
let pacote;
let progresso = {};
let estado = estadoInicial();
let exercicioAtual = '';
let confirmacaoAberta = false;
let aviso = '';

function leRota() {
  const [rota = '', id] = location.hash.slice(2).split('/');
  const licao = pacote?.lessons.find(l => l.id === id);
  if (['licao','praticar','resultado'].includes(rota)) return licao ? {rota, licao} : {rota:'licoes'};
  return {rota: ['licoes','fontes'].includes(rota) ? rota : ''};
}

function paleta() {
  const demo = pacote?.mode === 'demo';
  return demo
    ? `<div class="faixa-demo"><span class="ponto" aria-hidden="true"></span><span><strong>Demonstração técnica.</strong> Exercícios sintéticos em português. Não é uma lição de tupi antigo.</span></div>`
    : pacote ? '<div class="faixa-demo oficial"><span class="ponto" aria-hidden="true"></span><span>Conteúdo didático com fontes e revisão registradas.</span></div>' : '';
}

function moldura(conteudo, rota) {
  const atual = rota === '' ? 'inicio' : ['licao','praticar','resultado'].includes(rota) ? 'licoes' : rota;
  const nav = (rotulo, id, url) => `<a data-nav="${id}" href="${url}"${atual === id ? ' aria-current="page"' : ''}>${rotulo}</a>`;
  return `<header class="cabecalho"><div class="largura cabecalho-interno">
    <a class="marca" href="#/"><span class="selo">${marcaGrafica}</span><span>Tupi Antigo<small>Língua em estudo</small></span></a>
    <nav aria-label="Navegação principal">${nav('Início','inicio','#/')}${nav('Lições','licoes','#/licoes')}${nav('Fontes','fontes','#/fontes')}</nav>
  </div></header><main id="principal" class="largura pagina" tabindex="-1">${paleta()}${conteudo}
    ${aviso ? `<p class="aviso" role="status">${e(aviso)}</p>` : ''}</main>
  <footer class="rodape"><div class="largura rodape-interno"><span>Iniciação científica · IME-USP</span><span>${pacote ? 'Pacote ' + e(pacote.version) : 'Protótipo local'}</span></div></footer>`;
}

function titulo(sobretitulo, texto, subtitulo = '') {
  return `<div class="titulo">${marcacao(sobretitulo,'')}<h1 tabindex="-1" id="titulo-tela">${e(texto)}</h1>${subtitulo ? `<p>${e(subtitulo)}</p>` : ''}</div>`;
}

function inicio() {
  const demo = pacote.mode === 'demo';
  const mensagem = demo
    ? 'Um laboratório de aprendizagem do tupi antigo. Da frase registrada na fonte ao exercício que ajuda a entendê-la.'
    : 'Aprenda com atividades curtas de leitura e interpretação. A origem de cada exemplo está ao seu alcance.';
  return `<section class="capa">
    <div class="capa-texto">${titulo('PESQUISA E APRENDIZAGEM · IME-USP','Tupi\nAntigo.',mensagem)}
      <div class="acoes">${link('Começar','#/licoes')}${link('Sobre as fontes','#/fontes','botao secundario')}</div>
    </div>
    ${demo ? `<aside class="ficha" aria-label="Método da pesquisa">
      <svg class="orbita-tipo" viewBox="0 0 420 230" preserveAspectRatio="none" aria-hidden="true">
        <path d="M-10 206C95 206 117 30 232 30c74 0 91 115 196 115M-10 231C99 231 123 54 231 54c74 0 99 115 198 115M-10 255C102 255 129 78 230 78c74 0 105 115 199 115M-10 181C90 181 111 6 233 6c74 0 85 116 195 116" fill="none" stroke="currentColor" stroke-width="1"/>
      </svg>
      <div class="ficha-topo"><span>01 / DA PESQUISA À PRÁTICA</span><span>FASE 02</span></div>
      <h2 class="ficha-titulo">Da fonte<br>à lição.</h2>
      <div class="ficha-base">
        <span>Localizar o registro, conferir a leitura e preparar o exercício.</span>
        <span><a href="#/fontes">Conheça o método →</a></span>
      </div>
    </aside>` : ''}
  </section><div class="rodape-capa"><span>01 / DO DICIONÁRIO AO ENSINO</span><span>PROTÓTIPO DE PESQUISA</span></div>`;
}

function mapa() {
  const cards = pacote.lessons.map((l, i) => {
    const p = progresso[l.id];
    const rotulo = p?.concluiu ? 'Concluída' : p ? 'Em andamento' : 'Disponível';
    const acao = p?.concluiu ? 'Ver resultado' : p ? 'Continuar' : 'Abrir lição';
    const rota = p?.concluiu ? 'resultado' : p ? 'praticar' : 'licao';
    return `<article class="cartao cartao-licao"><span class="numero">${String(i + 1).padStart(2,'0')}</span><div>
      <span class="micro">${l.minutes} MIN · ${rotulo.toUpperCase()}</span><h2>${e(l.title)}</h2><p>${e(l.objective)}</p></div>
      ${link(acao,caminho(rota,l.id))}</article>`;
  }).join('');
  return `${titulo('PERCURSO','Lições','Escolha uma atividade curta. Você pode parar e retomar neste navegador.')}
    <div class="lista-licoes">${cards}</div>
    <details class="gestao"><summary>Gerenciar progresso local</summary>
    <p>A redefinição remove somente os resultados deste aplicativo.</p>
    ${botao('Redefinir progresso','pedir-reset','botao sutil')}</details>`;
}

function introducao(licao) {
  return `<div class="miolo">${link('‹ Voltar às lições','#/licoes','voltar')}
    ${titulo(`LIÇÃO · ${licao.minutes} MIN`,licao.title,licao.objective)}
    <section class="cartao"><h2>Antes de começar</h2>
    <p>${e(licao.intro || 'Observe as formas, responda e confira a explicação ao final de cada pergunta.')}</p>
    ${link('Sobre as fontes','#/fontes','voltar')}</section>
    <div class="acoes">${botao('Iniciar lição','iniciar')}</div></div>`;
}

function listaFontes(ids) {
  return pacote.sources.filter(f => !ids || ids.includes(f.id)).map(f => `<article class="nota-fonte">
    <h3>${e(f.title)}</h3>${f.note ? `<p>${e(f.note)}</p>` : ''}
    ${f.url ? `<a href="${e(f.url)}" target="_blank" rel="noopener noreferrer">Abrir referência (nova aba) ↗</a>` : ''}</article>`).join('');
}

function fontes() {
  return `<div class="miolo">${titulo('PROVENIÊNCIA','Sobre as fontes',
    pacote.mode === 'demo' ? 'O pacote atual demonstra o funcionamento da interface. Nenhum exercício sintético é uma citação histórica.'
      : 'Aqui estão as referências associadas às atividades do pacote atual.')}
    <section class="cartao" aria-labelledby="titulo-referencias"><h2 id="titulo-referencias">Referências do pacote</h2>${listaFontes()}</section>
    <div class="acoes">${link('Voltar às lições','#/licoes','botao secundario')}</div></div>`;
}

function selecionados(exercicio) {
  if (!estado.selecao.length) return '<p class="instrucao">As palavras escolhidas aparecem aqui.</p>';
  return `<ol class="palavras escolhidas" aria-label="Ordem da sua resposta">${estado.selecao.map((id, pos) => {
    const item = exercicio.items.find(i => i.id === id);
    const x = e(id);
    const desabilitar = estado.fase === 'corrigido';
    return `<li class="token-selecionado"><span data-testid="token-selected">${e(item.text)}</span>
      <button type="button" class="mini" data-acao="esquerda" data-id="${x}" aria-label="Mover ${e(item.text)}, posição ${pos + 1}, para antes"${pos === 0 || desabilitar ? ' disabled' : ''}>←</button>
      <button type="button" class="mini" data-acao="direita" data-id="${x}" aria-label="Mover ${e(item.text)}, posição ${pos + 1}, para depois"${pos === estado.selecao.length - 1 || desabilitar ? ' disabled' : ''}>→</button>
      <button type="button" class="mini" data-acao="token" data-id="${x}" data-parte="remover" aria-label="Remover ${e(item.text)}, posição ${pos + 1}"${desabilitar ? ' disabled' : ''}>×</button>
    </li>`;
  }).join('')}</ol>`;
}

function opcoes(exercicio, licao) {
  const itens = ordenarOpcoes(exercicio.items,`${pacote.version}:${licao.id}:${exercicio.id}`,
    exercicio.type === 'order' ? exercicio.answer : []);
  const corrigido = estado.fase === 'corrigido';
  const ordem = exercicio.type === 'order';
  return `<div class="${ordem ? 'palavras' : 'opcoes'}" role="group" aria-label="${ordem ? 'Palavras disponíveis' : 'Opções de resposta'}">${itens.map(item => {
    const marcado = estado.selecao.includes(item.id);
    return `<button type="button" class="${ordem ? 'token' : 'opcao'}${marcado ? ' marcado' : ''}" data-acao="token" data-id="${e(item.id)}" data-option-id="${e(item.id)}" data-testid="${ordem ? 'token-available' : 'option'}" aria-pressed="${marcado}"${corrigido || (ordem && marcado) ? ' disabled' : ''}>${e(item.text)}</button>`;
  }).join('')}</div>`;
}

function praticar(licao) {
  const p = progresso[licao.id] ?? novo();
  if (p.concluiu) return resultado(licao);
  const atual = licao.exercises[p.indice];
  const chave = `${licao.id}:${atual.id}`;
  if (chave !== exercicioAtual) {
    estado = {...estadoInicial(), primeira: p.primeiraPendente ?? null};
    exercicioAtual = chave;
  }
  const ordem = atual.type === 'order';
  const final = p.indice + 1 === licao.exercises.length;
  const tipo = ordem ? 'Ordenação' : atual.intent === 'interpretation' ? 'Interpretação' : 'Reconhecimento';
  const respondido = estado.fase === 'corrigido';
  const explicacao = respondido ? `<section tabindex="-1" class="retorno ${estado.correto ? 'certo' : 'rever'}" data-testid="feedback" aria-label="${estado.correto ? 'Resposta correta' : 'Vamos rever'}">
    <h2>${estado.correto ? '✓ Resposta correta' : '↻ Vamos rever'}</h2>
    ${estado.correto ? `<p>${e(atual.feedback)}</p>` : `<p>Você pode tentar novamente ou consultar a explicação antes de seguir.</p>
      <details data-preservar="explicacao"><summary>Ver explicação</summary><p>${e(atual.feedback)}</p></details>`}</section>` : '';
  return `<div class="grade-pratica"><div>${link('‹ Voltar às lições','#/licoes','voltar')}
    <div class="placar"><span class="micro">${e(licao.title)} · ${tipo}</span><span>${p.indice + 1} de ${licao.exercises.length}</span></div>
    <progress data-testid="progress" aria-label="Exercícios concluídos" value="${p.indice}" max="${licao.exercises.length}"></progress>
    <section class="cartao aula">
      ${titulo(tipo.toUpperCase(),atual.prompt)}
      ${atual.stimulus ? `<p class="estimulo">${e(atual.stimulus)}</p>` : ''}
      ${ordem ? `<p class="instrucao">Selecione palavras na lista e use as setas para mudar a ordem.</p><div class="resposta">${selecionados(atual)}</div>` : ''}
      ${opcoes(atual,licao)}
      <div class="acoes">
      ${respondido ? (estado.correto ? '' : botao('Tentar novamente','tentar','botao secundario'))
        + botao(final ? 'Ver resultado' : 'Próximo exercício','proximo')
        : botao('Verificar','corrigir','botao',estado.fase === 'pronto' ? '' : 'disabled')}
      </div>
      <div class="espaco-retorno">${explicacao}</div>
    </section></div>
    <aside class="origem"><details data-testid="source" data-preservar="fonte">
      <summary>Ver fonte</summary><h2 class="sr-only">Referências deste exercício</h2>${listaFontes(atual.sourceIds)}</details></aside></div>`;
}

function resultado(licao) {
  const p = progresso[licao.id] ?? novo();
  if (!p.concluiu) return introducao(licao);
  return `<div class="miolo" data-testid="result">${titulo('FIM DA LIÇÃO','Lição concluída',licao.title)}
    <div class="metricas"><div class="cartao"><strong>${p.acertos} / ${licao.exercises.length}</strong><span>Acertos na primeira tentativa</span></div>
      <div class="cartao"><strong>${p.revisados}</strong><span>Itens retomados após erro</span></div></div>
    <div class="acoes">${botao('Praticar novamente','reiniciar')}${link('Voltar às lições','#/licoes','botao secundario')}${link('Sobre as fontes','#/fontes','voltar')}</div></div>`;
}

function focar(seletor) {
  const alvo = raiz.querySelector(seletor);
  if (alvo && !alvo.disabled) { alvo.focus({preventScroll:true}); return true; }
  return false;
}

let quadroVisivel = '';
function renderizar({foco, topo = false, detalhes = true} = {}) {
  const abertos = detalhes ? [...raiz.querySelectorAll('details[data-preservar][open]')].map(d => d.dataset.preservar) : [];
  const {rota, licao} = leRota();
  const vistas = {'':inicio, licoes:mapa, licao:introducao, praticar, resultado, fontes};
  const i = rota === 'praticar' ? (progresso[licao.id]?.indice ?? 0) : '';
  const quadro = `${rota}:${licao?.id ?? ''}:${i}`;
  const transicao = quadro !== quadroVisivel;
  quadroVisivel = quadro;
  // Navegação e rodapé permanecem montados; só a vista ativa muda.
  if (!raiz.querySelector('[data-vista]')) raiz.innerHTML = moldura('<div data-vista></div>', rota);
  const vista = raiz.querySelector('[data-vista]');
  vista.innerHTML = `${vistas[rota](licao)}${aviso ? `<p class="aviso" role="status">${e(aviso)}</p>` : ''}`;
  const secao = rota === '' ? 'inicio' : ['licao','praticar','resultado'].includes(rota) ? 'licoes' : rota;
  for (const a of raiz.querySelectorAll('[data-nav]')) {
    if (a.dataset.nav === secao) a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  }
  for (const id of abertos) {
    const d = vista.querySelector(`[data-preservar="${id}"]`);
    if (d) d.open = true;
  }
  if (topo) window.scrollTo(0,0);
  if (foco) focar(foco);
  if (transicao && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    for (const animacao of vista.getAnimations()) animacao.cancel();
    vista.animate([{opacity:.75, transform:'translateY(5px)'},{opacity:1, transform:'none'}],
      {duration:145, easing:'cubic-bezier(.2,.7,.2,1)'});
  }
}

function persistir() {
  if (!gravar(armazenamento,pacote,progresso)) {
    aviso = 'O navegador não salvou o progresso. Você pode continuar nesta sessão.';
  }
}

function ir(rota, id) {
  const novoCaminho = caminho(rota,id);
  if (location.hash === novoCaminho) renderizar({foco:'#titulo-tela',detalhes:false});
  else location.hash = novoCaminho;
}

document.querySelector('.atalho').addEventListener('click', ev => {
  ev.preventDefault();
  document.querySelector('#principal')?.focus();
});
window.addEventListener('hashchange', () => {
  if (!pacote) return;
  confirmacaoAberta = false;
  renderizar({foco:'#titulo-tela', topo:true, detalhes:false});
});

raiz.addEventListener('click', ev => {
  const alvo = ev.target.closest('button[data-acao]');
  if (!alvo || alvo.disabled || !pacote) return;
  const {rota, licao} = leRota();
  const {acao,id,parte} = alvo.dataset;
  if (acao === 'pedir-reset' && rota === 'licoes') {
    if (confirmacaoAberta) return;
    confirmacaoAberta = true;
    const dialogo = document.createElement('dialog');
    dialogo.setAttribute('aria-labelledby','confirmar-titulo');
    dialogo.innerHTML = `<h2 id="confirmar-titulo">Redefinir o progresso?</h2><p>As lições salvas neste navegador serão removidas.</p>
      <form method="dialog" class="acoes"><button autofocus class="botao secundario" value="cancelar">Cancelar</button><button class="botao" value="confirmar">Redefinir</button></form>`;
    alvo.after(dialogo);
    dialogo.addEventListener('close', () => {
      if (dialogo.returnValue === 'confirmar') {
        progresso = {}; exercicioAtual = ''; estado = estadoInicial();
        aviso = limpar(armazenamento) ? 'Progresso local redefinido.' : 'O progresso da sessão foi redefinido.';
        renderizar({foco:'#titulo-tela'});
      }
      confirmacaoAberta = false;
      dialogo.remove();
    });
    dialogo.showModal();
    return;
  }
  if (!licao) return;
  if (['iniciar','reiniciar'].includes(acao)) {
    const anterior = progresso[licao.id];
    if (acao === 'reiniciar' || !anterior || anterior.concluiu) progresso = {...progresso, [licao.id]:novo()};
    exercicioAtual = '';
    persistir(); ir('praticar',licao.id); return;
  }
  if (rota !== 'praticar') return;
  const passo = progresso[licao.id] ?? novo();
  const atual = licao.exercises[passo.indice];
  if (!atual) return;
  if (acao === 'token') {
    const anterior = estado.selecao.length;
    estado = trocarSelecao(atual,estado,id);
    if (atual.type !== 'order') {
      // Na escolha simples, mantenha o botão focado em vez de montar toda a vista.
      for (const opcao of raiz.querySelectorAll('[data-testid="option"]')) {
        const marcado = estado.selecao.includes(opcao.dataset.id);
        opcao.classList.toggle('marcado',marcado);
        opcao.setAttribute('aria-pressed',String(marcado));
      }
      raiz.querySelector('[data-acao="corrigir"]').disabled = estado.fase !== 'pronto';
      return;
    }
    renderizar();
    if (atual.type === 'order') {
      anuncio.textContent = `${estado.selecao.length} de ${atual.items.length} palavras selecionadas.`;
      if (parte === 'remover') focar(`[data-testid="token-available"][data-id="${id}"]`);
      else if (anterior < estado.selecao.length) focar(`[data-parte="remover"][data-id="${id}"]`);
    }
  } else if (['esquerda','direita'].includes(acao)) {
    estado = mover(estado,id,acao === 'esquerda' ? -1 : 1);
    renderizar();
    if (!focar(`[data-acao="${acao}"][data-id="${id}"]`)) focar(`[data-parte="remover"][data-id="${id}"]`);
    anuncio.textContent = `Palavra movida à posição ${estado.selecao.indexOf(id) + 1}.`;
  } else if (acao === 'corrigir' && estado.fase === 'pronto') {
    estado = corrigir(atual,estado);
    progresso = {...progresso,[licao.id]:{...passo,primeiraPendente:estado.primeira}};
    persistir(); renderizar({foco: estado.correto ? '[data-acao="proximo"]' : '[data-acao="tentar"]'});
    anuncio.textContent = estado.correto ? `Resposta correta. ${atual.feedback}` : 'Vamos rever. Você pode tentar novamente, seguir ou ver a explicação.';
    raiz.querySelector('[data-testid="feedback"]')?.scrollIntoView({block:'nearest'});
  } else if (acao === 'tentar') {
    estado = tentarNovamente(estado);
    renderizar({foco:'[data-testid="option"],[data-testid="token-available"]'});
  } else if (acao === 'proximo' && estado.fase === 'corrigido') {
    const indice = passo.indice + 1;
    const concluiu = indice === licao.exercises.length;
    progresso = {...progresso,[licao.id]:{indice,concluiu,
      acertos:passo.acertos + Number(estado.primeira === true),
      revisados:passo.revisados + Number(estado.primeira === false)}};
    persistir();
    if (concluiu) ir('resultado',licao.id);
    else renderizar({foco:'#titulo-tela', topo:true, detalhes:false});
  }
});

raiz.innerHTML = moldura(titulo('CARREGANDO','Preparando a lição…'), '');
try {
  const resposta = await fetch(new URL('../public/conteudo.json',import.meta.url));
  if (!resposta.ok) throw new Error('Pacote indisponível');
  pacote = validarPacote(await resposta.json());
  progresso = ler(armazenamento,pacote);
  renderizar();
} catch {
  raiz.innerHTML = moldura(`${titulo('CONTEÚDO INDISPONÍVEL','Não foi possível carregar o conteúdo.',
    'Confira sua conexão e tente recarregar. O progresso salvo não será apagado.')}
    <a class="botao" href="${e(location.pathname)}">Recarregar</a>`, '');
}
