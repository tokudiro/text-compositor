'use strict';
// Viewer（Electron）のメインプロセス（#190）。
//
// ウィンドウは、2つのビューでできている。
//   - ウィンドウ本体（chrome/）: ツールバー・エラーの帯・診断の一覧。
//   - 内容のビュー: ワーカーが作ったHTMLを表示する。Chromiumが、再読み込みで、スクロール位置を保つ。
// Markdownのファイルは、Pythonの常駐ワーカー（render_html）でHTMLにする。ワーカーが返した診断は、画面に出す。

const fs = require('node:fs');
const path = require('node:path');
const { app, BrowserWindow, ClipboardItem, Menu, WebContentsView, clipboard, dialog, ipcMain, nativeTheme, net, screen, session, shell } = require('electron');

const { summarize } = require('./diagnostics');
const { DocumentTab } = require('./document-tab');
const {
  buildImageContextMenuTemplate, buildLayersContextMenuTemplate, buildStandaloneLayersSvg, copyLayersImage, layersAtPointScript,
  executeSaveImage,
} = require('./image-save');
const { PythonNotFoundError, resolveWorkerLaunch } = require('./python');
const { language, setLanguage, tr } = require('./i18n');
const { DEFAULTS, EDITABLE, featureRows, lintRows, loadSettings, normalizeSettings, resetSettings, saveSettings } = require('./settings');
const { addRecentFile, recentLabel, removeRecentFile } = require('./recent-files');
const { isInsideDirectory, listDirectory } = require('./directory-list');
const { DirectoryPoller } = require('./directory-poller');
const { currentHeadingId, effectiveSidebarView, sanitizeOutline } = require('./outline');
const { buildProject, isInsideProject, isProjectConfigFile, projectEntries } = require('./project');
const { checkOpenTarget, classifyNavigation, fileFromArgv, resolveRelativeLink, openDialogDirectory, openDialogFilters } = require('./targets');
const { buildSelectionContextMenuTemplate } = require('./selection-menu');
const githubExport = require('./github-export');
const { buildPathContextMenuTemplate, buildTabContextMenuTemplate, isSidebarPath: checkSidebarPath } = require('./path-menu');
const { chooseVoice, createSpeaker, rateOf } = require('./speech');
const { buildLineContextMenuTemplate, lineAtPointScript } = require('./line-ref');
const { buildLinkContextMenuTemplate, describeLink, headingLinkRef, linkAtPointScript } = require('./link-info');
const { MermaidHost } = require('./mermaid-host');
const { migrateLegacySettings } = require('./legacy-settings');
const { VegaHost } = require('./vega-host');
const { WaveDromHost } = require('./wavedrom-host');
const { BytefieldHost } = require('./bytefield-host');
const { cacheRoot, cacheUsage, clearCache, workLocation } = require('./workdir');
const { WorkerClient } = require('./worker-client');
const { isObunzuDirectory, writeLocation } = require('./obunzu-location');
const { installExtension } = require('./vscode-install');

// アプリケーション名（#194）。Observe（観察する）+ 文図（文章と図）の造語。
// AppUserModelIdは、Windowsのタスクバーの固定・通知が、このアプリとして扱われるための識別子。
const APP_NAME = 'Obunzu Markdown Viewer';
// ウィンドウのタイトルに、バージョン（package.jsonのversion）を添える。
const APP_TITLE = `${APP_NAME} ${app.getVersion()}`;
app.setAppUserModelId('io.github.tokudiro.obunzu-markdown-viewer');

// #180で調整した起動引数。GPUを使わず、GPU処理をブラウザのプロセスに統合する（メモリが約35%減り、体感で最速だった）。
// 環境変数 VIEWER_GPU=1 で、標準の動作に戻せる。
if (process.env.VIEWER_GPU !== '1') {
  app.commandLine.appendSwitch('disable-gpu');
  app.commandLine.appendSwitch('in-process-gpu');
}

// 環境変数 VIEWER_THEME=light|dark は、設定より優先して、配色を固定する（画面の確認用。#192）。
const THEME_FROM_ENV = process.env.VIEWER_THEME === 'light' || process.env.VIEWER_THEME === 'dark'
  ? process.env.VIEWER_THEME
  : null;

// 環境変数 VIEWER_TREE_ROOT=<絶対パスのフォルダ> は、起動時に、ファイルツリー（#339）のルートを決める（確認用。
// 「フォルダを開く」のダイアログは、自動では操作できないため）。
const TREE_ROOT_FROM_ENV = process.env.VIEWER_TREE_ROOT && path.isAbsolute(process.env.VIEWER_TREE_ROOT)
  ? process.env.VIEWER_TREE_ROOT
  : null;

// 環境変数 VIEWER_INACTIVE=1 は、ウィンドウを、フォーカスを奪わずに出す（確認スクリプト用。#557）。
// 確認の実行中に、ほかの作業の入力が途切れないようにする。ほかのウィンドウの背後でも、描画が止まらないよう、スロットリングも切る。
const INACTIVE_FROM_ENV = process.env.VIEWER_INACTIVE === '1';

// 環境変数 VIEWER_TRACE=1 で、起動の各段階の時刻（プロセスの開始から）を、標準エラーへ出す。
const trace = process.env.VIEWER_TRACE
  ? (label) => process.stderr.write(`[viewer] ${label} +${Math.round(process.uptime() * 1000)}ms\n`)
  : () => {};

const SIDEBAR_WIDTH = 240;   // サイドバー（ファイルツリー。#339）の幅。いまは固定（幅の変更は、必要になってから）

// アプリ全体（ウィンドウ全体）の状態。文書ごとの状態（ファイル・履歴・診断・検索・内容のビューなど）は、
// `DocumentTab`が持つ（#332）。ウィンドウ本体（chrome/）へは、この2つを合わせて、1つの`state`として送る（`push`）。
// プロジェクトモード（#373）の、章の一覧（project.jsのbuildProjectの結果）。stateには入れない（章が多くても、毎回の画面への通知を重くしない。
// 画面は、`list-directory`の依頼で、必要な見出しだけを読む）。
let project = null;

const state = {
  zoomPercent: 100,
  autoReload: DEFAULTS.autoReload,   // 原稿・参照ファイルの保存を検知して、自動で更新する（#170）。設定として保存する
  settingsOpen: false,   // 設定画面を開いているとき、内容のビューを隠して、設定を表示する（#200）
  settings: { ...DEFAULTS },
  sidebarWidth: SIDEBAR_WIDTH,   // 画面（chrome/）が、サイドバーの幅を、CSSに使う。
  // サイドバーを開いているか。覚えない（#373）。ルートを決めたら、開く。手動で閉じたら、そのルートの間は、閉じたまま。
  // 起動直後は、ルートが無い（単一ファイルモード）ため、閉じている。
  sidebarOpen: TREE_ROOT_FROM_ENV !== null,
  // サイドバーで、利用者が選んだ表示（'files'・'outline'。#329）。null＝自動（フォルダ・設定ファイルを開いていれば「ファイル」、
  // 単一のファイルなら「目次」）。覚えない。ルートを決める・手放すと、自動に戻す。実際に出す表示は、`push()`が決めて、画面へ送る。
  sidebarView: null,
  // サイドバーのモード（#373）。root: ルートのフォルダ。kind: null（単一ファイル。ルートなし）| 'folder'（フォルダ。
  // 「フォルダを開く」）。モードは、「いま開いているファイル」ではなく、ルートの開き方で決める。覚えない（起動のたびに、単一ファイルから）。
  // kind: 'project'（設定ファイルの章。「ファイルを開く」で設定ファイルを選ぶ。#373）のとき、root は設定ファイルのパス。
  tree: { root: TREE_ROOT_FROM_ENV, kind: TREE_ROOT_FROM_ENV ? 'folder' : null },
  language: 'ja',   // いまの画面の言語（'ja' | 'en'。#708）。設定の「言語」と、OSの表示言語から決める（applyLanguage）
  features: featureRows(),   // 設定画面の「表示する機能」の行を作る材料（#326）
  lints: lintRows(),   // 設定画面の「原稿の警告」の行を作る材料（#271）
  speech: { supported: process.platform === 'win32', voices: [] },   // 読み上げ（#430）。設定画面の、声の選択肢の材料
  cache: { bytes: null, clearing: false },   // アプリの領域（変換したHTML・図のキャッシュ）の使用量。設定画面を開いたときに数える（#258）
  appVersion: app.getVersion(),   // 設定画面に出す、アプリのバージョン（#567）。ウィンドウのタイトル（APP_TITLE）と、取得元をそろえる
  vscode: { supported: process.platform === 'win32', installing: false },   // VS Codeの拡張（#699）
};

// タブ（#332）。`tab`は、いま見ているタブ。設定「複数のタブ」がオフの間は、タブは常に1つ。
// 変換のような、await をまたぐ処理は、途中でタブが切り替わっても、始めたタブに書き込めるよう、タブを引数で受ける。
const tabs = [];
let tab = null;
let nextTabId = 1;

let settingsFile = null;

let win = null;
let chromeHeight = 40;
let zoomLevel = 0;
let worker = null;
const workRoot = cacheRoot();   // アプリの領域（#258）
// Mermaidの描画（非表示のウィンドウ。最初の図で作る。#207）および画像のラスタライズ（#327）。
const createHiddenWindow = (options = {}) => new BrowserWindow({
  show: false,
  width: 800,
  height: 600,
  webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false, backgroundThrottling: false, ...options.webPreferences },
  ...options,
});
const mermaidHost = new MermaidHost({ createWindow: createHiddenWindow });
const vegaHost = new VegaHost({ createWindow: createHiddenWindow });   // Vega・Vega-Lite（#351）
const wavedromHost = new WaveDromHost({ createWindow: createHiddenWindow });   // WaveDrom（#392）
const bytefieldHost = new BytefieldHost({ createWindow: createHiddenWindow });   // Bytefield-svg（#300）

// -- 起動 -----------------------------------------------------------------

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', (_event, argv, workingDirectory) => {
    if (win) {
      if (win.isMinimized()) win.restore();
      win.focus();
    }
    const file = targetFromArgv(argv, workingDirectory);
    if (file) openTarget(file);
  });

  app.whenReady().then(() => {
    trace('app-ready');
    // 改名（#394）の前の設定を、新しい置き場所へ、1回だけ引き継ぐ。
    // --user-data-dir を渡された起動は、確認スクリプト用の隔離環境とみなして引き継がない（#423）。
    // 旧名の置き場所は実環境のappDataのため、引き継ぐと確認の結果が実行する人の設定に左右される。
    if (!app.commandLine.hasSwitch('user-data-dir')) {
      migrateLegacySettings({ userData: app.getPath('userData'), appData: app.getPath('appData') });
    }
    settingsFile = path.join(app.getPath('userData'), 'settings.json');
    state.settings = loadSettings(settingsFile);
    state.autoReload = state.settings.autoReload;
    applyLanguage({ reopen: false });   // メニュー・ウィンドウより前に決める（最初に出す文字が、言語にそろうように）
    applyTheme();
    createWindow();
    Menu.setApplicationMenu(buildMenu());
    startWorker();
    recordLocation();
    const file = targetFromArgv(process.argv, process.cwd());
    if (file) openTarget(file);
  });
}

app.on('window-all-closed', () => app.quit());

// 選択範囲の読み上げ（#430）。読み上げているのは、同時に1つだけ。始めたタブを覚え、そのタブの文書が替わる・タブを閉じる・終了するときに止める。
const speaker = createSpeaker();
let speechTab = null;

// 設定画面に出す、OSの日本語の声の一覧。起動時に1回、裏で取得する（PowerShellの起動に、少し時間がかかるため）。
// 声の名前は、環境で違うため、コードに固定しない。
speaker.listVoices().then((voices) => {
  state.speech.voices = voices;
  if (win && tab) push();
});

function stopSpeech({ wait = false } = {}) {
  speaker.stop({ wait });
  speechTab = null;
}

async function speakSelection(origin, text) {
  // 声は、設定の声（OSに無ければ、日本語の声の先頭）。速さは、設定の3段階。一覧は、起動時に取得済み。
  const voices = state.speech.voices.length > 0 ? state.speech.voices : await speaker.listVoices();
  const voice = chooseVoice(state.settings.speechVoice, voices);
  if (speaker.speak(text, { voice, rate: rateOf(state.settings.speechRate) })) speechTab = origin;
}

let quitting = false;
app.on('before-quit', (event) => {
  stopSpeech({ wait: true });
  mermaidHost.dispose();
  vegaHost.dispose();
  wavedromHost.dispose();
  bytefieldHost.dispose();
  if (quitting || !worker) return;
  event.preventDefault();
  quitting = true;
  worker.dispose().finally(() => app.quit());
});

// -- ウィンドウ ---------------------------------------------------------------

function createWindow() {
  // 起動時に、白い画面を長く見せない。ウィンドウと内容のビューの背景を、ページの背景色に合わせる（#180）。
  const background = nativeTheme.shouldUseDarkColors ? '#0d1117' : '#ffffff';
  const saved = restoredWindow();
  win = new BrowserWindow({
    ...saved.bounds,
    title: APP_TITLE,
    icon: path.join(__dirname, '..', 'assets', process.platform === 'win32' ? 'icon.ico' : 'icon.png'),
    backgroundColor: background,
    autoHideMenuBar: true,
    ...(INACTIVE_FROM_ENV ? { show: false } : {}),
    webPreferences: {
      preload: path.join(__dirname, 'chrome', 'preload.js'),
      contextIsolation: true,
      sandbox: true,
      nodeIntegration: false,
      ...(INACTIVE_FROM_ENV ? { backgroundThrottling: false } : {}),
    },
  });
  if (INACTIVE_FROM_ENV) win.once('ready-to-show', () => win.showInactive());
  win.webContents.on('will-navigate', (event) => event.preventDefault());
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  win.loadFile(path.join(__dirname, 'chrome', 'chrome.html'));

  // 二重の防御（方針2章・#238）: 変換側（Python、既定で外部画像をプレースホルダに置き換える）に漏れがあっても、
  // http/httpsの通信そのものを、ここで止める。allowExternalImages（設定で許可）のときだけ、通す。
  // 内容のビューは、すべて、同じ既定のセッションを使うため、1回だけ設定する。
  session.defaultSession.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*'] },
    (_details, callback) => callback({ cancel: !state.settings.allowExternalImages }));

  tab = createTab();

  if (saved.maximized) win.maximize();
  win.on('resize', () => { layout(); scheduleWindowSave(); });
  win.on('move', scheduleWindowSave);
  win.on('maximize', scheduleWindowSave);
  win.on('unmaximize', scheduleWindowSave);
  win.on('close', saveWindowNow);
  // 非表示のMermaidのウィンドウが残ると、'window-all-closed'が発火せず、アプリが終了しない
  win.on('closed', () => { stopSpeech({ wait: true }); mermaidHost.dispose(); vegaHost.dispose(); wavedromHost.dispose(); bytefieldHost.dispose(); });
  handleEscape(win.webContents);
  // フォーカスが、どちらのビューにあるかを覚える（F6の切り替えに使う。`isFocused()`は、子のビューとの関係で、当てにならないため。#340）
  win.webContents.on('focus', () => { focusedArea = 'toolbar'; });
  handleNavigationShortcuts(win.webContents);
  win.on('app-command', (_event, cmd) => {
    if (cmd === 'browser-backward') goBack();
    else if (cmd === 'browser-forward') goForward();
  });
  nativeTheme.on('updated', applyBackground);
  layout();
  trace('window-created');
}

/**
 * タブを1つ作る（#332）。内容のビューは、タブごとに持つ（スクロール位置・検索のハイライトが、切り替えても保たれる）。
 * HTMLは、生成したもので、スクリプトを含まず、CSPでスクリプトを禁止している。
 * JavaScriptを有効にしているのは、ドロップの受け口（プリロード）を動かすため（無効だと、プリロードも動かない）。
 */
function createTab() {
  const created = new DocumentTab(nextTabId++);
  const background = nativeTheme.shouldUseDarkColors ? '#0d1117' : '#ffffff';
  created.contentView = new WebContentsView({
    webPreferences: {
      preload: path.join(__dirname, 'chrome', 'content-preload.js'),   // ドロップの受け口・検索・コピーなど
      sandbox: true, contextIsolation: true, nodeIntegration: false, javascript: true,
      ...(INACTIVE_FROM_ENV ? { backgroundThrottling: false } : {}),
    },
  });
  created.contentView.setBackgroundColor(background);
  win.contentView.addChildView(created.contentView);
  tabs.push(created);

  const contents = created.contentView.webContents;
  // content-preload.jsは、ドラッグ＆ドロップだけでなく、検索（#325）も持つようになった。失敗しても画面は白いままで
  // 気づけないため、標準エラーへ出す（サンドボックス化したプリロードは、electron以外のローカルファイルを
  // requireできない、という実測を、この行で見つけた）。
  contents.on('preload-error', (_e, path, error) => process.stderr.write(`[preload-error] ${path}: ${error.stack || error}\n`));
  contents.setWindowOpenHandler(({ url }) => { handleNavigation(url, created); return { action: 'deny' }; });
  // ドロップ・リンクで、アプリの表示が、他のページへ遷移してしまわないようにする
  contents.on('will-navigate', (event, url) => { event.preventDefault(); handleNavigation(url, created); });
  contents.on('zoom-changed', (_event, direction) => zoomBy(direction === 'in' ? 1 : -1));
  // 別のページへ移るとき、前の文書の目次を捨てる（変換に失敗して、新しいページが無いときに、古い目次が残らないように。#329）。
  // 同じページの中の移動（見出しへのジャンプ）は、対象外。新しい目次は、プリロードが、読み込み後に送ってくる
  contents.on('did-start-navigation', (_event, _url, isInPlace, isMainFrame) => {
    if (isMainFrame && !isInPlace && (created.outline.length > 0 || created.currentHeading !== null)) {
      created.outline = [];
      created.headingTops = [];
      created.currentHeading = null;
      created.scrollState = { y: 0, atBottom: false };
      if (created === tab) push();
    }
  });
  contents.on('did-finish-load', () => {
    contents.setZoomLevel(zoomLevel);
    resetLine(created);
    sendLineIndicator(created);
    sendContentFeatures(created);
    sendContentLanguage(created);
  });
  contents.on('context-menu', (_event, params) => { void handleContextMenu(created, params); });
  handleEscape(contents);
  contents.on('focus', () => { if (created === tab) focusedArea = 'content'; });
  handleNavigationShortcuts(contents);
  return created;
}

/** 内容のビューを、ツールバーの下（サイドバーを開いているときは、その右）に置く。文書がまだ無いときは、大きさ0にして、案内の表示を隠さない。見ていないタブは、隠す。 */
function layout() {
  if (!win || !tab?.contentView) return;
  const [windowWidth, height] = win.getContentSize();
  const x = sidebarShown() ? Math.min(SIDEBAR_WIDTH, windowWidth) : 0;
  const width = windowWidth - x;
  // ツールバーが下のときは、内容が、画面の上端から始まる（帯・一覧も、ツールバーの側に、まとまる）
  const y = state.settings.toolbarPosition === 'bottom' ? 0 : chromeHeight;
  for (const other of tabs) {
    // 設定画面を開いている間も、内容のビューを隠す（設定は、ウィンドウ本体の側に表示するため）
    const visible = other === tab && other.hasDocument && !state.settingsOpen;
    other.contentView.setBounds(visible
      ? { x, y, width, height: Math.max(0, height - chromeHeight) }
      : { x: 0, y, width: 0, height: 0 });
    other.contentView.setVisible(visible);
  }
}

/**
 * Escで、設定画面・検索欄を閉じる。設定画面のときは、文書の側は、隠れていてキーを受けないため、メインプロセスで受ける。
 * 検索欄は、文書の側（内容のビュー）にフォーカスがあるときも、閉じられるようにする（検索欄自身のEscは、chrome.js側で扱う）。
 */
function handleEscape(webContents) {
  webContents.on('before-input-event', (event, input) => {
    if (input.type !== 'keyDown' || input.key !== 'Escape') return;
    if (state.settingsOpen) {
      event.preventDefault();
      setSettingsOpen(false);
    } else if (tab.search.open) {
      event.preventDefault();
      setSearchOpen(false);
    }
  });
}

/** Alt+← / Alt+→ で、戻る・進むナビゲーションを行う（#330）。Chromiumの既定の動作を防ぎ、Viewerの履歴を動かす。 */
function handleNavigationShortcuts(webContents) {
  webContents.on('before-input-event', (event, input) => {
    if (input.type === 'keyDown' && input.alt && !input.control && !input.shift && !input.meta) {
      if (input.key === 'ArrowLeft') {
        event.preventDefault();
        goBack();
      } else if (input.key === 'ArrowRight') {
        event.preventDefault();
        goForward();
      }
    }
  });
}
// -- 設定（#200） -------------------------------------------------------------

function applyTheme() {
  nativeTheme.themeSource = THEME_FROM_ENV ?? state.settings.theme;
}

/** 配色が変わったとき（設定・OSの切り替え）、起動時に合わせた背景色も、合わせ直す。 */
function applyBackground() {
  const background = nativeTheme.shouldUseDarkColors ? '#0d1117' : '#ffffff';
  win?.setBackgroundColor(background);
  for (const each of tabs) each.contentView?.setBackgroundColor(background);
}

/** サイドバーを使えるか。設定「ファイルツリー」か「目次」の、どちらかがオンのとき（#329）。 */
function sidebarAvailable() {
  return state.settings.showFileTree || state.settings.showOutline;
}

/** サイドバーが、いま画面に出ているか。使えて、開いているとき。 */
function sidebarShown() {
  return sidebarAvailable() && state.sidebarOpen;
}

/** サイドバーが、いま出す表示（'files'・'outline'・null）。選ばれた表示と、設定・ルートの有無から決める（outline.js）。 */
function currentSidebarView() {
  return effectiveSidebarView({
    explicit: state.sidebarView, showFileTree: state.settings.showFileTree, showOutline: state.settings.showOutline, hasRoot: state.tree.root !== null,
  });
}

/** サイドバーを開閉する（#339）。開閉は、覚えない（#373）。設定画面を開いている間は、サイドバーも隠れるが、開閉の状態は変えない。 */
function setSidebarOpen(open) {
  if (!sidebarAvailable()) return;   // 設定「ファイルツリー」「目次」の、どちらも「出さない」のとき、サイドバーは使えない
  if (state.sidebarOpen === Boolean(open)) return;
  state.sidebarOpen = Boolean(open);
  layout();
  push();
}

/** サイドバーの表示（ファイル・目次）を、選ぶ（#329）。使えない表示は、選べない。 */
function setSidebarView(view) {
  if ((view !== 'files' || !state.settings.showFileTree) && (view !== 'outline' || !state.settings.showOutline)) return;
  state.sidebarView = view;
  push();
}

/** 目次を、サイドバーに出す（メニュー・ショートカット）。目次を出しているときに、もう一度押すと、サイドバーを閉じる。 */
function toggleOutline() {
  if (!state.settings.showOutline) return;
  if (sidebarShown() && currentSidebarView() === 'outline') { setSidebarOpen(false); return; }
  state.sidebarView = 'outline';
  state.sidebarOpen = true;
  layout();
  push();
}

/** ルート（サイドバーのモード）を決める。決めたら、サイドバーを開く（#373）。 */
function enterRoot(root, kind) {
  // version: 同じ設定ファイルを開き直したとき、画面が、一覧を読み直すための印（章を書き換えた後でも、古い一覧が残らない）
  state.tree = { root, kind, version: (state.tree.version ?? 0) + 1 };
  state.sidebarOpen = true;
  state.sidebarView = null;   // 自動に戻す（ルートを開いたら「ファイル」を出す。#329）
  layout();
  push();
}

/** `file`が、いまのルートの中か。フォルダモードは、フォルダの中。プロジェクトモードは、章か設定ファイル自身。 */
function isInsideRoot(file) {
  if (state.tree.kind === 'project') return isInsideProject(project, file);
  return isInsideDirectory(state.tree.root, path.dirname(file));
}

/** ルートを手放し、単一ファイルモードへ戻る。サイドバーは閉じる（`Ctrl+B`で、案内つきの空のサイドバーを開ける）。 */
function leaveRoot() {
  if (state.tree.root === null) return;
  project = null;
  state.tree = { root: null, kind: null };
  state.sidebarOpen = false;
  state.sidebarView = null;
  syncProjectWatch();   // プロジェクトの設定ファイルの監視を、やめる
  layout();
  push();
}

function setSettingsOpen(open) {
  state.settingsOpen = Boolean(open);
  layout();
  push();
  // 開いたら、フォーカスを設定画面（ウィンドウ本体）へ移す。文書に残ったままだと、隠れた文書がキーを受けて、
  // Escで閉じられない（実測）。閉じたら、文書へ戻す（スクロール・キー操作が、そのまま使える）。
  if (state.settingsOpen) { win.webContents.focus(); void refreshCacheUsage(); }
  else if (tab.hasDocument) tab.contentView.webContents.focus();
}

// -- 文書内検索（#325） ---------------------------------------------------------
// 検索欄（入力・トグル・件数）は、ツールバーの側（chrome.js）が持つ。ハイライトは、内容のビューのプリロードが、
// 表示中のDOMへ直接行う（生成したHTMLはscript-src 'none'で、ページ自身はスクリプトを持てないため）。
// ここ（メインプロセス）は、両者の間を、状態として仲立ちする。

/** 内容のビューへ送る、検索語一式。 */
function searchPayload(target = tab) {
  return { query: target.search.query, regex: target.search.regex, caseSensitive: target.search.caseSensitive };
}

/**
 * F6で、フォーカスを、ツールバー（ウィンドウ本体のビュー）と、文書（内容のビュー）の間で、行き来させる（#340）。
 * 2つは、別のビューで、Tabでは、行き来できない。キーボードだけで、ツールバーのボタンに届くようにするため。
 * 設定画面・検索欄を開いているときは、ウィンドウ本体のビューの中だけで操作するため、何もしない。
 */
let focusedArea = 'content';

function toggleFocusArea() {
  if (!win || state.settingsOpen) return;
  // 文書にフォーカスがあるときは、ツールバーへ。それ以外（ツールバーなど）は、文書へ
  if (!tab.hasDocument || focusedArea === 'content') {
    focusedArea = 'toolbar';   // プログラムからのfocus()では、'focus'のイベントが来ないことがあるため、ここでも、覚える
    win.webContents.focus();
    // 最初の操作できるボタンへ。文書が無いときは、「開く」
    void win.webContents.executeJavaScript(
      "(document.querySelector('#toolbar button:not(:disabled):not([hidden])') ?? document.getElementById('empty-open'))?.focus()").catch(() => {});
  } else {
    focusedArea = 'content';
    tab.contentView.webContents.focus();
  }
}

function setSearchOpen(open) {
  open = Boolean(open);
  if (open === tab.search.open) return;   // Escが、複数の経路から二重に届いても、無害にする
  tab.search = { ...tab.search, open };
  if (open) {
    // 前回の検索語を覚えていれば、開いたときに、もう一度ハイライトする（ブラウザのCtrl+Fに合わせる）
    if (tab.hasDocument && tab.search.query) tab.contentView.webContents.send('search-run', searchPayload());
  } else {
    tab.search = { ...tab.search, count: 0, current: 0, error: null };
    if (tab.hasDocument) { tab.contentView.webContents.send('search-clear'); tab.contentView.webContents.focus(); }
  }
  push();
}

/**
 * 右クリックの「選択範囲で検索」（#429）。検索欄を開き、選んだ文字を検索語にして、検索する。
 * 選んだ文字は、そのまま探したいため、正規表現はオフにする。`queryRevision`を進めて、すでに開いている検索欄の入力も、そろえさせる。
 */
function searchForSelection(origin, term) {
  if (origin !== tab || !origin.hasDocument) return;
  setSearchOpen(true);
  tab.search = { ...tab.search, queryRevision: (tab.search.queryRevision ?? 0) + 1 };
  setSearchQuery({ query: term, regex: false, caseSensitive: tab.search.caseSensitive });
}

/** 検索語・正規表現/大文字小文字の切り替え。入力のたびに呼ばれる。 */
function setSearchQuery({ query, regex, caseSensitive }) {
  tab.search = { ...tab.search, query: String(query ?? ''), regex: Boolean(regex), caseSensitive: Boolean(caseSensitive) };
  if (tab.hasDocument) tab.contentView.webContents.send('search-run', searchPayload());
  else tab.search = { ...tab.search, count: 0, current: 0, error: null };
  push();
}

function moveSearch(delta) {
  if (tab.hasDocument && tab.search.count > 0) tab.contentView.webContents.send('search-move', delta);
}

/** 内容のビューから届いた、検索結果（件数・現在位置・正規表現エラー）。 */
function onSearchResult(origin, { count, current, error }) {
  if (!origin) return;
  origin.search = { ...origin.search, count, current, error: error ?? null };
  if (origin === tab) push();
}

// -- ウィンドウの大きさ・位置の記憶（#192） ------------------------------------------

const DEFAULT_BOUNDS = { width: 1000, height: 800 };

/** 位置が、どれかの画面に、十分に見える（タイトルバーをつかめる）か。外付けの画面を外したあとの、画面外への復元を防ぐ。 */
function isVisibleOnScreen(bounds) {
  return screen.getAllDisplays().some(({ workArea }) => {
    const overlapX = Math.min(bounds.x + bounds.width, workArea.x + workArea.width) - Math.max(bounds.x, workArea.x);
    const overlapY = Math.min(bounds.y + bounds.height, workArea.y + workArea.height) - Math.max(bounds.y, workArea.y);
    return overlapX >= 100 && overlapY >= 50;
  });
}

/** 前回の大きさ・位置。位置が、今の画面に収まらないときは、大きさだけを使う（位置は、OSに任せる）。 */
function restoredWindow() {
  const saved = state.settings.window;
  if (!saved) return { bounds: { ...DEFAULT_BOUNDS }, maximized: false };
  const bounds = { width: saved.width, height: saved.height };
  if (saved.x !== undefined && isVisibleOnScreen({ x: saved.x, y: saved.y, width: saved.width, height: saved.height })) {
    bounds.x = saved.x;
    bounds.y = saved.y;
  }
  return { bounds, maximized: saved.maximized };
}

let windowSaveTimer = null;

/** 移動・サイズ変更は、続けて何度も届くため、落ち着いてから、1回だけ保存する。 */
function scheduleWindowSave() {
  clearTimeout(windowSaveTimer);
  windowSaveTimer = setTimeout(saveWindowNow, 400);
}

function saveWindowNow() {
  clearTimeout(windowSaveTimer);
  if (!win || win.isDestroyed() || win.isMinimized()) return;
  // 最大化中でも、元の大きさ・位置を保存する（戻したときに、その大きさになる）
  const { x, y, width, height } = win.getNormalBounds();
  const next = { x, y, width, height, maximized: win.isMaximized() };
  const current = state.settings.window;
  if (current && Object.keys(next).every((key) => current[key] === next[key])) return;
  state.settings = normalizeSettings({ ...state.settings, window: next });
  saveSettings(settingsFile, state.settings);
}
/** 利用者が、ファイルを開く・再読み込みをしたときは、設定画面を閉じて、文書を見せる（自動更新では、閉じない）。 */
function leaveSettings() {
  if (state.settingsOpen) setSettingsOpen(false);
}

/** 行番号の表示（#328）の、オン・オフを、内容のビューへ伝える。オンのときだけ、プリロードが、乗せたブロックの行を送ってくる。 */
/** 見出しのリンク（#337）・コードのコピーボタン（#336）・コードブロックの枠線（#511）の、オン・オフを、内容のビューへ伝える。表示・操作は、プリロードが行う。 */
function sendContentFeatures(target) {
  if (!target.contentView || target.contentView.webContents.isDestroyed()) return;
  target.contentView.webContents.send('content-features', {
    headingAnchor: state.settings.showHeadingAnchor,
    codeCopy: state.settings.showCodeCopy,
    codeBorder: state.settings.showCodeBorder,   // コードブロックの枠線（#511）
  });
}

/** 内容のビューの文（コードの「コピー」・図の拡大表示など）の言語を、伝える（#708）。 */
function sendContentLanguage(target) {
  if (target.contentView && !target.contentView.webContents.isDestroyed()) target.contentView.webContents.send('content-language', state.language);
}

function sendLineIndicator(target) {
  if (target.contentView && !target.contentView.webContents.isDestroyed()) target.contentView.webContents.send('line-indicator', state.settings.showLineNumber);
}

/** 行番号を消す。文書を表示し直したとき（自動更新を含む）と、表示をオフにしたとき。行が、ずれているかもしれないため。 */
function resetLine(target) {
  if (target.line === null) return;
  target.line = null;
  if (target === tab) push();
}

/** 設定を1つ変えて、すぐに反映し、保存する。想定外のキー・値は、無視する。 */
function changeSetting(key, value) {
  if (!EDITABLE.includes(key)) return;   // ウィンドウの状態などは、画面から変えさせない
  const next = normalizeSettings({ ...state.settings, [key]: value });
  // 正規化で値が変わった（想定外の値だった）ときは、受け付けない。lintは、オブジェクトで、正規化のたびに新しくなるため、
  // 「オブジェクトであること」だけを確かめる（名前・値の検証は、正規化がする）
  const accepted = key === 'lint' ? (value !== null && typeof value === 'object' && !Array.isArray(value)) : next[key] === value;
  if (!accepted) return;
  state.settings = next;
  applySettingEffect(key);
  saveSettings(settingsFile, state.settings);
  layout();
  push();
}

/**
 * 画面の言語を決めて、反映する（#708）。設定の「言語」が`system`のときは、OSの表示言語（`app.getLocale()`）に合わせる。
 * 日本語以外は、英語にする（対応は、日本語と英語だけ）。メニュー・設定の行・内容のビュー・ワーカーの文を、新しい言語にそろえる。
 * `reopen`: 開いている文書を、変換し直す（ワーカーの警告・エラーの文も、新しい言語で出すため）。起動時は、まだ文書が無い。
 */
function applyLanguage({ reopen = true } = {}) {
  const chosen = state.settings.language;
  setLanguage(chosen === 'system' ? app.getLocale() : chosen);
  state.language = language();
  state.features = featureRows();
  state.lints = lintRows();
  if (!reopen) return;   // 起動時は、まだ、タブもメニューも無い（このあと、作られる）
  Menu.setApplicationMenu(buildMenu());
  for (const each of tabs) sendContentLanguage(each);
  win?.setTitle(tab.file ? `${path.basename(tab.file)} - ${APP_TITLE}` : APP_TITLE);
  if (state.tree.kind === 'project') void refreshProject();   // 章の一覧に、言語ごとの文字（「（表）」など）が入っているため、作り直す
  for (const each of tabs) if (each.file) openFile(each.file, {}, each);
}

/** 変えた項目を、画面と動作に反映する。`state.settings`は、変えた後の値。 */
function applySettingEffect(key) {
  const next = state.settings;
  if (key === 'theme') applyTheme();
  if (key === 'language') applyLanguage();
  if (key === 'autoReload') {
    state.autoReload = next.autoReload;
    syncAutoReload();
    const item = Menu.getApplicationMenu()?.getMenuItemById('auto-reload');
    if (item) item.checked = state.autoReload;
  }
  // 開いているCSVを、表示し直す（#220。スクロール位置は、保たれる）
  if (key === 'csvHeader') for (const each of tabs) if (each.isCsv && each.file) openFile(each.file, {}, each);
  if (key === 'showLineNumber') for (const each of tabs) { resetLine(each); sendLineIndicator(each); }
  if (key === 'showHeadingAnchor' || key === 'showCodeCopy' || key === 'showCodeBorder') for (const each of tabs) sendContentFeatures(each);
  if (key === 'showFileTree' && !next.showFileTree) { project = null; state.tree = { root: null, kind: null }; state.sidebarOpen = state.sidebarOpen && next.showOutline; syncProjectWatch(); }   // 「出さない」にしたら、開いていたフォルダも、手放す（目次が使えれば、サイドバーは、そのまま）
  if (key === 'showOutline' && !next.showOutline && !next.showFileTree) state.sidebarOpen = false;   // 使える表示が、なくなる
  if (key === 'enableTabs' && !next.enableTabs) closeOtherTabs();   // 「使わない」にしたら、いま見ているタブだけを残す
}

/** 設定を初期の状態に戻す（#259）。元には戻せないため、確認する。キャッシュは、設定ではないため、消さない。 */
async function resetAllSettings() {
  const answer = await dialog.showMessageBox(win, {
    type: 'question',
    message: tr('設定を初期の状態に戻します。よろしいですか。', 'Reset the settings to their initial state?'),
    detail: tr('設定画面で決めた項目が、すべて既定値になります。「複数のタブ」は「使わない」になるため、ほかのタブは閉じます。\n'
      + 'ウィンドウの大きさ・位置、最近開いたファイル、キャッシュは、そのままです。',
      'Every item set on the settings screen returns to its default. "Multiple tabs" becomes "Do not use", so the other tabs are closed.\n'
      + 'The window size and position, recent files and the cache are left as they are.'),
    buttons: [tr('キャンセル', 'Cancel'), tr('初期設定に戻す', 'Reset to defaults')],
    defaultId: 0,
    cancelId: 0,
  });
  if (answer.response !== 1) return;
  const before = state.settings;
  state.settings = resetSettings(before);
  for (const key of EDITABLE) {
    if (JSON.stringify(before[key]) !== JSON.stringify(state.settings[key])) applySettingEffect(key);
  }
  saveSettings(settingsFile, state.settings);
  layout();
  push();
}

function push() {
  syncTreePoller();   // 設定・ルートが変わったら、ファイルツリーの自動更新を、動かす・止める（#549）
  const menu = Menu.getApplicationMenu();
  const backItem = menu?.getMenuItemById('go-back');
  if (backItem) backItem.enabled = tab.canGoBack;
  const forwardItem = menu?.getMenuItemById('go-forward');
  if (forwardItem) forwardItem.enabled = tab.canGoForward;
  // 「表示」メニューの、CSVの見出し行の項目は、.csvを開いているときだけ、有効にする
  const csvItem = menu?.getMenuItemById('csv-header');
  if (csvItem) { csvItem.enabled = tab.isCsv; csvItem.checked = state.settings.csvHeader; }
  // 印刷は、内容のビューが見えているとき（文書があり、設定画面を開いていないとき）だけ使える（#333）
  const printItem = menu?.getMenuItemById('print');
  if (printItem) printItem.enabled = Boolean(tab.hasDocument && !state.settingsOpen);
  const exportItem = menu?.getMenuItemById('export-github');
  if (exportItem) exportItem.enabled = githubExport.isExportable(tab.file);
  // ファイルツリーの入口は、設定「ファイルツリー」がオンのときだけ出す（#339）
  for (const [id, visible] of [['open-folder', state.settings.showFileTree], ['toggle-sidebar', sidebarAvailable()], ['toggle-outline', state.settings.showOutline]]) {
    const item = menu?.getMenuItemById(id);
    if (item) item.visible = visible;
  }
  // タブの操作は、設定「複数のタブ」がオンのときだけ使える（#332）
  for (const [id, enabled] of [['new-tab', true], ['close-tab', tabs.length > 1], ['next-tab', tabs.length > 1], ['previous-tab', tabs.length > 1]]) {
    const item = menu?.getMenuItemById(id);
    if (item) item.enabled = state.settings.enableTabs && enabled;
  }
  if (win && !win.isDestroyed()) {
    const tabList = tabs.map((each) => ({ ...each.summary(), active: each === tab }));
    // sidebarView（実際に出す表示。#329）は、選ばれた表示を、設定・ルートの有無で補正した値で、上書きして送る
    win.webContents.send('state', { ...state, ...tab.snapshot(), tabs: tabList, sidebarView: currentSidebarView() });
  }
}

// -- ワーカーと変換 -------------------------------------------------------------

function appDirectory() {
  return app.isPackaged ? path.dirname(process.execPath) : path.resolve(__dirname, '..');
}

/** VS Codeの拡張が、このObunzuを見つけられるように、場所を記録する。開発中の起動では、書かない（配布版を指し示したままにする）。 */
function recordLocation() {
  if (!app.isPackaged || !isObunzuDirectory(appDirectory())) return;
  try {
    writeLocation(appDirectory(), app.getVersion());
  } catch {
    /* 書けなくても、閲覧には影響しない。拡張は、フォルダの指定を案内する */
  }
}

async function installVsCodeExtension() {
  if (state.vscode.installing) return;   // 設定画面とメニューの両方から呼べるため、重ねて実行しない
  state.vscode = { ...state.vscode, installing: true };
  push();
  const result = await installExtension(appDirectory());
  state.vscode = { ...state.vscode, installing: false };
  push();
  await dialog.showMessageBox(win,{ type: result.ok ? 'info' : 'warning', message: result.message, detail: result.detail, buttons: ['OK'] });
}

/** SysMLの図を`mermaid`にした、GitHub向けのMarkdownを書き出す（#704）。原稿は変えない。 */
async function exportForGithub(file) {
  if (!githubExport.isExportable(file)) return;
  const picked = await dialog.showSaveDialog(win, githubExport.saveDialogOptions(file));
  if (picked.canceled || !picked.filePath) return;
  let shown;
  try {
    const client = await getWorker();
    shown = githubExport.resultMessage(await client.exportGithub(file, picked.filePath));
  } catch (error) {
    shown = { ok: false, message: tr('書き出せませんでした。', 'Export failed.'), detail: error.message };
  }
  await dialog.showMessageBox(win, { type: shown.ok && !shown.warned ? 'info' : 'warning', message: shown.message, detail: shown.detail, buttons: ['OK'] });
}

/** ワーカーを、先に起動しておく。Pythonが見つからないときは、診断に出す（ウィンドウは、開いたままにする）。 */
function startWorker() {
  getWorker()
    .then((client) => client.warmUp())
    .then(() => trace('worker-ready'))
    .catch((error) => {
      tab.diagnostics = summarize([{ severity: 'error', message: error.message }]);
      tab.status = tr('Pythonのワーカーを起動できません', 'Cannot start the Python worker');
      push();
    });
}

async function getWorker() {
  if (!worker) {
    // 見つからない場合は、キャッシュせず、次の依頼でも、探し直す（環境変数を直した後に、再試行できるように）
    const launch = resolveWorkerLaunch(appDirectory());
    // Mermaid・Vega・Vega-Lite・WaveDrom・Bytefieldは、Pythonのplaywrightではなく、こちら（ElectronのChromium）で描画する（#207）
    launch.env = { ...launch.env, TEXT_COMPOSITOR_MERMAID_HOST: '1' };
    worker = new WorkerClient(launch, {
      services: {
        render_mermaid: (payload) => mermaidHost.render(payload),
        render_vega: (payload) => vegaHost.render(payload),
        render_wavedrom: (payload) => wavedromHost.render(payload),
        render_bytefield: (payload) => bytefieldHost.render(payload),
      },
      // 原稿・参照ファイル・設定ファイルの変更の検知は、ワーカーが行う（#284）。変換し直した結果と変更は、通知で届く
      onEvent: onWorkerEvent,
      onReady: resyncWorker,
      onExit: reviveWorker,
    });
  }
  return worker;
}

let lastRevive = 0;

/**
 * ワーカーが、終了を頼んでいないのに終わった（クラッシュなど）。次の依頼を待たずに、起動し直す。待つと、その間は、
 * 原稿の変更の検知が止まるため（#284）。起動し直すと、`resyncWorker`が、自動更新の設定と、開いているタブを戻す。
 * 起動の直後に落ち続けても、嵐にならないよう、5秒以内の2回目は、しない（次の依頼で、起動し直す）。
 */
function reviveWorker() {
  if (quitting || Date.now() - lastRevive < 5000) return;
  lastRevive = Date.now();
  getWorker().then((client) => client.warmUp()).catch(() => {});
}

/** ワーカーに開かせる文書の識別子。タブの番号。 */
const docId = (target) => String(target.id);

/**
 * ワーカーが準備できた。ワーカーは、起動し直すと、文書も自動更新の設定も忘れるため、送り直す。
 * 起動し直した場合は、開いているタブを、開き直す（監視を戻すため。変換が1回走る）。
 */
async function resyncWorker({ restarted }) {
  await worker.setAutoReload(state.autoReload);
  await worker.watch('project', projectWatchFiles());
  if (restarted) for (const each of tabs) if (each.file && !each.closed) openFile(each.file, {}, each);
}

function projectWatchFiles() {
  return state.tree.kind === 'project' ? [state.tree.root] : [];
}

/** プロジェクトの設定ファイルの監視を、いまのルートに合わせる（プロジェクトモードの間だけ監視する。#373）。 */
function syncProjectWatch() {
  getWorker().then((client) => client.watch('project', projectWatchFiles())).catch(() => {});
}

/** 自動更新の設定を、ワーカーへ送る。 */
function syncAutoReload() {
  getWorker().then((client) => client.setAutoReload(state.autoReload)).catch(() => {});
}

/**
 * 起動引数から、開くファイルを探す。開発時（`electron <アプリのフォルダ> <ファイル>`）は、引数に、アプリのフォルダも
 * 入るため、外す。拡張子では絞らない（#196）ため、外さないと、アプリのフォルダを、ファイルとして開こうとしてしまう。
 */
function targetFromArgv(argv, cwd) {
  const appPath = path.resolve(app.getAppPath());
  const args = argv.slice(1).filter((arg) => !arg || arg.startsWith('-') || path.resolve(cwd, arg) !== appPath);
  return fileFromArgv(args, { cwd });
}
/**
 * ファイルを開く。変換中に、同じタブへ次の依頼が来たときは、ワーカーが、最後の依頼だけを処理する（古い依頼は`superseded`）。
 * 開く先は、指定がなければ、いま見ているタブ。
 */
function openFile(file, { targetScrollY = null, historyNav = null, fragment = null, notices = [] } = {}, target = tab) {
  const full = path.resolve(file);
  const check = checkOpenTarget(full);
  if (!check.ok) {
    target.diagnostics = summarize([{ severity: 'error', message: check.message }]);
    push();
    return;
  }
  // ルートの外のファイルを開いたら、単一ファイルモードへ戻る（#373）。ルートの中なら、モードを保つ（サイドバーの
  // クリック・相対リンク）。開けない対象（上のcheck）では、モードを変えない。
  if (state.tree.root !== null && !isInsideRoot(full)) leaveRoot();
  // 履歴の戻る・進む移動では、ファイルを開くダイアログの初期フォルダ（lastDirectory）を書き換えない（#342レビュー指摘）
  if (!historyNav) {
    rememberDirectory(path.dirname(full));
    rememberRecentFile(full);
  }
  void renderOnce(target, full, targetScrollY, historyNav, fragment, notices);
}

/** 開いたファイルのフォルダを覚える（ファイルを開くダイアログの、最初の場所）。変わったときだけ保存する。 */
function rememberDirectory(directory) {
  if (state.settings.lastDirectory === directory) return;
  state.settings = normalizeSettings({ ...state.settings, lastDirectory: directory });
  saveSettings(settingsFile, state.settings);
}

/** 一覧（settings.recentFiles）を替えて保存し、「最近開いたファイル」のメニューを作り直す（#331）。 */
function updateRecentFiles(list) {
  state.settings = normalizeSettings({ ...state.settings, recentFiles: list });
  saveSettings(settingsFile, state.settings);
  Menu.setApplicationMenu(buildMenu());
  push();   // 作り直したメニューの、有効・無効の状態を戻す
}

/** 開いたファイルを、「最近開いたファイル」の先頭に覚える。先頭のままなら、何もしない。 */
function rememberRecentFile(file) {
  const current = state.settings.recentFiles;
  const next = addRecentFile(current, file);
  if (next.length === current.length && next.every((each, i) => each === current[i])) return;
  updateRecentFiles(next);
}

/**
 * 「最近開いたファイル」から開く。ファイルが無くなっていたら、案内を出して、一覧から除く。
 * メニューを作るときには存在を確認しない（ネットワーク上のパスで、メニューの表示が止まるのを避ける）。
 */
function openRecentFile(file) {
  if (fs.existsSync(file)) {
    openTarget(file);
    return;
  }
  updateRecentFiles(removeRecentFile(state.settings.recentFiles, file));
  void dialog.showMessageBox(win, {
    type: 'warning',
    message: tr('ファイルが見つかりません。', 'File not found.'),
    detail: tr(`${file}\n\n移動または削除された可能性があります。「最近開いたファイル」から除きました。`, `${file}\n\nIt may have been moved or deleted. It was removed from "Recent files".`),
    buttons: ['OK'],
  });
}

/** 「ファイル」メニューの、「最近開いたファイル」の項目（#331）。一覧が空のときは、押せない「（なし）」だけを出す。 */
function recentFilesMenuItem() {
  const files = state.settings.recentFiles;
  const submenu = files.length === 0
    ? [{ label: tr('（なし）', '(none)'), enabled: false }]
    : [
      ...files.map((file) => ({ label: recentLabel(file), click: () => openRecentFile(file) })),
      { type: 'separator' },
      { label: tr('一覧を消去', 'Clear list'), click: () => updateRecentFiles([]) },
    ];
  return { id: 'recent-files', label: tr('最近開いたファイル', 'Recent files'), submenu };
}

/**
 * 表示中の文書を、システムの印刷ダイアログへ渡す（#333）。「PDFとして保存」は、OS標準の仮想プリンターに任せる。
 * ダーク配色のまま印刷すると、黒背景・白文字で出てしまう。紙に出すものなので、印刷の間だけ、内容のビューを
 * ライト配色にする（nativeThemeを切り替えると、ウィンドウ全体がちらつくため、このビューだけに限る）。
 */
function printDocument() {
  if (!tab.hasDocument || state.settingsOpen || !tab.contentView || printing) return;
  const contents = tab.contentView.webContents;
  printing = true;
  const finish = () => {
    printing = false;
    try { if (contents.debugger.isAttached()) contents.debugger.detach(); } catch { /* ビューが破棄済み */ }
  };
  const start = async () => {
    try {
      contents.debugger.attach('1.3');
      await contents.debugger.sendCommand('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] });
    } catch {
      // 配色を切り替えられなくても、印刷自体は続ける（ダークのまま出るだけ）
    }
    contents.print({ silent: false, printBackground: false }, finish);
  };
  void start();
}

let printing = false;   // 印刷ダイアログを開いている間は、二重に開かない

function reload() {
  leaveSettings();
  if (tab.file) openFile(tab.file);
}

/** どのタブも、変換が終わるまで待つ（変換中に、変換の材料を消さないため）。 */
function whenIdle() {
  return Promise.all(tabs.map((each) => each.whenIdle()));
}

async function renderOnce(target, file, targetScrollY = null, historyNav = null, fragment = null, notices = []) {
  target.file = file;
  target.beginOpen();
  target.status = '';
  // 原稿の監視は、ワーカーが、`open`の変換の前から始める。変換中の保存も取りこぼさない（#424）。
  push();
  try {
    await renderOpened(target, file, targetScrollY, historyNav, fragment, notices);
  } finally {
    target.endOpen();
    push();
  }
}

async function renderOpened(target, file, targetScrollY, historyNav, fragment, notices) {
  let result;
  let fellBack = false;
  try {
    const client = await getWorker();
    // 既定では、HTMLと図のキャッシュを、アプリの領域に置く（原稿のフォルダには、何も書かない。#258）
    const location = workLocation(state.settings.workLocation, file, { root: workRoot });
    fellBack = location.fellBack;
    // plugins.structurizrは、text-compositor本体では既定false（内部で使うstructurizr-cliが重いため、#212）。
    // Obunzuは、Mermaid/PlantUML/D2と同じく常に有効にする（#290。同梱すれば追加取得なし、無くてもPlantUML/D2と同じ
    // ライブ取得にフォールバックするだけで、CLIのconfig.yamlのような「意図しない重い取得」への配慮は要らない）。
    // plugins.sysmlも、同じ理由で常に有効にする（本体の既定はfalse。#687）。
    // ワーカーは、全タブで1つ。変換は、1件ずつ順に処理される（#332）。
    result = await client.open({
      doc: docId(target), path: file, csv_header: state.settings.csvHeader, allow_external_images: state.settings.allowExternalImages,
      lint: state.settings.lint,   // 原稿の警告のON/OFF（{名前: 真偽値}。#271）。変換のたびに渡すので、変えたら、次の変換から効く
      plugins: { structurizr: true, sysml: true }, ...location.params,
    });
  } catch (error) {
    if (error.code === 'superseded') return;   // 同じタブへの、より新しい依頼に置き換えられた。結果は、そちらが持ってくる
    if (error instanceof PythonNotFoundError) worker = null;
    // 想定外の例外でも、アプリを落とさず、原因を診断として見せる
    result = { ok: false, html: null, timings_ms: {}, diagnostics: [{ severity: 'error', message: error.message }] };
  }

  if (fellBack) {
    // 設定は「原稿の隣」でも、書き込めない場所の原稿は、開けないより、開けるほうがよい。切り替えたことを知らせる
    result.diagnostics = [...(result.diagnostics ?? []), { severity: 'warning', message: tr('原稿のフォルダに書き込めないため、変換したファイルを、アプリの領域に保存しました（設定は「原稿の隣」）', 'The manuscript folder is not writable, so the converted files were saved in the app area (the setting is "Beside the manuscript")'), file }];
  }
  await applyResult(target, file, result, { targetScrollY, historyNav, fragment, notices });
}

/**
 * ワーカーが返した変換の結果（`open`の応答、または、変更を検知して変換し直した`rendered`の通知）を、タブに反映する。
 * タブごとに、順番に処理する（表示の読み込みが終わる前に、次の結果で、表示を差し替えないため）。
 */
function applyResult(target, file, result, context) {
  const run = target.applying.then(() => applyResultNow(target, file, result, context));
  target.applying = run.catch(() => {});
  return run;
}

async function applyResultNow(target, file, result, { targetScrollY = null, historyNav = null, fragment = null, notices = [] }) {
  // 開く前に分かった注意（章の一覧の誤りなど。#373）は、変換の診断の前に並べる
  target.diagnostics = summarize([...notices, ...result.diagnostics]);
  if (target.closed) return;   // 変換の途中で、タブが閉じられた
  // 同じ文書の再読み込みか。前の結果の反映が済んでから決める（重なった依頼で、前の結果が表示を替えることがあるため）
  const sameDocument = target.shown?.md === file;
  if (result.ok && result.html) {
    await showHtml(target, file, result.html, sameDocument, result.dependencies, targetScrollY, fragment);
    // 変換に成功して表示できた段階で、履歴の位置を更新する（#342レビュー指摘）。
    // 失敗したときはインデックスを動かさないため、ロールバックや永続的な食い違いが起きない。
    if (historyNav === 'back') {
      target.history.back();
    } else if (historyNav === 'forward') {
      target.history.forward();
    } else {
      target.history.push(file);
    }
    const total = result.timings_ms.total;
    // 警告の件数は、帯に出るため、状態の表示には、入れない（同じ内容を2か所に出さない）
    target.status = `${clock()} ${total !== undefined ? tr(`更新 ${Math.round(total)} ms`, `Updated ${Math.round(total)} ms`) : tr('更新済み', 'Updated')}`;
    if (target === tab) win?.setTitle(`${path.basename(file)} - ${APP_TITLE}`);
    trace('content-shown');
  } else {
    // 失敗しても、直前に成功した表示を残す。ファイル名も、表示中の文書に戻す。
    target.file = target.shown ? target.shown.md : file;
    target.status = target.shown ? tr('変換に失敗しました。前回の成功した表示を残しています', 'Conversion failed. The last successful view is kept') : tr('変換に失敗しました', 'Conversion failed');
  }
  push();
}

/**
 * ワーカーからの通知（#284）。`rendered`は、開いている文書の原稿・参照ファイルの保存を検知して、ワーカーが変換し直した結果。
 * `changed`は、監視を頼んだファイル（プロジェクトの設定ファイル）の保存。どちらも、自動更新が入っている間だけ届く。
 */
function onWorkerEvent(message) {
  if (message.event === 'changed') {
    trace(`changed ${message.name}`);
    if (message.name === 'project' && state.tree.kind === 'project') void refreshProject();
    return;
  }
  if (message.event !== 'rendered') return;
  const target = tabs.find((each) => docId(each) === message.doc);
  // 閉じたタブ・別のファイルに切り替わったタブの通知は、捨てる（ワーカーは、実行中の変換を取り消せない）。
  // 開く依頼が処理中のタブも、捨てる（その応答が、より新しい結果を持ってくる）。
  if (!target || target.closed || target.file !== message.path || target.inFlight) return;
  trace('rendered');
  void applyResult(target, target.file, {
    ok: message.ok === true,
    html: message.html ?? null,
    diagnostics: message.diagnostics ?? [],
    timings_ms: message.timings_ms ?? {},
    dependencies: message.dependencies ?? [],
  }, {});
}

/** .csvの1行目を、見出し行にするか（#220）。設定として覚える。 */
function setCsvHeader(value) {
  changeSetting('csvHeader', Boolean(value));
}

function setAutoReload(value) {
  changeSetting('autoReload', Boolean(value));   // 設定として保存し、次の起動でも保つ
}

function clock() {
  const now = new Date();
  return [now.getHours(), now.getMinutes(), now.getSeconds()].map((n) => String(n).padStart(2, '0')).join(':');
}

/** HTMLを表示する。同じ文書の再読み込みは、`reload`で、スクロール位置を保つ。別の文書は、先頭から表示する。 */
async function showHtml(target, md, html, sameDocument, dependencies = [], targetScrollY = null, fragment = null) {
  const contents = target.contentView.webContents;
  if (!sameDocument && speechTab === target) stopSpeech();
  const loaded = new Promise((resolve) => {
    const done = () => { contents.removeListener('did-finish-load', done); contents.removeListener('did-fail-load', done); resolve(); };
    contents.once('did-finish-load', done);
    contents.once('did-fail-load', done);
  });
  if (sameDocument && target.shown?.html === html) contents.reloadIgnoringCache();
  else contents.loadFile(html).catch(() => {});
  await loaded;
  if (targetScrollY !== null && targetScrollY > 0) {
    contents.executeJavaScript(`window.scrollTo(0, ${targetScrollY}); requestAnimationFrame(() => window.scrollTo(0, ${targetScrollY}));`).catch(() => {});
  }
  // `other.md#見出し`のリンクで開いたときは、その見出しへ（#361）
  if (fragment) {
    contents.executeJavaScript(`document.getElementById(${JSON.stringify(fragment)})?.scrollIntoView()`).catch(() => {});
  }
  target.shown = { md, html, deps: dependencies };
  if (!target.hasDocument) { target.hasDocument = true; layout(); }
  // 表示し直すたび（自動更新を含む）、内容のビューは、プリロードから作り直される。検索語が残っていれば、
  // 新しいDOMへ、もう一度ハイライトを掛け直す（ハイライトは、内容のビュー側の状態のため、こちらでは持ち越せない）。
  if (target.search.open && target.search.query) contents.send('search-run', searchPayload(target));
  // 検索欄に入力中は、フォーカスを奪わない（自動更新中でも、続けて打てるように）。見ていないタブも、奪わない
  if (target === tab && !state.settingsOpen && !target.search.open) contents.focus();
}

// -- ナビゲーション・ズーム -------------------------------------------------------

/**
 * 戻る・進むナビゲーションを行う（#330）。
 * 到達可能性チェックはopenFileに任せ、ここではガードとキューイングのみを同期的に行う（#342レビュー指摘）。
 */
function navigateHistory(direction) {
  leaveSettings();
  if (tab.inFlight || tab.busy) return;
  const target = direction === 'back' ? tab.history.peekBack() : tab.history.peekForward();
  if (!target) return;
  openFile(target.file, { targetScrollY: target.scrollY, historyNav: direction });
}

function goBack() {
  navigateHistory('back');
}

function goForward() {
  navigateHistory('forward');
}

/** リンク・ドロップ（`origin`のタブの内容のビューから）。Markdownなどは、そのタブで開く。 */
function handleNavigation(url, origin = tab) {
  const target = classifyNavigation(url);
  if (target.type === 'external') shell.openExternal(target.url);
  else if (target.type === 'open') openFile(target.path, {}, origin);
}

/** 文書内の相対リンクを、原稿のフォルダを基準に開く（#361）。 */
function handleRelativeLink(href, origin = tab) {
  const target = origin.file ? resolveRelativeLink(href, origin.file) : null;
  if (target) openFile(target.path, { fragment: target.fragment }, origin);
}

function zoomBy(delta) {
  zoomLevel = Math.min(5, Math.max(-3, zoomLevel + delta * 0.5));
  for (const each of tabs) each.contentView?.webContents.setZoomLevel(zoomLevel);
  state.zoomPercent = Math.round(Math.pow(1.2, zoomLevel) * 100);
  push();
}

function zoomReset() {
  zoomLevel = 0;
  for (const each of tabs) each.contentView?.webContents.setZoomLevel(0);
  state.zoomPercent = 100;
  push();
}

/** ファイルを開くダイアログ。選んだファイルを返す（キャンセルは、null）。 */
async function chooseFileToOpen() {
  leaveSettings();
  const result = await dialog.showOpenDialog(win, {
    title: tr('ファイルを開く', 'Open file'),
    defaultPath: openDialogDirectory(state.settings, app.getPath('documents')),   // 'os'のときは、undefined（OSにゆだねる）
    properties: ['openFile'],
    filters: openDialogFilters(),
  });
  return !result.canceled && result.filePaths[0] ? result.filePaths[0] : null;
}

async function openWithDialog() {
  const file = await chooseFileToOpen();
  if (file) openTarget(file);
}

/** 「フォルダを開く」（#339）。選んだフォルダを、サイドバーのファイルツリーのルートにして、サイドバーを開く。キャンセルしたときは、変えない。 */
async function openFolder() {
  if (!state.settings.showFileTree) return;
  leaveSettings();
  const result = await dialog.showOpenDialog(win, {
    title: tr('フォルダを開く', 'Open folder'),
    defaultPath: state.tree.root ?? openDialogDirectory(state.settings, app.getPath('documents')),
    properties: ['openDirectory'],
  });
  if (result.canceled || !result.filePaths[0]) return;
  enterRoot(result.filePaths[0], 'folder');
}

/** ファイルツリーが読んでよいフォルダか。ルートの中（ルート自身を含む）だけ。画面からの依頼で、無関係な場所を、一覧させない。 */
function isInsideTreeRoot(directory) {
  return state.settings.showFileTree && state.tree.kind === 'folder' && isInsideDirectory(state.tree.root, directory);
}

// -- ファイルツリーの自動更新（#549） -------------------------------------------------
// 画面が、展開中のフォルダの一覧を知らせてくる（`tree-watch`）。ここで、その更新時刻を一定の間隔で確かめ、変わったフォルダを、
// 画面へ知らせる（`tree-changed`）。画面は、そのフォルダだけを読み直す。方式の理由は、`directory-poller.js`。
// 確認を動かすのは、設定「ファイルツリーの自動更新」がオンで、フォルダモードのときだけ（章の一覧は、設定ファイルの監視が更新する）。
// 一覧を読むたびに基準を控えるのは、設定がオフの間も続ける。オンに戻したとき、オフの間の変更も、最初の確認で見つかる。
const TREE_POLL_INTERVAL_MS = 1000;
const TREE_WATCH_LIMIT = 500;   // 画面からの一覧の上限（異常な数を、受け付けない）
const treePoller = new DirectoryPoller();
let polledTreeRoot = null;

function treePollWanted() {
  return state.settings.treeAutoRefresh && state.settings.showFileTree && state.tree.kind === 'folder' && state.tree.root !== null;
}

/** いまの設定・ルートに合わせて、確認を、動かす・止める。状態が変わるたび（`push`）に呼ぶ。 */
function syncTreePoller() {
  const root = state.tree.kind === 'folder' ? state.tree.root : null;
  if (root !== polledTreeRoot) { polledTreeRoot = root; treePoller.setWatched([]); }   // ルートが替わったら、前のルートの対象を捨てる
  if (treePollWanted()) {
    if (!treePoller.running) treePoller.start(TREE_POLL_INTERVAL_MS, notifyTreeChanged);
  } else {
    treePoller.stop();
  }
}

function notifyTreeChanged(directories) {
  if (win && !win.isDestroyed()) win.webContents.send('tree-changed', directories);
}

/**
 * ファイルを開く入口（ダイアログ・ドロップ・コマンドライン引数）。設定ファイルの名前なら、プロジェクトモードで開く（#373）。
 * サイドバーの項目のクリック・相対リンクは、ここを通さない（クリックで、モードを変えないため）。
 */
function openTarget(file) {
  if (state.settings.showFileTree && isProjectConfigFile(file)) void openProject(path.resolve(file));
  else openFile(file);
}

/**
 * 設定ファイルを、プロジェクトとして開く（#373）。章の一覧を、ワーカーに1回だけ問い合わせ、サイドバーに出す。
 * 本文には、設定ファイルのソースを出す。一覧を作れなかった（設定の誤り）ときは、サイドバーは出さず、本文に、案内を添える。
 */
async function openProject(configPath) {
  leaveSettings();
  const { built, notices } = await loadProject(configPath);
  if (built) {
    project = built;
    enterRoot(configPath, 'project');
    syncProjectWatch();   // 設定ファイルの変更を検知して、一覧を更新する
  } else {
    leaveRoot();
  }
  openFile(configPath, { notices });
}

/** 設定ファイルから、章の一覧を作る。作れなかったとき（設定の誤り）は、`built`が`null`で、理由が、`notices`に入る。 */
async function loadProject(configPath) {
  const notices = [];
  try {
    const client = await getWorker();
    const { items, warnings } = await client.listChapters(configPath);
    for (const message of warnings) notices.push({ severity: 'warning', message: tr(`章の一覧: ${message}`, `Chapter list: ${message}`), file: configPath });
    return { built: buildProject(configPath, items), notices };
  } catch (error) {
    const reason = error.code === 'bad_config' ? error.message.replace(/^bad_config: /, '') : error.message;
    notices.push({ severity: 'warning', message: tr(`章の一覧を作れません: ${reason}`, `Cannot build the chapter list: ${reason}`), file: configPath });
    return { built: null, notices };
  }
}

/**
 * 設定ファイルが保存されたとき、章の一覧を作り直す（#373）。読めなかった（編集の途中で、構文が壊れている）ときは、
 * 前の一覧を残す（直して保存すれば、また更新される）。待っている間に、プロジェクトを離れていたら、何もしない。
 */
async function refreshProject() {
  const configPath = state.tree.kind === 'project' ? state.tree.root : null;
  if (!configPath) return;
  const { built } = await loadProject(configPath);
  if (!built || state.tree.kind !== 'project' || state.tree.root !== configPath) return;
  project = built;
  state.tree = { ...state.tree, version: (state.tree.version ?? 0) + 1 };
  push();
}

/** 設定画面の「フォルダを選ぶ」。選んだフォルダを、「特定のフォルダ」として保存する。キャンセルしたときは、変えない。 */
async function chooseOpenDirectory() {
  const result = await dialog.showOpenDialog(win, {
    title: tr('ファイルを開く場所', 'Folder to start in'),
    defaultPath: state.settings.fixedDirectory ?? app.getPath('documents'),
    properties: ['openDirectory'],
  });
  if (result.canceled || !result.filePaths[0]) return;
  state.settings = normalizeSettings({ ...state.settings, fixedDirectory: result.filePaths[0] });
  saveSettings(settingsFile, state.settings);
  push();
}

// -- タブ（#332） -----------------------------------------------------------------

/** 見ているタブを切り替える。見ていたタブの内容のビューは、隠す（スクロール位置・検索のハイライトは、そのまま残る）。 */
function activateTab(target) {
  if (!target || target === tab || target.closed) return;
  tab = target;
  focusedArea = 'content';
  layout();
  win?.setTitle(tab.file ? `${path.basename(tab.file)} - ${APP_TITLE}` : APP_TITLE);
  push();
  if (!state.settingsOpen && tab.hasDocument) tab.contentView.webContents.focus();
}

/** 「新しいタブで開く」。ファイルを選んでから、タブを作る（キャンセルしたときは、タブを増やさない）。 */
async function openInNewTab(file = null) {
  if (!state.settings.enableTabs) return;
  const chosen = file ?? await chooseFileToOpen();
  if (!chosen) return;
  const created = createTab();
  activateTab(created);
  openFile(chosen, {}, created);
}

/** タブを閉じる。最後の1つは、閉じない。見ていたタブを閉じたときは、隣のタブを見る。 */
function closeTab(target = tab) {
  if (tabs.length <= 1 || target.closed) return;
  const index = tabs.indexOf(target);
  if (speechTab === target) stopSpeech();
  target.closed = true;
  worker?.closeDoc(docId(target)).catch(() => {});   // ワーカーの記憶と監視を捨てる。失敗しても、タブは閉じる
  tabs.splice(index, 1);
  win.contentView.removeChildView(target.contentView);
  if (!target.contentView.webContents.isDestroyed()) target.contentView.webContents.close();
  if (target === tab) {
    tab = tabs[Math.min(index, tabs.length - 1)];
    layout();
    win?.setTitle(tab.file ? `${path.basename(tab.file)} - ${APP_TITLE}` : APP_TITLE);
    if (!state.settingsOpen && tab.hasDocument) tab.contentView.webContents.focus();
  }
  push();
}

/** いま見ているタブ以外を、すべて閉じる（設定「複数のタブ」を「使わない」にしたとき）。 */
function closeOtherTabs() {
  for (const each of [...tabs]) if (each !== tab) closeTab(each);
}

/** 次・前のタブへ（端では、反対側へ回る）。 */
function cycleTab(delta) {
  if (tabs.length < 2) return;
  const index = tabs.indexOf(tab);
  activateTab(tabs[(index + delta + tabs.length) % tabs.length]);
}

/** 内容のビューを送り元とするメッセージの、持ち主のタブ。 */
function tabFromSender(sender) {
  return tabs.find((each) => each.contentView?.webContents === sender) ?? null;
}

// -- 画像の保存（#327） ---------------------------------------------------------

/** 右クリックの位置の、いちばん内側のブロックの行（原稿での行）。ブロックの外・失敗は、null。 */
async function lineAtPoint(origin, params) {
  try {
    const line = await origin.contentView.webContents.executeJavaScript(
      lineAtPointScript(params.x, params.y, origin.contentView.webContents.getZoomFactor()));
    return Number.isInteger(line) ? line : null;
  } catch {
    return null;
  }
}

/** 右クリックした位置の重ね（layers。#560）の、SVGの文字列と文書のURL。重ねの外では、null。 */
async function layersAtPoint(origin, params) {
  try {
    const found = await origin.contentView.webContents.executeJavaScript(
      layersAtPointScript(params.x, params.y, origin.contentView.webContents.getZoomFactor()));
    return found && typeof found.markup === 'string' ? found : null;
  } catch {
    return null;
  }
}

/** 右クリックした位置のリンクの、href属性の値（#362）。リンクの外では、null。 */
async function linkAtPoint(origin, params) {
  try {
    const href = await origin.contentView.webContents.executeJavaScript(
      linkAtPointScript(params.x, params.y, origin.contentView.webContents.getZoomFactor()));
    return typeof href === 'string' && href ? href : null;
  } catch {
    return null;
  }
}

/** 「リンクを開く」。文書内のアンカーは、その見出しへスクロールし、相対リンク・外部リンクは、クリックと同じ扱いにする。 */
/** ファイルの場所を、OSのファイルマネージャーで示す（ファイルは選択した状態、フォルダはそのフォルダを開く）。無いパスは、何もしない。 */
function revealInFileManager(target, isDirectory) {
  if (typeof target !== 'string' || !fs.existsSync(target)) return;
  if (isDirectory) void shell.openPath(target);
  else shell.showItemInFolder(target);
}

/** サイドバーの右クリックを受け付けるパスか（判定は、path-menu.js）。 */
const isSidebarPath = (filePath, type) => checkSidebarPath({
  filePath, type, showFileTree: state.settings.showFileTree, tree: state.tree, projectFiles: project?.files,
  isAbsolute: path.isAbsolute, isInside: isInsideDirectory,
});

function openLink(origin, href) {
  if (href.startsWith('#')) {
    let id = href.slice(1);
    try { id = decodeURIComponent(id); } catch { /* そのまま使う */ }
    origin.contentView.webContents.executeJavaScript(`document.getElementById(${JSON.stringify(id)})?.scrollIntoView()`).catch(() => {});
  } else if (resolveRelativeLink(href, origin.file ?? '')) {
    handleRelativeLink(href, origin);
  } else {
    handleNavigation(href, origin);
  }
}

/**
 * 内容のビューの右クリックのメニュー。項目は、次の4種類で、あるものを、区切り線で分けて並べる。
 *   - コピー（選択があるとき）・すべて選択（常に。#409）
 *   - 画像の保存（#327）・重ね（layers）を合成した1枚としての保存とコピー（#560）
 *   - リンクを開く・リンクのアドレスをコピー（#362）
 *   - 行番号のコピー（#328・#357）: `ファイル名:行`を、クリップボードへ入れる。行は、右クリックの位置から、その場で求める
 *     （ホバーで保持している最後の行ではなく、今の位置のブロック。余白では、項目を出さない）。設定「行番号の表示」がオフなら、出さない。
 */
async function handleContextMenu(origin, params) {
  // 先頭は、コピー（選択があるとき）・すべて選択（#409）。文書の上では、メニューが、常に出る
  const contents = origin.contentView.webContents;
  const template = buildSelectionContextMenuTemplate(params, {
    onCopy: () => { contents.focus(); contents.copy(); },
    onSearch: (term) => searchForSelection(origin, term),
    onSelectAll: () => { contents.focus(); contents.selectAll(); },
    onSpeak: (text) => void speakSelection(origin, text),
    onStopSpeaking: () => stopSpeech(),
    onPause: () => speaker.pause(),
    onResume: () => speaker.resume(),
    speaking: speaker.isSpeaking(),
    paused: speaker.isPaused(),
  });
  // GitHub用の書き出し（#704）。メニューバーは、ふだん隠れているため、右クリックにも出す
  if (githubExport.isExportable(origin.file)) {
    template.push({ type: 'separator' }, { label: githubExport.menuLabel(), click: () => void exportForGithub(origin.file) });
  }
  // 重ね（layers。#560）は、先に調べる。中の`<image>`は、Chromiumが「画像」として報告する（mediaTypeがimage）ため、
  // 後に回すと、一番上の部品1枚だけを保存するメニューになってしまう（実機で確認した）
  const layers = await layersAtPoint(origin, params);
  if (layers) {
    template.push({ type: 'separator' });
    template.push(...buildLayersContextMenuTemplate(layers, {
      onSave: (l, format) => void saveImageFromContextMenu(origin, { layers: l, altText: l.label }, format),
      onCopy: (l) => void copyLayersFromContextMenu(origin, l),
    }));
  } else if (params.mediaType === 'image' && params.srcURL) {
    template.push({ type: 'separator' });
    template.push(...buildImageContextMenuTemplate(params, {
      onSave: (p, format) => void saveImageFromContextMenu(origin, p, format),
    }));
  }
  const href = await linkAtPoint(origin, params);
  if (href !== null) {
    template.push({ type: 'separator' });
    template.push(...buildLinkContextMenuTemplate({
      href, markdownFile: origin.file, canOpenInNewTab: state.settings.enableTabs,
      onCopy: (text) => clipboard.writeText(text), onOpen: (link) => openLink(origin, link),
      onOpenInNewTab: (file) => void openInNewTab(file), onReveal: revealInFileManager,
    }));
  }
  if (state.settings.showLineNumber && origin.file) {
    const line = await lineAtPoint(origin, params);
    if (line !== null) {
      template.push({ type: 'separator' });
      template.push(...buildLineContextMenuTemplate({ file: origin.file, line, onCopy: (text) => clipboard.writeText(text) }));
    }
  }
  const menu = Menu.buildFromTemplate(template);
  menu.popup({ window: win });
}

/** 重ね（layers。#560）を、合成した1枚の画像として、クリップボードへコピーする。失敗は、保存と同じく、診断に出す。 */
async function copyLayersFromContextMenu(origin, layers) {
  try {
    await copyLayersImage(layers, {
      // Electron 45のclipboardは、Promise形式（`write`とClipboardItem）。`writeImage`は、無い
      writeImage: (png) => clipboard.write([new ClipboardItem({ 'image/png': new Blob([png], { type: 'image/png' }) })]),
      createWindow: createHiddenWindow,
      netFetch: net.fetch,
    });
  } catch (error) {
    origin.diagnostics = summarize([{
      severity: 'error',
      message: tr(`画像のコピーに失敗しました: ${error.message}`, `Failed to copy the image: ${error.message}`),
    }]);
    push();
  }
}

async function saveImageFromContextMenu(origin, params, requestedFormat) {
  try {
    // 重ねは、部品の画像を埋め込んだ、それだけで開ける1枚のSVGにしてから保存する
    if (params.layers) {
      params = { ...params, inlineSvg: await buildStandaloneLayersSvg(params.layers.markup, params.layers.base, { netFetch: net.fetch }) };
    }
    const result = await executeSaveImage(params, requestedFormat, {
      win,
      documentFile: origin.file,
      lastDirectory: state.settings.lastDirectory,
      downloadsDirectory: app.getPath('downloads'),
      showSaveDialog: (w, opts) => dialog.showSaveDialog(w, opts),
      createWindow: createHiddenWindow,
      netFetch: net.fetch,
    });
    if (result.saved && result.directory) {
      rememberDirectory(result.directory);
    }
  } catch (error) {
    origin.diagnostics = summarize([{
      severity: 'error',
      message: tr(`画像の保存に失敗しました: ${error.message}`, `Failed to save the image: ${error.message}`),
    }]);
    push();
  }
}

// -- アプリの領域（変換したHTML・図のキャッシュ）の管理（#258） ----------------------------

/** 使用量を数えて、設定画面に出す。 */
async function refreshCacheUsage() {
  const usage = await cacheUsage(workRoot);
  state.cache = { ...state.cache, bytes: usage.bytes };
  push();
}

/**
 * 設定画面の「キャッシュを削除」。消すのは、アプリの領域の、HTMLと図のSVGだけ（原稿の隣の`.text-compositor/`は、
 * 利用者のフォルダのため、消さない）。表示中の文書は、HTMLと図のファイルを消したため、変換し直して、表示し直す。
 */
async function clearWorkCache() {
  if (state.cache.clearing) return;
  state.cache = { ...state.cache, clearing: true };
  push();
  try {
    await whenIdle();   // 変換中は、変換の材料を消さない
    await clearCache(workRoot);
  } catch (error) {
    tab.diagnostics = summarize([{ severity: 'error', message: tr(`キャッシュを削除できません: ${error.message}`, `Cannot delete the cache: ${error.message}`) }]);
  } finally {
    state.cache = { ...state.cache, clearing: false };
  }
  await refreshCacheUsage();
  // 設定画面は、開いたままにする（reloadと違い、leaveSettingsは呼ばない）。どのタブの文書も、HTMLを消したため、変換し直す
  for (const each of tabs) if (each.file) openFile(each.file, {}, each);
}
// -- メニュー・IPC --------------------------------------------------------------

function buildMenu() {
  return Menu.buildFromTemplate([
    {
      label: tr('ファイル', 'File'),
      submenu: [
        { label: tr('開く…', 'Open...'), accelerator: 'CommandOrControl+O', click: () => openWithDialog() },
        recentFilesMenuItem(),
        { id: 'open-folder', label: tr('フォルダを開く…', 'Open folder...'), click: () => void openFolder() },
        // タブの操作は、設定「複数のタブ」がオンのときだけ使える（#332。pushが、有効・無効を切り替える）
        { id: 'new-tab', label: tr('新しいタブで開く…', 'Open in new tab...'), accelerator: 'CommandOrControl+Shift+O', enabled: false, click: () => void openInNewTab() },
        { id: 'close-tab', label: tr('タブを閉じる', 'Close tab'), accelerator: 'CommandOrControl+W', enabled: false, click: () => closeTab() },
        { id: 'next-tab', label: tr('次のタブ', 'Next tab'), accelerator: 'Ctrl+Tab', enabled: false, click: () => cycleTab(1) },
        { id: 'previous-tab', label: tr('前のタブ', 'Previous tab'), accelerator: 'Ctrl+Shift+Tab', enabled: false, click: () => cycleTab(-1) },
        { label: tr('再読み込み', 'Reload'), accelerator: 'F5', click: reload },
        { label: tr('再読み込み', 'Reload'), accelerator: 'CommandOrControl+R', click: reload, visible: false },
        { id: 'auto-reload', label: tr('保存したら自動で更新', 'Auto-refresh on save'), type: 'checkbox', checked: state.autoReload, click: (item) => setAutoReload(item.checked) },
        { type: 'separator' },
        // 画面の表示のまま印刷する簡易な機能（#333）。ページ番号・表紙などを反映した正式なPDFは、text-compositor本体が作る
        { id: 'print', label: tr('印刷…（画面の表示のまま）', 'Print... (as shown on screen)'), accelerator: 'CommandOrControl+P', enabled: false, click: () => printDocument() },
        { type: 'separator' },
        // VS Codeの拡張（#699）。Windowsの配布版だけが、.vsixを同梱している
        { id: 'export-github', label: githubExport.menuLabel(), enabled: false, click: () => void exportForGithub(tab.file) },
        { id: 'install-vscode', label: tr('VS Codeに拡張を入れる…', 'Install the extension in VS Code...'), visible: process.platform === 'win32', click: () => void installVsCodeExtension() },
        { type: 'separator' },
        { label: tr('終了', 'Quit'), accelerator: 'CommandOrControl+Q', click: () => app.quit() },
      ],
    },
    {
      label: tr('表示', 'View'),
      submenu: [
        { id: 'go-back', label: tr('戻る', 'Back'), accelerator: 'Alt+Left', enabled: tab.canGoBack, click: goBack },
        { label: tr('戻る', 'Back'), accelerator: 'CommandOrControl+[', enabled: tab.canGoBack, click: goBack, visible: false },
        { id: 'go-forward', label: tr('進む', 'Forward'), accelerator: 'Alt+Right', enabled: tab.canGoForward, click: goForward },
        { label: tr('進む', 'Forward'), accelerator: 'CommandOrControl+]', enabled: tab.canGoForward, click: goForward, visible: false },
        { type: 'separator' },
        { label: tr('拡大', 'Zoom in'), accelerator: 'CommandOrControl+Plus', click: () => zoomBy(1) },
        { label: tr('拡大', 'Zoom in'), accelerator: 'CommandOrControl+=', click: () => zoomBy(1), visible: false },
        { label: tr('縮小', 'Zoom out'), accelerator: 'CommandOrControl+-', click: () => zoomBy(-1) },
        { label: tr('実寸', 'Actual size'), accelerator: 'CommandOrControl+0', click: zoomReset },
        { type: 'separator' },
        { id: 'toggle-sidebar', label: tr('サイドバー', 'Sidebar'), accelerator: 'CommandOrControl+B', click: () => setSidebarOpen(!state.sidebarOpen) },
        { id: 'toggle-outline', label: tr('目次', 'Outline'), accelerator: 'CommandOrControl+Shift+B', click: toggleOutline },
        { label: tr('検索…', 'Find...'), accelerator: 'CommandOrControl+F', click: () => setSearchOpen(!tab.search.open) },
        { label: tr('ツールバーと文書を行き来', 'Switch between toolbar and document'), accelerator: 'F6', click: toggleFocusArea },
        { type: 'separator' },
        { id: 'csv-header', label: tr('CSV: 1行目を見出しにする', 'CSV: Use the first row as the header'), type: 'checkbox', checked: state.settings.csvHeader, enabled: false, click: (item) => setCsvHeader(item.checked) },
        { type: 'separator' },
        { label: tr('設定…', 'Settings...'), accelerator: 'CommandOrControl+,', click: () => setSettingsOpen(!state.settingsOpen) },
        ...(process.env.VIEWER_DEBUG ? [{ type: 'separator' }, { role: 'toggleDevTools' }] : []),
      ],
    },
  ]);
}

ipcMain.on('chrome-ready', push);
ipcMain.on('chrome-height', (_event, height) => { chromeHeight = Math.max(0, Math.round(height)); layout(); });
ipcMain.on('open-dialog', () => openWithDialog());
ipcMain.on('open-link', (event, href) => handleRelativeLink(href, tabFromSender(event.sender) ?? tab));
// 内容のビューの、見出しの「#」・コードの「コピー」（#337・#336）。クリップボードへの書き込みは、こちらで行う
ipcMain.on('copy-heading-link', (event, id) => {
  const origin = tabFromSender(event.sender);
  if (!origin || !state.settings.showHeadingAnchor || !origin.file) return;
  const text = headingLinkRef(origin.file, id);
  if (text) clipboard.writeText(text);
});
const COPY_CODE_MAX = 5 * 1024 * 1024;   // 巨大なコードでも、メモリを使い切らないための上限（超えたら、コピーしない）
ipcMain.on('copy-code', (event, text) => {
  if (!tabFromSender(event.sender) || !state.settings.showCodeCopy) return;
  if (typeof text === 'string' && text.length <= COPY_CODE_MAX) clipboard.writeText(text);
});
// ホバー中のリンクの飛び先を、内容のビューの下方に出す（#362）。表示する文字列は、こちらで作り、送り返す
ipcMain.on('link-hover', (event, href) => {
  event.sender.send('link-hover-text', describeLink(href, tabFromSender(event.sender)?.file ?? null));
});
ipcMain.on('content-scroll', (event, scrollY, atBottom) => {
  const origin = tabFromSender(event.sender);
  if (origin && typeof scrollY === 'number' && Number.isFinite(scrollY)) {
    origin.history.updateCurrentScroll(Math.max(0, Math.round(scrollY)));
    // 目次の強調（#329）。スクロールのたびに届くため、強調する見出しが変わったときだけ、画面へ送る
    origin.scrollState = { y: Math.max(0, scrollY), atBottom: atBottom === true };
    if (updateCurrentHeading(origin) && origin === tab) push();
  }
});
ipcMain.on('go-back', () => goBack());
ipcMain.on('go-forward', () => goForward());
ipcMain.on('reload', reload);
ipcMain.on('auto-reload', (_event, value) => setAutoReload(value));
ipcMain.on('csv-header', (_event, value) => setCsvHeader(value));
ipcMain.on('zoom', (_event, direction) => zoomBy(direction));
ipcMain.on('zoom-reset', zoomReset);
ipcMain.on('settings-toggle', () => setSettingsOpen(!state.settingsOpen));
ipcMain.on('sidebar-toggle', () => setSidebarOpen(!state.sidebarOpen));
ipcMain.on('sidebar-view', (event, view) => { if (event.sender === win?.webContents) setSidebarView(view); });
// 目次（#329）。内容のビューのプリロードが、読み込みのたびに、見出しの一覧を送ってくる。形は、信用せず、整える
ipcMain.on('content-outline', (event, headings) => {
  const origin = tabFromSender(event.sender);
  if (!origin) return;
  const items = sanitizeOutline(headings);
  // 見出しの位置（top）は、画像の読み込み・大きさの変化で、何度も届く。目次（画面へ送るもの）は、位置を含めず、変わったときだけ更新する
  const outline = items.map(({ top, ...rest }) => rest);
  const outlineChanged = JSON.stringify(outline) !== JSON.stringify(origin.outline);
  if (outlineChanged) origin.outline = outline;
  origin.headingTops = items.map(({ id, top }) => ({ id, top }));
  const currentChanged = updateCurrentHeading(origin);
  if ((outlineChanged || currentChanged) && origin === tab) push();
});

/** いま読んでいる見出しを求め直す（#329）。変わったかを返す。 */
function updateCurrentHeading(target) {
  const id = currentHeadingId(target.headingTops, target.scrollState.y, target.scrollState.atBottom);
  if (id === target.currentHeading) return false;
  target.currentHeading = id;
  return true;
}
// 目次の見出しを押した。目次にある見出しのidだけを、内容のビューへ渡す（画面からの入力を、そのまま通さない）
ipcMain.on('outline-jump', (event, id) => {
  if (event.sender !== win?.webContents || !state.settings.showOutline || typeof id !== 'string') return;
  if (!tab.outline.some((heading) => heading.id === id) || tab.contentView.webContents.isDestroyed()) return;
  tab.contentView.webContents.send('scroll-to-heading', id);
});
ipcMain.on('open-folder', () => void openFolder());
// ファイルツリーの一覧。ワーカー（変換の直列キュー）を通さず、ここで直接読む（変換中でも、展開が待たされない）
ipcMain.handle('list-directory', async (event, directory) => {
  if (event.sender === win?.webContents && state.settings.showFileTree && state.tree.kind === 'project') return projectEntries(project, directory);   // 章の一覧（#373）
  if (event.sender !== win?.webContents || !isInsideTreeRoot(directory)) return { ok: false, message: tr('このフォルダは、読めません', 'This folder cannot be read') };
  await treePoller.record(directory);   // 読む「前」に、更新時刻を控える。読んでいる間の変更を、取りこぼさないため（#549）
  return listDirectory(directory);
});
// ファイルツリーの自動更新（#549）。画面が、いま展開しているフォルダ（ルートを含む）の一覧を知らせる。ルートの外は、受け付けない
ipcMain.on('tree-watch', (event, directories) => {
  if (event.sender !== win?.webContents || !Array.isArray(directories)) return;
  treePoller.setWatched(directories.slice(0, TREE_WATCH_LIMIT).filter((each) => typeof each === 'string' && isInsideTreeRoot(each)));
});
// サイドバーの項目のクリック。設定ファイルでも、モードを変えず、ただのファイルとして開く（#373）
ipcMain.on('open-from-sidebar', (event, filePath) => {
  if (event.sender !== win?.webContents || typeof filePath !== 'string') return;
  leaveSettings();
  openFile(filePath);
});
ipcMain.on('settings-set', (_event, key, value) => changeSetting(key, value));
ipcMain.on('choose-open-directory', () => chooseOpenDirectory());
ipcMain.on('clear-cache', () => clearWorkCache());
ipcMain.on('reset-settings', () => void resetAllSettings());
ipcMain.on('install-vscode-extension', () => void installVsCodeExtension());
// 設定画面の「試し聞き」（#430）。いまの設定の声と速さで、短い文を読む。文書のタブとは無関係のため、文書の切り替えでは止めない
ipcMain.on('speech-test', (event) => {
  if (event.sender !== win?.webContents) return;
  void speakSelection(null, tr('これは、読み上げの試し聞きです。声と速さを、確かめてください。', 'This is a test of reading aloud. Please check the voice and the speed.'));
});
// 行番号の表示（#328）。内容のビューが、マウスを乗せたブロックの行を、変わったときだけ送ってくる。値は、正の整数だけ受け付ける
ipcMain.on('content-line', (event, line) => {
  const origin = tabFromSender(event.sender);
  if (!origin || !state.settings.showLineNumber) return;
  if (!Number.isInteger(line) || line < 1 || line > 999999999 || line === origin.line) return;
  origin.line = line;
  if (origin === tab) push();
});
// 画面へのドロップ。Ctrlを押しながらのドロップは、設定「複数のタブ」がオンのとき、新しいタブで開く（#332）
ipcMain.on('open-path', (_event, filePath, inNewTab) => {
  if (typeof filePath !== 'string') return;
  leaveSettings();
  if (inNewTab === true && state.settings.enableTabs) void openInNewTab(filePath);
  else openTarget(filePath);
});
ipcMain.on('search-toggle', () => setSearchOpen(!tab.search.open));
ipcMain.on('search-close', () => setSearchOpen(false));
ipcMain.on('search-set', (_event, payload) => setSearchQuery(payload ?? {}));
ipcMain.on('search-move', (_event, delta) => moveSearch(delta));
ipcMain.on('search-result', (event, result) => onSearchResult(tabFromSender(event.sender), result ?? {}));
// タブ列（#332）。設定がオフのときは、タブ列そのものが出ないが、念のため、ここでも、はじく
// サイドバー・タブ列の右クリック（#428）。画面側は、右クリックされた項目だけを送り、メニューは、ここで出す
ipcMain.on('sidebar-context-menu', (event, filePath, type) => {
  if (event.sender !== win?.webContents || !isSidebarPath(filePath, type)) return;
  const template = buildPathContextMenuTemplate({
    filePath, isDirectory: type === 'directory', canOpenInNewTab: state.settings.enableTabs,
    onCopy: (text) => clipboard.writeText(text), onReveal: revealInFileManager, onOpenInNewTab: (file) => void openInNewTab(file),
  });
  if (template.length > 0) Menu.buildFromTemplate(template).popup({ window: win });
});
// ツールバーのファイル名の右クリック（#497）。パスは、画面から受け取らず、いま見ているタブのファイルを使う（画面の値を、信用しない）。
// 「新しいタブで開く」は、すでに開いているファイルのため、出さない。ファイルが無いとき（案内の画面）は、メニューを出さない
ipcMain.on('file-context-menu', (event) => {
  if (event.sender !== win?.webContents) return;
  const template = buildPathContextMenuTemplate({
    filePath: tab.file, isDirectory: false, canOpenInNewTab: false,
    onCopy: (text) => clipboard.writeText(text), onReveal: revealInFileManager,
  });
  if (template.length > 0) Menu.buildFromTemplate(template).popup({ window: win });
});
ipcMain.on('tab-context-menu', (event, id) => {
  const target = tabs.find((each) => each.id === id);
  if (event.sender !== win?.webContents || !state.settings.enableTabs || !target) return;
  const template = buildTabContextMenuTemplate({
    file: target.file, tabCount: tabs.length,
    onClose: () => closeTab(target),
    onCloseOthers: () => { activateTab(target); closeOtherTabs(); },
    onCopy: (text) => clipboard.writeText(text), onReveal: revealInFileManager,
  });
  Menu.buildFromTemplate(template).popup({ window: win });
});
ipcMain.on('tab-activate', (_event, id) => { if (state.settings.enableTabs) activateTab(tabs.find((each) => each.id === id)); });
ipcMain.on('tab-close', (_event, id) => { if (state.settings.enableTabs) closeTab(tabs.find((each) => each.id === id)); });
ipcMain.on('tab-new', () => void openInNewTab());
