'use strict';
// プレビューの、VS CodeのAPIに依らない部分（`node --test`で確かめる。viewer/test/vscode-extension.test.js）。

const path = require('node:path');
const { fileURLToPath } = require('node:url');
const shared = require('./shared');

const { INITIALIZE } = shared('mermaid-host');
const { tr } = shared('i18n');

/** 生成したHTMLから、差し替える部分（スタイルと本文）を取り出す。 */
function splitHtml(html) {
  const style = [...html.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/gi)].map((m) => m[1]).join('\n');
  const body = html.match(/<body([^>]*)>([\s\S]*)<\/body>/i);
  const bodyClass = body?.[1].match(/\bclass="([^"]*)"/)?.[1] ?? '';
  return { style, body: body ? body[2] : html, bodyClass };
}

/** 画像の相対パス（HTMLの置き場所が基準）を、Webviewが読めるURIにする。 */
function rewriteImages(body, htmlDir, toUri) {
  return body.replace(/(<img\b[^>]*?\ssrc=")([^"]*)(")/gi, (all, head, src, tail) => {
    let file;
    if (/^file:/i.test(src)) file = fileURLToPath(src);
    else if (!src || /^[a-z][a-z0-9+.-]+:/i.test(src) || src.startsWith('//')) return all;   // data:・https:など
    else {
      let decoded = src.split(/[?#]/)[0];
      try { decoded = decodeURIComponent(decoded); } catch { /* %を含むファイル名は、そのまま使う */ }
      file = path.resolve(htmlDir, decoded);
    }
    return head + toUri(file) + tail;
  });
}

/**
 * ワーカーの描画の依頼（仕様書14章）を、Webviewの空の文書で実行する内容にする。Obunzuの各`*-host.js`と同じ
 * 読み込み順・式にして、図の見た目をそろえる。
 * @returns {{kind: string, libs: string[], prepare: string, expression: string}}
 */
function renderRequest(event, payload) {
  const call = (args) => `(${payload.script})(${JSON.stringify(args)})`;
  switch (event) {
    case 'render_mermaid':
      return { kind: 'mermaid', libs: [payload.js], prepare: INITIALIZE,
        expression: `mermaid.render(${JSON.stringify(payload.diagram_id)}, ${JSON.stringify(payload.code)}).then((result) => result.svg)` };
    case 'render_vega':   // vega-liteは、vegaを前提にする
      return { kind: 'vega', libs: [payload.js.vega, payload.js.vega_lite], prepare: '', expression: call([payload.lang, payload.spec]) };
    case 'render_wavedrom':   // wavedrom.min.jsは、スキンを前提にする
      return { kind: 'wavedrom', libs: [payload.js.skin, payload.js.wavedrom],
        // 描画のスクリプトは、この要素があることを前提にする（wavedrom_render.RENDER_SCRIPT）
        prepare: "document.body.innerHTML = '<div id=\"WaveDrom_Display_0\"></div>'",
        expression: call([payload.spec]) };
    case 'render_bytefield':
      return { kind: 'bytefield', libs: [payload.js.bytefield], prepare: '', expression: call([payload.source]) };
    default:
      throw new Error(tr(`未対応の依頼です: ${event}`, `Unsupported request: ${event}`));
  }
}

/** 診断を、ファイルごとにまとめる。行は0始まりにする。`file`の無い診断は、原稿のものにする。 */
function groupDiagnostics(diagnostics, source) {
  const groups = new Map();
  for (const item of diagnostics ?? []) {
    if (item.severity === 'info') continue;   // 処理の経過。Obunzuの画面と同じく、出さない
    const file = item.file ? path.resolve(path.dirname(source), item.file) : source;
    if (!groups.has(file)) groups.set(file, []);
    groups.get(file).push({
      severity: item.severity,
      message: [item.message, item.detail].filter(Boolean).join('\n'),
      line: Number.isInteger(item.line) && item.line > 0 ? item.line - 1 : 0,
    });
  }
  return groups;
}

/**
 * Webviewの外枠。内容は後から差し替える（描画のライブラリを読み直さないため）。
 * `'unsafe-eval'`は、Vegaの描画に要る。原稿のHTMLは`innerHTML`で入れるため、原稿の中のスクリプトは動かない
 * （インラインのスクリプト・イベント属性は、このCSPが拒否する）。
 */
function shellHtml({ nonce, cspSource, scriptUri, language = 'ja' }) {
  const csp = [
    "default-src 'none'",
    `img-src ${cspSource} data:`,
    `font-src ${cspSource} data:`,
    "style-src 'unsafe-inline'",
    `connect-src ${cspSource}`,   // 図を描くライブラリの取得（media/preview.js）
    `script-src 'nonce-${nonce}' 'unsafe-eval'`,
  ].join('; ');
  return `<!doctype html>
<html lang="${language}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="${csp}">
<style>html { background: #fff; color: #222; }</style>
<style id="document-style"></style>
</head><body>
<main id="document-body"></main>
<script nonce="${nonce}" src="${scriptUri}"></script>
</body></html>`;
}

module.exports = { splitHtml, rewriteImages, renderRequest, groupDiagnostics, shellHtml };
