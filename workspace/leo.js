// Estado e conversa do LEO no topo da página. Só exibe: nada recebido dele é executado ou vira HTML.
(() => {
  const ENDERECO = 'ws://127.0.0.1:8765';
  const CHAVE = 'leo_token';
  const ESTADOS = ['ocioso', 'ouvindo', 'processando', 'falando'];
  const TEXTOS = {
    sem_token: 'Conectar LEO', recusado: 'Token recusado', desconectado: 'LEO desconectado',
    ocioso: 'LEO ocioso', ouvindo: 'Ouvindo', processando: 'Processando', falando: 'Falando'
  };
  const botao = document.getElementById('leo');
  if (!botao) return;
  const rotulo = botao.querySelector('.leo-rotulo');
  const painel = document.getElementById('leoPainel');
  const lista = painel.querySelector('.leo-conversa');
  const vazio = painel.querySelector('.leo-vazio');
  const rolagem = painel.querySelector('.leo-rolagem');
  const aviso = painel.querySelector('.leo-aviso');
  const formulario = painel.querySelector('.leo-form');
  const campo = formulario.querySelector('input');
  const itens = new Map(); // id -> linha da conversa
  // A aba Configurações fala com o LEO por aqui.
  globalThis.leoEnviar = (tipo, campos = {}) => {
    if (conexao?.readyState !== WebSocket.OPEN) return false;
    conexao.send(JSON.stringify({ v: 1, tipo, ...campos }));
    return true;
  };
  const pedirConfig = () => globalThis.leoEnviar('config');

  // Clima e computador: pede ao conectar e de tempos em tempos, com a aba visível.
  function pedirPainel() {
    if (conexao?.readyState === WebSocket.OPEN && !globalThis.document.hidden) {
      conexao.send(JSON.stringify({ v: 1, tipo: 'painel' }));
    }
  }
  setInterval(pedirPainel, 15000);
  let conexao = null, agendado = null, espera = 2000, token = lerToken();

  function lerToken() { try { return localStorage.getItem(CHAVE) || ''; } catch { return ''; } }
  function guardarToken(valor) {
    token = valor;
    try { valor ? localStorage.setItem(CHAVE, valor) : localStorage.removeItem(CHAVE); } catch {}
  }
  function mostrar(estado) {
    botao.dataset.estado = estado;
    botao.title = TEXTOS[estado];
    rotulo.textContent = TEXTOS[estado];
  }

  // textContent sempre: o que vem do LEO é dado, nunca HTML.
  function linha(classe, texto) {
    const p = document.createElement('span');
    p.className = classe;
    p.textContent = texto;
    return p;
  }
  function anotar(id, texto, resposta) {
    let item = itens.get(id);
    if (!item) {
      item = document.createElement('li');
      item.append(linha('leo-pedido', ''), linha('leo-resposta', ''));
      itens.set(id, item);
      lista.append(item);
    }
    const [pedido, volta] = item.children;
    if (typeof texto === 'string') pedido.textContent = texto;
    if (typeof resposta === 'string') leoEscrever(volta, resposta);
    else if (!volta.textContent) volta.textContent = '…';
    vazio.hidden = true;
    if (painel.hidden && typeof resposta === 'string') botao.classList.add('leo-novo');
    rolagem.scrollTop = rolagem.scrollHeight;
  }
  function recomecar(historico) {
    itens.clear();
    lista.textContent = '';
    vazio.hidden = false;
    for (const item of historico) anotar(item.id, item.texto, item.resposta);
    botao.classList.remove('leo-novo'); // histórico não é novidade
  }

  function conectar() {
    clearTimeout(agendado);
    if (conexao) return;
    if (!token) return mostrar('sem_token');
    const ws = new WebSocket(ENDERECO);
    let recusado = false;
    conexao = ws;
    ws.onopen = () => ws.send(JSON.stringify({ v: 1, tipo: 'autenticar', token }));
    ws.onmessage = evento => {
      let m;
      try { m = JSON.parse(evento.data); } catch { return; }
      if (!m || m.v !== 1) return;
      if (m.tipo === 'ola' && Array.isArray(m.historico)) recomecar(m.historico);
      if (m.tipo === 'ola') pedirPainel();
      if (m.tipo === 'painel') return mostrarDadosLeo(m);
      if (m.tipo === 'config') return mostrarConfig(m);
      if (m.tipo === 'ola') pedirConfig();
      if (m.tipo === 'ola' && state.activeSpace === 'historico') leoHistorico.carregar();
      if (m.tipo === 'ola' && state.activeSpace === 'cerebro') leoCerebro.carregar();
      if (m.tipo === 'notas') return leoCerebro.receberLista(m);
      if (m.tipo === 'nota') return leoCerebro.receberNota(m);
      if (m.tipo === 'nota_criada') return leoCerebro.criada(m);
      if (m.tipo === 'nota_salva') return leoCerebro.salva(m);
      if (m.tipo === 'grafo') return leoCerebro.receberGrafo(m);
      if (m.tipo === 'erro' && m.codigo === 'cerebro') return leoCerebro.falhar(m.mensagem);
      if (m.tipo === 'conversas') return leoHistorico.receber(m);
      if (m.tipo === 'conversa_apagada') {
        itens.get(m.balao)?.remove();
        itens.delete(m.balao);
        vazio.hidden = itens.size > 0;
        return leoHistorico.apagada(m.id);
      }
      if (m.tipo === 'erro' && m.codigo === 'historico') return leoHistorico.falhar(m.mensagem);
      if (m.tipo === 'transcricao') {
        anotar(m.id, m.texto);
        if (m.origem === 'web') campo.value = aviso.textContent = '';
      }
      else if (m.tipo === 'resposta') anotar(m.id, undefined, m.texto);
      else if ((m.tipo === 'ola' || m.tipo === 'estado') && ESTADOS.includes(m.estado)) {
        espera = 2000;
        mostrar(m.estado);
      } else if (m.tipo === 'erro' && m.codigo === 'nao_autorizado') {
        recusado = true;
        guardarToken('');
      } else if (m.tipo === 'erro' && typeof m.mensagem === 'string') {
        aviso.textContent = m.mensagem;
      }
    };
    ws.onclose = () => {
      conexao = null;
      mostrarDadosLeo(null);
      mostrarConfig(null);
      leoHistorico.limpar();
      leoCerebro.limpar();
      if (recusado) return mostrar('recusado');
      mostrar('desconectado');
      // O LEO pode estar reiniciando: tenta de novo, cada vez mais espaçado.
      agendado = setTimeout(conectar, espera);
      espera = Math.min(espera * 2, 30000);
    };
  }

  function abrirPainel(aberto) {
    painel.hidden = !aberto;
    botao.setAttribute('aria-expanded', String(aberto));
    if (!aberto) return;
    botao.classList.remove('leo-novo');
    sugerir();
    rolagem.scrollTop = rolagem.scrollHeight;
    campo.focus();
  }

  painel.querySelector('.leo-fechar').onclick = () => abrirPainel(false);
  painel.onkeydown = e => { if (e.key === 'Escape') { abrirPainel(false); botao.focus(); } };
  const sugestoes = painel.querySelector('.leo-sugestoes');
  function sugerir() {
    const hora = new Date().getHours(), vez = Math.floor(Date.now() / 60000);
    const doPeriodo = SUGESTOES[hora >= 5 && hora < 12 ? 'manha' : hora >= 12 && hora < 18 ? 'tarde' : 'noite'];
    const em = (lista, i) => lista[(vez + i) % lista.length];
    sugestoes.textContent = '';
    for (const frase of new Set([em(doPeriodo, 0), em(doPeriodo, 1), em(SUGESTOES.sempre, 0)])) {
      const b = globalThis.document.createElement('button');
      b.type = 'button';
      b.textContent = frase;
      b.onclick = () => { campo.value = frase; formulario.requestSubmit(); };
      sugestoes.append(b);
    }
  }
  // Não troca embaixo do mouse ou do teclado.
  setInterval(() => { if (!sugestoes.matches(':hover, :focus-within')) sugerir(); }, 60000);

  formulario.onsubmit = evento => {
    evento.preventDefault();
    const texto = campo.value.trim();
    if (!texto) return;
    if (!conexao || conexao.readyState !== WebSocket.OPEN) {
      aviso.textContent = 'LEO desconectado.';
      return;
    }
    aviso.textContent = '';
    conexao.send(JSON.stringify({ v: 1, tipo: 'comando', texto }));
  };

  // Conectado, o botão abre e fecha a conversa; sem conexão, tenta conectar.
  botao.onclick = () => {
    if (conexao) return abrirPainel(painel.hidden);
    if (!token) {
      const digitado = (prompt('Cole o token do LEO (~/.config/leonidas/interface.token):') || '').trim();
      if (!digitado) return;
      guardarToken(digitado);
    }
    espera = 2000;
    conectar();
  };

  conectar();
})();
