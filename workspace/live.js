// Dados reais. Substitui as telas de exemplo do app.js.
const esc = s => escapeHTML(String(s ?? ''));
const href = u => /^https:\/\//.test(u || '') ? escapeAttr(u) : '#';
const dia = d => new Date(d).toLocaleDateString('pt-BR');
const card = c => `<div class="rounded-2xl bg-bgCard border border-borderSubtle p-4 space-y-2">${c}</div>`;
const botao = (txt, acao) => `<button onclick="${acao}" class="px-3.5 py-2 rounded-full bg-bgDeep border border-borderSubtle text-xs font-semibold cursor-pointer">${txt}</button>`;
const link = (u, t) => `<a href="${href(u)}" target="_blank" rel="noopener noreferrer" class="block text-sm text-textPrimary hover:text-iceBlue">${esc(t)}</a>`;
const meta = t => `<p class="text-[11px] text-textMuted">${esc(t)}</p>`;
const titulo = (t, extra = '') => `<div class="flex flex-wrap justify-between items-center gap-2"><h1 class="font-serif text-3xl font-bold">${t}</h1><div class="flex gap-2">${extra}</div></div>`;
const ler = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const gravar = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };

// ---------- Notícias ----------
const news = {}, salvos = ler('bd_salvos', {});
let verSalvos = false;
const filtro = {};
async function carregarNoticias(e, forcar) {
  news[e] = { carregando: true };
  try {
    const r = await fetch(`/api/noticias?espaco=${e}`, forcar ? { cache: 'reload' } : {});
    if (!r.ok) throw new Error(r.status);
    news[e] = await r.json();
  } catch (err) { news[e] = { erro: err.message }; }
  render();
}
function alternarSalvo(e, url) {
  if (salvos[url]) delete salvos[url];
  else salvos[url] = { ...news[e].itens.find(i => i.url === url), espaco: e };
  gravar('bd_salvos', salvos); render();
}
function telaNoticias(e, nome) {
  if (!news[e]) carregarNoticias(e);
  const n = news[e];
  const todos = verSalvos ? Object.values(salvos).filter(i => i.espaco === e) : n.itens || [];
  const temas = [...new Set(todos.map(i => i.area))].sort((a, b) => a.localeCompare(b, 'pt-BR'));
  const atual = temas.includes(filtro[e]) ? filtro[e] : '';
  const itens = atual ? todos.filter(i => i.area === atual) : todos;
  const chip = (t, v) => `<button onclick="filtro['${e}']='${v}';render()" class="shrink-0 px-3.5 py-1.5 rounded-full text-xs cursor-pointer ${v === atual ? 'bg-iceBlue' : 'bg-bgCard border border-borderSubtle'}">${esc(t)}</button>`;
  return `<section class="space-y-4">
    ${titulo(nome, botao(verSalvos ? 'Edição' : 'Salvos', 'verSalvos=!verSalvos;render()') + botao('Recarregar', `carregarNoticias('${e}',true)`))}
    ${n.carregando ? meta('Carregando notícias…') : ''}${n.erro ? meta('Falha ao carregar: ' + n.erro) : ''}
    ${!verSalvos && n.sintese ? card(meta('Síntese gerada por IA a partir das manchetes') + `<p class="text-sm">${esc(n.sintese)}</p>`) : ''}
    ${temas.length ? `<div class="flex gap-2 overflow-x-auto no-scrollbar pb-1">${chip('Todos', '')}${temas.map(t => chip(t, t)).join('')}</div>` : ''}
    ${itens.map(i => card(meta(`${i.area} · ${i.fonte} · ${dia(i.data)}`) + link(i.url, i.titulo) +
      botao(salvos[i.url] ? '✓ Salvo' : 'Salvar', `alternarSalvo('${e}',${escapeAttr(JSON.stringify(i.url))})`))).join('')}
  </section>`;
}
function renderEngenharia() { return telaNoticias('engenharia', 'Engenharia da Computação'); }
function renderGeo() { return telaNoticias('geo', 'Geotecnologias'); }

// ---------- Painel Google ----------
const contas = [];
const ESCOPOS = ['calendar.readonly', 'gmail.readonly', 'drive.metadata.readonly'].map(s => 'https://www.googleapis.com/auth/' + s).join(' ');
async function g(token, url) {
  const r = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
  if (!r.ok) throw new Error(`Google ${r.status}`);
  return r.json();
}
async function lerConta(token) {
  const ini = new Date(); ini.setHours(0, 0, 0, 0);
  const fim = new Date(ini); fim.setDate(fim.getDate() + 1); // a tela Início mostra só hoje
  const gm = 'https://gmail.googleapis.com/gmail/v1/users/me/';
  const [perfil, agenda, lista, drive] = await Promise.all([
    g(token, gm + 'profile'),
    g(token, `https://www.googleapis.com/calendar/v3/calendars/primary/events?singleEvents=true&orderBy=startTime&timeMin=${ini.toISOString()}&timeMax=${fim.toISOString()}`),
    g(token, gm + 'messages?maxResults=20&q=' + encodeURIComponent('in:inbox -category:promotions -category:social')),
    g(token, 'https://www.googleapis.com/drive/v3/files?pageSize=20&orderBy=modifiedTime%20desc&q=trashed%3Dfalse&fields=files(name,webViewLink,modifiedTime)')
  ]);
  const emails = await Promise.all((lista.messages || []).map(m => g(token, `${gm}messages/${m.id}?format=metadata&metadataHeaders=From&metadataHeaders=Subject`)));
  return { email: perfil.emailAddress, eventos: agenda.items || [], emails, arquivos: drive.files || [] };
}
// O script do Google só entra na página quando você vai conectar uma conta.
let carregandoGoogle = null;
function carregarGoogle() {
  carregandoGoogle ||= new Promise((ok, falhou) => {
    const s = document.createElement('script');
    s.src = 'https://accounts.google.com/gsi/client';
    s.onload = ok;
    s.onerror = () => { s.remove(); carregandoGoogle = null; falhou(); };
    document.head.appendChild(s);
  });
  return carregandoGoogle;
}
async function conectar() {
  const id = document.getElementById('clientId')?.value.trim() || ler('bd_client', '');
  if (!id) return showToast('Informe o Client ID do Google.');
  try { await carregarGoogle(); } catch { return showToast('Não consegui carregar o login do Google.'); }
  gravar('bd_client', id);
  google.accounts.oauth2.initTokenClient({
    client_id: id, scope: ESCOPOS, prompt: 'select_account',
    error_callback: () => showToast('A janela do Google não abriu. Clique de novo.'),
    callback: async t => {
      if (!t.access_token) return showToast('Acesso não autorizado.');
      try {
        const c = await lerConta(t.access_token);
        const i = contas.findIndex(x => x.email === c.email);
        i < 0 ? contas.push(c) : contas.splice(i, 1, c);
        render();
      } catch (e) { showToast(e.message); }
    }
  }).requestAccessToken();
}
// ---------- Início ----------
let dadosLeo = null; // clima e computador, enviados pelo LEO deste PC
const num = v => Number(v).toLocaleString('pt-BR');
function htmlClima() {
  const c = dadosLeo?.clima;
  return c ? `<strong>${num(c.temperatura)}°</strong><small>${esc(c.descricao)} · ${num(c.minima)}° a ${num(c.maxima)}°${c.chuva == null ? '' : ' · chuva ' + num(c.chuva) + '%'}</small>` : '';
}
function htmlPc() {
  const p = dadosLeo?.pc;
  if (!p) return '<p class="vazio">LEO desconectado.</p>';
  const barra = (nome, texto, pct) => `<div class="medida"><span>${nome}</span><small>${texto}</small><progress max="100" value="${Math.round(pct) || 0}"></progress></div>`;
  const min = Math.floor(p.ligado_s / 60), usado = p.disco_total - p.disco_livre;
  const ficha = [
    ['Sistema', p.sistema], ['Kernel', p.kernel], ['Núcleos', p.nucleos],
    ['Temperatura', p.temperatura == null ? null : p.temperatura + ' °C'],
    ['Troca (swap)', p.troca == null ? null : p.troca + '%'],
    ['Bateria', p.bateria == null ? null : p.bateria + '%'],
    ...(p.maiores || []).map((m, i) => [i ? '' : 'Mais memória', `${m.nome} · ${num(m.gb)} GB`])
  ].filter(([, v]) => v != null).map(([n, v]) => `<div class="medida"><span>${n}</span><small>${esc(String(v))}</small></div>`).join('');

  return barra('Processador', num(p.cpu) + '%', p.cpu) +
    barra('Memória', `${num(p.ram_usada)} de ${num(p.ram_total)} GB`, p.ram_usada / p.ram_total * 100) +
    barra('Armazenamento', `${num(p.disco_livre)} GB livres de ${num(p.disco_total)}`, usado / p.disco_total * 100) +
    `<div class="ficha">${ficha}</div><p class="vazio">Ligado há ${Math.floor(min / 60)} h ${min % 60} min</p>`;
}
// Atualiza só os dois blocos, sem redesenhar a tela.
function mostrarDadosLeo(dados) {
  dadosLeo = dados;
  const clima = document.getElementById('clima'), pc = document.getElementById('pc');
  if (clima) clima.innerHTML = htmlClima();
  if (pc) pc.innerHTML = htmlPc();
}
const NA_TELA = 5;
const aberto = {}; // cartões mostrando a lista toda
const agora = () => new Date();
const hora = d => new Date(d).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
const dataLonga = () => agora().toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' });
const quandoFoi = d => new Date(d).toDateString() === agora().toDateString() ? hora(d) : dia(d);
const saudacao = () => { const h = agora().getHours(); return h < 5 ? 'Boa noite' : h < 12 ? 'Bom dia' : h < 18 ? 'Boa tarde' : 'Boa noite'; };

const linha = (url, nome, detalhe, lado, classe = '') =>
  `<a class="linha ${classe}" href="${href(url)}" target="_blank" rel="noopener noreferrer"><span><strong>${esc(nome)}</strong><small>${esc(detalhe)}</small></span><time>${esc(lado)}</time></a>`;

function cartao(id, nome, linhas, site, classe = '') {
  const tudo = aberto[id];
  const mais = linhas.length > NA_TELA
    ? `<button type="button" onclick="aberto['${id}']=!aberto['${id}'];render()">${tudo ? 'Ver menos' : 'Ver mais'}</button>` : '';
  return `<article class="cartao ${classe}"><div class="cab"><h2>${nome}</h2><span>${mais}<a href="${site}" target="_blank" rel="noopener noreferrer">Abrir</a></span></div>
    ${(tudo ? linhas : linhas.slice(0, NA_TELA)).join('') || '<p class="vazio">Nada por aqui.</p>'}</article>`;
}

function renderPainel() {
  const junta = k => contas.flatMap(c => c[k].map(x => ({ ...x, conta: c.email })));
  const deQuem = c => contas.length > 1 ? ' · ' + c : '';
  const comeco = e => new Date(e.start.dateTime || e.start.date + 'T00:00');
  const eventos = junta('eventos').sort((a, b) => comeco(a) - comeco(b));
  const proximo = eventos.find(e => e.start.dateTime && comeco(e) > agora());
  const falta = proximo ? Math.ceil((comeco(proximo) - agora()) / 60000) : 0;
  const destaque = proximo
    ? `<a class="proximo" href="${href(proximo.htmlLink)}" target="_blank" rel="noopener noreferrer"><small>Próximo · em ${falta < 60 ? falta + ' min' : Math.floor(falta / 60) + ' h ' + (falta % 60) + ' min'}</small><strong>${esc(proximo.summary || '(sem título)')}</strong><span>${hora(comeco(proximo))}</span></a>` : '';
  const agenda = eventos.filter(e => e !== proximo).map(e => {
    const fim = e.end?.dateTime;
    return linha(e.htmlLink, e.summary || '(sem título)', (e.location || '') + deQuem(e.conta),
      e.start.dateTime ? hora(comeco(e)) : 'Dia todo', fim && new Date(fim) < agora() ? 'passou' : '');
  });
  const cabecalho = (m, n) => m.payload.headers.find(x => x.name.toLowerCase() === n)?.value || '';
  const emails = junta('emails').sort((a, b) => b.internalDate - a.internalDate).map(m =>
    linha(`https://mail.google.com/mail/?authuser=${encodeURIComponent(m.conta)}#inbox/${m.threadId}`,
      cabecalho(m, 'subject') || '(sem assunto)', cabecalho(m, 'from').replace(/\s*<.*>$/, '').replace(/"/g, '') + deQuem(m.conta),
      quandoFoi(Number(m.internalDate)), m.labelIds?.includes('UNREAD') ? 'nao-lido' : ''));
  const arquivos = junta('arquivos').sort((a, b) => b.modifiedTime.localeCompare(a.modifiedTime)).map(f =>
    linha(f.webViewLink, f.name, deQuem(f.conta).slice(3), quandoFoi(f.modifiedTime)));

  const computador = `<article class="cartao"><div class="cab"><h2>Computador</h2></div><div id="pc">${htmlPc()}</div></article>`;
  let corpo = `<p class="vazio">Conecte sua conta do Google para ver agenda, e-mails e arquivos.</p><div class="grade">${computador}</div>`;
  if (contas.length) {
    const nAgenda = destaque && !agenda.length ? '' : agenda.join('') || '<p class="vazio">Nenhum compromisso hoje.</p>';
    corpo = `<div class="grade">
      <article class="cartao"><div class="cab"><h2>Agenda de hoje</h2><span><a href="https://calendar.google.com" target="_blank" rel="noopener noreferrer">Abrir</a></span></div>${destaque}${nAgenda}</article>
      ${computador}
      ${cartao('emails', 'E-mails recentes', emails, 'https://mail.google.com')}
      ${cartao('arquivos', 'Arquivos recentes', arquivos, 'https://drive.google.com')}
    </div>`;
  }
  return `<section class="inicio">
    <div class="topo"><div><h1>${saudacao()}, Paulo</h1><p>${dataLonga()}</p></div>
      <div class="lado"><div id="clima">${htmlClima()}</div><time id="relogio">${hora(agora())}</time>${contas.length < 3 ? botao(`Conectar conta (${contas.length}/3)`, 'conectar()') : ''}</div></div>
    ${ler('bd_client', '') ? '' : '<input id="clientId" placeholder="Client ID OAuth do Google" class="campo">'}
    ${corpo}
    <div class="conexoes" id="conexoes">${htmlConexoes()}</div>
  </section>`;
}

// O relógio anda sozinho; a cada minuto a tela se atualiza (o "próximo" muda).
let minuto = agora().getMinutes();
setInterval(() => {
  if (agora().getMinutes() === minuto) return;
  minuto = agora().getMinutes();
  if (state.activeSpace === 'painel' && document.activeElement?.id !== 'clientId') render();
}, 5000);

// ---------- Artistas ----------
const lanc = {};
async function carregarArtista(nome) {
  lanc[nome] = [];
  try {
    const r = await fetch(`/api/artistas?nome=${encodeURIComponent(nome)}`);
    if (!r.ok) throw new Error();
    lanc[nome] = (await r.json()).lancamentos;
  } catch { delete lanc[nome]; return showToast(`Falha ao buscar ${nome}. Recarregue a página.`); }
  render();
}
let fila = null;
async function carregarArtistas() {
  if (fila) return;
  fila = true;
  for (const a of state.artists) if (!lanc[a.name]) await carregarArtista(a.name);
  fila = null;
}
function renderMusicas() {
  if (state.artists.some(a => !lanc[a.name])) setTimeout(carregarArtistas);
  const todos = state.artists.flatMap(a => lanc[a.name] || []).filter(r => new Date(r.data) <= new Date()).sort((a, b) => new Date(b.data) - new Date(a.data));
  const limite = Date.now() - 90 * 864e5;
  const item = r => card(`<div class="flex gap-3"><img src="${href(r.capa)}" alt="" class="w-16 h-16 rounded-lg"><div>${link(r.url, r.titulo)}${meta(r.artista + ' · ' + dia(r.data))}</div></div>`);
  const sec = (t, l) => `<h2 class="text-xs uppercase font-semibold text-iceBlue">${t}</h2>${l.map(item).join('') || meta('Nada ainda.')}`;
  return `<section class="space-y-4">
    ${titulo('Músicas', botao('Importar do Spotify', 'openSpotifyImportModal()'))}
    <div class="flex gap-2"><input id="newArtistInput" placeholder="Adicionar artista" class="flex-1 px-3 py-2 rounded-xl bg-bgDeep border border-borderSubtle text-xs">${botao('Adicionar', 'addArtist()')}</div>
    ${sec('Mais recente', todos.slice(0, 1))}
    ${sec('Últimos 90 dias', todos.slice(1).filter(r => new Date(r.data) >= limite))}
    ${sec('Anteriores', todos.slice(1).filter(r => new Date(r.data) < limite).slice(0, 10))}
    ${card(state.artists.map(a => `<div class="flex justify-between items-center text-sm">${esc(a.name)}${botao('Remover', `removeArtist('${escapeAttr(a.id)}')`)}</div>`).join(''))}
  </section>`;
}
render();