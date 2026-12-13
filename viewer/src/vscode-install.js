'use strict';
// メニュー「VS Codeに拡張を入れる」（#699）。同梱の.vsixを、VS Codeの`code`コマンドで入れる。
// .vsixをObunzuに同梱するのは、拡張とワーカーのバージョンをそろえるため（Marketplaceは使わない）。

const { execFile } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const { tr } = require('./i18n');

const VSIX_PATH = path.join('vscode', 'obunzu-preview.vsix');   // アプリのフォルダからの相対（build-dist.js）

/** `code.cmd`を探す。PATHになくても、既定のインストール先（ユーザー・システム）は見る。 */
function findCodeCommand({ env = process.env, exists = fs.existsSync } = {}) {
  const candidates = (env.PATH ?? env.Path ?? '').split(path.delimiter).filter(Boolean)
    .map((dir) => path.join(dir.replace(/^"|"$/g, ''), 'code.cmd'));
  if (env.LOCALAPPDATA) candidates.push(path.join(env.LOCALAPPDATA, 'Programs', 'Microsoft VS Code', 'bin', 'code.cmd'));
  if (env.ProgramFiles) candidates.push(path.join(env.ProgramFiles, 'Microsoft VS Code', 'bin', 'code.cmd'));
  return candidates.find((candidate) => exists(candidate)) ?? null;
}

/** .cmdは直接起動できないため、cmd.exeを通す。空白を含むパスのため、引用符は自分で付ける。 */
function installCommand(code, vsix, env = process.env) {
  return {
    file: env.ComSpec || 'cmd.exe',
    args: ['/d', '/s', '/c', `""${code}" --install-extension "${vsix}" --force"`],
    options: { windowsVerbatimArguments: true, windowsHide: true },
  };
}

/** @returns {Promise<{ok: boolean, message: string, detail: string}>} 画面に出す結果 */
function installExtension(appDir, { env = process.env, exists = fs.existsSync, run = execFile } = {}) {
  const vsix = path.join(appDir, VSIX_PATH);
  if (!exists(vsix)) {
    return Promise.resolve({ ok: false, message: tr('拡張のファイルがありません。', 'The extension file was not found.'), detail: tr(`配布版のObunzuで使ってください。\n\n${vsix}`, `Use the distributed version of Obunzu.\n\n${vsix}`) });
  }
  const code = findCodeCommand({ env, exists });
  if (!code) {
    return Promise.resolve({
      ok: false,
      message: tr('VS Codeが見つかりません。', 'VS Code was not found.'),
      detail: tr(`VS Codeをインストールするか、VS Codeの「VSIXからのインストール」で、次のファイルを選んでください。\n\n${vsix}`,
        `Install VS Code, or choose "Install from VSIX" in VS Code and select the following file.\n\n${vsix}`),
    });
  }
  const command = installCommand(code, vsix, env);
  return new Promise((resolve) => {
    run(command.file, command.args, command.options, (error, stdout, stderr) => {
      resolve(error
        ? { ok: false, message: tr('拡張を入れられませんでした。', 'Could not install the extension.'), detail: String(stderr || stdout || error.message).trim() }
        : { ok: true, message: tr('VS Codeに拡張を入れました。', 'Installed the extension in VS Code.'),
          detail: tr('VS Codeで原稿を開き、コマンド「Obunzu: プレビューを開く」を実行してください。VS Codeを開いていた場合は、再読み込みが必要なことがあります。',
            'Open a manuscript in VS Code and run the command "Obunzu: Open Preview". If VS Code was already open, you may need to reload it.') });
    });
  });
}

module.exports = { VSIX_PATH, findCodeCommand, installCommand, installExtension };
