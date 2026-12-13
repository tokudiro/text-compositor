'use strict';
// プレビューのWebview側。内容の差し替え、図の描画、行の対応、リンク。
/* global acquireVsCodeApi */
(() => {
  const vscode = acquireVsCodeApi();
  const nonce = document.currentScript.nonce;
  const tr = (ja, en) => (document.documentElement.lang === 'ja' ? ja : en);
  const style = document.getElementById('document-style');
  const container = document.getElementById('document-body');

  // 図は、種類ごとの空の文書（iframe）で描く。Obunzuの非表示のウィンドウと同じ条件にして、
  // 原稿のスタイルが、文字の大きさの測定に影響しないようにする。
  const hosts = new Map();
  function host(kind) {
    if (!hosts.has(kind)) {
      const frame = document.createElement('iframe');
      frame.setAttribute('aria-hidden', 'true');
      frame.tabIndex = -1;
      frame.style.cssText = 'position:absolute;left:-10000px;top:0;width:800px;height:600px;border:0;visibility:hidden';
      document.body.appendChild(frame);
      hosts.set(kind, { frame, libs: new Map(), prepared: false, queue: Promise.resolve() });
    }
    return hosts.get(kind);
  }

  // iframeには、Webviewのサービスワーカーが効かず、`<script src>`ではファイルを読めない。
  // 外側の文書で取得して、中身を差し込む（Obunzuのホストと同じ方法）。
  function load(target, url) {
    if (!target.libs.has(url)) {
      const loading = (async () => {
        const response = await fetch(url);
        if (!response.ok) throw new Error(tr(`読み込めません: ${url}`, `Cannot load: ${url}`));
        const doc = target.frame.contentDocument;
        const script = doc.createElement('script');
        script.nonce = nonce;
        script.textContent = await response.text();
        doc.head.appendChild(script);
      })();
      loading.catch(() => target.libs.delete(url));
      target.libs.set(url, loading);
    }
    return target.libs.get(url);
  }

  async function draw(message) {
    const target = host(message.kind);
    for (const url of message.libs) await load(target, url);
    const view = target.frame.contentWindow;
    if (message.prepare && !target.prepared) {
      view.eval(message.prepare);
      target.prepared = true;
    }
    return view.eval(message.expression);
  }

  function render(message) {
    const target = host(message.kind);
    target.queue = target.queue.then(async () => {
      try {
        const svg = await draw(message);
        if (typeof svg !== 'string' || !svg.includes('<svg')) throw new Error(tr('SVGが返りませんでした。', 'No SVG was returned.'));
        vscode.postMessage({ type: 'rendered', id: message.id, ok: true, svg });
      } catch (error) {
        vscode.postMessage({ type: 'rendered', id: message.id, ok: false, error: String(error?.message ?? error) });
      }
    });
  }

  const lineElements = () => [...container.querySelectorAll('[data-line]')];

  function scrollToLine(line) {
    if (line <= 1) { window.scrollTo(0, 0); return; }
    let found = null;
    for (const element of lineElements()) {
      if (Number(element.dataset.line) > line) break;
      found = element;
    }
    found?.scrollIntoView({ block: 'start' });
  }

  window.addEventListener('message', ({ data }) => {
    if (data.type === 'render') render(data);
    else if (data.type === 'scroll') scrollToLine(data.line);
    else if (data.type === 'content') {
      const top = window.scrollY;
      style.textContent = data.style;
      document.body.className = data.bodyClass;
      container.innerHTML = data.body;
      if (data.line === null) window.scrollTo(0, top);
      else scrollToLine(data.line);
    }
  });

  container.addEventListener('dblclick', (event) => {
    const element = event.target.closest('[data-line]');
    if (element) vscode.postMessage({ type: 'reveal', line: Number(element.dataset.line) });
  });

  // 相対パスのリンクは、原稿のフォルダを基準に、拡張が開く。スキーム付きと`#…`は、VS Codeの標準の動作に任せる
  container.addEventListener('click', (event) => {
    const href = event.target.closest('a[href]')?.getAttribute('href');
    if (!href || href.startsWith('#') || /^[a-z][a-z0-9+.-]*:/i.test(href)) return;
    event.preventDefault();
    vscode.postMessage({ type: 'open', href });
  });

  vscode.postMessage({ type: 'ready' });
})();
