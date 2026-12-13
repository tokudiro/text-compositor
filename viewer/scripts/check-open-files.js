'use strict';
// Markdown以外のファイル（.txt・.csv・.svg・図の単体ファイル・対象外の拡張子・文字コード・フォルダ・存在しない・大きなファイル）を、
// コマンドライン引数で渡して、実際のアプリで、表示・案内が出ることを確認する（手動。#196）。
//   TEXT_COMPOSITOR_PYTHON=<python> TEXT_COMPOSITOR_PYTHONPATH=<repo> node scripts/check-open-files.js
// 配布物を確認するときは、引数に、展開したフォルダ（obunzu-markdown-viewer.exeがある場所）を渡す。

const { spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const viewerDir = path.resolve(__dirname, '..');
const packaged = process.argv[2] ? path.resolve(process.argv[2]) : null;
const electron = packaged ? path.join(packaged, 'obunzu-markdown-viewer.exe') : require('electron');
// ケースごとに、別のポートを使う（前のケースのプロセスが、終わりきっていなくても、ぶつからないため。並行実行にも備える）
const basePort = 9700 + Math.floor(Math.random() * 100);
let portCounter = 0;
const nextPort = () => basePort + portCounter++;
const { sleep, waitFor } = require('./wait-for');

let failures = 0;
function check(name, ok, detail = '') {
  if (!ok) failures += 1;
  console.log(`${ok ? 'OK  ' : 'NG  '} ${name}${detail ? `  ${detail}` : ''}`);
}

/** 文書のビューのURL。変換したHTMLは、アプリの領域の`html/<ハッシュ>.html`（設定が「原稿の隣」のときは`preview.html`）。ツールバーの`chrome.html`は除く。 */
const isContent = (url) => url.endsWith('.html') && !url.endsWith('/chrome.html');

async function connect(match, port) {
  const targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  const matches = typeof match === 'function' ? match : (url) => url.includes(match);
  const target = targets.find((t) => matches(t.url));
  if (!target) return null;
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve) => ws.addEventListener('open', resolve));
  let id = 0;
  const pending = new Map();
  ws.addEventListener('message', (event) => { const m = JSON.parse(event.data); pending.get(m.id)?.(m); });
  const evaluate = (expression) => new Promise((resolve) => {
    const i = ++id;
    pending.set(i, (m) => resolve(m.result.result.value));
    ws.send(JSON.stringify({ id: i, method: 'Runtime.evaluate', params: { expression, returnByValue: true } }));
  });
  evaluate.close = () => ws.close();
  return evaluate;
}

/**
 * ツールバー（chrome.html）の状態が、決まるまで、短い間隔で確かめる（固定の待ちをやめて、時間を減らす。#467）。
 * 決まった、とは、変換が終わって状態の表示が出た（変換中は空）こと。状態が出ないまま、帯（案内・エラー）が、
 * 少しの間、出続けているときも、決まったとみなす（帯が、状態より、わずかに先に出ることがある）。
 * timeoutは、上限。超えたら、そのときの画面を、そのまま読む（判定は、これまでと同じ）。
 * requireStatusは、状態の表示を、必ず待つ（帯が出ていても、状態の表示を、判定に使うケース用）。
 */
async function waitReady(timeout, requireStatus, port) {
  const deadline = Date.now() + timeout;
  let chrome = null;
  let bannerPolls = 0;
  while (Date.now() < deadline) {
    try {
      chrome = chrome || await connect('chrome.html', port);
      if (chrome) {
        const s = JSON.parse(await chrome("JSON.stringify({ status: document.getElementById('status').textContent, "
          + "banner: document.getElementById('banner').hidden ? '' : document.getElementById('banner-text').textContent })"));
        bannerPolls = s.banner !== '' ? bannerPolls + 1 : 0;
        if (s.status !== '' || (!requireStatus && bannerPolls >= 5)) return chrome;
      }
    } catch { chrome = null; }
    await sleep(100);
  }
  return chrome ?? await connect('chrome.html', port).catch(() => null);
}

/** 文書のビューが、読み込み終わり、画像も、読み込みが済むまで、短い間隔で確かめる。見つからなければ、nullを返す。 */
async function waitContent(timeout, port) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    let content = null;
    try {
      content = await connect(isContent, port);
      if (content && await content("document.readyState === 'complete' && [...document.images].every((i) => i.complete)")) return content;
    } catch { /* 次の確認で、もう一度 */ }
    content?.close();
    await sleep(100);
  }
  return connect(isContent, port);
}

/** ポートが閉じる（アプリが終わる）まで待つ。次のケースに、前のプロセスを、持ち越さないため。 */
async function waitPortClosed(port, timeout = 6000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    try { await fetch(`http://127.0.0.1:${port}/json`); } catch { return; }
    await sleep(100);
  }
}

/** ファイルを引数にして起動し、画面の状態が決まるまで待って（waitは、その上限）、画面の状態（帯・状態・文書の中身）を読む。 */
async function open(arg, wait = 4500, act = null, { requireStatus = false, until = null } = {}) {
  const userData = fs.mkdtempSync(path.join(os.tmpdir(), 'obunzu-open-'));
  const port = nextPort();
  const args = packaged ? [] : [viewerDir];
  const proc = spawn(electron, ['--lang=ja', `--remote-debugging-port=${port}`, `--user-data-dir=${userData}`, ...args, arg], { env: { ...process.env, VIEWER_INACTIVE: '1' }, stdio: 'ignore' });
  const started = Date.now();
  try {
    // 待ちの上限は、起動に掛かる時間（数秒。負荷で伸びる）より短くしない。成功すれば、すぐ先へ進むため、待ちは増えない
    const chrome = await waitReady(Math.max(wait, 10000), requireStatus, port);
    if (!chrome) throw new Error(`アプリの画面に、接続できませんでした（${arg}）。起動に失敗したか、ポートが使えません`);
    if (act) { await waitContent(Math.min(wait, 5000), port); await act(chrome, (match) => connect(match, port));
      // 操作の結果が出るまで待つ（固定の時間ではなく、条件で。#557）。`until`は、保存された設定を受け取って、真偽を返す
      if (until) await waitFor(() => { try { return until(JSON.parse(fs.readFileSync(path.join(userData, 'settings.json'), 'utf8'))); } catch { return false; } }, { timeout: 5000, label: '操作の結果' }).catch(() => {});
    }
    const state = JSON.parse(await chrome("JSON.stringify({ status: document.getElementById('status').textContent, "
      + "banner: document.getElementById('banner').hidden ? '' : document.getElementById('banner-text').textContent, "
      + "detail: document.querySelector('#details .item')?.textContent ?? '' })"));
    // 帯（エラー）が出ていないときは、文書の読み込みが済むまで待つ。帯が出ているときは、文書は、無いか、前のまま
    const content = state.banner === '' ? await waitContent(Math.min(wait, 5000), port) : await connect(isContent, port);
    const page = content ? JSON.parse(await content("JSON.stringify({ text: (() => { const pre = document.querySelector('pre.plain-text')?.cloneNode(true); pre?.querySelectorAll('.tc-ui').forEach((e) => e.remove()); return pre?.textContent ?? null; })(), "
      + "notes: [...document.querySelectorAll('.text-note')].map((n) => n.textContent), headings: document.querySelectorAll('h1,h2,ul').length, "
      + "images: [...document.querySelectorAll('img')].map((i) => i.complete && i.naturalWidth > 0), "
      + "diagrams: [...document.querySelectorAll('.diagram')].map((el) => ({ kind: [...el.classList].find((c) => c.startsWith('diagram-'))?.slice(8) ?? null, ok: (() => { const i = el.querySelector('img'); return !!i && i.complete && i.naturalWidth > 0; })() })), "
      + "tableHead: [...document.querySelectorAll('table.csv th')].map((c) => c.textContent), tableRows: document.querySelectorAll('table.csv tbody tr').length, "
      + "chordSegments: document.querySelectorAll('.chordpro .cp-seg').length, "
      + "chordMeta: document.querySelector('.chordpro .cp-meta')?.textContent ?? null, "
      + "chords: [...document.querySelectorAll('.chordpro .cp-chord')].map((c) => c.textContent), "
      + "code: document.querySelector('pre code')?.textContent ?? null })")) : null;
    const csvButton = JSON.parse(await chrome("JSON.stringify({ hidden: document.getElementById('csv-header').hidden, checked: document.getElementById('csv-header').getAttribute('aria-checked') })"));
    let saved = null;
    try { saved = JSON.parse(fs.readFileSync(path.join(userData, 'settings.json'), 'utf8')); } catch { /* 保存されていない */ }
    return { state, page, csvButton, saved, ms: Date.now() - started };
  } finally {
    spawn('taskkill', ['/PID', String(proc.pid), '/T', '/F'], { stdio: 'ignore' });
    await waitPortClosed(port);
    await sleep(500);
    try { fs.rmSync(userData, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }); } catch { /* 一時ファイルが残るだけ */ }
  }
}

async function main() {
  const startedAll = Date.now();
  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'obunzu-open-docs-'));
  const write = (name, data) => { const p = path.join(work, name); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, data); return p; };
  const guide = (state) => /Markdown（\.md）/.test(state.detail) && /テキスト（\.txt）/.test(state.detail);

  let r = await open(write('memo.txt', '# 見出しに見える行\n- リストに見える行\n    インデント\n'));
  check('.txtが、Markdownとして解釈されず、等幅の素のテキストで表示される',
    r.page?.text === '# 見出しに見える行\n- リストに見える行\n    インデント\n' && r.page.headings === 0 && r.state.banner === '', JSON.stringify(r.page));

  r = await open(write('song.cho', '{title: 蛍の光}\n[C]ほたるの[G]ひかり\n'), 4000);
  check('.cho（ChordPro）が、コードと歌詞を組にしたコード譜で表示される（#440）', r.page?.chordSegments === 2 && r.state.banner === '', JSON.stringify(r.page));
  r = await open(write('key.cho', '{key: B}\n{transpose: 1}\n{capo: 2}\n[B]la [E]la [F#m]la\n'), 4000);
  check('.choの{key}・{transpose}・{capo}が、転調したコードと、見出しの1行で表示される（#442）',
    r.page?.chordMeta === 'Key: B (play in C) / Capo: 2' && JSON.stringify(r.page.chords) === JSON.stringify(['C', 'F', 'Gm']) && r.state.banner === '', JSON.stringify(r.page));
  r = await open(write('日本語の フォルダ/一覧.csv', '名前,数,備考\nりんご,10,"甘い, 赤い"\nみかん,3,\n'));
  check('.csvが、1行目を見出しにした表で表示される（日本語のフォルダ名）',
    JSON.stringify(r.page?.tableHead) === JSON.stringify(['名前', '数', '備考']) && r.page.tableRows === 2 && r.state.banner === '', JSON.stringify(r.page));

  r = await open(write('pic.svg', '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="60"><rect width="120" height="60" fill="#3f9be0"/></svg>'));
  check('.svgが、画像として表示される', r.page?.images.length === 1 && r.page.images[0] === true && r.state.banner === '', JSON.stringify(r.page?.images));

  // 画像ファイル（#413）。1x1のPNGを、画像として表示する（Pythonは、中身を読まず、`<img>`で参照する）
  const png = Buffer.from('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082', 'hex');
  r = await open(write('shot.png', png));
  check('.pngが、画像として表示される（本文の幅の制限を受けない）', r.page?.images.length === 1 && r.page.images[0] === true && r.state.banner === '', JSON.stringify(r.page?.images));

  // クリックで、窓の幅に収める表示と、原寸を切り替える（#413）。見た目の違いを測るため、幅2000pxのBMP（無圧縮）を作る。
  const bmp = Buffer.alloc(54 + 2000 * 3 * 50);
  bmp.write('BM', 0); bmp.writeUInt32LE(bmp.length, 2); bmp.writeUInt32LE(54, 10); bmp.writeUInt32LE(40, 14);
  bmp.writeInt32LE(2000, 18); bmp.writeInt32LE(50, 22); bmp.writeUInt16LE(1, 26); bmp.writeUInt16LE(24, 28);
  bmp.fill(0x80, 54);
  const widths = [];
  const zoomed = [];
  await open(write('wide.bmp', bmp), 4500, async (chrome, connectTo) => {
    const content = await connectTo(isContent);
    // ズームとの関係。画面上の幅は、描画の幅 × ページのズーム倍率（devicePixelRatio）で測る。
    const screenWidth = async () => content("document.querySelector('.image-view img').getBoundingClientRect().width * window.devicePixelRatio");
    await chrome("document.getElementById('zoom-in').click()"); await chrome("document.getElementById('zoom-in').click()");
    await sleep(500);
    zoomed.push(await screenWidth());
    await content("document.querySelector('.image-view img').click()");
    await sleep(300);
    zoomed.push(await screenWidth());
    await chrome("document.getElementById('zoom').click()");
    await content("document.querySelector('.image-view img').click()");   // 収める表示へ戻す
    await sleep(500);
    const measure = async () => widths.push(await content("document.querySelector('.image-view img').getBoundingClientRect().width"));
    await measure();
    await content("document.querySelector('.image-view img').click()");
    await sleep(300);
    await measure();
    await content("document.querySelector('.image-view img').click()");
    await sleep(300);
    await measure();
  });
  check('画像をクリックすると、窓の幅に収める表示と、原寸（2000px）が、切り替わる',
    widths.length === 3 && widths[0] < 2000 && widths[1] === 2000 && widths[2] === widths[0], JSON.stringify(widths));
  console.log(`INFO ズーム2段階の画面上の幅（収める表示 → 原寸）: ${JSON.stringify(zoomed)}`);

  // .yaml・.json・.htmlは、設定ファイル・ソースコード（#218）として開けるため、ここには含めない
  for (const name of ['archive.zip', 'README', 'app.log', 'sheet.xlsx', 'image.tiff', 'doc.pdf']) {
    r = await open(write(name, name.endsWith('.tiff') || name.endsWith('.pdf') ? Buffer.from([0x89, 0x50, 0x4e, 0x47, 0, 1, 2]) : 'content\n'), 3500);
    check(`${name}: 対象外のファイルは、案内つきのエラーになる`, r.state.banner.includes('変換エラー') && guide(r.state), r.state.detail.slice(0, 80));
  }

  r = await open(write('sjis.txt', Buffer.from([0x93, 0xfa, 0x96, 0x7b, 0x8c, 0xea, 0x0a])), 3500);   // 「日本語」（Shift_JIS）
  check('Shift_JISのファイルは、UTF-8（BOMなし）だけに対応、と案内される', r.state.banner.includes('変換エラー') && /UTF-8（BOMなし）/.test(r.state.detail) && /Shift_JIS/.test(r.state.detail), r.state.detail.slice(0, 100));
  r = await open(write('bom.txt', Buffer.concat([Buffer.from([0xef, 0xbb, 0xbf]), Buffer.from('abc')])), 3500);
  check('BOMつきのUTF-8は、案内つきのエラーになる', r.state.banner.includes('変換エラー') && /BOM/.test(r.state.detail), r.state.detail.slice(0, 100));

  r = await open(path.join(work, '存在しない.txt'), 3000);
  check('存在しないファイルの指定は、黙って無視されず、案内が出る', r.state.banner.includes('変換エラー') && r.state.detail.includes('ファイルが見つかりません: 存在しない.txt'), r.state.detail);
  fs.mkdirSync(path.join(work, 'フォルダ'), { recursive: true });
  r = await open(path.join(work, 'フォルダ'), 3000);
  check('フォルダの指定は、案内が出る', r.state.detail.includes('フォルダは開けません'), r.state.detail);

  r = await open(write('big.txt', ('2026-09-20 12:34:56 INFO request handled path=/api/items id=42 ms=13 ok\n').repeat(30_000)), 7000, null, { requireStatus: true });
  check('大きなファイル（約2 MB）は、先頭の約512 KBだけが、表示され、案内が出る（固まらない）',
    r.page?.notes.some((n) => n.includes('先頭の約512 KB')) && r.page.text.length <= 512 * 1024 && /更新/.test(r.state.status), `${r.state.status} / ${r.page?.notes}`);

  // CSVの、1行目を見出しにするかの切り替え（#220）。ボタンは、.csvのときだけ出て、切り替えは、設定として覚える。
  const csvText = 'りんご,10\nみかん,3\nぶどう,2\n';
  r = await open(write('noheader.csv', csvText));
  check('.csvでは、見出しの切り替えのボタンが出て、既定は、1行目が見出し', r.csvButton.hidden === false && r.csvButton.checked === 'true' && r.page?.tableHead.length === 2 && r.page.tableRows === 2, JSON.stringify(r.csvButton));
  r = await open(write('noheader2.csv', csvText), 4500, (chrome) => chrome("document.getElementById('csv-header').click()"), { until: (saved) => saved.csvHeader === false });
  check('ボタンを押すと、すべての行がデータ行になり、設定として覚える',
    r.page?.tableHead.length === 0 && r.page.tableRows === 3 && r.csvButton.checked === 'false' && r.saved?.csvHeader === false, JSON.stringify({ head: r.page?.tableHead, rows: r.page?.tableRows, saved: r.saved?.csvHeader }));
  r = await open(write('other.txt', 'text\n'));
  check('.csv以外では、見出しの切り替えのボタンが出ない', r.csvButton.hidden === true);
  // 図の種類（フェンス）は、1つの文書に並べて、1回の起動で確かめる（描画の中身は、pytestが確かめる。#467）。
  // 外部のツール（Mermaid・PlantUML・D2）は、起動が重いため、単体ファイルの確認は、ここに寄せている（拡張子の扱いは、
  // pytestの`.mmd`のHTML出力と、Viewerの対象拡張子のテスト（targets.test.js）、下の`.dot`・`.pikchr`・`.bizmodel`が確かめる）。
  const kindsDoc = [
    '# 図の種類',
    '',
    '```mermaid', 'graph LR', '  A[開始] --> B[終了]', '```', '',
    '```plantuml', '@startuml', 'Alice -> Bob: Hello', '@enduml', '```', '',
    '```d2', 'A -> B: hello', '```', '',
    '```dot', 'digraph { rankdir=LR; 長い日本語のラベルを持つノード -> b }', '```', '',
    '```graphviz', 'graph { a -- b }', '```', '',
    '```pikchr', 'box "開始" fit; arrow; circle "終了"', '```', '',
    '```flowchart', 'start', 'judge 在庫がある?', '  はい: 出荷する', '  いいえ: 取り寄せる', 'end', '```', '',
    '```bizmodel', 'company A "売り手"', 'person B "買い手"', 'A -> B : goods "商品" / money "100円"', '```', '',
    '```bizmodel', 'type canvas', 'title "題"', 'value "価値"', 'segments "顧客"', '```', '',
    '```svg', '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="60"><rect width="120" height="60" fill="#3f9be0"/></svg>', '```', '',
  ].join('\n');
  r = await open(write('kinds.md', kindsDoc), 25000);
  const kinds = {};
  for (const d of r.page?.diagrams ?? []) (kinds[d.kind] ??= []).push(d.ok);
  const loaded = (kind, count) => kinds[kind]?.length === count && kinds[kind].every(Boolean);
  const kindsNote = `${r.state.status} ${r.state.banner} ${JSON.stringify(kinds)} ${r.state.detail.slice(0, 120)}`;
  check('図の種類を並べた文書が、エラーの帯なしで、10の図として表示される', r.state.banner === '' && r.page?.diagrams.length === 10, kindsNote);
  check('```mermaid（Mermaid）が、図として表示される', loaded('mermaid', 1), kindsNote);
  check('```plantuml（PlantUML）が、図として表示される', loaded('plantuml', 1), kindsNote);
  check('```d2（D2）が、図として表示される', loaded('d2', 1), kindsNote);
  check('```dot（Graphviz）が、図として表示される', loaded('dot', 1), kindsNote);
  check('```graphviz（Graphviz）が、図として表示される', loaded('graphviz', 1), kindsNote);
  check('```pikchr（Pikchr）が、図として表示される', loaded('pikchr', 1), kindsNote);
  check('```flowchart（フローチャートの記法）が、図として表示される', loaded('flowchart', 1), kindsNote);
  check('```bizmodel（モノ・カネの流れの図と、キャンバス）が、2つの図として表示される', loaded('bizmodel', 2), kindsNote);
  check('```svgが、図として表示される', loaded('svg', 1), kindsNote);
  // 図の単体ファイルは、拡張子ごとの扱い（Python側の表と、Viewerの対象）を、代表で確かめる。Graphviz（#264）は、
  // 同梱のtypstとdiagraph（Typstのパッケージ）で描画する。
  for (const name of ['g.dot', 'g.gv']) {
    r = await open(write(name, 'digraph { 開始 -> 処理 -> 終了 }\n'), 9000);
    check(`${name}（Graphviz）が、図として表示される`, r.page?.images.length === 1 && r.page.images[0] === true && r.state.banner === '', `${r.state.status} ${r.state.banner}`);
  }
  // Pikchr（#213）。同梱のtypstとkipで描画する。
  r = await open(write('p.pikchr', 'box "開始" fit; arrow; circle "終了"\n'), 9000);
  check('.pikchr（Pikchr）が、図として表示される', r.page?.images.length === 1 && r.page.images[0] === true && r.state.banner === '', `${r.state.status} ${r.state.banner}`);
  r = await open(write('bad.pikchr', 'box "unterminated\n'), 9000);
  check('Pikchrの構文エラーは、変換エラーとして、Pikchr自身の原因が示される', r.state.banner.includes('変換エラー') && /unrecognized token/.test(r.state.detail), `${r.state.banner} / ${r.state.detail.slice(0, 120)}`);
  // フローチャートの記法（#536）。自作の変換器で描画する（配置は、同梱のtypstとdiagraph-layout）。
  r = await open(write('f.flow', 'start\nloop 注文処理: 注文がなくなるまで\n  data 注文を入力\n  judge 在庫がある?\n    はい: 出荷する\n    いいえ: 取り寄せる\nendloop\nend\n'), 9000);
  check('.flow（フローチャートの記法）が、図として表示される', r.page?.images.length === 1 && r.page.images[0] === true && r.state.banner === '', `${r.state.status} ${r.state.banner}`);
  r = await open(write('bad.flow', 'start\nloop L\n'), 9000);
  check('フローチャートの構文エラーは、変換エラーとして、原因と行が示される', r.state.banner.includes('変換エラー') && /no matching endloop/.test(r.state.detail), `${r.state.banner} / ${r.state.detail.slice(0, 120)}`);
  // bizmodel（#447）。Pythonだけで描画する（外部ツールは、使わない）。
  r = await open(write('t.bizmodel', 'company A "売り手"\nperson B "買い手"\nA -> B : goods "商品" / money "100円"\n'), 9000);
  check('.bizmodel（モノ・カネの流れの図）が、図として表示される', r.page?.images.length === 1 && r.page.images[0] === true && r.state.banner === '', `${r.state.status} ${r.state.banner}`);
  r = await open(write('bad.bizmodel', 'company A "売り手"\nperson B "買い手"\nA -> B : goods "商品"\n'), 9000);
  check('bizmodelの構文エラーは、変換エラーとして、エラー番号が示される', r.state.banner.includes('変換エラー') && /E01/.test(r.state.detail), `${r.state.banner} / ${r.state.detail.slice(0, 120)}`);
  // bizmodelのキャンバス（#458）。
  r = await open(write('c.bizmodel', 'type canvas\ntitle "題"\nvalue "価値"\nsegments "顧客"\n'), 9000);
  check('type canvas（ビジネスモデルキャンバス）が、図として表示される', r.page?.images.length === 1 && r.page.images[0] === true && r.state.banner === '', `${r.state.status} ${r.state.banner}`);
  r = await open(write('bad-canvas.bizmodel', 'type canvas\nbanana "x"\n'), 9000);
  check('キャンバスの構文エラーは、変換エラーとして、エラー番号が示される', r.state.banner.includes('変換エラー') && /E06/.test(r.state.detail), `${r.state.banner} / ${r.state.detail.slice(0, 120)}`);
  r = await open(write('bad.dot', 'graph { a -- b -- }\n'), 9000);
  check('Graphvizの構文エラーは、変換エラーとして、原因が示される', r.state.banner.includes('変換エラー') && /syntax error/.test(r.state.detail), `${r.state.banner} / ${r.state.detail.slice(0, 120)}`);

  fs.rmSync(work, { recursive: true, force: true });
  console.log(`INFO 所要時間: ${Math.round((Date.now() - startedAll) / 1000)} 秒`);
  console.log(failures === 0 ? '\nすべて成功' : `\n失敗 ${failures} 件`);
  process.exit(failures === 0 ? 0 : 1);
}

main().catch((error) => { console.error(error); process.exit(1); });