'use strict';
// Obunzu Preview（#699）。インストール済みのObunzuの、同梱のPythonのワーカーを起動して、プレビューを出す。
// 図（Mermaid・Vega・WaveDrom・Bytefield）は、Obunzuの非表示のウィンドウの代わりに、プレビューのWebviewが描く。

const vscode = require('vscode');
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const shared = require('./shared');
const model = require('./preview-model');

const { isObunzuDirectory, readLocation } = shared('obunzu-location');
const { resolveWorkerLaunch } = shared('python');
const { WorkerClient } = shared('worker-client');
const githubExport = shared('github-export');
const { setLanguage, language, tr } = shared('i18n');

const RENDER_EVENTS = ['render_mermaid', 'render_vega', 'render_wavedrom', 'render_bytefield'];
const SEVERITY = {
  error: vscode.DiagnosticSeverity.Error,
  warning: vscode.DiagnosticSeverity.Warning,
  hint: vscode.DiagnosticSeverity.Hint,
  info: vscode.DiagnosticSeverity.Information,
};

let context;
let diagnostics;
let worker = null;       // {client, directory}
let preview = null;      // 開いているプレビュー（1つ。別の原稿で開くと、切り替える）
let versionWarned = false;

function activate(extensionContext) {
  context = extensionContext;
  setLanguage(vscode.env.language);
  diagnostics = vscode.languages.createDiagnosticCollection('obunzu');
  context.subscriptions.push(
    diagnostics,
    vscode.commands.registerCommand('obunzu.openPreview', openPreview),
    vscode.commands.registerCommand('obunzu.exportGithub', exportForGithub),
    vscode.workspace.onDidSaveTextDocument((document) => {
      if (preview?.watches(document.uri.fsPath)) void preview.refresh();
    }),
    vscode.window.onDidChangeTextEditorVisibleRanges(({ textEditor, visibleRanges }) => {
      if (preview && visibleRanges.length && samePath(textEditor.document.uri.fsPath, preview.source)) {
        preview.scrollTo(visibleRanges[0].start.line + 1);
      }
    }),
    vscode.workspace.onDidChangeConfiguration((event) => {
      if (event.affectsConfiguration('obunzu.directory')) void stopWorker();
    }),
  );
}

async function deactivate() {
  await stopWorker();
}

const samePath = (a, b) => path.resolve(a).toLowerCase() === path.resolve(b).toLowerCase();

async function stopWorker() {
  const current = worker;
  worker = null;
  await current?.client.dispose();
}

/** 設定、次にObunzuが記録した場所。見つからなければ`null`。 */
function findObunzu() {
  const configured = vscode.workspace.getConfiguration('obunzu').get('directory', '').trim();
  if (configured) return isObunzuDirectory(configured) ? { directory: configured, version: '' } : null;
  const recorded = readLocation();
  return recorded && isObunzuDirectory(recorded.directory) ? recorded : null;
}

async function askForObunzu(uri, retry = openPreview) {
  const choose = tr('フォルダを指定', 'Choose Folder');
  const answer = await vscode.window.showErrorMessage(
    tr('Obunzuが見つかりません。Obunzu Markdown Viewer（配布版）を一度起動するか、展開したフォルダを指定してください。', 'Obunzu was not found. Start Obunzu Markdown Viewer (the distributed ZIP) once, or choose the folder you extracted it to.'), choose);
  if (answer !== choose) return;
  const picked = await vscode.window.showOpenDialog({ canSelectFolders: true, canSelectFiles: false, openLabel: tr('Obunzuのフォルダを選ぶ', 'Select the Obunzu folder') });
  if (!picked) return;
  if (!isObunzuDirectory(picked[0].fsPath)) {
    void vscode.window.showErrorMessage(tr('そのフォルダには、Obunzuがありません（python-embed/がありません）。', 'That folder does not contain Obunzu (there is no python-embed/).'));
    return;
  }
  await vscode.workspace.getConfiguration('obunzu').update('directory', picked[0].fsPath, vscode.ConfigurationTarget.Global);
  await retry(uri);
}

function getWorker(obunzu) {
  if (worker && !samePath(worker.directory, obunzu.directory)) void stopWorker();
  if (!worker) {
    const launch = resolveWorkerLaunch(obunzu.directory);
    launch.env = { ...launch.env, TEXT_COMPOSITOR_MERMAID_HOST: '1' };
    launch.cwd = obunzu.directory;   // 原稿のフォルダにはしない（そこのファイルを、Pythonが読み込まないように）
    const services = Object.fromEntries(RENDER_EVENTS.map((event) => [event, (payload) => {
      if (!preview) throw new Error(tr('プレビューが閉じられました。', 'The preview was closed.'));
      return preview.draw(event, payload);
    }]));
    worker = { client: new WorkerClient(launch, { services }), directory: obunzu.directory };
  }
  return worker.client;
}

/** 右クリックやアイコンからは、対象のファイルの`uri`が渡る。開いていなければ、エディタで開いてから出す。 */
async function openPreview(uri) {
  let editor = vscode.window.activeTextEditor;
  if (uri?.scheme === 'file' && !(editor && samePath(editor.document.uri.fsPath, uri.fsPath))) {
    editor = await vscode.window.showTextDocument(uri);
  }
  if (!editor || editor.document.uri.scheme !== 'file') {
    void vscode.window.showInformationMessage(tr('保存してあるファイルを開いてから、実行してください。', 'Open a saved file, then run this command.'));
    return;
  }
  const obunzu = findObunzu();
  if (!obunzu) return askForObunzu(editor.document.uri);
  const extensionVersion = context.extension.packageJSON.version;
  if (!versionWarned && obunzu.version && obunzu.version !== extensionVersion) {
    versionWarned = true;
    void vscode.window.showWarningMessage(
      tr(`拡張（${extensionVersion}）とObunzu（${obunzu.version}）のバージョンが違います。Obunzuの設定画面から、拡張を入れ直してください。`, `The extension (${extensionVersion}) and Obunzu (${obunzu.version}) are different versions. Reinstall the extension from the Obunzu settings.`));
  }
  if (!preview) preview = new Preview(obunzu);
  else preview.panel.reveal(undefined, true);
  await preview.show(editor, obunzu);
}

/** SysMLの図を`mermaid`にした、GitHub向けのMarkdownを書き出す（#704）。原稿は変えない。 */
async function exportForGithub(uri) {
  const target = uri ?? vscode.window.activeTextEditor?.document.uri;
  if (target?.scheme !== 'file' || !githubExport.isExportable(target.fsPath)) {
    void vscode.window.showInformationMessage(tr('Markdownか`.sysml`のファイルを開いてから、実行してください。', 'Open a Markdown or `.sysml` file, then run this command.'));
    return;
  }
  const obunzu = findObunzu();
  if (!obunzu) return askForObunzu(target, exportForGithub);
  const document = vscode.workspace.textDocuments.find((each) => samePath(each.uri.fsPath, target.fsPath));
  if (document?.isDirty) await document.save();   // 書き出すのは、保存された内容
  const options = githubExport.saveDialogOptions(target.fsPath);
  const output = await vscode.window.showSaveDialog({
    title: options.title, defaultUri: vscode.Uri.file(options.defaultPath), filters: { Markdown: ['md'] } });
  if (!output) return;
  let shown;
  try {
    shown = githubExport.resultMessage(await vscode.window.withProgress(
      { location: vscode.ProgressLocation.Window, title: tr('Obunzu: 書き出し中', 'Obunzu: Exporting') },
      () => getWorker(obunzu).exportGithub(target.fsPath, output.fsPath)));
  } catch (error) {
    shown = { ok: false, message: tr('書き出せませんでした。', 'Export failed.'), detail: error.message };
  }
  const text = [`Obunzu: ${shown.message}`, shown.detail].filter(Boolean).join('\n');
  if (!shown.ok) void vscode.window.showErrorMessage(text);
  else if (shown.warned) void vscode.window.showWarningMessage(text);
  else void vscode.window.showInformationMessage(text);
}

class Preview {
  constructor(obunzu) {
    this.obunzu = obunzu;
    this.source = '';
    this.dependencies = [];
    this.pending = new Map();   // 描画の依頼の番号 → {resolve, reject}
    this.nextId = 0;
    this.running = null;
    this.again = false;
    this.line = 1;
    this.roots = '';
    this.panel = vscode.window.createWebviewPanel('obunzu.preview', 'Obunzu', { viewColumn: vscode.ViewColumn.Beside, preserveFocus: true },
      // 隠れている間も保存で描き直せるように、Webviewを残す（残さないと、描画の依頼が失われる）
      { enableScripts: true, retainContextWhenHidden: true });
    this.panel.webview.onDidReceiveMessage((message) => this.receive(message));
    this.panel.onDidDispose(() => {
      for (const { reject } of this.pending.values()) reject(new Error(tr('プレビューが閉じられました。', 'The preview was closed.')));
      this.pending.clear();
      this.disposed = true;
      this.ready?.resolve();
      diagnostics.clear();
      if (preview === this) preview = null;
    });
  }

  async show(editor, obunzu) {
    this.obunzu = obunzu;
    if (this.source !== editor.document.uri.fsPath) diagnostics.clear();
    this.source = editor.document.uri.fsPath;
    this.line = (editor.visibleRanges[0]?.start.line ?? 0) + 1;
    this.scrollPending = true;
    this.panel.title = `Obunzu: ${path.basename(this.source)}`;
    await this.load();
    if (editor.document.isDirty) await editor.document.save();
    await this.refresh();
  }

  /** 読んでよいフォルダを決めて、外枠を読み込む。変わらなければ何もしない。 */
  load() {
    // 原稿は、画像を任意の場所（`../`など）から参照できる。Obunzuと同じく表示するため、原稿のあるドライブを許す
    const roots = [context.extensionUri.fsPath, context.globalStorageUri.fsPath, this.obunzu.directory, path.parse(this.source).root];
    if (roots.join('\n') === this.roots) return this.ready.promise;
    this.roots = roots.join('\n');
    let resolve;
    const promise = new Promise((done) => { resolve = done; });
    this.ready = { promise, resolve };
    const webview = this.panel.webview;
    webview.options = { enableScripts: true, localResourceRoots: roots.map((root) => vscode.Uri.file(root)) };
    webview.html = model.shellHtml({
      nonce: crypto.randomBytes(16).toString('hex'),
      cspSource: webview.cspSource,
      language: language(),
      scriptUri: webview.asWebviewUri(vscode.Uri.joinPath(context.extensionUri, 'media', 'preview.js')),
    });
    return promise;
  }

  watches(file) {
    return samePath(file, this.source) || this.dependencies.some((dependency) => samePath(file, dependency));
  }

  /** 描き直す。実行中に呼ばれたら、終わった後に1回だけやり直す。 */
  refresh() {
    if (this.running) {
      this.again = true;
      return this.running;
    }
    this.running = (async () => {
      do {
        this.again = false;
        await this.renderOnce();
      } while (this.again && !this.disposed);
    })().finally(() => { this.running = null; });
    return this.running;
  }

  async renderOnce() {
    const source = this.source;
    const storage = context.globalStorageUri.fsPath;
    // 生成物は、原稿のフォルダに置かず、拡張の保存領域に置く
    const name = crypto.createHash('sha256').update(source.toLowerCase()).digest('hex').slice(0, 16);
    const output = path.join(storage, 'html', `${name}.html`);
    let result;
    try {
      const client = getWorker(this.obunzu);
      result = await vscode.window.withProgress({ location: vscode.ProgressLocation.Window, title: tr('Obunzu: 変換中', 'Obunzu: Converting') },
        () => client.renderHtml({ path: source, output, cache_dir: path.join(storage, 'cache'), plugins: { structurizr: true, sysml: true } }));
    } catch (error) {
      void vscode.window.showErrorMessage(`Obunzu: ${error.message}`);
      return;
    }
    if (this.disposed || source !== this.source) return;
    this.dependencies = result.dependencies;
    this.report(result.diagnostics, source);
    // 失敗したときは、直前の表示を残す（理由は、「問題」パネルに出る）。まだ何も出していなければ、白いままにしない
    if (!result.ok || !result.html) {
      if (this.shown !== source) {
        await this.panel.webview.postMessage({ type: 'content', style: '', bodyClass: '', line: null,
          body: tr('<p>変換に失敗しました。理由は「問題」パネルを見てください。直して保存すると、描き直します。</p>', '<p>The conversion failed. See the Problems panel for the reason. Fix it and save to redraw.</p>') });
      }
      return;
    }
    this.shown = source;
    // `html`は、中身ではなく、書き出したファイルのパス
    const parts = model.splitHtml(await fs.readFile(result.html, 'utf8'));
    const body = model.rewriteImages(parts.body, path.dirname(result.html),
      (file) => `${this.panel.webview.asWebviewUri(vscode.Uri.file(file))}?v=${Date.now()}`);
    const line = this.scrollPending ? this.line : null;
    this.scrollPending = false;
    await this.panel.webview.postMessage({ type: 'content', style: parts.style, body, bodyClass: parts.bodyClass, line });
  }

  report(items, source) {
    diagnostics.clear();
    for (const [file, list] of model.groupDiagnostics(items, source)) {
      diagnostics.set(vscode.Uri.file(file), list.map((item) => {
        const range = new vscode.Range(item.line, 0, item.line, Number.MAX_SAFE_INTEGER);
        const diagnostic = new vscode.Diagnostic(range, item.message, SEVERITY[item.severity] ?? SEVERITY.info);
        diagnostic.source = 'Obunzu';
        return diagnostic;
      }));
    }
  }

  async draw(event, payload) {
    await this.ready.promise;
    if (this.disposed) throw new Error(tr('プレビューが閉じられました。', 'The preview was closed.'));
    const request = model.renderRequest(event, payload);
    const libs = request.libs.map((file) => String(this.panel.webview.asWebviewUri(vscode.Uri.file(file))));
    const id = ++this.nextId;
    const reply = new Promise((resolve, reject) => {
      const timer = setTimeout(() => { this.pending.delete(id); reject(new Error(tr('図の描画が、60秒以内に終わりませんでした。', 'Drawing the diagram did not finish within 60 seconds.'))); }, 60_000);
      this.pending.set(id, {
        resolve: (value) => { clearTimeout(timer); resolve(value); },
        reject: (error) => { clearTimeout(timer); reject(error); },
      });
    });
    void this.panel.webview.postMessage({ type: 'render', id, ...request, libs });
    return reply;
  }

  scrollTo(line) {
    void this.panel.webview.postMessage({ type: 'scroll', line });
  }

  async receive(message) {
    if (message.type === 'ready') this.ready.resolve();
    else if (message.type === 'rendered') {
      const pending = this.pending.get(message.id);
      this.pending.delete(message.id);
      if (message.ok) pending?.resolve(message.svg);
      else pending?.reject(new Error(message.error));
    } else if (message.type === 'reveal') {
      const position = new vscode.Position(Math.max(0, message.line - 1), 0);
      const editor = await vscode.window.showTextDocument(vscode.Uri.file(this.source), {
        viewColumn: vscode.window.visibleTextEditors.find((e) => samePath(e.document.uri.fsPath, this.source))?.viewColumn
          ?? vscode.ViewColumn.One,
      });
      editor.selection = new vscode.Selection(position, position);
      editor.revealRange(new vscode.Range(position, position), vscode.TextEditorRevealType.InCenterIfOutsideViewport);
    } else if (message.type === 'open') {
      let target = String(message.href).split(/[?#]/)[0];
      try { target = decodeURIComponent(target); } catch { /* そのまま使う */ }
      await vscode.commands.executeCommand('vscode.open', vscode.Uri.file(path.resolve(path.dirname(this.source), target)));
    }
  }
}

module.exports = { activate, deactivate };
