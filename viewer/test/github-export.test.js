'use strict';
const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const { isExportable, defaultOutput, resultMessage } = require('../src/github-export');

test('only Markdown and .sysml files can be exported (#704)', () => {
  for (const file of ['a.md', 'a.MARKDOWN', 'm.sysml']) assert.ok(isExportable(file), file);
  for (const file of ['a.mmd', 'a.txt', '', null]) assert.ok(!isExportable(file), String(file));
});

test('the default output is next to the source', () => {
  assert.strictEqual(defaultOutput(path.join('dir', 'design.md')), path.join('dir', 'design.github.md'));
});

test('a failure lists the line and the reason', () => {
  const shown = resultMessage({
    ok: false,
    output: null,
    diagnostics: [{ severity: 'error', line: 5, message: 'failed', detail: 'why' }, { severity: 'info', message: 'skip' }],
  });
  assert.deepStrictEqual(shown, { ok: false, message: '書き出せませんでした。', detail: '5行目: failed\nwhy', warned: false });
});
