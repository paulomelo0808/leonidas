// Aba Histórico. As conversas ficam no computador do LEO e só aparecem aqui; nada vira HTML.
(() => {
  const doc = globalThis.document;
  let tela, busca, situacao, lista, mais, espera;
  let pedido = { termo: '', antes_de: null }; // a consulta cuja resposta é esperada
  let ultimo = null; // id mais antigo já mostrado

  function criar(nome, classe, texto) {
    const e = doc.createElement(nome);
    if (classe) e.className = classe;
    if (texto) e.textContent = texto;
    return e;
  }

  // Blocos entre crases viram caixas de código. Tudo entra como texto, nunca HTML.
  function escrever(elemento, texto) {
    elemento.textContent = '';
    texto.split(/```[^\n`]*\n?/).forEach((parte, i) => {
      if (!parte) return;
      elemento.append(i % 2 ? criar('pre', 'codigo', parte.replace(/\n+$/, '')) : doc.createTextNode(parte));
    });
  }
  globalThis.leoEscrever = escrever;

  // Montada uma vez só: redesenhar a página não apaga o que foi digitado na busca.
  function montar() {
    if (tela) return tela;
    tela = criar('section', 'historico');
    const linha = criar('div', 'historico-busca');
    busca = criar('input', 'campo');
    busca.type = 'search';
    busca.maxLength = 100;
    busca.placeholder = 'Buscar nas conversas';
    busca.setAttribute('aria-label', 'Buscar nas conversas');
    busca.oninput = () => { clearTimeout(espera); espera = setTimeout(carregar, 300); };
    const atualizar = criar('button', '', 'Atualizar');
    atualizar.type = 'button';
    atualizar.onclick = () => carregar();
    linha.append(busca, atualizar);
    situacao = criar('p', 'vazio');
    situacao.setAttribute('role', 'status');
    lista = criar('ol', 'historico-lista');
    mais = criar('button', '', 'Carregar mais');
    mais.type = 'button';
    mais.hidden = true;
    mais.onclick = () => consultar(pedido.termo, ultimo);
    tela.append(criar('h1', '', 'Histórico'), linha, situacao, lista, mais);
    return tela;
  }

  function consultar(termo, antes_de) {
    pedido = { termo, antes_de };
    mais.disabled = true;
    const enviado = globalThis.leoEnviar?.('conversas', antes_de ? pedido : { termo });
    situacao.textContent = enviado ? 'Carregando…' : 'Conecte o LEO pelo balão para ver o histórico.';
  }

  function carregar() {
    montar();
    consultar(busca.value.trim(), null);
  }

  function item(conversa) {
    const li = criar('li', 'cartao');
    const quando = new Date(conversa.momento * 1000).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
    li.dataset.id = conversa.id;
    const apagar = criar('button', 'historico-apagar', 'Apagar');
    apagar.type = 'button';
    apagar.onclick = () => {
      if (!globalThis.confirm('Apagar esta conversa?')) return;
      if (!globalThis.leoEnviar?.('apagar_conversa', { id: conversa.id, confirmar: true })) {
        situacao.textContent = 'LEO desconectado.';
      }
    };
    const resposta = criar('p');
    escrever(resposta, conversa.resposta);
    li.append(
      criar('small', 'vazio', `${quando} · ${conversa.origem === 'web' ? 'site' : 'voz'}`),
      criar('strong', '', conversa.pedido),
      resposta,
      apagar
    );
    return li;
  }

  function receber(m) {
    // Resposta de uma busca que já mudou é descartada.
    if (!tela || m.termo !== pedido.termo || m.antes_de !== pedido.antes_de) return;
    if (m.antes_de === null) lista.textContent = '';
    for (const conversa of m.itens) {
      lista.append(item(conversa));
      ultimo = conversa.id;
    }
    mais.hidden = !m.mais;
    mais.disabled = false;
    situacao.textContent = lista.children.length ? '' : 'Nenhuma conversa encontrada.';
  }

  function apagada(id) {
    if (!tela) return;
    [...lista.children].find(li => li.dataset.id === String(id))?.remove();
    // "Carregar mais" continua de onde parou: o id apagado ainda serve de marco.
    if (!lista.children.length) carregar();
  }

  function falhar(mensagem) {
    if (!tela) return;
    mais.disabled = false;
    situacao.textContent = mensagem;
  }

  // Sem conexão, o que veio do LEO sai da tela.
  function limpar() {
    if (!tela) return;
    lista.textContent = '';
    mais.hidden = true;
    situacao.textContent = 'LEO desconectado.';
  }

  globalThis.leoHistorico = { montar, carregar, receber, apagada, falhar, limpar };
})();
