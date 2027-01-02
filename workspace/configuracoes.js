// Aba Configurações. O LEO manda os valores e decide o que aceita.
let dadosConfig = null;

let abaConfig = 'geral';
const pendentes = { ajustes: {}, modelo: null, cidade: null }; // só vão ao LEO no Salvar
const limpo = v => String(v).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);

// Nota de rodapé discreta, usada aqui e no Início.
function htmlConexoes() {
  if (!dadosConfig) return '<span><span class="bolinha"></span>LEO desconectado</span>';
  return Object.entries({ LEO: true, ...dadosConfig.conexoes }).map(([nome, ok]) =>
    `<span title="${ok ? 'conectado' : 'não conectado'}"><span class="bolinha ${ok ? 'ok' : ''}"></span>${limpo(nome.replace(' do Leo', '').replace(' do Google', ''))}${ok ? '' : ' (fora)'}</span>`).join('');
}

function abrirAbaConfig(aba) {
  abaConfig = aba;
  render();
}

function abasConfig() {
  return `<div class="config-abas">${[['geral', 'Geral'], ['contas', 'Contas']].map(([id, nome]) =>
    `<button type="button" class="space-pill" aria-current="${id === abaConfig}" onclick="abrirAbaConfig('${id}')">${nome}</button>`).join('')}</div>`;
}

function renderConfig() {
  if (abaConfig === 'contas') return `<section class="config">${abasConfig()}${cartaoContas()}</section>`;
  const t = limpo;
  const topo = aviso => `<div class="config-topo"><p class="vazio" role="status">${aviso}</p></div>`;
  const d = dadosConfig;
  if (!d) return `<section class="config">${abasConfig()}${topo('Conecte o LEO pelo balão para ver os ajustes.')}</section>`;

  const numero = i => {
    const valor = Number(pendentes.ajustes[i.chave] ?? i.valor);
    return `<div class="ajuste"><label for="${t(i.chave)}">${t(i.nome)}<small>${t(i.ajuda)}</small></label>
      <input id="${t(i.chave)}" type="number" min="${Number(i.minimo)}" max="${Number(i.maximo)}" step="${Number(i.passo)}" value="${valor}" data-antes="${Number(i.valor)}" onchange="mudarConfig(this)">
      <button type="button" data-chave="${t(i.chave)}" data-padrao="${Number(i.padrao)}" onclick="usarPadrao(this)">Padrão</button></div>`;
  };
  const grupo = g => d.itens.filter(i => i.grupo === g).map(numero).join('');
  const cartao = (titulo, corpo) => `<article class="cartao"><h2>${titulo}</h2>${corpo}</article>`;
  const modelo = pendentes.modelo ?? d.modelo;
  return `<section class="config">${abasConfig()}${topo(t(d.aviso || ''))}
    <div class="config-grade">
      ${cartao('Escuta', grupo('Escuta'))}
      ${cartao('Perguntas livres', grupo('Perguntas livres') + `<div class="ajuste larga"><label for="modelo">Modelo do Ollama</label>
        <select id="modelo" onchange="pendentes.modelo = this.value">${d.modelos.map(m => `<option ${m === modelo ? 'selected' : ''}>${t(m)}</option>`).join('')}</select></div>`)}
      ${cartao('Voz', grupo('Voz') + '<div class="ajuste"><button type="button" onclick="leoEnviar(\'testar_voz\')">Ouvir teste</button></div>')}
      ${cartao('Clima e privacidade', `<div class="ajuste larga"><label for="cidade">Cidade<small>A busca usa o Open-Meteo.</small></label>
        <input id="cidade" type="text" maxlength="60" value="${t(pendentes.cidade ?? d.cidade)}" onchange="pendentes.cidade = this.value"></div>` + grupo('Privacidade') +
        `<div class="ajuste"><button type="button" onclick="if (confirm('Apagar todo o histórico de comandos e perguntas?')) leoEnviar('apagar_historico', { confirmar: true })">Apagar histórico</button></div>`)}
    </div>
    <div class="config-salvar"><button type="button" onclick="salvarConfig()">Salvar</button></div>
    <div class="conexoes">${htmlConexoes()}</div>
  </section>`;
}

// As contas do site não dependem do LEO estar ligado.
function cartaoContas() {
  const google = typeof contas === 'undefined' ? [] : contas;
  const spotify = typeof sp === 'undefined' ? null : sp;
  const linha = conteudo => `<div class="ajuste">${conteudo}</div>`;
  const guardado = k => typeof ler === 'function' ? ler(k, '') : ''; // no 1º desenho ainda não existe
  const botaoConta = (rotulo, acao) => `<button type="button" onclick="${acao}">${rotulo}</button>`;
  return `<article class="cartao contas"><h2>Google</h2>
      ${google.map(c => linha(`<span>${limpo(c.email)}</span>`)).join('') || linha('<span class="vazio">Nenhuma conta conectada.</span>')}
      ${guardado('bd_client') ? '' : linha('<input id="clientId" placeholder="Client ID OAuth do Google" aria-label="Client ID do Google">')}
      ${google.length < 3 ? linha(botaoConta(`Conectar conta (${google.length}/3)`, 'conectar()')) : ''}
      <h2>Spotify</h2>
      ${spotify
        ? linha('<span>Conectado</span>' + botaoConta('Desconectar', 'spSair()'))
        : linha(`<input id="spClient" value="${limpo(guardado('bd_sp_client'))}" placeholder="Client ID do Spotify" aria-label="Client ID do Spotify">`) + linha(botaoConta('Conectar Spotify', 'spEntrar()'))}</article>`;
}

function mudarConfig(campo) {
  const valor = Number(campo.value);
  const apaga = campo.id === 'seguranca.retencao_dias' && valor < Number(campo.dataset.antes);
  if (!campo.value || (apaga && !confirm('Ao salvar, o histórico mais antigo será apagado. Continuar?'))) {
    campo.value = campo.dataset.antes;
    delete pendentes.ajustes[campo.id];
    return;
  }
  pendentes.ajustes[campo.id] = valor;
}

function usarPadrao(botao) {
  const campo = document.getElementById(botao.dataset.chave);
  campo.value = botao.dataset.padrao;
  mudarConfig(campo);
}

function salvarConfig() {
  const envios = Object.entries(pendentes.ajustes).map(([chave, valor]) => ['ajustar', { chave, valor }]);
  if (pendentes.modelo !== null) envios.push(['modelo', { nome: pendentes.modelo }]);
  if (pendentes.cidade !== null) envios.push(['cidade', { nome: pendentes.cidade }]);
  if (!envios.length) { dadosConfig.aviso = 'Nada para salvar.'; return render(); }
  if (!envios.every(([tipo, campos]) => leoEnviar(tipo, campos))) return;
  pendentes.ajustes = {};
  pendentes.modelo = pendentes.cidade = null;
}

function mostrarConfig(dados) {
  dadosConfig = dados;
  if (state.activeSpace === 'config') return render();
  const rodape = document.getElementById('conexoes');
  if (rodape) rodape.innerHTML = htmlConexoes();
}
