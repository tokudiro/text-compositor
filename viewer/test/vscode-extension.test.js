'use strict';
// VS Codeの拡張（vscode/）と、Obunzu側の受け渡し（#699）。VS CodeのAPIに依らない部分を確かめる。
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const model = require('../../vscode/src/preview-model');
const { isObunzuDirectory, locationFile, readLocation, writeLocation } = require('../src/obunzu-location');
const { findCodeCommand, installCommand, installExtension } = require('../src/vscode-install');
const { SHARED, buildVsix, manifest } = require('../scripts/build-vsix');

const temporary = (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'vscode-ext-test-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
};

test('Obunzuの場所は、書いた内容を読める。無い・壊れている場合はnull', (t) => {
  const file = path.join(temporary(t), 'sub', 'obunzu.json');
  assert.strictEqual(readLocation({ file }), null);
  writeLocation('C:\\apps\\Obunzu', '0.4.8', { file });
  assert.deepStrictEqual(readLocation({ file }), { directory: 'C:\\apps\\Obunzu', version: '0.4.8' });
  fs.writeFileSync(file, '{');
  assert.strictEqual(readLocation({ file }), null);
  assert.strictEqual(locationFile({ env: { LOCALAPPDATA: 'L' } }), path.join('L', 'text-compositor', 'obunzu.json'));
});

test('同梱のPythonがあるフォルダだけを、Obunzuとみなす', () => {
  assert.strictEqual(isObunzuDirectory('C:\\a', (p) => p === path.join('C:\\a', 'python-embed', 'python.exe')), true);
  assert.strictEqual(isObunzuDirectory('C:\\a', () => false), false);
  assert.strictEqual(isObunzuDirectory('', () => true), false);
});

test('code.cmdを、PATHと既定のインストール先から探し、引用符を付けて呼ぶ', () => {
  const code = path.join('C:\\Local', 'Programs', 'Microsoft VS Code', 'bin', 'code.cmd');
  assert.strictEqual(findCodeCommand({ env: { PATH: '', LOCALAPPDATA: 'C:\\Local' }, exists: (p) => p === code }), code);
  assert.strictEqual(findCodeCommand({ env: { PATH: '' }, exists: () => false }), null);
  assert.strictEqual(installCommand('C:\\a b\\code.cmd', 'C:\\c d\\x.vsix', {}).args.at(-1),
    '""C:\\a b\\code.cmd" --install-extension "C:\\c d\\x.vsix" --force"');
});

test('.vsixや、VS Codeが無い場合は、理由を返す', async () => {
  assert.match((await installExtension('C:\\app', { env: { PATH: '' }, exists: () => false })).message, /拡張のファイル/);
  assert.match((await installExtension('C:\\app', { env: { PATH: '' }, exists: (p) => p.endsWith('.vsix') })).message, /VS Codeが見つかりません/);
});

test('画像の相対パスを、HTMLの置き場所を基準に書き換える', () => {
  const dir = path.resolve('out', 'html');
  const body = '<img alt="a" src="../cache/x%20y.svg"><img src="data:image/png;base64,AA"><img src="https://example.com/a.png">';
  const out = model.rewriteImages(body, dir, (file) => `URI:${file}`);
  assert.ok(out.includes(`src="URI:${path.resolve(dir, '../cache/x y.svg')}"`));
  assert.ok(out.includes('src="data:image/png;base64,AA"'));
  assert.ok(out.includes('src="https://example.com/a.png"'));
});

test('生成したHTMLから、スタイルと本文を取り出す', () => {
  const parts = model.splitHtml('<html><head><style>p{}</style></head><body class="doc"><p data-line="1">a</p></body></html>');
  assert.deepStrictEqual(parts, { style: 'p{}', body: '<p data-line="1">a</p>', bodyClass: 'doc' });
});

test('描画の依頼を、Obunzuのホストと同じ読み込み順にする', () => {
  const mermaid = model.renderRequest('render_mermaid', { diagram_id: 'd1', code: 'graph TD;A-->B', js: 'm.js' });
  assert.deepStrictEqual(mermaid.libs, ['m.js']);
  assert.match(mermaid.prepare, /mermaid\.initialize/);
  assert.match(mermaid.expression, /^mermaid\.render\("d1", "graph TD;A-->B"\)/);
  const vega = model.renderRequest('render_vega', { lang: 'vega', spec: '{}', script: 'async ([l, s]) => s', js: { vega: 'v.js', vega_lite: 'l.js' } });
  assert.deepStrictEqual(vega.libs, ['v.js', 'l.js']);
  assert.strictEqual(vega.expression, '(async ([l, s]) => s)(["vega","{}"])');
  const wavedrom = model.renderRequest('render_wavedrom', { spec: 's', script: 'f', js: { skin: 'skin.js', wavedrom: 'w.js' } });
  assert.deepStrictEqual(wavedrom.libs, ['skin.js', 'w.js']);
  assert.deepStrictEqual(model.renderRequest('render_bytefield', { source: 's', script: 'f', js: { bytefield: 'b.js' } }).libs, ['b.js']);
  assert.throws(() => model.renderRequest('render_x', {}), /未対応/);
});

test('診断は、ファイルごとにまとめ、行を0始まりにする', () => {
  const source = path.resolve('docs', 'a.md');
  const groups = model.groupDiagnostics([
    { severity: 'info', message: 'progress' },
    { severity: 'error', message: 'x', line: 3 },
    { severity: 'warning', message: 'y', detail: 'z', file: 'b.md' },
  ], source);
  assert.deepStrictEqual(groups.get(source), [{ severity: 'error', message: 'x', line: 2 }]);
  assert.deepStrictEqual(groups.get(path.resolve('docs', 'b.md')), [{ severity: 'warning', message: 'y\nz', line: 0 }]);
});

test('外枠のCSPは、nonceの無いスクリプトと、外部の通信を許さない', () => {
  const html = model.shellHtml({ nonce: 'N', cspSource: 'S', scriptUri: 'U' });
  assert.match(html, /default-src 'none'/);
  assert.match(html, /script-src 'nonce-N' 'unsafe-eval'"/);
  assert.match(html, /<script nonce="N" src="U">/);
});

test('拡張が読む共通のモジュールは、.vsixに写す一覧にある', () => {
  const src = path.join(__dirname, '..', '..', 'vscode', 'src');
  const used = fs.readdirSync(src).flatMap((name) => [...fs.readFileSync(path.join(src, name), 'utf8').matchAll(/shared\('([\w-]+)'\)/g)].map((m) => `${m[1]}.js`));
  assert.deepStrictEqual([...new Set(used)].sort(), [...SHARED].sort());
});

test('右クリックとアイコンは、Obunzuの「文」と「図」の拡張子にだけ出る', () => {
  const menus = require('../../vscode/package.json').contributes.menus;
  assert.deepStrictEqual(Object.keys(menus).sort(), ['editor/context', 'editor/title', 'explorer/context']);
  const { openDialogFilters } = require('../src/targets');
  const expected = openDialogFilters().filter((f) => f.name === 'Markdown' || f.name.startsWith('図')).flatMap((f) => f.extensions);
  for (const items of Object.values(menus)) {
    const listed = (command) => items.find((item) => item.command === command)?.when.match(/\/\^\\\.\((.*)\)\$\/i/)[1].split('|');
    assert.deepStrictEqual(listed('obunzu.openPreview').sort(), [...expected].sort());
    // 「GitHub用に書き出す」（#704）は、右クリックにだけ、変換できる拡張子で出る
    const { isExportable } = require('../src/github-export');
    for (const ext of listed('obunzu.exportGithub') ?? []) assert.ok(isExportable(`a.${ext}`), ext);
  }
  assert.ok(menus['editor/context'].some((item) => item.command === 'obunzu.exportGithub'));
});

test('拡張のバージョンは、Obunzuと同じ', () => {
  assert.strictEqual(require('../../vscode/package.json').version, require('../package.json').version);
});

test('.vsixに、拡張と共通のモジュールが入る', { skip: process.platform !== 'win32' }, (t) => {
  const dir = temporary(t);
  const vsix = path.join(dir, 'x.vsix');
  buildVsix(vsix, '9.9.9');
  const tar = path.join(process.env.SystemRoot, 'System32', 'tar.exe');
  require('node:child_process').execFileSync(tar, ['-xf', vsix, '-C', dir]);
  assert.strictEqual(JSON.parse(fs.readFileSync(path.join(dir, 'extension', 'package.json'), 'utf8')).version, '9.9.9');
  assert.ok(fs.existsSync(path.join(dir, '[Content_Types].xml')));
  assert.match(fs.readFileSync(path.join(dir, 'extension.vsixmanifest'), 'utf8'), /Version="9\.9\.9"/);
  for (const name of SHARED) assert.ok(fs.existsSync(path.join(dir, 'extension', 'shared', name)), name);
  require(path.join(dir, 'extension', 'src', 'preview-model.js'));   // 展開した形でも、共通のモジュールを読める
});

test('VS Codeの表示言語に合わせて、日本語と英語を切り替える（#708）', (t) => {
  const { setLanguage, language, tr } = require('../src/i18n');
  const { resultMessage } = require('../src/github-export');
  t.after(() => setLanguage('ja'));
  setLanguage('ja');
  assert.strictEqual(tr('あ', 'a'), 'あ');
  setLanguage('en-US');
  assert.strictEqual(language(), 'en');
  const shown = resultMessage({ ok: false, diagnostics: [{ severity: 'error', message: 'x', line: 3 }] });
  assert.deepStrictEqual([shown.message, shown.detail], ['Export failed.', 'Line 3: x']);
  assert.throws(() => model.renderRequest('render_x', {}), /Unsupported request/);
  assert.match(model.shellHtml({ nonce: 'N', cspSource: 'S', scriptUri: 'U', language: language() }), /<html lang="en">/);
});

test('`package.json`の`%鍵%`は、英語と日本語の両方にある', () => {
  const dir = path.join(__dirname, '..', '..', 'vscode');
  const read = (name) => JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8'));
  const used = [...fs.readFileSync(path.join(dir, 'package.json'), 'utf8').matchAll(/"%([\w.]+)%"/g)].map((m) => m[1]).sort();
  assert.ok(used.length > 0);
  assert.deepStrictEqual(Object.keys(read('package.nls.json')).sort(), used);
  assert.deepStrictEqual(Object.keys(read('package.nls.ja.json')).sort(), used);
  assert.ok(!manifest(read('package.json')).includes('%'), 'マニフェストには、%鍵%を残さない');
});
