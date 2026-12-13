'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { test } = require('node:test');

const { DEFAULTS, EDITABLE, FEATURES, LINTS, loadSettings, normalizeSettings, normalizeWindow, resetSettings, saveSettings } = require('../src/settings');

test('reset returns every editable setting to its default, and keeps what the app remembers by itself (#259)', () => {
  const directory = path.resolve('some-folder');
  const current = normalizeSettings({
    theme: 'dark', toolbarPosition: 'bottom', autoReload: false, csvHeader: false, enableTabs: true,
    lint: { bold: false }, openDirectoryMode: 'fixed', fixedDirectory: directory, speechRate: 'fast',
    window: { width: 900, height: 700, x: 1, y: 2 }, lastDirectory: directory, recentFiles: [path.join(directory, 'a.md')],
  });
  const reset = resetSettings(current);
  for (const key of [...EDITABLE, 'fixedDirectory']) assert.deepEqual(reset[key], DEFAULTS[key], key);
  assert.deepEqual(reset.window, current.window);
  assert.equal(reset.lastDirectory, directory);
  assert.deepEqual(reset.recentFiles, current.recentFiles);
});

function temporaryFile() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'obunzu-settings-'));
  return { dir, file: path.join(dir, 'settings.json') };
}

test('a missing file gives the defaults', () => {
  const { dir, file } = temporaryFile();
  assert.deepEqual(loadSettings(file), DEFAULTS);
  fs.rmSync(dir, { recursive: true });
});

test('a broken file gives the defaults and does not throw', () => {
  const { dir, file } = temporaryFile();
  for (const text of ['{ not json', '', '[]', 'null', '"text"', '42']) {
    fs.writeFileSync(file, text);
    assert.deepEqual(loadSettings(file), DEFAULTS, `input: ${JSON.stringify(text)}`);
  }
  fs.rmSync(dir, { recursive: true });
});

test('only the unexpected values fall back; valid ones are kept', () => {
  assert.deepEqual(
    normalizeSettings({ toolbarPosition: 'bottom', theme: 'purple', autoReload: 'yes', unknown: 1 }),
    { toolbarPosition: 'bottom', theme: 'system', language: 'system', autoReload: true, treeAutoRefresh: true, csvHeader: true, allowExternalImages: false, showLineNumber: true, showHeadingAnchor: true, showCodeCopy: true, showCodeBorder: false, showFileTree: true, showOutline: true, enableTabs: false, lint: { bold: true }, window: null, openDirectoryMode: 'last', fixedDirectory: null, workLocation: 'app', speechVoice: '', speechRate: 'normal', lastDirectory: null, recentFiles: [] },
  );
  assert.deepEqual(
    normalizeSettings({ toolbarPosition: 'left', theme: 'dark', autoReload: false }),
    { toolbarPosition: 'top', theme: 'dark', language: 'system', autoReload: false, treeAutoRefresh: true, csvHeader: true, allowExternalImages: false, showLineNumber: true, showHeadingAnchor: true, showCodeCopy: true, showCodeBorder: false, showFileTree: true, showOutline: true, enableTabs: false, lint: { bold: true }, window: null, openDirectoryMode: 'last', fixedDirectory: null, workLocation: 'app', speechVoice: '', speechRate: 'normal', lastDirectory: null, recentFiles: [] },
  );
});

test('saved settings are read back, and no temporary file is left', () => {
  const { dir, file } = temporaryFile();
  const settings = { toolbarPosition: 'bottom', theme: 'dark', language: 'en', autoReload: false, treeAutoRefresh: false, csvHeader: false, allowExternalImages: true, showLineNumber: false, showHeadingAnchor: false, showCodeCopy: false, showCodeBorder: true, showFileTree: false, showOutline: false, enableTabs: true, lint: { bold: false }, window: { width: 900, height: 700, maximized: false, x: 10, y: 20 }, openDirectoryMode: 'fixed', fixedDirectory: path.resolve(path.sep, 'notes'), workLocation: 'beside', speechVoice: 'Microsoft Ayumi', speechRate: 'fast', lastDirectory: path.resolve(path.sep, 'docs'), recentFiles: [path.resolve(path.sep, 'docs', 'a.md')] };
  assert.equal(saveSettings(file, settings), true);
  assert.deepEqual(loadSettings(file), settings);
  assert.deepEqual(fs.readdirSync(dir), ['settings.json']);
  fs.rmSync(dir, { recursive: true });
});

test('saving creates the folder, and a failure is reported without throwing', () => {
  const { dir } = temporaryFile();
  const nested = path.join(dir, 'a', 'b', 'settings.json');
  assert.equal(saveSettings(nested, DEFAULTS), true);
  // 親がファイルのとき（書けない場所）
  const blocker = path.join(dir, 'blocker');
  fs.writeFileSync(blocker, 'x');
  assert.equal(saveSettings(path.join(blocker, 'settings.json'), DEFAULTS), false);
  fs.rmSync(dir, { recursive: true });
});

test('a saved window state is kept, with the position only when both x and y are valid', () => {
  assert.deepEqual(normalizeWindow({ x: 100, y: -20, width: 1000.4, height: 800, maximized: true }),
    { width: 1000, height: 800, maximized: true, x: 100, y: -20 });
  assert.deepEqual(normalizeWindow({ x: 100, width: 900, height: 700 }), { width: 900, height: 700, maximized: false });
  assert.deepEqual(normalizeWindow({ x: 'a', y: 5, width: 900, height: 700, maximized: 'yes' }),
    { width: 900, height: 700, maximized: false });
});

test('an unusable window size drops the whole window state (the default size is used)', () => {
  for (const value of [null, 3, 'x', [], {}, { width: 10, height: 700 }, { width: 900, height: 10 },
    { width: 'wide', height: 700 }, { width: 99999, height: 700 }, { width: NaN, height: 700 }]) {
    assert.equal(normalizeWindow(value), null, JSON.stringify(value));
  }
});
test('csvHeader is a boolean setting that defaults to true and is kept when valid (#220)', () => {
  assert.equal(normalizeSettings({}).csvHeader, true);
  assert.equal(normalizeSettings({ csvHeader: false }).csvHeader, false);
  for (const bad of ['false', 0, null, undefined, [false]]) assert.equal(normalizeSettings({ csvHeader: bad }).csvHeader, true, String(bad));
});
test('sidebarOpen is no longer a setting: it is dropped, so the sidebar state is not remembered (#373)', () => {
  assert.ok(!('sidebarOpen' in normalizeSettings({ sidebarOpen: true })));
  assert.ok(!('sidebarOpen' in normalizeSettings({})));
  assert.ok(!EDITABLE.includes('sidebarOpen'));
});
test('showLineNumber is a boolean setting that defaults to true, is editable, and is kept when valid (#328)', () => {
  assert.equal(normalizeSettings({}).showLineNumber, true);
  assert.equal(normalizeSettings({ showLineNumber: false }).showLineNumber, false);
  for (const bad of ['false', 0, null, undefined, [false]]) assert.equal(normalizeSettings({ showLineNumber: bad }).showLineNumber, true, String(bad));
  assert.ok(EDITABLE.includes('showLineNumber'));
});
test('allowExternalImages is a boolean setting that defaults to false and is kept when valid (#238)', () => {
  assert.equal(normalizeSettings({}).allowExternalImages, false);
  assert.equal(normalizeSettings({ allowExternalImages: true }).allowExternalImages, true);
  for (const bad of ['true', 1, null, undefined, [true]]) assert.equal(normalizeSettings({ allowExternalImages: bad }).allowExternalImages, false, String(bad));
  assert.ok(EDITABLE.includes('allowExternalImages'));
});

test('openDirectoryMode is one of os, last and fixed, and defaults to last (#226)', () => {
  assert.equal(normalizeSettings({}).openDirectoryMode, 'last');
  for (const mode of ['os', 'last', 'fixed']) assert.equal(normalizeSettings({ openDirectoryMode: mode }).openDirectoryMode, mode);
  for (const bad of ['', 'Last', 'documents', 1, null, ['os']]) assert.equal(normalizeSettings({ openDirectoryMode: bad }).openDirectoryMode, 'last', JSON.stringify(bad));
});

test('fixedDirectory is an absolute path or null; anything else is dropped', () => {
  const absolute = path.resolve(path.sep, 'docs', 'notes');
  assert.equal(normalizeSettings({}).fixedDirectory, null);
  assert.equal(normalizeSettings({ fixedDirectory: absolute }).fixedDirectory, absolute);
  for (const bad of ['', 'relative/dir', 42, null, [absolute], {}]) assert.equal(normalizeSettings({ fixedDirectory: bad }).fixedDirectory, null, JSON.stringify(bad));
});

test('the start folder mode can be changed from the settings screen, but the folders cannot (#226)', () => {
  assert.ok(EDITABLE.includes('openDirectoryMode'));
  assert.ok(!EDITABLE.includes('fixedDirectory') && !EDITABLE.includes('lastDirectory'));
});

test('lastDirectory is an absolute path or null; anything else is dropped', () => {
  const absolute = path.resolve(path.sep, 'docs', 'notes');
  assert.equal(normalizeSettings({}).lastDirectory, null);
  assert.equal(normalizeSettings({ lastDirectory: absolute }).lastDirectory, absolute);
  for (const bad of ['', 'relative/dir', 42, null, [absolute], {}]) assert.equal(normalizeSettings({ lastDirectory: bad }).lastDirectory, null, JSON.stringify(bad));
});

test('workLocation is app or beside, defaults to app, and can be changed from the settings screen (#258)', () => {
  assert.equal(normalizeSettings({}).workLocation, 'app');
  for (const mode of ['app', 'beside']) assert.equal(normalizeSettings({ workLocation: mode }).workLocation, mode);
  // 「ファイルを作らない」は、まだ実装していないため、選べない（保存された値でも、既定に戻す）
  for (const bad of ['none', 'memory', 'App', '', 1, null, ['app']]) assert.equal(normalizeSettings({ workLocation: bad }).workLocation, 'app', JSON.stringify(bad));
  assert.ok(EDITABLE.includes('workLocation'));
});

// -- 「表示する機能」の一覧（#326） ---------------------------------------------------

test('FEATURES: every entry is well-formed, has a unique key, and is wired into the defaults and the editable list', () => {
  assert.ok(FEATURES.length >= 1);
  const keys = FEATURES.map((feature) => feature.key);
  assert.equal(new Set(keys).size, keys.length, 'keys are unique');
  for (const feature of FEATURES) {
    assert.match(feature.key, /^[a-z][A-Za-z0-9]*$/);
    assert.equal(typeof feature.default, 'boolean', `${feature.key}: default is a boolean`);
    for (const field of ['label', 'description', 'on', 'off']) {
      assert.equal(typeof feature[field], 'string', `${feature.key}.${field}`);
      assert.ok(feature[field].length > 0, `${feature.key}.${field} is not empty`);
      assert.ok(!/[<>]/.test(feature[field]), `${feature.key}.${field} has no HTML`);
    }
    assert.equal(DEFAULTS[feature.key], feature.default, `${feature.key} is in DEFAULTS`);
    assert.ok(EDITABLE.includes(feature.key), `${feature.key} is editable`);
  }
});

test('FEATURES: normalizeSettings keeps a valid boolean, and falls back to the feature default for anything else', () => {
  for (const feature of FEATURES) {
    assert.equal(normalizeSettings({ [feature.key]: !feature.default })[feature.key], !feature.default);
    assert.equal(normalizeSettings({})[feature.key], feature.default);
    for (const bad of ['true', 0, 1, null, undefined, [true]]) {
      assert.equal(normalizeSettings({ [feature.key]: bad })[feature.key], feature.default, `${feature.key}: ${String(bad)}`);
    }
  }
});

test('FEATURES: the line number is on by default (a small display inside the existing toolbar row, #326)', () => {
  assert.equal(FEATURES.find((feature) => feature.key === 'showLineNumber')?.default, true);
  // 見出しのリンク（#337）・コードのコピーボタン（#336）も、ホバーしたときだけ出す小さな表示のため、既定は「出す」
  assert.equal(FEATURES.find((feature) => feature.key === 'showHeadingAnchor')?.default, true);
  assert.equal(FEATURES.find((feature) => feature.key === 'showCodeCopy')?.default, true);
});

test('FEATURES: the code block border is off by default, like the PDF code_block border (#511)', () => {
  assert.equal(FEATURES.find((feature) => feature.key === 'showCodeBorder')?.default, false);
  assert.ok(EDITABLE.includes('showCodeBorder'));
  assert.equal(normalizeSettings({ showCodeBorder: true }).showCodeBorder, true);
  assert.equal(normalizeSettings({ showCodeBorder: 'yes' }).showCodeBorder, false);
});

test('FEATURES: the file tree is on by default, because nothing changes until a folder is opened (#339)', () => {
  assert.equal(FEATURES.find((feature) => feature.key === 'showFileTree')?.default, true);
  assert.ok(EDITABLE.includes('showFileTree'));
  assert.equal(normalizeSettings({ showFileTree: false }).showFileTree, false);
  assert.equal(normalizeSettings({ showFileTree: 'no' }).showFileTree, true);
});

test('FEATURES: tabs are off by default (they change the structure of the screen, #326 class D, #332)', () => {
  assert.equal(FEATURES.find((feature) => feature.key === 'enableTabs')?.default, false);
});

test('speechVoice is any short string (the OS decides which exist), speechRate is one of five speeds (#430)', () => {
  assert.deepEqual([normalizeSettings({}).speechVoice, normalizeSettings({}).speechRate], ['', 'normal']);
  assert.equal(normalizeSettings({ speechVoice: 'Microsoft Ayumi' }).speechVoice, 'Microsoft Ayumi');
  for (const bad of [1, null, {}, 'x'.repeat(201)]) assert.equal(normalizeSettings({ speechVoice: bad }).speechVoice, '', String(bad).slice(0, 10));
  for (const ok of ['slowest', 'slow', 'normal', 'fast', 'fastest']) assert.equal(normalizeSettings({ speechRate: ok }).speechRate, ok);
  for (const bad of ['turbo', 3, null]) assert.equal(normalizeSettings({ speechRate: bad }).speechRate, 'normal', String(bad));
  assert.ok(EDITABLE.includes('speechVoice') && EDITABLE.includes('speechRate'));
});

test('lint settings: defaults, valid values are kept, and anything else falls back (#271)', () => {
  assert.deepEqual(DEFAULTS.lint, { bold: true });
  assert.deepEqual(normalizeSettings({}).lint, { bold: true });
  assert.deepEqual(normalizeSettings({ lint: { bold: false } }).lint, { bold: false });
  // 知らない名前は捨て、真偽値でない値は既定値に戻す。オブジェクトでない値は、すべて既定値にする
  assert.deepEqual(normalizeSettings({ lint: { bold: 'no', nope: false } }).lint, { bold: true });
  for (const value of [null, [], 'bold', 42, true]) {
    assert.deepEqual(normalizeSettings({ lint: value }).lint, { bold: true }, JSON.stringify(value));
  }
});

test('lint is editable from the settings screen, and every listed lint has a screen row (#271)', () => {
  assert.ok(EDITABLE.includes('lint'));
  for (const lint of LINTS) {
    assert.match(lint.name, /^[a-z]+$/, 'the name is used in a radio name (lint:<name>)');
    assert.ok(lint.label && lint.description && lint.on && lint.off, lint.name);
    assert.equal(typeof lint.default, 'boolean');
    assert.equal(DEFAULTS.lint[lint.name], lint.default);
  }
});

test('normalizing does not share the frozen default object, so a change cannot leak into the defaults (#271)', () => {
  const settings = normalizeSettings({});
  settings.lint.bold = false;
  assert.equal(DEFAULTS.lint.bold, true);
  assert.equal(normalizeSettings({}).lint.bold, true);
});

test('treeAutoRefresh (#549) defaults to true, is editable, and only a boolean is kept', () => {
  assert.equal(DEFAULTS.treeAutoRefresh, true);
  assert.ok(EDITABLE.includes('treeAutoRefresh'));
  assert.equal(normalizeSettings({ treeAutoRefresh: false }).treeAutoRefresh, false);
  assert.equal(normalizeSettings({ treeAutoRefresh: 'no' }).treeAutoRefresh, true);
  // independent from autoReload
  assert.equal(normalizeSettings({ autoReload: false }).treeAutoRefresh, true);
});

test('the language is one of system, ja and en; anything else falls back to system (#708)', () => {
  assert.equal(DEFAULTS.language, 'system');
  assert.ok(EDITABLE.includes('language'));
  for (const language of ['system', 'ja', 'en']) assert.equal(normalizeSettings({ language }).language, language);
  for (const language of ['fr', '', null, 1, undefined]) assert.equal(normalizeSettings({ language }).language, 'system');
});

test('the settings rows follow the display language (#708)', () => {
  const { setLanguage } = require('../src/i18n');
  const { featureRows, lintRows } = require('../src/settings');
  try {
    setLanguage('en-US');
    assert.equal(featureRows().find((row) => row.key === 'showFileTree').label, 'Sidebar');
    assert.equal(lintRows()[0].on, 'Show');
    setLanguage('ja');
    assert.equal(featureRows().find((row) => row.key === 'showFileTree').label, 'サイドバー');
  } finally {
    setLanguage('ja');
  }
  // 英語を足し忘れて、日本語のまま出ることを防ぐ
  for (const item of [...FEATURES, ...LINTS]) {
    assert.deepEqual(Object.keys(item.en).sort(), ['description', 'label', 'off', 'on']);
    assert.notEqual(item.en.label, item.label);
  }
});
