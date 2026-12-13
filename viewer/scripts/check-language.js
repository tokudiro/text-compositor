'use strict';
// 画面の言語（#708）を、実際にObunzuを起動して確認する。Electronと、Pythonのワーカーが要る（CIでは動かさない）。
//
//   TEXT_COMPOSITOR_PYTHON=<python> TEXT_COMPOSITOR_PYTHONPATH=<repo> node scripts/check-language.js
//
// 確認すること:
//   1. 設定の「言語」が`en`のとき、ツールバー・設定画面・状態の文・内容のビューの部品が、英語で出る。
//   2. 設定を`ja`へ変えると、その場で、日本語に戻る（HTMLの文も、動的な文も、内容のビューも）。
//   3. 設定が`system`（既定）のとき、OSの表示言語に合わせる（日本語なら日本語、それ以外は英語）。ここでは、Chromiumの`--lang`で、OSの言語の代わりにする。
// メニューバー・右クリックのメニューは、OSのメニューで、この確認からは見えない。単体テスト（test/*menu*.test.js）が確認する。

const { spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const electron = require('electron');
const viewerDir = path.resolve(__dirname, '..');
const { sleep, waitExit } = require('./wait-for');

let failures = 0;
function check(name, ok, detail = '') {
  if (!ok) failures += 1;
  console.log(`${ok ? 'OK  ' : 'NG  '} ${name}${detail ? `  ${detail}` : ''}`);
}

async function connect(port, match, timeoutMs = 30000) {
  const start = Date.now();
  let target;
  while (!target) {
    if (Date.now() - start > timeoutMs) throw new Error('target not found');
    const targets = await (await fetch(`http://127.0.0.1:${port}/json`).catch(() => ({ json: async () => [] }))).json();
    target = targets.find((t) => match(t.url));
    if (!target) await sleep(100);
  }
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
  let id = 0;
  const waiting = new Map();
  ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (waiting.has(message.id)) { waiting.get(message.id)(message); waiting.delete(message.id); }
  };
  const call = (method, params) => new Promise((resolve) => { const n = ++id; waiting.set(n, resolve); ws.send(JSON.stringify({ id: n, method, params })); });
  return {
    eval: async (expression) => (await call('Runtime.evaluate', { expression, returnByValue: true })).result?.result?.value,
    close: () => ws.close(),
  };
}

async function until(predicate, timeoutMs = 30000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (await predicate()) return true;
    await sleep(100);
  }
  return false;
}

/** 設定とChromiumの言語を指定してObunzuを起動し、`run({ chrome, content })`を呼ぶ。 */
async function launch(label, { settings = null, lang = null }, run) {
  const port = 9900 + Math.floor(Math.random() * 90);
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'obunzu-lang-'));
  const md = path.join(root, 'README.md');
  fs.writeFileSync(md, '# Title\n\n本文。\n\n```\ncode\n```\n');
  const userData = path.join(root, 'user-data');
  if (settings) {
    fs.mkdirSync(userData, { recursive: true });
    fs.writeFileSync(path.join(userData, 'settings.json'), JSON.stringify(settings));
  }
  const args = [`--remote-debugging-port=${port}`, `--user-data-dir=${userData}`, ...(lang ? [`--lang=${lang}`] : []), viewerDir, md];
  const proc = spawn(electron, args, { stdio: 'ignore' });
  console.log(`\n== ${label}`);
  try {
    const chrome = await connect(port, (url) => url.endsWith('/chrome.html'));
    const content = await connect(port, (url) => url.startsWith('file:') && url.includes('/obunzu') && !url.endsWith('/chrome.html'), 60000).catch(() => null);
    await until(async () => (await chrome.eval("document.getElementById('file-name').textContent")) === 'README.md');
    await until(async () => /更新|Updated/.test(await chrome.eval("document.getElementById('status').textContent")), 60000);
    await run({ chrome, content, port });
    chrome.close();
    content?.close();
  } catch (error) {
    check('確認を最後まで実行できた', false, error.message);
  } finally {
    spawn('taskkill', ['/PID', String(proc.pid), '/T', '/F'], { stdio: 'ignore' });
    await waitExit(proc);
    try { fs.rmSync(root, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }); } catch { /* 一時ファイルが残るだけ */ }
  }
}

const text = (chrome, expression) => chrome.eval(expression);

(async () => {
  await launch('設定が en: 英語で出る。ja に変えると、その場で日本語に戻る', { settings: { language: 'en' } }, async ({ chrome, port }) => {
    check('html の lang が en', (await text(chrome, 'document.documentElement.lang')) === 'en');
    check('ツールバーのボタンの名前（title）が英語', (await text(chrome, "document.getElementById('back').title")) === 'Back (Alt+←)');
    check('ボタンの名前（aria-label）が英語', (await text(chrome, "document.getElementById('settings-button').getAttribute('aria-label')")) === 'Settings');
    check('状態の文が英語（Updated …）', /Updated/.test(await text(chrome, "document.getElementById('status').textContent")));
    check('動的に入れる title が英語', /on\)$/.test(await text(chrome, "document.getElementById('auto-reload').title")));
    check('設定画面の見出しが英語', (await text(chrome, "document.getElementById('settings-title').textContent")) === 'Settings');
    check('設定画面の「表示する機能」（メインから来る行）が英語', (await text(chrome, "document.querySelector('#feature-rows .name').textContent")) === 'Line numbers');
    check('言語の行が出ている（system・ja・en）', (await text(chrome, "[...document.querySelectorAll('input[name=language]')].map((r) => r.value).join()")) === 'system,ja,en');
    check('言語の行の選択が en', (await text(chrome, "document.querySelector('input[name=language]:checked')?.value")) === 'en');
    check('日本語の文字が、画面に残っていない（言語の名前の「日本語」を除く）', await text(chrome,
      "(() => { const own = new Set([...document.querySelectorAll('[lang=ja]')]); const bad = [...document.querySelectorAll('body *')].filter((e) => !e.closest('[hidden]') && !own.has(e) && !e.children.length && /[\\u3040-\\u30ff\\u4e00-\\u9fff]/.test(e.textContent)); return bad.length === 0 ? true : bad.map((e) => e.id + ':' + e.textContent).join('|'); })()") === true);

    // 内容のビュー（コードの「コピー」）。ターゲットが、chrome.html 以外のファイルの表示
    const contentTarget = await connect(port, (url) => /\.html$/.test(url) && !url.endsWith('/chrome.html'), 30000).catch(() => null);
    if (contentTarget) {
      check('内容のビューのコピーボタンが英語', await until(async () => (await contentTarget.eval("document.querySelector('.tc-copy')?.textContent")) === 'Copy', 10000));
      await chrome.eval("window.viewer.setSetting('language', 'ja')");
      check('ja に変えると、内容のビューのコピーボタンも日本語になる', await until(async () => (await contentTarget.eval("document.querySelector('.tc-copy')?.textContent")) === 'コピー', 15000));
      contentTarget.close();
    } else {
      await chrome.eval("window.viewer.setSetting('language', 'ja')");
      check('内容のビューへ接続できた', false);
    }
    check('ja に変えると、html の lang が ja', await until(async () => (await text(chrome, 'document.documentElement.lang')) === 'ja', 10000));
    check('ツールバーのボタンの名前が日本語に戻る', (await text(chrome, "document.getElementById('back').title")) === '戻る（Alt+←）');
    check('設定の行（メインから来る行）が日本語に戻る', await until(async () => (await text(chrome, "document.querySelector('#feature-rows .name').textContent")) === '行番号の表示', 10000));
    check('状態の文が日本語に戻る（変換し直した結果）', await until(async () => /更新/.test(await text(chrome, "document.getElementById('status').textContent")), 30000));
    check('設定画面の見出しが日本語に戻る', (await text(chrome, "document.getElementById('settings-title').textContent")) === '設定');
  });

  await launch('設定が system、OSの言語が ja: 日本語', { lang: 'ja' }, async ({ chrome }) => {
    check('日本語で出る', (await text(chrome, "document.getElementById('back').title")) === '戻る（Alt+←）');
    check('言語の行の選択が system', (await text(chrome, "document.querySelector('input[name=language]:checked')?.value")) === 'system');
  });

  await launch('設定が system、OSの言語が fr（日本語以外）: 英語', { lang: 'fr' }, async ({ chrome }) => {
    check('英語で出る', (await text(chrome, "document.getElementById('back').title")) === 'Back (Alt+←)');
  });

  await launch('設定が ja: OSの言語が en でも、日本語', { settings: { language: 'ja' }, lang: 'en-US' }, async ({ chrome }) => {
    check('日本語で出る', (await text(chrome, "document.getElementById('back').title")) === '戻る（Alt+←）');
  });

  console.log(failures === 0 ? '\nすべて成功' : `\n失敗: ${failures}件`);
  process.exit(failures === 0 ? 0 : 1);
})();
