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
  const itens = new Map(); // id -> linha da conversa
  let conexao = null, agendado = null, espera = 2000, token = lerToken();

  function lerToken() { try { return localStorage.getItem(CHAVE) || ''; } catch { return ''; } }
  function guardarToken(valor) {
    token = valor;
    try { valor ? localStorage.setItem(CHAVE, valor) : localStorage.removeItem(CHAVE); } catch {}
  }
  function mostrar(estado) {
    botao.dataset.estado = estado;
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
    if (typeof texto === 'string') pedido.textContent = 'Você: ' + texto;
    if (typeof resposta === 'string') volta.textContent = 'LEO: ' + resposta;
    vazio.hidden = true;
    painel.scrollTop = painel.scrollHeight;
  }
  function recomecar(historico) {
    itens.clear();
    lista.textContent = '';
    vazio.hidden = false;
    for (const item of historico) anotar(item.id, item.texto, item.resposta);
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
      if (m.tipo === 'transcricao') anotar(m.id, m.texto);
      else if (m.tipo === 'resposta') anotar(m.id, undefined, m.texto);
      else if ((m.tipo === 'ola' || m.tipo === 'estado') && ESTADOS.includes(m.estado)) {
        espera = 2000;
        mostrar(m.estado);
      } else if (m.tipo === 'erro' && m.codigo === 'nao_autorizado') {
        recusado = true;
        guardarToken('');
      }
    };
    ws.onclose = () => {
      conexao = null;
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
    if (aberto) painel.scrollTop = painel.scrollHeight;
  }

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
