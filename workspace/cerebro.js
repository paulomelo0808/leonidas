// Aba Cérebro: notas do vault, só leitura. Vêm do computador do LEO; nada vira HTML.
(() => {
  const doc = globalThis.document;
  let tela, busca, situacao, lista, leitor, espera;
  let termo = '', aberta = null, botaoGrafo, quadro;
  let atual = null, edicao = null, editarAoAbrir = null;

  function criar(nome, classe, texto) {
    const e = doc.createElement(nome);
    if (classe) e.className = classe;
    if (texto) e.textContent = texto;
    return e;
  }

  function montar() {
    if (tela) return tela;
    tela = criar('section', 'cerebro');
    busca = criar('input', 'campo');
    busca.type = 'search';
    busca.maxLength = 100;
    busca.placeholder = 'Buscar nas notas';
    busca.setAttribute('aria-label', 'Buscar nas notas');
    busca.oninput = () => { clearTimeout(espera); espera = setTimeout(carregar, 300); };
    situacao = criar('p', 'vazio');
    situacao.setAttribute('role', 'status');
    lista = criar('nav', 'cerebro-lista');
    leitor = criar('article', 'cartao cerebro-nota', 'Escolha uma nota.');
    botaoGrafo = botao('Grafo', () => verGrafo(quadro.hidden));
    const nova = botao('+ Nova', () => {
      if (!largar()) return;
      const pasta = aberta?.includes('/') ? aberta.slice(0, aberta.lastIndexOf('/') + 1) : '00-Inbox/';
      const nome = globalThis.prompt('Nome da nota (pasta/nome):', pasta)?.trim();
      if (nome && !globalThis.leoEnviar?.('criar_nota', { nome })) situacao.textContent = 'LEO desconectado.';
    });
    quadro = criar('div', 'cartao cerebro-grafo');
    quadro.hidden = true;
    const acoes = criar('div', 'cerebro-acoes');
    acoes.append(nova, botaoGrafo);
    const lateral = criar('aside', 'cerebro-lateral');
    lateral.append(criar('h1', '', 'Cérebro'), busca, acoes, situacao, lista);
    const area = criar('div', 'cerebro-area');
    area.append(quadro, leitor);
    tela.append(lateral, area);
    return tela;
  }

  function botao(rotulo, acao) {
    const b = criar('button', '', rotulo);
    b.type = 'button';
    b.onclick = acao;
    return b;
  }

  // Só sai da edição sem perguntar se nada foi digitado.
  function largar() {
    if (edicao && edicao.campo.value !== edicao.original
        && !globalThis.confirm('Descartar o que você escreveu?')) return false;
    edicao = null;
    return true;
  }
  globalThis.addEventListener?.('beforeunload', e => {
    if (edicao && edicao.campo.value !== edicao.original) e.preventDefault();
  });
  // Ao voltar do editor de texto, mostra o que foi salvo lá.
  globalThis.addEventListener?.('focus', () => {
    if (tela?.isConnected && aberta && !edicao) globalThis.leoEnviar?.('nota', { nome: aberta });
  });

  function editar() {
    const { nome, fonte, versao } = atual;
    const campo = criar('textarea', 'campo cerebro-editor');
    campo.value = fonte;
    campo.setAttribute('aria-label', `Texto de ${nome}`);
    const aviso = criar('p', 'vazio');
    aviso.setAttribute('role', 'alert');
    edicao = { nome, campo, aviso, original: campo.value };
    const salvar = botao('Salvar', () => {
      const enviado = globalThis.leoEnviar?.('salvar_nota', { nome, texto: campo.value, versao });
      aviso.textContent = enviado ? 'Salvando…' : 'LEO desconectado. Seu texto continua aqui.';
    });
    const cancelar = botao('Cancelar', () => { if (largar()) abrir(nome); });
    leitor.textContent = '';
    leitor.append(criar('small', 'vazio', nome), campo, salvar, cancelar, aviso);
    campo.focus();
  }

  // O grafo e a nota dividem o mesmo espaço: aparece um de cada vez.
  function verGrafo(ver) {
    quadro.hidden = !ver;
    leitor.hidden = ver;
    botaoGrafo.setAttribute('aria-pressed', String(ver));
    if (ver) pedirGrafo();
  }

  function criada(m) {
    verGrafo(false);
    aberta = editarAoAbrir = m.nome;
    busca.value = '';
    carregar();
  }

  function salva(m) {
    if (edicao?.nome !== m.nome) return;
    edicao = null;
    carregar();
  }

  function carregar() {
    montar();
    termo = busca.value.trim();
    const enviado = globalThis.leoEnviar?.('notas', { termo });
    situacao.textContent = enviado ? 'Carregando…' : 'Conecte o LEO pelo balão para ver as notas.';
    if (enviado && aberta) globalThis.leoEnviar('nota', { nome: aberta });
    if (enviado && !quadro.hidden) pedirGrafo();
  }

  function abrir(nome) {
    if (edicao && (edicao.nome === nome || !largar())) return;
    verGrafo(false);
    aberta = nome;
    marcar();
    if (!globalThis.leoEnviar?.('nota', { nome })) situacao.textContent = 'LEO desconectado.';
  }

  function pedirGrafo() {
    if (!globalThis.leoEnviar?.('grafo')) quadro.textContent = 'LEO desconectado.';
  }

  function svg(nome, atributos) {
    const e = doc.createElementNS('http://www.w3.org/2000/svg', nome);
    for (const [chave, valor] of Object.entries(atributos)) e.setAttribute(chave, valor);
    return e;
  }

  // Notas se repelem, ligações puxam e o centro segura. Posições iniciais fixas: o desenho não muda à toa.
  function distribuir(total, pares) {
    const pontos = Array.from({ length: total }, (_, i) => ({
      x: Math.cos(i * 2.4) * 12 * Math.sqrt(i + 1), y: Math.sin(i * 2.4) * 12 * Math.sqrt(i + 1) }));
    for (let passo = 0; passo < 300; passo++) {
      const forca = pontos.map(p => ({ x: -p.x * 0.02, y: -p.y * 0.02 }));
      for (let i = 0; i < total; i++) {
        for (let j = i + 1; j < total; j++) {
          const dx = pontos[i].x - pontos[j].x, dy = pontos[i].y - pontos[j].y;
          const f = 2500 / Math.max(dx * dx + dy * dy, 25);
          forca[i].x += dx * f; forca[i].y += dy * f;
          forca[j].x -= dx * f; forca[j].y -= dy * f;
        }
      }
      for (const [a, b] of pares) {
        const dx = (pontos[b].x - pontos[a].x) * 0.03, dy = (pontos[b].y - pontos[a].y) * 0.03;
        forca[a].x += dx; forca[a].y += dy;
        forca[b].x -= dx; forca[b].y -= dy;
      }
      const limite = 20 * (1 - passo / 300) + 0.5;
      pontos.forEach((p, i) => {
        const tamanho = Math.hypot(forca[i].x, forca[i].y) || 1;
        const anda = Math.min(tamanho, limite) / tamanho;
        p.x += forca[i].x * anda; p.y += forca[i].y * anda;
      });
    }
    return pontos;
  }

  function receberGrafo(m) {
    if (!tela || quadro.hidden) return;
    quadro.textContent = '';
    if (!m.notas.length) { quadro.textContent = 'Nenhuma nota.'; return; }
    const pontos = distribuir(m.notas.length, m.pares);
    const xs = pontos.map(p => p.x), ys = pontos.map(p => p.y);
    const x = Math.min(...xs) - 80, y = Math.min(...ys) - 30;
    const desenho = svg('svg', { viewBox: `${x} ${y} ${Math.max(...xs) - x + 80} ${Math.max(...ys) - y + 40}` });
    for (const [a, b] of m.pares) {
      desenho.append(svg('line', { x1: pontos[a].x, y1: pontos[a].y, x2: pontos[b].x, y2: pontos[b].y }));
    }
    const grupos = m.pares.flat();
    const pastas = [...new Set(m.notas.map(n => n.split('/').slice(0, -1).join('/')))];
    const cores = ['#D99400', '#B4461F', '#2F7D5C', '#3B6EA8', '#8A4F9E', '#776A3C'];
    m.notas.forEach((nome, i) => {
      const grupo = svg('g', { tabindex: 0, role: 'button', 'data-nome': nome });
      const dica = svg('title', {});
      dica.textContent = nome;
      const rotulo = svg('text', { x: pontos[i].x, y: pontos[i].y + 20 });
      rotulo.textContent = nome.split('/').pop().slice(0, -3);
      grupo.append(dica, svg('circle', {
        cx: pontos[i].x, cy: pontos[i].y,
        r: 5 + Math.min(grupos.filter(n => n === i).length, 10),
        fill: cores[pastas.indexOf(nome.split('/').slice(0, -1).join('/')) % cores.length]
      }), rotulo);
      grupo.onclick = () => abrir(nome);
      grupo.onkeydown = e => { if (e.key === 'Enter') abrir(nome); };
      desenho.append(grupo);
    });
    quadro.append(desenho);
    marcar();
  }

  function marcar() {
    for (const g of quadro.querySelectorAll('g')) g.setAttribute('aria-current', String(g.getAttribute('data-nome') === aberta));
    for (const b of lista.querySelectorAll('button')) b.setAttribute('aria-current', String(b.dataset.nome === aberta));
  }

  function receberLista(m) {
    if (!tela || m.termo !== termo) return;
    lista.textContent = '';
    let pasta = '';
    for (const nome of m.itens) {
      const corte = nome.lastIndexOf('/');
      const desta = nome.slice(0, Math.max(corte, 0));
      if (desta !== pasta) lista.append(criar('small', 'vazio', desta));
      pasta = desta;
      const b = criar('button', '', nome.slice(corte + 1, -3));
      b.type = 'button';
      b.dataset.nome = nome;
      b.onclick = () => abrir(nome);
      lista.append(b);
    }
    marcar();
    situacao.textContent = m.itens.length ? `${m.itens.length} nota(s)` : 'Nenhuma nota encontrada.';
  }

  function botaoNota(nome, rotulo, classe) {
    const b = criar('button', classe, rotulo);
    b.type = 'button';
    b.onclick = () => { abrir(nome); };
    return b;
  }

  // [[alvo#seção|rótulo]] vira botão; entre crases fica como está. Tudo entra como texto.
  function escrever(elemento, texto, links) {
    for (const parte of texto.split(/(`[^`]*`|\[\[[^\[\]]+\]\])/)) {
      if (!parte.startsWith('[[')) {
        elemento.append(doc.createTextNode(parte));
        continue;
      }
      const dentro = parte.slice(2, -2);
      const barra = dentro.indexOf('|');
      const escrito = barra < 0 ? dentro : dentro.slice(0, barra);
      const alvo = escrito.split('#')[0].trim().replace(/\\+$/, '');
      const rotulo = barra < 0 ? dentro : dentro.slice(barra + 1);
      const destino = Object.hasOwn(links, alvo) ? links[alvo] : null;
      elemento.append(destino ? botaoNota(destino, rotulo, 'cerebro-link') : criar('span', 'cerebro-falta', rotulo));
    }
    return elemento;
  }

  // Formatação simples: títulos, listas, código e parágrafos.
  function formatar(texto, links) {
    let codigo = null;
    for (const linha of texto.split('\n')) {
      if (linha.startsWith('```')) {
        codigo = codigo ? null : leitor.appendChild(criar('pre', 'codigo'));
      } else if (codigo) {
        codigo.textContent += `${linha}\n`;
      } else if (linha.trim()) {
        const titulo = linha.match(/^(#{1,6})\s+(.*)/);
        const item = linha.match(/^\s*[-*]\s+(.*)/);
        const bloco = titulo
          ? criar(titulo[1].length < 3 ? 'h2' : 'h3')
          : criar('p', item ? 'cerebro-item' : '');
        leitor.append(escrever(bloco, titulo ? titulo[2] : item ? item[1] : linha, links));
      }
    }
  }

  function receberNota(m) {
    if (!tela || m.nome !== aberta || edicao) return;
    const rolagem = atual?.nome === m.nome ? leitor.scrollTop : 0; // recarregar não volta ao topo
    atual = m;
    leitor.textContent = '';
    if (m.texto === null) {
      leitor.textContent = 'Essa nota não existe mais.';
      return;
    }
    const acoes = criar('div', 'cerebro-acoes');
    if (typeof m.fonte === 'string') acoes.append(botao('Editar', editar));
    acoes.append(botao('Abrir no editor', () => {
      if (!globalThis.leoEnviar?.('editor_nota', { nome: m.nome })) situacao.textContent = 'LEO desconectado.';
    }));
    leitor.append(criar('small', 'vazio', m.nome), acoes);
    formatar(m.texto, m.links || {});
    const volta = criar('footer', 'cerebro-volta');
    volta.append(criar('h3', '', 'Quem aponta para esta nota'));
    for (const nome of m.citada_por || []) volta.append(botaoNota(nome, nome.slice(0, -3), 'cerebro-link'));
    if (!m.citada_por?.length) volta.append(criar('p', 'vazio', 'Nenhuma nota.'));
    leitor.append(volta);
    leitor.scrollTop = rolagem;
    if (editarAoAbrir === m.nome) {
      editarAoAbrir = null;
      if (typeof m.fonte === 'string') editar();
    }
  }

  function falhar(mensagem) {
    if (!tela) return;
    situacao.textContent = mensagem;
    if (edicao) edicao.aviso.textContent = mensagem;
  }

  // Sem conexão, o que veio do LEO sai da tela.
  function limpar() {
    if (!tela) return;
    lista.textContent = '';
    if (!edicao) leitor.textContent = ''; // o texto em edição não se perde
    quadro.textContent = '';
    situacao.textContent = 'LEO desconectado.';
  }

  globalThis.leoCerebro = { montar, carregar, receberLista, receberNota, receberGrafo, criada, salva, falhar, limpar };
})();
