'use strict';
// 配布物の起動確認（check-dist.js）を、Windows Sandboxの中で動かす（手動。Windowsのみ。#552）。
//   node scripts/check-dist-sandbox.js [展開したフォルダ] [--keep] [--prepare-only]
//     展開したフォルダ: 省略すると、dist/stage/ のフォルダを使う
//     --keep: 確認が終わっても、Sandboxを閉じない（失敗の調査用）
//     --prepare-only: 共有するフォルダと.wsbを作るだけで、起動しない
//
// 依存ライブラリや同梱物を変えた時など、まっさらな環境で確かめたい時だけ使う。
// Sandboxには、Node.jsがないので、手元のnode.exeを、確認のスクリプトと一緒に、共有フォルダに置く。
// 共有フォルダの読み書きは遅いので、配布物は、Sandboxの中にコピーしてから起動する（sandbox-guest.js）。

const { execFileSync, spawn, spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

if (process.platform !== 'win32') {
  console.log('このスクリプトは、Windowsでだけ動きます。');
  process.exit(0);
}

const TIMEOUT_MS = 20 * 60 * 1000;
const GUEST_ROOT = 'C:\\obunzu';

const viewerDir = path.resolve(__dirname, '..');
const stage = path.join(viewerDir, 'dist', 'stage');
const workDir = path.join(viewerDir, 'dist', 'sandbox');
const flags = process.argv.slice(2).filter((a) => a.startsWith('--'));
const dirArg = process.argv.slice(2).find((a) => !a.startsWith('--'));

function findAppDir() {
  if (dirArg) return path.resolve(dirArg);
  const name = fs.existsSync(stage) && fs.readdirSync(stage).find((n) => n.startsWith('Obunzu-Markdown-Viewer-'));
  return name ? path.join(stage, name) : null;
}

const xml = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function mappedFolder(host, name, readOnly) {
  return `    <MappedFolder>\n      <HostFolder>${xml(host)}</HostFolder>\n      <SandboxFolder>${GUEST_ROOT}\\${name}</SandboxFolder>\n`
    + `      <ReadOnly>${readOnly}</ReadOnly>\n    </MappedFolder>\n`;
}

/** 共有するフォルダと.wsbを作る。書き込めるのは、結果を置くoutだけ。 */
function prepare(appDir) {
  fs.rmSync(workDir, { recursive: true, force: true });
  const payload = path.join(workDir, 'payload');
  const out = path.join(workDir, 'out');
  fs.mkdirSync(path.join(payload, 'viewer', 'scripts'), { recursive: true });
  fs.mkdirSync(out, { recursive: true });
  fs.copyFileSync(process.execPath, path.join(payload, 'node.exe'));
  fs.copyFileSync(path.join(__dirname, 'sandbox-guest.js'), path.join(payload, 'guest.js'));
  // check-dist.jsは、隣のwait-for.jsと、1つ上のpackage.json（版の確認）を読む
  for (const name of ['check-dist.js', 'wait-for.js']) fs.copyFileSync(path.join(__dirname, name), path.join(payload, 'viewer', 'scripts', name));
  fs.copyFileSync(path.join(viewerDir, 'package.json'), path.join(payload, 'viewer', 'package.json'));

  const args = flags.includes('--keep') ? ' --keep' : '';
  const wsb = path.join(workDir, 'check-dist.wsb');
  fs.writeFileSync(wsb, '<Configuration>\n  <MemoryInMB>8192</MemoryInMB>\n  <MappedFolders>\n'
    + mappedFolder(payload, 'payload', true) + mappedFolder(appDir, 'app', true) + mappedFolder(out, 'out', false)
    + '  </MappedFolders>\n  <LogonCommand>\n'
    + `    <Command>${GUEST_ROOT}\\payload\\node.exe ${GUEST_ROOT}\\payload\\guest.js${args}</Command>\n`
    + '  </LogonCommand>\n</Configuration>\n');
  return { wsb, out };
}

function sandboxRunning() {
  return /WindowsSandbox/i.test(execFileSync('tasklist', ['/NH', '/FO', 'CSV'], { encoding: 'utf8' }));
}

const seconds = (ms) => `${(ms / 1000).toFixed(1)}秒`;

async function main() {
  const appDir = findAppDir();
  if (!appDir || !fs.existsSync(path.join(appDir, 'obunzu-markdown-viewer.exe'))) {
    console.error(`展開した配布物がありません: ${appDir ?? stage}\n先に、npm run build-dist を実行してください。`);
    process.exit(1);
  }
  const prepareOnly = flags.includes('--prepare-only');
  const sandboxExe = path.join(process.env.SystemRoot, 'System32', 'WindowsSandbox.exe');
  if (!prepareOnly && !fs.existsSync(sandboxExe)) {
    console.error('Windows Sandboxが、有効になっていません。管理者のPowerShellで、次を実行して、再起動してください。\n'
      + '  dism.exe /Online /Enable-Feature /FeatureName:Containers-DisposableClientVM /All');
    process.exit(1);
  }
  if (!prepareOnly && sandboxRunning()) {
    console.error('Windows Sandboxが、すでに起動しています。同時に1つしか起動できないので、閉じてから実行してください。');
    process.exit(1);
  }

  const { wsb, out } = prepare(appDir);
  if (prepareOnly) {
    console.log(`作成しました: ${wsb}`);
    return;
  }

  const started = Date.now();
  console.log('Windows Sandboxを起動して、確認します…');
  spawn(sandboxExe, [wsb], { detached: true, stdio: 'ignore' }).unref();
  const resultFile = path.join(out, 'result.json');
  while (!fs.existsSync(resultFile)) {
    if (Date.now() - started > TIMEOUT_MS) {
      console.error(`時間切れです（${seconds(TIMEOUT_MS)}）。Sandboxの画面と、${out} を確認してください。`);
      process.exit(1);
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  const total = Date.now() - started;
  const result = JSON.parse(fs.readFileSync(resultFile, 'utf8'));
  const log = path.join(out, 'check-dist.log');
  if (fs.existsSync(log)) process.stdout.write(fs.readFileSync(log, 'utf8'));
  if (result.error) console.error(result.error);
  console.log(`\n所要時間: 合計 ${seconds(total)}（配布物のコピー ${seconds(result.copyMs)}、確認 ${seconds(result.checkMs)}、残りは起動など）`);
  if (!flags.includes('--keep')) await closeSandbox();
  process.exit(result.exitCode);
}

/**
 * 中をシャットダウンしても、ウィンドウが残り、次の実行が「起動中」で止まるので、閉じる。
 * 起動の前に、ほかのSandboxがないことを確かめているので、残っているのは、この実行のもの。
 */
async function closeSandbox() {
  await new Promise((resolve) => setTimeout(resolve, 10000));   // 中のシャットダウンを待つ
  spawnSync('taskkill', ['/IM', 'WindowsSandboxRemoteSession.exe', '/F'], { stdio: 'ignore' });
}

main().catch((error) => { console.error(error); process.exit(1); });
