// Aba Comandos: o que o LEO faz e o que dizer. Os dados vêm de comandos-dados.js.
function renderComandos() {
  const texto = t => String(t).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
  const topicos = [...new Set(COMANDOS.map(c => c.topico))];
  const item = c => `<li><p class="diga">“${texto(c.diga)}”</p><p>${texto(c.faz)}</p>
    <span class="selo">${c.site ? 'Voz e site' : 'Só voz'}</span>${c.confirma ? '<span class="selo">Pede confirmação</span>' : ''}</li>`;
  return `<section class="comandos">
    <h1>Comandos</h1>
    <p class="vazio">Diga “Ei Léo” e depois a frase. Pode juntar dois pedidos com “e”, menos os que pedem confirmação.</p>
    <p class="vazio">Perguntas livres, como “o que é uma API?”: por voz, responda “sim” quando ele perguntar; no site, é só digitar.</p>
    <input type="search" class="campo" placeholder="Buscar: renomear, música, volume…" aria-label="Buscar comando" oninput="buscarComando(this.value)">
    ${topicos.map(t => `<article class="cartao"><h2>${texto(t)}</h2><ul>${COMANDOS.filter(c => c.topico === t).map(item).join('')}</ul></article>`).join('')}
  </section>`;
}

// Esconde o que não casa com a busca, sem redesenhar (o campo mantém o foco).
function buscarComando(termo) {
  const limpar = t => t.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const pedido = limpar(termo.trim());
  for (const cartao of document.querySelectorAll('.comandos .cartao')) {
    const titulo = limpar(cartao.querySelector('h2').textContent);
    let algum = false;
    for (const li of cartao.querySelectorAll('li')) {
      li.hidden = !(titulo.includes(pedido) || limpar(li.textContent).includes(pedido));
      algum ||= !li.hidden;
    }
    cartao.hidden = !algum;
  }
}
