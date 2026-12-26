'use strict';
// 配布物（build-distの成果物）が、Pythonのインストールなしで動くことを確認する（手動。Windowsのみ。#168）。
//   node scripts/check-dist.js [展開したフォルダ]      （省略すると、dist/stage/ のフォルダを使う）
//
// 確認すること:
//   - 環境変数（PATH・TEXT_COMPOSITOR_*・PYTHON*）から、Pythonを、すべて外して起動しても、文書が表示される。
//   - ワーカーが、同梱の python-embed/python.exe で動いている（PATH上のPythonではない）。
//   - 日本語のファイル名・フォルダ名の原稿も、表示できる。
//   - Mermaidの図が、playwrightもシステムのブラウザもなしで、ElectronのChromiumで描画され、表示される（#207）。
//   - Mermaidの構文エラーは、原稿の行つきで、帯・一覧に出る。
//   - Vega-Lite・Vegaの図が、同梱のjsだけで、ElectronのChromiumで描画され、表示される。外部データの参照は、エラーで止まる（#351）。
//   - WaveDromの図が、同梱のjsだけで、ElectronのChromiumで描画され、表示される。描けない仕様は、エラーで止まる（#392）。
//   - .yaml・.py・Markdownのコードブロックが、同梱のPygmentsで、色分けされて表示される（#218）。
//   - Bytefieldの図が、同梱のjsだけで、ElectronのChromiumで描画され、表示される。構文の誤りは、行・桁つきで止まる（#300）。
//     EPL-2.0の全文と、ソースの入手先（THIRD-PARTY-NOTICES.md）が、同梱されている。
//   - Graphviz（dot・graphviz）が、システムのGraphvizなしで、Typstのdiagraph（同梱）で描画され、構文エラーは、原稿の行つきで出る（#264）。
//   - 同梱のワーカーが、package.jsonと同じ版を、`ready`で報告する（#235）。
//   - 同梱しないもの（typst・playwright）が、なくても、HTML出力は成功する。

const { execFileSync, spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

if (process.platform !== 'win32') {
  console.log('このスクリプトは、Windowsでだけ動きます。');
  process.exit(0);
}

const viewerDir = path.resolve(__dirname, '..');
const stage = path.join(viewerDir, 'dist', 'stage');
const appDir = process.argv[2] ? path.resolve(process.argv[2]) : path.join(stage, fs.readdirSync(stage).find((n) => n.startsWith('Obunzu-Markdown-Viewer-')));
const exe = path.join(appDir, 'obunzu-markdown-viewer.exe');
const port = 9500 + Math.floor(Math.random() * 100);
const { waitFor, waitExit } = require('./wait-for');

let failures = 0;
function check(name, ok, detail = '') {
  if (!ok) failures += 1;
  console.log(`${ok ? 'OK  ' : 'NG  '} ${name}${detail ? `  ${detail}` : ''}`);
}

/** 文書のビューのURL。変換したHTMLは、アプリの領域の`html/<ハッシュ>.html`（設定が「原稿の隣」のときは`preview.html`）。ツールバーの`chrome.html`は除く。 */
const isContent = (url) => url.endsWith('.html') && !url.endsWith('/chrome.html');

async function connect(match = 'chrome.html') {
  const targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  const matches = typeof match === 'function' ? match : (url) => url.includes(match);
  const ws = new WebSocket(targets.find((t) => matches(t.url)).webSocketDebuggerUrl);
  await new Promise((resolve) => ws.addEventListener('open', resolve));
  let id = 0;
  const pending = new Map();
  ws.addEventListener('message', (event) => { const m = JSON.parse(event.data); pending.get(m.id)?.(m); });
  return (expression) => new Promise((resolve) => {
    const i = ++id;
    pending.set(i, (m) => resolve(m.result.result.value));
    ws.send(JSON.stringify({ id: i, method: 'Runtime.evaluate', params: { expression, returnByValue: true } }));
  });
}

/** アプリの子プロセスのうち、Pythonの実行ファイルのパスを返す。 */
function workerPythonPaths() {
  const out = execFileSync('powershell', ['-NoProfile', '-Command',
    'Get-CimInstance Win32_Process | Where-Object { $_.Name -like "python*" } | ForEach-Object { $_.ExecutablePath }'], { encoding: 'utf8' });
  return out.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
}

async function runCase(name, markdown, file, expect, wait = 6000, extraEnv = {}) {
  const userData = fs.mkdtempSync(path.join(os.tmpdir(), 'obunzu-dist-'));
  // 最小の環境: Windowsの基本のフォルダだけ。Pythonへの手がかりを、すべて外す。
  const env = { SystemRoot: process.env.SystemRoot, windir: process.env.windir, TEMP: process.env.TEMP, TMP: process.env.TMP,
    USERPROFILE: process.env.USERPROFILE, APPDATA: process.env.APPDATA, LOCALAPPDATA: process.env.LOCALAPPDATA,
    PATH: `${process.env.SystemRoot}\\System32;${process.env.SystemRoot}`, ...extraEnv };
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, markdown);
  const proc = spawn(exe, [`--remote-debugging-port=${port}`, `--user-data-dir=${userData}`, file], { env, stdio: 'ignore' });
  try {
    // 画面の状態（状態表示か、エラーの帯）が決まるまで待つ。決まらないケースは、上限まで待って、そのまま読む（#557）
    await waitFor(async () => {
      const probe = await connect();
      return probe("document.getElementById('status').textContent !== '' || !document.getElementById('banner').hidden");
    }, { timeout: wait, interval: 200, label: '画面の状態' }).catch(() => {});
    const evaluate = await connect();
    const content = await connect(isContent).catch(() => null);   // 文書のビュー（表示できなかったときは、無い）
    const state = JSON.parse(await evaluate("JSON.stringify({ status: document.getElementById('status').textContent, "
      + "banner: document.getElementById('banner').hidden ? '' : document.getElementById('banner-text').textContent, "
      + "file: document.getElementById('file-name').textContent })"));
    await expect(state, workerPythonPaths(), { chrome: evaluate, content });
  } finally {
    spawn('taskkill', ['/PID', String(proc.pid), '/T', '/F'], { stdio: 'ignore' });
    await waitExit(proc);
    try { fs.rmSync(userData, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }); } catch { /* 一時ファイルが残るだけ */ }
  }
  console.log(`   （${name}）`);
}

// 同梱のワーカーが、正しい版を報告すること（#235）。`dist-info`（最小のメタデータ）がないと、`ready`の版が`0+unknown`になる。
// ワーカーは、標準入力が閉じると、`ready`を出して、終了する。
function checkWorkerVersion() {
  const python = path.join(appDir, 'python-embed', 'python.exe');
  const expected = JSON.parse(fs.readFileSync(path.join(viewerDir, 'package.json'), 'utf8')).version;
  const env = { SystemRoot: process.env.SystemRoot, windir: process.env.windir, TEMP: process.env.TEMP, TMP: process.env.TMP,
    USERPROFILE: process.env.USERPROFILE, APPDATA: process.env.APPDATA, LOCALAPPDATA: process.env.LOCALAPPDATA, PATH: `${process.env.SystemRoot}\\System32` };
  try {
    const out = execFileSync(python, ['-m', 'text_compositor.worker'], { input: '', encoding: 'utf8', env });
    const ready = JSON.parse(out.split(/\r?\n/).find((line) => line.includes('"ready"')) || '{}');
    check('同梱のワーカーが、package.jsonと同じ版を、`ready`で報告する（`0+unknown`ではない）', ready.version === expected, `${ready.version} / ${expected}`);
  } catch (error) {
    check('同梱のワーカーが、package.jsonと同じ版を、`ready`で報告する', false, String(error.stderr || error.message).split(/\r?\n/).filter(Boolean).slice(-2).join(' / '));
  }
  const sitePackages = path.join(appDir, 'python-embed', 'Lib', 'site-packages');
  const infos = fs.readdirSync(sitePackages).filter((name) => /^text_compositor-.+\.dist-info$/.test(name));
  check('site-packages/ に、text_compositor-<版>.dist-info/METADATA がある', infos.length === 1 && fs.existsSync(path.join(sitePackages, infos[0], 'METADATA')), infos.join(', '));
  const notices = fs.readFileSync(path.join(appDir, 'licenses', 'THIRD-PARTY-NOTICES.md'), 'utf8');
  for (const name of ['OpenSysML-LICENSE.txt', 'OpenSysML-stdlib-LICENSE-EPL-2.0.txt', 'OpenSysML-libavoid-LICENSE.txt', 'go-LICENSE.txt']) {
    check(`licenses/sysml/${name} が、同梱されている`, fs.existsSync(path.join(appDir, 'licenses', 'sysml', name)));
  }
  check('THIRD-PARTY-NOTICES.md に、sysmlのEPL-2.0とLGPLの表記と、差し替え方がある',
    ['Eclipse', 'GNU LGPL 2.1', 'OPENSYSML_LIBAVOID_WASM'].every((word) => notices.includes(word)));
  check('THIRD-PARTY-NOTICES.md に、text-compositorの行が、1つだけある（dist-infoで二重にならない）',
    notices.split(/\r?\n/).filter((line) => /^\| (Obunzu Markdown Viewer \/ )?text-compositor \|/i.test(line)).length === 1);
}

// 同梱の typst・フォント・Typstのパッケージだけで、ネットワークなしで、Typstを通した処理が動くこと（#263）。
// ネットワークは、使えないプロキシを指定して、遮断する。ユーザーのキャッシュ（LOCALAPPDATA）は、空の使い捨てのフォルダにして、
// 開発機に取得済みのフォント・パッケージに、頼っていないことも確かめる。対照として、同じ環境で、同梱のフォルダを教えないときは、失敗する。
const OFFLINE_TYPST_SCRIPT = `import os, sys, tempfile
from text_compositor.compiler import typst_lib, typst_package_options
from text_compositor.deps import ensure_fonts
d = tempfile.mkdtemp()
src = os.path.join(d, 'doc.typ')
with open(src, 'w', encoding='utf-8') as f:
    f.write('#import "@preview/diagraph:0.3.8": render\\n#import "@preview/note-me:0.6.0": note\\n#import "@preview/kip:0.1.0": pikchr-plugin\\n'
            '#set text(font: "Noto Sans JP")\\n#note[日本語の注記]\\n#render("digraph { あ -> い }")\\n'
            '#image(pikchr-plugin.typst_pikchr(bytes("box \\\\"あ\\\\" fit")), format: "svg")\\n'
            '#import "@preview/fletcher:0.5.8": diagram, node, edge\\n#import "@preview/cetz:0.5.3"\\n'
            '#diagram(node((0, 0), [あ]), edge("->"), node((1, 0), [い]))\\n#cetz.canvas({ import cetz.draw: *; circle((0, 0)) })\\n'
            '#import "@preview/timeliney:0.4.0" as timeliney\\n'
            '#timeliney.timeline(show-grid: true, { timeliney.headerline(timeliney.group(([*2024*], 1))); timeliney.taskgroup(title: [あ], { timeliney.task("A", (0, 1)) }) })\\n'
            '#import "@preview/finite:0.5.1": automaton\\n#automaton((q0: (q1: "a"), q1: none), initial: "q0", final: ("q1",))\\n'
            '#import "@preview/mitex:0.2.7": mi\\n#mi("x+y")\\n')
fonts = ensure_fonts()
pdf = typst_lib.compile(src, root=d, font_paths=[fonts], ignore_system_fonts=True, **typst_package_options())
print(fonts)
print(len(pdf) > 1000)
`;

function checkOfflineTypst(work) {
  const python = path.join(appDir, 'python-embed', 'python.exe');
  const script = path.join(work, 'offline-typst.py');
  fs.writeFileSync(script, OFFLINE_TYPST_SCRIPT, 'utf8');
  const isolated = fs.mkdtempSync(path.join(os.tmpdir(), 'obunzu-offline-'));
  const baseEnv = { SystemRoot: process.env.SystemRoot, windir: process.env.windir, TEMP: process.env.TEMP, TMP: process.env.TMP,
    USERPROFILE: isolated, APPDATA: isolated, LOCALAPPDATA: isolated, PATH: `${process.env.SystemRoot}\\System32`,
    HTTPS_PROXY: 'http://127.0.0.1:9', HTTP_PROXY: 'http://127.0.0.1:9', https_proxy: 'http://127.0.0.1:9', http_proxy: 'http://127.0.0.1:9' };
  const fonts = path.join(appDir, 'fonts');
  const packages = path.join(appDir, 'typst-packages');
  check('fonts/ に、Noto Sans JPと、コードブロック用の等幅フォント（Noto Sans Mono CJK JP）の、RegularとBoldと、ライセンスがある',
    ['NotoSansJP-Regular.otf', 'NotoSansJP-Bold.otf', 'NotoSansMonoCJKjp-Regular.otf', 'NotoSansMonoCJKjp-Bold.otf', 'LICENSE', 'LICENSE-NotoSansMonoCJKjp']
      .every((name) => fs.existsSync(path.join(fonts, name))));
  check('typst-packages/ に、diagraph・kip・note-me・cetz（4つの版）・fletcher・timeliney・finite（diagraph-layout・t4tを含む）・oxifmt（2つの版）がある',
    ['diagraph/0.3.8', 'kip/0.1.0', 'note-me/0.6.0', 'cetz/0.5.3', 'cetz/0.4.2', 'cetz/0.4.1', 'cetz/0.3.4', 'fletcher/0.5.8', 'timeliney/0.4.0',
      'finite/0.5.1', 'diagraph-layout/0.0.1', 't4t/0.4.3', 'oxifmt/0.2.1', 'oxifmt/1.0.0']
      .every((name) => fs.existsSync(path.join(packages, 'preview', ...name.split('/'), 'typst.toml'))));
  check('CeTZ（LGPL）の全文が、パッケージのフォルダに、改造されずに、入っている', ['cetz/0.5.3', 'cetz/0.4.2', 'cetz/0.4.1', 'cetz/0.3.4']
    .every((name) => /GNU LESSER GENERAL PUBLIC LICENSE/i.test(fs.readFileSync(path.join(packages, 'preview', ...name.split('/'), 'LICENSE'), 'utf8'))));
  try {
    const out = execFileSync(python, [script], { encoding: 'utf8', env: { ...baseEnv, TEXT_COMPOSITOR_FONT_DIR: fonts, TEXT_COMPOSITOR_TYPST_PACKAGES: packages } }).trim().split(/\r?\n/);
    check('同梱のtypst・フォント・パッケージだけで、ネットワークなしで、Typstをコンパイルできる（diagraph・kip・cetz・fletcher・timeliney・finite・note-me・日本語）',
      out[0] === fonts && out[1] === 'True', out.join(' / '));
  } catch (error) {
    check('同梱のtypst・フォント・パッケージだけで、ネットワークなしで、Typstをコンパイルできる', false, String(error.stderr || error.message).split(/\r?\n/).filter(Boolean).slice(-2).join(' / '));
  }
  let controlFailed = false;
  try {
    // フォントは同梱を使い、パッケージだけ教えない。空のキャッシュでは、ダウンロードが要るため、遮断した環境では、失敗する
    execFileSync(python, [script], { encoding: 'utf8', stdio: 'pipe', env: { ...baseEnv, TEXT_COMPOSITOR_FONT_DIR: fonts } });
  } catch { controlFailed = true; }
  check('（対照）パッケージのフォルダを教えないと、同じ環境で失敗する（遮断が効いていて、ユーザーのキャッシュに頼っていない）', controlFailed);
  try { fs.rmSync(isolated, { recursive: true, force: true }); } catch { /* 一時ファイルが残るだけ */ }
}

async function main() {
  check('展開したアプリがある（obunzu-markdown-viewer.exe と python-embed/）', fs.existsSync(exe) && fs.existsSync(path.join(appDir, 'python-embed', 'python.exe')));
  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'obunzu-dist-docs-'));
  const embedded = path.join(appDir, 'python-embed', 'python.exe').toLowerCase();

  await runCase('通常の原稿', '# 配布物のテスト\n\n本文。\n\n> [!NOTE]\n> alert\n', path.join(work, 'plain.md'), (state, pythons) => {
    check('Pythonなしの環境で、文書が表示される', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    check('ワーカーは、同梱のpython-embedで動く', pythons.length > 0 && pythons.every((p) => p.toLowerCase() === embedded), pythons.join(', '));
    // 既定では、原稿のフォルダに、何も書かない（変換したHTMLと図のキャッシュは、アプリの領域。#258）
    check('原稿のフォルダに、.text-compositor/ が作られない', !fs.existsSync(path.join(work, '.text-compositor')), fs.readdirSync(work).join(', '));
  });
  await runCase('日本語のフォルダ名・ファイル名', '# 日本語のパス\n\n本文。\n', path.join(work, '日本語のフォルダ', '原稿 その1.md'), (state) => {
    check('日本語のパスの原稿が、表示される', /更新/.test(state.status) && state.banner === '' && state.file === '原稿 その1.md', JSON.stringify(state));
  });
  // Mermaid（#207）。playwrightもシステムのブラウザも使わず、ElectronのChromiumで描画される。
  // 初回の図は、mermaid.min.jsの取得（未取得なら、数秒）と、描画用のウィンドウの準備を含むため、長めに待つ。
  const mermaidDoc = '# Mermaid\n\n```mermaid\ngraph LR\n  A[開始] --> B[終了]\n```\n\n'
    + '```mermaid\nsequenceDiagram\n  Viewer->>Worker: render_html\n  Worker-->>Viewer: SVG\n```\n';
  await runCase('Mermaidの図', mermaidDoc, path.join(work, 'mermaid.md'), async (state, _pythons, { content }) => {
    check('Mermaidを含む文書が、表示される（エラーの帯がない）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram-mermaid img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('2つのMermaidの図が、画像として読み込まれている', images.length === 2 && images.every(Boolean), JSON.stringify(images));
    console.log(`   初回の変換（Mermaid 2図、準備を含む）: ${state.status}`);
  }, 12000);
  // キャッシュがない環境（初めて使う人）: mermaid.min.js（約5.5 MB）を、組込版Pythonが、HTTPSで取得できること。
  // 配布物はmermaid.min.jsを同梱するので、通常は取得しない。pip版と同じ取得の処理が、まっさらなWindowsでも
  // 通ることを、Sandbox（check-dist-sandbox.js）で確かめるために、残している（#741）。
  // （キャッシュの場所は、環境変数ではなく、Windowsのフォルダ設定で決まるため、取得の処理を、直接呼んで確認する）
  const fetchCheck = 'import hashlib, os, tempfile; from text_compositor import deps\n'
    + 'p = os.path.join(tempfile.mkdtemp(), "m.js"); deps._download(deps.MERMAID_JS_URL, p)\n'
    + 'print(hashlib.sha256(open(p, "rb").read()).hexdigest() == deps.MERMAID_JS_SHA256)';
  let fetched;
  try {
    fetched = execFileSync(path.join(appDir, 'python-embed', 'python.exe'), ['-c', fetchCheck], {
      encoding: 'utf8', stdio: 'pipe', env: { SystemRoot: process.env.SystemRoot, TEMP: process.env.TEMP, TMP: process.env.TMP, USERPROFILE: process.env.USERPROFILE,
        APPDATA: process.env.APPDATA, LOCALAPPDATA: process.env.LOCALAPPDATA, PATH: `${process.env.SystemRoot}\\System32` } }).trim();
  } catch (error) {
    // 失敗しても、残りの確認は続ける
    fetched = String(error.stderr || error.message).split(/\r?\n/).filter(Boolean).slice(-1)[0];
  }
  check('組込版Pythonが、HTTPSで、mermaid.min.jsを取得でき、SHA256が一致する（初回の取得）', fetched === 'True', fetched);
  checkWorkerVersion();
  checkOfflineTypst(work);
  await runCase('Mermaidの構文エラー', '# エラー\n\n本文。\n\n```mermaid\ngraph TD\n  A --> \n  B[[[\n```\n', path.join(work, 'error.md'), async (state, _pythons, { chrome }) => {
    const item = JSON.parse(await chrome("JSON.stringify({ head: document.querySelector('#details .item .head')?.textContent ?? '', detail: document.querySelector('#details .item pre')?.textContent ?? '' })"));
    check('構文エラーが、原稿の行つきで、一覧に出る', state.banner.includes('変換エラー') && item.head.includes('error.md:5'), JSON.stringify(item.head));
    check('Mermaidのエラーの内容が、詳細に出る', /Parse error/.test(item.detail), item.detail.split('\n')[0]);
  }, 12000);

  // Graphviz（#264）。システムの`dot`を使わず、同梱のtypstとdiagraphで描画する（ネットワークは、使わない）。
  const graphvizDoc = '# Graphviz\n\n```dot\ndigraph { rankdir=LR; 開始 -> 処理 -> 終了 }\n```\n\n```graphviz\ngraph { a -- b }\n```\n';
  await runCase('Graphvizの図', graphvizDoc, path.join(work, 'graphviz.md'), async (state, _pythons, { content }) => {
    check('Graphvizを含む文書が、表示される（エラーの帯がない）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('2つのGraphvizの図が、画像として読み込まれている', images.length === 2 && images.every(Boolean), JSON.stringify(images));
    console.log(`   初回の変換（Graphviz 2図、準備を含む）: ${state.status}`);
  }, 12000);
  // Pikchr（#213）。同梱のtypstとkip（PikchrのWASM）で描画する（ネットワークは、使わない）。
  await runCase('Pikchrの図', '# Pikchr\n\n```pikchr\nbox "開始" fit; arrow; circle "終了"\n```\n', path.join(work, 'pikchr.md'), async (state, _pythons, { content }) => {
    check('Pikchrを含む文書が、表示される（エラーの帯がない）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('Pikchrの図が、画像として読み込まれている', images.length === 1 && images.every(Boolean), JSON.stringify(images));
  }, 12000);
  await runCase('Pikchrの構文エラー', '# エラー\n\n本文。\n\n```pikchr\nbox "ok"\nbox "unterminated\n```\n', path.join(work, 'pikchr-error.md'), async (state, _pythons, { chrome }) => {
    const item = JSON.parse(await chrome("JSON.stringify({ head: document.querySelector('#details .item .head')?.textContent ?? '', detail: document.querySelector('#details .item pre')?.textContent ?? '' })"));
    check('Pikchrの構文エラーが、原稿の行つきで、一覧に出る', state.banner.includes('変換エラー') && item.head.includes('pikchr-error.md:7'), JSON.stringify(item.head));   // フェンスは5行目。Pikchrの2行目は、7行目
    check('Pikchr自身のエラーの内容が、詳細に出る', /unrecognized token/.test(item.detail), item.detail.split('\n').slice(-1)[0]);
  }, 12000);
  // CeTZ・Fletcher（#236）・timeliney（#294）・finite（#292）。同梱のtypstとパッケージで描画する（ネットワークは、使わない）。
  await runCase('CeTZ・Fletcher・timeliney・finiteの図', '# 図\n\n```cetz\ncircle((0, 0), radius: 1)\ncontent((0, 0), [日本語])\n```\n\n```fletcher\nnode((0, 0), [開始]), edge("->"), node((1, 0), [終了])\n```\n\n```timeliney\nheaderline(group(([*2024*], 1)))\ntaskgroup(title: [日本語], { task("A", (0, 1)) })\n```\n\n```finite\n(\n  q0: (q1: "a"),\n  q1: (q0: "b"),\n),\ninitial: "q0",\nfinal: ("q1",)\n```\n', path.join(work, 'cetz.md'), async (state, _pythons, { content }) => {
    check('CeTZ・Fletcher・timeliney・finiteを含む文書が、表示される（エラーの帯がない）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('CeTZ・Fletcher・timeliney・finiteの図が、画像として読み込まれている', images.length === 4 && images.every(Boolean), JSON.stringify(images));
  }, 12000);
  await runCase('CeTZのimport', '# エラー\n\n本文。\n\n```cetz\ncircle((0, 0))\nimport "/secret.typ"\n```\n', path.join(work, 'cetz-error.md'), async (state, _pythons, { chrome }) => {
    const item = JSON.parse(await chrome("JSON.stringify({ head: document.querySelector('#details .item .head')?.textContent ?? '', detail: document.querySelector('#details .item pre')?.textContent ?? '' })"));
    check('CeTZのimportが、原稿の行つきで、一覧に出る', state.banner.includes('変換エラー') && item.head.includes('cetz-error.md:7'), JSON.stringify(item.head));   // フェンスは5行目。importは、コードの2行目で、7行目
    check('importを使えない理由が、詳細に出る', /cannot be used|は使えません/.test(item.detail), item.detail.split('\n')[0]);
  }, 12000);
  await runCase('Graphvizの構文エラー','# エラー\n\n本文。\n\n```dot\ngraph { a -- b -- }\n```\n', path.join(work, 'dot-error.md'), async (state, _pythons, { chrome }) => {
    const item = JSON.parse(await chrome("JSON.stringify({ head: document.querySelector('#details .item .head')?.textContent ?? '', detail: document.querySelector('#details .item pre')?.textContent ?? '' })"));
    check('Graphvizの構文エラーが、原稿の行つきで、一覧に出る', state.banner.includes('変換エラー') && item.head.includes('dot-error.md:6'), JSON.stringify(item.head));   // フェンスは5行目。DOTの1行目は、6行目
    check('Graphvizのエラーの内容が、詳細に出る', /syntax error/.test(item.detail), item.detail.split('\n')[0]);
  }, 12000);

  // PlantUML・D2・Structurizr（#290）。JRE・plantuml.jar・D2・structurizr-cliを同梱しているため、runCaseの最小環境
  // （システムのJava・D2には、そもそも手がかりがない）のままで、追加の取得なしに、表示できるはず。
  await runCase('PlantUMLの図', '# PlantUML\n\n```plantuml\n@startuml\nAlice -> Bob: こんにちは\n@enduml\n```\n', path.join(work, 'plantuml.md'), async (state, _pythons, { content }) => {
    check('PlantUMLを含む文書が、表示される（エラーの帯がない。同梱のJava・plantuml.jarだけで、追加の取得なし）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('PlantUMLの図が、画像として読み込まれている', images.length === 1 && images.every(Boolean), JSON.stringify(images));
    console.log(`   初回の変換（PlantUML、Java起動を含む）: ${state.status}`);
  }, 15000);
  await runCase('D2の図', '# D2\n\n```d2\nサーバー -> データベース: 問い合わせ\n```\n', path.join(work, 'd2.md'), async (state, _pythons, { content }) => {
    check('D2を含む文書が、表示される（エラーの帯がない。同梱のD2だけで、追加の取得なし）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('D2の図が、画像として読み込まれている', images.length === 1 && images.every(Boolean), JSON.stringify(images));
  }, 12000);
  // SysML v2（#687）。同梱のsysml・D2だけで、内部接続図と状態遷移図が表示される。
  const sysmlDoc = '# SysML\n\n```sysml\npackage P {\n private import Views::*;\n port def S;\n part def A { port o : S; }\n'
    + ' part def B { port i : S; }\n part x { part a : A; part b : B; connect a.o to b.i; }\n'
    + ' view v { expose P::x::**; render asInterconnectionDiagram; }\n}\n```\n\n```sysml\npackage Q {\n'
    + ' private import StandardViewDefinitions::*;\n attribute def Go;\n state def M {\n  entry; then off;\n  state off;\n  state on;\n'
    + '  transition first off accept Go then on;\n }\n view m : StateTransitionView { expose Q::M::**; }\n}\n```\n';
  await runCase('SysML v2の図', sysmlDoc, path.join(work, 'sysml.md'), async (state, _pythons, { content }) => {
    check('SysML v2を含む文書が、表示される（エラーの帯がない。plugins指定なしでも有効。同梱のsysml・D2だけで、追加の取得なし）',
      /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('SysML v2の図が、2つとも画像として読み込まれている', images.length === 2 && images.every(Boolean), JSON.stringify(images));
  }, 15000);

  const structurizrDoc = '# Structurizr\n\n```structurizr\nworkspace "Test" "desc" {\n    model {\n        user = person "User"\n'
    + '        softwareSystem = softwareSystem "Software System"\n        user -> softwareSystem "Uses"\n    }\n'
    + '    views {\n        systemContext softwareSystem "SystemContext" {\n            include *\n            autoLayout\n        }\n    }\n}\n```\n';
  await runCase('Structurizrの図', structurizrDoc, path.join(work, 'structurizr.md'), async (state, _pythons, { content }) => {
    check('Structurizrを含む文書が、表示される（エラーの帯がない。plugins指定なしでも常に有効。同梱のJava・structurizr-cliだけで、追加の取得なし）',
      /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('Structurizrの図が、画像として読み込まれている', images.length === 1 && images.every(Boolean), JSON.stringify(images));
  }, 15000);

  // Vega-Lite・Vega（#351）。mermaidと同じく、ElectronのChromiumで描画される。同梱のvega/を使うため、追加の取得はない。
  const vegaDoc = '# Vega\n\n```vega-lite\n{"data": {"values": [{"a": "あ", "b": 1}, {"a": "い", "b": 3}]}, "mark": "bar", '
    + '"encoding": {"x": {"field": "a", "type": "nominal"}, "y": {"field": "b", "type": "quantitative"}}}\n```\n\n'
    + '```vega\n{"width": 40, "height": 40, "marks": [{"type": "rect", "encode": {"enter": {"width": {"value": 20}, "height": {"value": 20}}}}]}\n```\n';
  await runCase('Vega-Lite・Vegaの図', vegaDoc, path.join(work, 'vega.md'), async (state, _pythons, { content }) => {
    check('Vega-Lite・Vegaを含む文書が、表示される（エラーの帯がない。同梱のjsだけで、追加の取得なし）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram-vega-lite img, .diagram-vega img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('Vega-Lite・Vegaの2つの図が、画像として読み込まれている', images.length === 2 && images.every(Boolean), JSON.stringify(images));
  }, 12000);
  await runCase('Vega-Liteの外部データ', '# エラー\n\n本文。\n\n```vega-lite\n{"data": {"url": "https://example.com/x.csv"}, "mark": "bar"}\n```\n', path.join(work, 'vega-error.md'), async (state, _pythons, { chrome }) => {
    const item = JSON.parse(await chrome("JSON.stringify({ head: document.querySelector('#details .item .head')?.textContent ?? '', detail: document.querySelector('#details .item pre')?.textContent ?? '' })"));
    check('外部データ（url）の参照が、原稿の行つきで、一覧に出る', state.banner.includes('変換エラー') && item.head.includes('vega-error.md:5'), JSON.stringify(item.head));
    check('エラーの内容が、詳細に出る', /External URLs are not supported|外部のURLには、対応していません/.test(item.detail), item.detail.split('\n')[0]);
  }, 12000);

  // WaveDrom（#392）。Vega・Mermaidと同じく、ElectronのChromiumで描画される。同梱のwavedrom/を使うため、追加の取得はない。
  const wavedromDoc = '# WaveDrom\n\n```wavedrom\n{"signal": [{"name": "clk", "wave": "p...."}, {"name": "データ", "wave": "x.345", "data": ["a", "b", "c"]}]}\n```\n\n'
    + '```wavedrom\n{"reg": [{"name": "opcode", "bits": 7}, {"name": "rd", "bits": 5}]}\n```\n';
  await runCase('WaveDromの図', wavedromDoc, path.join(work, 'wavedrom.md'), async (state, _pythons, { content }) => {
    check('WaveDromを含む文書が、表示される（エラーの帯がない。同梱のjsだけで、追加の取得なし）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram-wavedrom img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('WaveDromの2つの図が、画像として読み込まれている', images.length === 2 && images.every(Boolean), JSON.stringify(images));
  }, 12000);
  await runCase('WaveDromの描けない仕様', '# エラー\n\n本文。\n\n```wavedrom\n{"signal": "x"}\n```\n', path.join(work, 'wavedrom-error.md'), async (state, _pythons, { chrome }) => {
    const item = JSON.parse(await chrome("JSON.stringify({ head: document.querySelector('#details .item .head')?.textContent ?? '', detail: document.querySelector('#details .item pre')?.textContent ?? '' })"));
    check('描けない仕様が、原稿の行つきで、一覧に出る', state.banner.includes('変換エラー') && item.head.includes('wavedrom-error.md:5'), JSON.stringify(item.head));
    check('エラーの内容が、詳細に出る', /non-empty array|空でない配列/.test(item.detail), item.detail.split('\n')[0]);
  }, 12000);

  // シンタックスハイライト（#218）。同梱のPygmentsで、設定ファイル・ソースコード・Markdownのコードブロックを、色分けする。
  await runCase('YAMLの色分け', 'name: demo\nitems:\n  - a: 1  # コメント\n', path.join(work, 'sample.yaml'), async (state, _pythons, { content }) => {
    check('.yamlが、表示される（エラーの帯がない）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const spans = content ? JSON.parse(await content("JSON.stringify({ code: !!document.querySelector('code.language-yaml.highlighted'), tokens: document.querySelectorAll('code.highlighted span').length })")) : {};
    check('.yamlが、色分けされている（Pygmentsの、トークンのspanがある）', spans.code === true && spans.tokens > 5, JSON.stringify(spans));
  }, 12000);
  await runCase('Markdownのコードブロックの色分け', '# コード\n\n```python\ndef f(x):\n    return x + 1\n```\n', path.join(work, 'code.md'), async (state, _pythons, { content }) => {
    check('コードブロックを含む文書が、表示される', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const spans = content ? JSON.parse(await content("JSON.stringify({ code: !!document.querySelector('code.language-python.highlighted'), tokens: document.querySelectorAll('code.highlighted span').length })")) : {};
    check('コードブロックが、色分けされている', spans.code === true && spans.tokens > 3, JSON.stringify(spans));
  }, 12000);

  // Bytefield-svg（#300）。ElectronのChromiumで描画される。同梱のbytefield/を使うため、追加の取得はない。
  const bytefieldDoc = '# Bytefield\n\n```bytefield\n(def boxes-per-row 32)\n(def column-labels (mapv str (range 32)))\n(draw-column-headers)\n(draw-box "送信元" {:span 16})\n(draw-box "Destination Port" {:span 16})\n(draw-gap "Data")\n(draw-bottom)\n```\n';
  await runCase('Bytefieldの図', bytefieldDoc, path.join(work, 'bytefield.md'), async (state, _pythons, { content }) => {
    check('Bytefieldを含む文書が、表示される（エラーの帯がない。同梱のjsだけで、追加の取得なし）', /更新/.test(state.status) && state.banner === '', JSON.stringify(state));
    const images = content ? JSON.parse(await content("JSON.stringify([...document.querySelectorAll('.diagram-bytefield img')].map((i) => i.complete && i.naturalWidth > 0))")) : [];
    check('Bytefieldの図が、画像として読み込まれている', images.length === 1 && images.every(Boolean), JSON.stringify(images));
  }, 12000);
  await runCase('Bytefieldの構文エラー', '# エラー\n\n本文。\n\n```bytefield\n(draw-box "A" {:span 99})\n```\n', path.join(work, 'bytefield-error.md'), async (state, _pythons, { chrome }) => {
    const item = JSON.parse(await chrome("JSON.stringify({ head: document.querySelector('#details .item .head')?.textContent ?? '', detail: document.querySelector('#details .item pre')?.textContent ?? '' })"));
    check('構文の誤りが、原稿の行つきで、一覧に出る', state.banner.includes('変換エラー') && item.head.includes('bytefield-error.md:5'), JSON.stringify(item.head));
    check('Bytefield-svgの、行・桁つきの説明が、詳細に出る', /span larger than remaining columns.*\[at line 1, column 1\]/.test(item.detail), item.detail.split('\n')[0]);
  }, 12000);
  // EPL-2.0（#300）: ライセンス全文と、ソースの入手先が、同梱されている
  const bytefieldLicense = path.join(appDir, 'licenses', 'Bytefield-svg-LICENSE.txt');
  const noticesText = fs.readFileSync(path.join(appDir, 'licenses', 'THIRD-PARTY-NOTICES.md'), 'utf8');
  check('Bytefield-svgのEPL-2.0の全文と、改変されていないlib.jsが、同梱されている',
    fs.existsSync(path.join(appDir, 'bytefield', 'lib.js')) && /Eclipse Public License - v 2\.0/.test(fs.readFileSync(bytefieldLicense, 'utf8')));
  check('ソースの入手先が、THIRD-PARTY-NOTICES.mdに書かれている', noticesText.includes('https://github.com/Deep-Symmetry/bytefield-svg') && noticesText.includes('EPL-2.0'));

  fs.rmSync(work, { recursive: true, force: true });
  console.log(failures === 0 ? '\nすべて成功' : `\n失敗 ${failures} 件`);
  process.exit(failures === 0 ? 0 : 1);
}

main().catch((error) => { console.error(error); process.exit(1); });
