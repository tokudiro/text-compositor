'use strict';
// メニュー・ダイアログの文が、言語に従うこと（#708）。日本語のとき日本語、英語のとき英語（日本語が混ざらない）。

const assert = require('node:assert/strict');
const { afterEach, test } = require('node:test');

const { setLanguage } = require('../src/i18n');
const { buildImageContextMenuTemplate, buildLayersContextMenuTemplate } = require('../src/image-save');
const { buildLineContextMenuTemplate } = require('../src/line-ref');
const { buildLinkContextMenuTemplate } = require('../src/link-info');
const { buildPathContextMenuTemplate, buildTabContextMenuTemplate } = require('../src/path-menu');
const { buildSelectionContextMenuTemplate } = require('../src/selection-menu');
const { menuLabel } = require('../src/github-export');
const { openDialogFilters, checkOpenTarget } = require('../src/targets');
const { aggregateHint, aggregateSuffix } = require('../src/project');
const { installExtension } = require('../src/vscode-install');

const JAPANESE = /[\u3040-\u30ff\u4e00-\u9fff]/;
afterEach(() => setLanguage('ja'));

const labels = (items) => items.map((item) => item.label).filter(Boolean);

function menus() {
  return [
    ...buildPathContextMenuTemplate({ filePath: '/a/b.md', canOpenInNewTab: true }),
    ...buildTabContextMenuTemplate({ file: '/a/b.md', tabCount: 2 }),
    ...buildLinkContextMenuTemplate({ href: 'other.md', markdownFile: '/a/b.md', canOpenInNewTab: true }),
    ...buildLineContextMenuTemplate({ file: '/a/b.md', line: 14 }),
    ...buildSelectionContextMenuTemplate({ selectionText: 'abc', isEditable: false }, { onSearch: () => {}, onSpeak: () => {}, speaking: true }),
    ...buildImageContextMenuTemplate({ srcURL: 'file:///a.svg' }),
    ...buildImageContextMenuTemplate({ srcURL: 'file:///a.png' }),
    ...buildLayersContextMenuTemplate({ markup: '', base: '' }),
  ];
}

test('menu labels are English in English, with no Japanese left (#708)', () => {
  setLanguage('en');
  const shown = labels(menus());
  assert.ok(shown.length >= 15, String(shown.length));
  for (const label of shown) assert.ok(!JAPANESE.test(label), label);
  assert.ok(shown.includes('Copy path'));
  assert.ok(shown.includes('Show in Explorer'));
  assert.ok(shown.includes('Copy line number (b.md:14)'));
  assert.equal(menuLabel(), 'Export for GitHub...');
});

test('menu labels are Japanese in Japanese', () => {
  setLanguage('ja');
  assert.ok(labels(menus()).includes('パスをコピー'));
  assert.equal(menuLabel(), 'GitHub用に書き出す…');
});

test('file dialog filters, project notes and open errors follow the language (#708)', () => {
  setLanguage('en');
  for (const filter of openDialogFilters()) assert.ok(!JAPANESE.test(filter.name), filter.name);
  assert.ok(!JAPANESE.test(aggregateHint()) && !JAPANESE.test(aggregateSuffix()));
  assert.match(checkOpenTarget('/no/such/file.md').message, /^File not found: file\.md$/);
  assert.equal(checkOpenTarget('').message, 'No file to open was given.');
  setLanguage('ja');
  assert.match(checkOpenTarget('/no/such/file.md').message, /^ファイルが見つかりません: file\.md$/);
});

test('the VS Code installer messages follow the language (#708)', async () => {
  setLanguage('en');
  const result = await installExtension('C:\\app', { env: { PATH: '' }, exists: () => false });
  assert.equal(result.message, 'The extension file was not found.');
  assert.ok(!JAPANESE.test(result.detail));
});
