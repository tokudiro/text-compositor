'use strict';
// 「GitHub用に書き出す」（#704）の、ObunzuとVS Codeの拡張の共通部分。変換は、ワーカー（text-compositor）が行う。
// ElectronにもVS Codeにも依存しない（build-vsix.jsで、拡張にもコピーする）。

const path = require('node:path');
const { tr } = require('./i18n');

const menuLabel = () => tr('GitHub用に書き出す…', 'Export for GitHub...');
const EXPORTABLE_RE = /\.(md|markdown|sysml)$/i;

const isExportable = (file) => typeof file === 'string' && EXPORTABLE_RE.test(file);

/** 原稿と同じフォルダの`名前.github.md`（Python側の`default_output`と、そろえる）。画像などの相対リンクが、そのまま使える。 */
function defaultOutput(file) {
  const { dir, name } = path.parse(file);
  return path.join(dir, `${name}.github.md`);
}

/** 保存の画面の指定。 */
function saveDialogOptions(file) {
  return { title: tr('GitHub用に書き出す', 'Export for GitHub'), defaultPath: defaultOutput(file), filters: [{ name: 'Markdown', extensions: ['md'] }] };
}

/** 変換の結果を、利用者へ見せる文にする。失敗は、行番号と理由を並べる。 */
function resultMessage(result) {
  const lines = result.diagnostics.filter((item) => item.severity !== 'info').map((item) => (
    [item.line ? tr(`${item.line}行目: ${item.message}`, `Line ${item.line}: ${item.message}`) : item.message, item.detail].filter(Boolean).join('\n')));
  return {
    ok: result.ok,
    message: result.ok
      ? tr(`書き出しました: ${path.basename(result.output)}`, `Exported: ${path.basename(result.output)}`)
      : tr('書き出せませんでした。', 'Export failed.'),
    detail: lines.join('\n\n'),
    warned: result.diagnostics.some((item) => item.severity === 'warning'),
  };
}

module.exports = { menuLabel, isExportable, defaultOutput, saveDialogOptions, resultMessage };
