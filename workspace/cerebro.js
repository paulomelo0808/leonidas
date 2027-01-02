// Aba Cérebro: notas do vault, só leitura. Vêm do computador do LEO; nada vira HTML.
(() => {
  const doc = globalThis.document;
  let tela, busca, situacao, lista, leitor, espera;
  let termo = '', aberta = null;

  function criar(nome, classe, texto) {
    const e = doc.createElement(nome);
    if (classe) e.className = classe;
    if (texto) e.textContent = texto;
    return e;
  }

  function montar() {
    if (tela) return tela;
    tela = criar('section', 'historico cerebro');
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
    const colunas = criar('div', 'cerebro-colunas');
    colunas.append(lista, leitor);
    tela.append(criar('h1', '', 'Cérebro'), busca, situacao, colunas);
    return tela;
  }

  function carregar() {
    montar();
    termo = busca.value.trim();
    const enviado = globalThis.leoEnviar?.('notas', { termo });
    situacao.textContent = enviado ? 'Carregando…' : 'Conecte o LEO pelo balão para ver as notas.';
    if (enviado && aberta) globalThis.leoEnviar('nota', { nome: aberta });
  }

  function abrir(nome) {
    aberta = nome;
    marcar();
    if (!globalThis.leoEnviar?.('nota', { nome })) situacao.textContent = 'LEO desconectado.';
  }

  function marcar() {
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

  // Formatação simples: títulos, listas, código e parágrafos.
  function formatar(texto) {
    let codigo = null;
    for (const linha of texto.split('\n')) {
      if (linha.startsWith('```')) {
        codigo = codigo ? null : leitor.appendChild(criar('pre', 'codigo'));
      } else if (codigo) {
        codigo.textContent += `${linha}\n`;
      } else if (linha.trim()) {
        const titulo = linha.match(/^(#{1,6})\s+(.*)/);
        const item = linha.match(/^\s*[-*]\s+(.*)/);
        if (titulo) leitor.append(criar(titulo[1].length < 3 ? 'h2' : 'h3', '', titulo[2]));
        else leitor.append(criar('p', item ? 'cerebro-item' : '', item ? item[1] : linha));
      }
    }
  }

  function receberNota(m) {
    if (!tela || m.nome !== aberta) return;
    leitor.textContent = '';
    if (m.texto === null) {
      leitor.textContent = 'Essa nota não existe mais.';
      return;
    }
    leitor.append(criar('small', 'vazio', m.nome));
    formatar(m.texto);
  }

  function falhar(mensagem) { if (tela) situacao.textContent = mensagem; }

  // Sem conexão, o que veio do LEO sai da tela.
  function limpar() {
    if (!tela) return;
    lista.textContent = '';
    leitor.textContent = '';
    situacao.textContent = 'LEO desconectado.';
  }

  globalThis.leoCerebro = { montar, carregar, receberLista, receberNota, falhar, limpar };
})();
