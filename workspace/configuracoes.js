// Aba Configurações. O LEO manda os valores e decide o que aceita.
let dadosConfig = null;

function renderConfig() {
  const t = v => String(v).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
  const cartao = (titulo, corpo) => `<article class="cartao"><h2>${titulo}</h2>${corpo}</article>`;
  const topo = aviso => `<h1>Configurações</h1><p class="vazio" role="status">${aviso}</p>`;
  const d = dadosConfig;
  if (!d) return `<section class="config">${topo('Conecte o LEO pelo balão para ver os ajustes.')}</section>`;

  const numero = i => `<div class="ajuste"><label for="${t(i.chave)}">${t(i.nome)}<small>${t(i.ajuda)}</small></label>
    <input id="${t(i.chave)}" type="number" min="${Number(i.minimo)}" max="${Number(i.maximo)}" step="${Number(i.passo)}" value="${Number(i.valor)}" data-antes="${Number(i.valor)}" onchange="mudarConfig(this)">
    <button type="button" data-chave="${t(i.chave)}" onclick="leoEnviar('ajustar', { chave: this.dataset.chave, valor: null })" ${i.valor === i.padrao ? 'disabled' : ''}>Padrão</button></div>`;
  const grupos = [...new Set(d.itens.map(i => i.grupo))];
  const extra = {
    'Voz': '<button type="button" onclick="leoEnviar(\'testar_voz\')">Ouvir teste</button>',
    'Perguntas livres': `<div class="ajuste larga"><label for="modelo">Modelo do Ollama</label>
      <select id="modelo" onchange="leoEnviar('modelo', { nome: this.value })">${d.modelos.map(m => `<option ${m === d.modelo ? 'selected' : ''}>${t(m)}</option>`).join('')}</select></div>`,
    'Privacidade': `<button type="button" onclick="if (confirm('Apagar todo o histórico de comandos e perguntas?')) leoEnviar('apagar_historico', { confirmar: true })">Apagar histórico</button>`
  };
  return `<section class="config">${topo(t(d.aviso || ''))}
    <div class="config-salvar"><button type="button" onclick="leoEnviar('reiniciar', { confirmar: true })">Salvar e reiniciar o Leo</button></div>
    ${grupos.map(g => cartao(t(g), d.itens.filter(i => i.grupo === g).map(numero).join('') + (extra[g] || ''))).join('')}
    ${cartao('Clima', `<div class="ajuste larga"><label for="cidade">Cidade<small>Digite e pressione Enter. A busca usa o Open-Meteo.</small></label>
      <input id="cidade" type="text" maxlength="60" value="${t(d.cidade)}" onchange="leoEnviar('cidade', { nome: this.value })"></div>`)}
    ${cartao('Conexões', Object.entries(d.conexoes).map(([nome, ok]) => `<div class="ajuste"><span><span class="bolinha ${ok ? 'ok' : ''}"></span>${t(nome)}: ${ok ? 'conectado' : 'não conectado'}</span></div>`).join(''))}
  </section>`;
}

function mudarConfig(campo) {
  const valor = Number(campo.value);
  const apaga = campo.id === 'seguranca.retencao_dias' && valor < Number(campo.dataset.antes);
  if (!campo.value || (apaga && !confirm('Isso apaga o histórico mais antigo. Continuar?'))) {
    campo.value = campo.dataset.antes;
    return;
  }
  leoEnviar('ajustar', { chave: campo.id, valor });
}

function mostrarConfig(dados) {
  dadosConfig = dados;
  if (state.activeSpace === 'config') render();
}
