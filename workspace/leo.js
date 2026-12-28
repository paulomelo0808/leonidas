// Estado do LEO no topo da página. Só exibe: nada recebido dele é executado ou vira HTML.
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
      if ((m.tipo === 'ola' || m.tipo === 'estado') && ESTADOS.includes(m.estado)) {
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

  botao.onclick = () => {
    if (conexao) return;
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
