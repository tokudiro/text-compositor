'use strict';
// Windows Sandboxの中で動く側（check-dist-sandbox.jsが、共有フォルダに写して、ログオン時に実行する。#552）。
//   <root>/payload/guest.js（このファイル）・<root>/app（配布物。読み取り専用）・<root>/out（結果）
// 手元で直接実行するものではない。

const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const out = path.join(root, 'out');
const local = path.join(os.tmpdir(), 'obunzu-app');
const result = { exitCode: 1, copyMs: 0, checkMs: 0 };

try {
  let started = Date.now();
  const copy = spawnSync('robocopy', [path.join(root, 'app'), local, '/E', '/MT:16', '/R:1', '/W:1', '/NFL', '/NDL', '/NJH', '/NJS', '/NP'], { stdio: 'ignore' });
  result.copyMs = Date.now() - started;
  // robocopyは、8未満が成功
  if (copy.status === null || copy.status >= 8) throw new Error(`配布物のコピーに失敗しました（robocopy: ${copy.status}）`);

  started = Date.now();
  const log = fs.openSync(path.join(out, 'check-dist.log'), 'w');
  const check = spawnSync(process.execPath, [path.join(__dirname, 'viewer', 'scripts', 'check-dist.js'), local], { stdio: ['ignore', log, log] });
  fs.closeSync(log);
  result.checkMs = Date.now() - started;
  result.exitCode = check.status ?? 1;
} catch (error) {
  result.error = String(error.stack || error);
}

// ホストは、result.jsonができたら読むので、書き終えてから、名前を変える
const temp = path.join(out, 'result.tmp');
fs.writeFileSync(temp, JSON.stringify(result));
fs.renameSync(temp, path.join(out, 'result.json'));

// Sandboxの中でだけ、シャットダウンして閉じる（手元で誤って実行しても、PCは止めない）
if (!process.argv.includes('--keep') && os.userInfo().username === 'WDAGUtilityAccount') {
  spawnSync('shutdown', ['/s', '/t', '0']);
}
