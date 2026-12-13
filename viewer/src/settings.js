'use strict';
// 設定の読み書き（#200）。ユーザーのデータの場所に、JSONで保存する。
// 壊れている・存在しない・値が想定外のときは、既定値にして、起動を止めない。

const fs = require('node:fs');
const path = require('node:path');
const { normalizeRecentFiles } = require('./recent-files');
const { language } = require('./i18n');

/**
 * 「表示する機能」の一覧（#326）。画面に、常時、要素を足す機能（行番号・目次パネルなど）は、ここに1行足すだけで、
 * 設定（既定値・正規化・保存）と、設定画面の行が、そろう。方針（何を、ここに入れるか。既定値の基準）は、
 * `doc/viewer-visual-design.md`の「機能を足すときの基準」。
 *   key: 設定のキー（`state.settings[key]`で、機能を使う側が読む）。 default: 既定値（真偽値）。
 *   label・description: 設定画面の名前と説明（文字列。HTMLは使えない）。 on・off: 選択肢の文字。
 */
const FEATURES = Object.freeze([
  Object.freeze({
    key: 'showLineNumber',
    default: true,   // ツールバーの、既存の行の中で完結する、小さな表示のため、既定は「出す」（#328・#357）
    label: '行番号の表示',
    description: '段落・見出し・リスト・表・図などにマウスを乗せると、ツールバーのファイル名の右横に、元のMarkdownの行番号'
      + '（check.md:14の:14）を出します。右クリックのメニューの「行番号をコピー」で、ファイル名:行をコピーできます。'
      + '長い原稿を、直しに戻るときの目印です。',
    on: '出す',
    off: '出さない',
    en: Object.freeze({ label: 'Line numbers', description: 'When you hover over a paragraph, heading, list, table or diagram, the line number in the original Markdown (the :14 in check.md:14) is shown to the right of the file name in the toolbar. "Copy line number" in the right-click menu copies file:line. A landmark for going back to fix a long manuscript.', on: 'Show', off: 'Hide' }),
  }),
  Object.freeze({
    key: 'showHeadingAnchor',
    default: true,   // ホバーしたときだけ出す、小さな表示のため、既定は「出す」（#337）
    label: '見出しのリンク',
    description: '見出しにマウスを乗せると、右に「#」が出ます。クリックすると、その見出しへのリンク（check.md#見出し）をコピーします。'
      + '別の文書から[…](check.md#見出し)と書くと、Obunzuで、その見出しへ飛べます。',
    on: '出す',
    off: '出さない',
    en: Object.freeze({ label: 'Heading links', description: 'When you hover over a heading, a "#" appears on its right. Click it to copy a link to that heading (check.md#heading). Writing [...](check.md#heading) in another document lets you jump to that heading in Obunzu.', on: 'Show', off: 'Hide' }),
  }),
  Object.freeze({
    key: 'showCodeCopy',
    default: true,   // ホバーしたときだけ出す、小さな表示のため、既定は「出す」（#336）
    label: 'コードのコピーボタン',
    description: 'コードブロックにマウスを乗せると、右上に「コピー」が出ます。クリックすると、コードの内容（フェンスの中身）をコピーします。',
    on: '出す',
    off: '出さない',
    en: Object.freeze({ label: 'Code copy button', description: 'When you hover over a code block, a "Copy" button appears at the top right. Click it to copy the code (the contents of the fence).', on: 'Show', off: 'Hide' }),
  }),
  Object.freeze({
    key: 'showCodeBorder',
    default: false,   // PDFの`code_block.border`と同じく、枠線は、既定では付けない（#511）。背景は、今も付いており、枠線だけを足す
    label: 'コードブロックの枠線',
    description: 'コードブロックに、細い枠線を付けます。背景（薄いグレー）は、この設定によらず付きます。'
      + 'PDFの、コードブロックの枠線（config.yamlの code_block の border）とは、別の設定です（この画面の設定は、読む人の表示用です）。',
    on: '付ける',
    off: '付けない',
    en: Object.freeze({ label: 'Code block border', description: "Adds a thin border to code blocks. The background (light gray) is drawn regardless of this setting. This is separate from the PDF's code block border (border of code_block in config.yaml); this setting is for the reader's display.", on: 'Add', off: 'Do not add' }),
  }),
  Object.freeze({
    key: 'showFileTree',
    default: true,   // フォルダを開くまで、画面は何も変わらない（サイドバーは閉じている）ため、既定は「出す」（#339。#326のDの例外）
    label: 'サイドバー',
    description: '「フォルダを開く」で選んだフォルダを、サイドバー（Ctrl+B）に、ファイルのツリーで出します。設定ファイル（text-compositor.config.yaml）を開くと、章の一覧を出します。'
      + 'クリックで、ファイルを開けます。「出さない」にすると、サイドバーのボタンと、メニューの「フォルダを開く」も出ません。',
    on: '出す',
    off: '出さない',
    en: Object.freeze({ label: 'Sidebar', description: 'Shows the folder chosen with "Open folder" in the sidebar (Ctrl+B) as a file tree. Opening a configuration file (text-compositor.config.yaml) shows the list of chapters. Click to open a file. When set to "Hide", the sidebar button and "Open folder" in the menu also disappear.', on: 'Show', off: 'Hide' }),
  }),
  Object.freeze({
    key: 'showOutline',
    default: true,   // サイドバーの中の表示で、画面の領域を、新しく占有しない（サイドバーは、開くまで閉じている）ため、既定は「出す」（#329。ファイルツリーと同じ理屈）
    label: '目次',
    description: '見出しの一覧（目次）を、サイドバー（Ctrl+B）に出します。見出しを押すと、その位置へ移ります。'
      + '「出さない」にすると、サイドバーの「目次」の切り替えが消えます（ファイルツリーだけになります）。',
    on: '出す',
    off: '出さない',
    en: Object.freeze({ label: 'Outline', description: 'Shows the list of headings (outline) in the sidebar (Ctrl+B). Pressing a heading moves to its position. When set to "Hide", the "Outline" switch in the sidebar disappears (only the file tree remains).', on: 'Show', off: 'Hide' }),
  }),
  Object.freeze({
    key: 'enableTabs',
    default: false,   // 画面の構造を変える（タブ列が増える）ため、既定は「使わない」（#326のD。#332）
    label: '複数のタブ',
    description: '複数の文書を、タブで切り替えて開きます。「新しいタブで開く」（Ctrl+Shift+O）で、いまの文書を残したまま、別の文書を開けます。'
      + 'タブを閉じるのは、Ctrl+W、切り替えは、Ctrl+Tab・Ctrl+Shift+Tabです。「使わない」にすると、いま見ているタブだけを残して、ほかは閉じます。',
    on: '使う',
    off: '使わない',
    en: Object.freeze({ label: 'Multiple tabs', description: 'Opens several documents and switches between them with tabs. "Open in new tab" (Ctrl+Shift+O) opens another document while keeping the current one. Close a tab with Ctrl+W; switch with Ctrl+Tab and Ctrl+Shift+Tab. When set to "Do not use", only the tab you are viewing is kept and the others are closed.', on: 'Use', off: 'Do not use' }),
  }),
]);

/**
 * lint（原稿の警告）の一覧（#271）。名前は、text-compositor本体の`text_compositor/lints.py`の`LINTS`と、同じにする
 * （ワーカーの`params.lint`へ、そのまま渡すため）。ずれは、`test/lints-contract.test.js`が、検出する。
 * lintを足すときは、`lints.py`と、ここに、1行ずつ足す（設定画面の行は、ここから作られる）。
 *   name: lintの名前。 default: 既定値（真偽値。`lints.py`の既定値と同じ）。 label・description: 設定画面の名前と説明。
 *   on・off: 選択肢の文字。
 */
const LINTS = Object.freeze([
  Object.freeze({
    name: 'bold',
    default: true,   // 警告は、原稿を直す手がかりで、無害のため、既定は「出す」（#215）
    label: '太字のチェック',
    description: '太字（**…**）が効かず、**がそのまま出た箇所を、警告します（括弧や句読点の隣で、外側に空白がないときなど）。'
      + '**をそのまま見せたい原稿では、「出さない」にします。変更は、次に文書を開く（更新する）ときから効きます。',
    on: '出す',
    off: '出さない',
    en: Object.freeze({ label: 'Bold check', description: 'Warns where bold (**...**) did not take effect and the ** is shown as is (for example, next to brackets or punctuation with no space outside). For a manuscript where you want to show ** as is, set this to "Hide". A change takes effect the next time you open (refresh) a document.', on: 'Show', off: 'Hide' }),
  }),
]);

/**
 * 設定画面の行の材料を、いまの表示言語の文字にする（#708）。各項目は、日本語の文字を直接持ち、英語は`en`に持つ。
 * 画面（chrome/）へ渡す形（label・description・on・off）にそろえるため、言語ごとに選んで返す。
 */
const localized = (item) => {
  const { label, description, on, off } = language() === 'en' && item.en ? item.en : item;
  return { label, description, on, off };
};
const featureRows = () => FEATURES.map((feature) => ({ key: feature.key, ...localized(feature) }));
const lintRows = () => LINTS.map((lint) => ({ name: lint.name, ...localized(lint) }));

const DEFAULTS = Object.freeze({
  ...Object.fromEntries(FEATURES.map((feature) => [feature.key, feature.default])),
  lint: Object.freeze(Object.fromEntries(LINTS.map((lint) => [lint.name, lint.default]))),   // {lintの名前: 出す(true)・出さない(false)}
  toolbarPosition: 'top',   // 'top' | 'bottom'
  theme: 'system',          // 'system' | 'light' | 'dark'
  language: 'system',       // 画面の言語（#708）。'system'（OSの表示言語に合わせる） | 'ja' | 'en'
  autoReload: true,         // 保存したら、自動で更新する（#170）
  treeAutoRefresh: true,    // ファイルツリーを、フォルダ内のファイルの増減・改名に合わせて、自動で更新する（#549）。原稿の自動更新（autoReload）とは、独立した設定
  csvHeader: true,          // .csvの1行目を、見出し行にする（#220）。ツールバーで切り替え、覚える
  allowExternalImages: false, // 外部の画像（https://...等）を読み込むか（既定false。方針2章「ローカルに閉じる」。#238）
  window: null,             // 前回のウィンドウの大きさ・位置（#192）。設定画面では変えない
  openDirectoryMode: 'last', // ファイルを開くダイアログの、最初の場所（#226）。'os'（OSにゆだねる） | 'last'（前回開いたフォルダ） | 'fixed'（特定のフォルダ）
  fixedDirectory: null,     // 'fixed'のときのフォルダ。設定画面の、フォルダを選ぶボタンで決める
  workLocation: 'app',      // 変換したHTML・図のキャッシュの置き場所（#258）。'app'（アプリの領域。原稿のフォルダには書かない） | 'beside'（原稿の隣の.text-compositor/）
  speechVoice: '',          // 読み上げの声の名前（#430）。''は、自動（OSの日本語の声の先頭）。OSから消えた声は、自動と同じに扱う
  speechRate: 'normal',     // 読み上げの速さ（#430）。'slowest' | 'slow' | 'normal' | 'fast' | 'fastest'
  lastDirectory: null,      // 前回開いたファイルのフォルダ。アプリが自動で保存する。設定画面では変えない
  recentFiles: Object.freeze([]), // 最近開いたファイル（#331）。新しい順の絶対パス。アプリが自動で保存する。設定画面では変えない
});

/** 設定画面から変えられる項目（ウィンドウの状態などは、アプリが自動で保存する） */
const EDITABLE = Object.freeze(['toolbarPosition', 'theme', 'language', 'autoReload', 'treeAutoRefresh', 'csvHeader', 'allowExternalImages', ...FEATURES.map((feature) => feature.key), 'lint', 'openDirectoryMode', 'workLocation', 'speechVoice', 'speechRate']);

const WINDOW_MIN = Object.freeze({ width: 400, height: 300 });
const WINDOW_MAX = 20000;

const CHOICES = Object.freeze({
  toolbarPosition: ['top', 'bottom'],
  theme: ['system', 'light', 'dark'],
  language: ['system', 'ja', 'en'],
  openDirectoryMode: ['os', 'last', 'fixed'],
  speechRate: ['slowest', 'slow', 'normal', 'fast', 'fastest'],
  workLocation: ['app', 'beside'],   // 「ファイルを作らない」（カスタムプロトコル）は、実装できてから加える（#258）
});

function integer(value, min, max) {
  return Number.isFinite(value) && Math.round(value) >= min && Math.round(value) <= max ? Math.round(value) : null;
}

/**
 * 保存されたウィンドウの状態を、使える値にする。大きさが不正なら、まるごと捨てる（既定の大きさで開く）。
 * 位置は、xとyの両方が正しいときだけ使う（片方だけでは、画面の外に出るおそれがある）。
 */
function normalizeWindow(value) {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) return null;
  const width = integer(value.width, WINDOW_MIN.width, WINDOW_MAX);
  const height = integer(value.height, WINDOW_MIN.height, WINDOW_MAX);
  if (width === null || height === null) return null;
  const x = integer(value.x, -WINDOW_MAX, WINDOW_MAX);
  const y = integer(value.y, -WINDOW_MAX, WINDOW_MAX);
  const result = { width, height, maximized: value.maximized === true };
  if (x !== null && y !== null) { result.x = x; result.y = y; }
  return result;
}

/** 任意の値から、正しい設定を作る。項目ごとに、想定外の値だけを既定値に戻し、知らない項目は捨てる。 */
function normalizeSettings(value) {
  const source = value !== null && typeof value === 'object' && !Array.isArray(value) ? value : {};
  const result = { ...DEFAULTS };
  for (const [key, choices] of Object.entries(CHOICES)) {
    if (choices.includes(source[key])) result[key] = source[key];
  }
  if (typeof source.autoReload === 'boolean') result.autoReload = source.autoReload;
  if (typeof source.treeAutoRefresh === 'boolean') result.treeAutoRefresh = source.treeAutoRefresh;
  if (typeof source.csvHeader === 'boolean') result.csvHeader = source.csvHeader;
  if (typeof source.allowExternalImages === 'boolean') result.allowExternalImages = source.allowExternalImages;
  for (const feature of FEATURES) {
    if (typeof source[feature.key] === 'boolean') result[feature.key] = source[feature.key];
  }
  // lintは、一覧にある名前の、真偽値だけを採る（知らない名前・真偽値でない値は、捨てて、既定値に戻す）
  result.lint = { ...DEFAULTS.lint };
  if (source.lint !== null && typeof source.lint === 'object' && !Array.isArray(source.lint)) {
    for (const { name } of LINTS) {
      if (typeof source.lint[name] === 'boolean') result.lint[name] = source.lint[name];
    }
  }
  // 声の名前は、環境で違うため、候補を固定しない。長すぎる・文字でない値だけ、自動に戻す
  if (typeof source.speechVoice === 'string' && source.speechVoice.length <= 200) result.speechVoice = source.speechVoice;
  result.window = normalizeWindow(source.window);
  result.recentFiles = normalizeRecentFiles(source.recentFiles);
  for (const key of ['lastDirectory', 'fixedDirectory']) {
    if (typeof source[key] === 'string' && path.isAbsolute(source[key])) result[key] = source[key];
  }
  return result;
}

function loadSettings(file) {
  try {
    return normalizeSettings(JSON.parse(fs.readFileSync(file, 'utf8')));
  } catch {
    return { ...DEFAULTS };
  }
}

/** 書きかけのファイルが残らないように、一時ファイルに書いてから、置き換える。失敗しても、アプリは止めない。 */
function saveSettings(file, settings) {
  const temporary = `${file}.tmp`;
  try {
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(temporary, `${JSON.stringify(normalizeSettings(settings), null, 2)}\n`, 'utf8');
    fs.renameSync(temporary, file);
    return true;
  } catch {
    try { fs.rmSync(temporary, { force: true }); } catch { /* 後始末の失敗は、無視する */ }
    return false;
  }
}

/**
 * 初期設定に戻した後の設定（#259）。戻すのは、利用者が画面で決める項目（`EDITABLE`と`fixedDirectory`）だけ。
 * アプリが自動で覚える値（ウィンドウの大きさ・位置、前回開いたフォルダ、最近開いたファイル）は、「設定」ではないため、残す。
 */
function resetSettings(current) {
  const { window, lastDirectory, recentFiles } = current;
  return normalizeSettings({ window, lastDirectory, recentFiles });
}

module.exports = { CHOICES, DEFAULTS, EDITABLE, FEATURES, LINTS, featureRows, lintRows, loadSettings, normalizeSettings, normalizeWindow, resetSettings, saveSettings };
