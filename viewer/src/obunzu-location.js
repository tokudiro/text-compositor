'use strict';
// Obunzuの場所を、VS Codeの拡張へ伝える固定ファイル（#699）。
//
// ポータブル版は、展開先が利用者ごとに違う。そこで、Obunzuが起動のたびに自分の場所を書き、拡張が読む。
// Obunzu（書く側）と拡張（読む側）で、ファイルの場所と形式がずれないよう、このファイルを両方で使う
// （拡張には、.vsixを作るときに写す）。

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const LOCATION_FILE_ENV = 'TEXT_COMPOSITOR_OBUNZU_LOCATION_FILE';   // テスト用の差し替え

/** `%LOCALAPPDATA%\text-compositor\obunzu.json`。キャッシュ（`Cache\`）の削除に巻き込まれないよう、1つ上に置く。 */
function locationFile({ env = process.env, home = os.homedir() } = {}) {
  if (env[LOCATION_FILE_ENV]) return env[LOCATION_FILE_ENV];
  return path.join(env.LOCALAPPDATA || path.join(home, 'AppData', 'Local'), 'text-compositor', 'obunzu.json');
}

/** 展開したObunzuのフォルダか（拡張が使う、同梱のPythonがあるか）。 */
function isObunzuDirectory(directory, exists = fs.existsSync) {
  return Boolean(directory) && exists(path.join(directory, 'python-embed', 'python.exe'));
}

function writeLocation(directory, version, { file = locationFile(), fsApi = fs } = {}) {
  fsApi.mkdirSync(path.dirname(file), { recursive: true });
  fsApi.writeFileSync(file, `${JSON.stringify({ directory, version }, null, 2)}\n`);
}

/** 記録を読む。無い・壊れている場合は`null`。 */
function readLocation({ file = locationFile(), fsApi = fs } = {}) {
  try {
    const data = JSON.parse(fsApi.readFileSync(file, 'utf8'));
    return typeof data?.directory === 'string' ? { directory: data.directory, version: String(data.version ?? '') } : null;
  } catch {
    return null;
  }
}

module.exports = { LOCATION_FILE_ENV, locationFile, isObunzuDirectory, writeLocation, readLocation };
