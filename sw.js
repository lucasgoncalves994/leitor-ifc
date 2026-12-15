/* Service worker do leitor.
   Serve para duas coisas: deixar o site instalável no celular (o Chrome do
   Android só oferece "instalar aplicativo" quando existe um SW com fetch) e
   fazer o leitor abrir offline depois da primeira visita.

   Estratégia:
   - casca (HTML, scripts, ícones): guardada na instalação e servida do cache,
     atualizando por trás (stale-while-revalidate);
   - modelos (.json, 6 a 20 MB): nunca pré-baixados; entram no cache só depois
     que você abriu aquele modelo uma vez;
   - fontes do Google: cache primeiro, para não depender da rede;
   - .ifc e .xlsx: sempre da rede, são downloads, não fazem parte do app.
*/
const VERSAO = 'leitor-ifc-v32';
const CASCA = [
  './',
  './index.html',
  './ifc-core.js',
  './ifc-build.js',
  './three.min.js',
  './manifest.json',
  './icone-192.png',
  './icone-512.png',
  './icone-mascara-512.png',
  './apple-touch-icon.png',
  './favicon.png'
];

self.addEventListener('install', (ev) => {
  ev.waitUntil(
    caches.open(VERSAO)
      // addAll falha inteiro se um item falhar; guardamos um a um
      .then((c) => Promise.all(CASCA.map((u) => c.add(u).catch(() => null))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (ev) => {
  ev.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== VERSAO).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

const guardavel = (url) => !/\.(ifc|xlsx|zip)$/i.test(url.pathname);

self.addEventListener('fetch', (ev) => {
  const req = ev.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return;
  if (!guardavel(url)) return;

  /* Só a própria origem (e as fontes) passam por aqui. Sem esta linha o service
     worker respondia também às chamadas de API de outros domínios a partir do
     seu cache, e a sincronização lia sempre a mesma cópia velha: um computador
     nunca via o que o outro tinha acabado de gravar. `cache: 'no-store'` no
     fetch não resolve, porque o service worker responde antes de o navegador
     chegar na rede. */
  const FONTES = /^https:\/\/fonts\.(googleapis|gstatic)\.com$/;
  if (url.origin !== location.origin && !FONTES.test(url.origin)) return;

  // navegação: rede primeiro (pega a versão nova), cache se estiver offline
  if (req.mode === 'navigate') {
    ev.respondWith(
      fetch(req)
        .then((r) => {
          const copia = r.clone();
          caches.open(VERSAO).then((c) => c.put(req, copia)).catch(() => { });
          return r;
        })
        .catch(() => caches.match(req).then((r) => r || caches.match('./index.html')))
    );
    return;
  }

  /* modelos (.json): REDE primeiro, cache só sem internet. Com cache primeiro o modelo novo só aparecia na
     segunda abertura (ou nunca, enquanto a versão do service worker não trocava): em 15/12/2026 o projetista
     via 653 elementos e 406,83 m com o modelo publicado já em 655 e 412,76 m. */
  if (/\.json$/i.test(url.pathname) && !/manifest\.json$/i.test(url.pathname)) {
    ev.respondWith(
      fetch(req, { cache: 'no-cache' })
        .then((r) => {
          if (r && r.ok) { const copia = r.clone(); caches.open(VERSAO).then((c) => c.put(req, copia)).catch(() => { }); }
          return r;
        })
        .catch(() => caches.match(req))
    );
    return;
  }

  // o resto: cache primeiro, e revalida por trás quando é da própria origem
  ev.respondWith(
    caches.match(req).then((cacheado) => {
      const naRede = fetch(req).then((r) => {
        if (r && (r.ok || r.type === 'opaque')) {
          const copia = r.clone();
          caches.open(VERSAO).then((c) => c.put(req, copia)).catch(() => { });
        }
        return r;
      }).catch(() => cacheado);
      return cacheado || naRede;
    })
  );
});
