'use strict';
// 開くファイルの判定（起動引数・リンク・ドロップ）。Electronに依存しない、純粋な関数（#190）。

const fs = require('node:fs');
const path = require('node:path');
const { fileURLToPath, pathToFileURL } = require('node:url');
const { tr } = require('./i18n');

/**
 * Viewerで開ける拡張子（#196）。Markdown・図の単体ファイル（SVGを含む）・CSV（表）・コード譜（ChordPro。#440）・Text（.txt）・画像（#413）・設定ファイルとソースコード（#218）。
 * それ以外は、開こうとすると、ワーカーが、案内つきのエラーにする。
 */
const MARKDOWN_EXTENSIONS = ['.md', '.markdown'];
const DIAGRAM_EXTENSIONS = ['.mmd', '.puml', '.plantuml', '.pu', '.d2', '.dot', '.gv', '.pikchr', '.flow', '.bizmodel', '.bmv', '.sysml', '.svg'];
const CSV_EXTENSIONS = ['.csv'];
// コード譜（ChordPro。#440）。ワーカー側の`chordpro_render.FILE_EXTS`と、そろえる。
const CHORDPRO_EXTENSIONS = ['.cho', '.chordpro', '.pro'];
// 画像ファイル（#413）。ワーカー側の`html_output.IMAGE_FILE_EXTS`と、そろえる。`.svg`は、図の種類に入れている。
const IMAGE_EXTENSIONS = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.avif', '.bmp'];
const TEXT_EXTENSIONS = ['.txt'];
// 設定ファイル・ソースコード（シンタックスハイライトつきの等幅表示。#218）。ワーカー側の`highlight.SOURCE_FILE_LANGS`と、そろえる。
const SOURCE_EXTENSIONS = [
  '.yaml', '.yml', '.json', '.toml', '.xml', '.ini', '.html', '.htm', '.css', '.sql', '.sh', '.bash', '.ps1',
  '.py', '.js', '.mjs', '.ts', '.jsx', '.tsx', '.java', '.c', '.h', '.cpp', '.hpp', '.go', '.rs', '.rb', '.php',
];

/**
 * ファイルを開くダイアログの、種類ごとの絞り込み。名前の「文」と「図」は、Obunzu（文図）の由来。
 * 「文」は、MarkdownとText（.txt）をまとめた種類で、Markdownだけの絞り込みも、別に持つ（種類は、重なってよい）。
 * 設定ファイル・ソースコード（#218）は、「設定・ソース」の種類にする。
 */
const OPEN_FILE_KINDS = [
  { get name() { return tr('文（Markdown・Text）', 'Text (Markdown, Text)'); }, extensions: [...MARKDOWN_EXTENSIONS, ...TEXT_EXTENSIONS] },
  { name: 'Markdown', extensions: MARKDOWN_EXTENSIONS },
  { get name() { return tr('図（Mermaid・PlantUML・D2・Graphviz・Pikchr・フローチャート・bizmodel・SysML・SVG）', 'Diagrams (Mermaid, PlantUML, D2, Graphviz, Pikchr, Flowchart, bizmodel, SysML, SVG)'); }, extensions: DIAGRAM_EXTENSIONS },
  { name: 'CSV', extensions: CSV_EXTENSIONS },
  { get name() { return tr('コード譜（ChordPro）', 'Chord sheets (ChordPro)'); }, extensions: CHORDPRO_EXTENSIONS },
  { get name() { return tr('画像（PNG・JPEG・GIF・WebP・AVIF・BMP）', 'Images (PNG, JPEG, GIF, WebP, AVIF, BMP)'); }, extensions: IMAGE_EXTENSIONS },
  { get name() { return tr('設定・ソース（YAML・JSON・コード）', 'Config and source (YAML, JSON, code)'); }, extensions: SOURCE_EXTENSIONS },
];

const OPENABLE_EXTENSIONS = new Set(OPEN_FILE_KINDS.flatMap((kind) => kind.extensions));

/**
 * Viewerが対象とする拡張子のファイルか（ファイルツリーに出すかの判定。#339）。大文字小文字は区別しない。
 * 「ファイルを開くダイアログ」の「対象ファイル」と同じ集合にそろえ、ツリーに出るものと、ダイアログで選べるものを食い違わせない。
 */
function isOpenableFile(name) {
  return OPENABLE_EXTENSIONS.has(path.extname(name).toLowerCase());
}

/**
 * ファイルを開くダイアログの絞り込み（Electronの`filters`の形）。先頭は、対象のファイルすべて（既定）、
 * 末尾は、拡張子を問わないすべてのファイル（対象外の場合は、開くときに、ワーカーが案内する）。
 */
function openDialogFilters() {
  const dotless = (extensions) => extensions.map((extension) => extension.slice(1));
  const everything = [...new Set(OPEN_FILE_KINDS.flatMap((kind) => kind.extensions))];
  return [
    { name: tr('対象ファイル', 'Supported files'), extensions: dotless(everything) },
    ...OPEN_FILE_KINDS.map((kind) => ({ name: kind.name, extensions: dotless(kind.extensions) })),
    { name: tr('すべてのファイル', 'All files'), extensions: ['*'] },
  ];
}

/**
 * ファイルを開くダイアログが、最初に見せるフォルダ（設定の`openDirectoryMode`、#226）。
 *   os: 指定しない（`undefined`。OSの既定の動きになる）
 *   last: 前回開いたファイルのフォルダ（`lastDirectory`）
 *   fixed: 利用者が指定したフォルダ（`fixedDirectory`）
 * 指定したフォルダが、未設定・消えている・フォルダでないときは、`fallback`（「ドキュメント」）にする。
 * 何も指定しないと、場所はOS任せになり、開いている文書とは無関係な場所（例: 起動したフォルダ）から始まることがある。
 */
function openDialogDirectory(settings, fallback, { statSync = fs.statSync } = {}) {
  if (settings.openDirectoryMode === 'os') return undefined;
  const directory = settings.openDirectoryMode === 'fixed' ? settings.fixedDirectory : settings.lastDirectory;
  if (typeof directory !== 'string' || !directory) return fallback;
  try {
    return statSync(directory).isDirectory() ? directory : fallback;
  } catch {
    return fallback;
  }
}

/**
 * 開こうとするファイルの、事前の確認（存在するか、フォルダでないか）。拡張子では、絞らない。
 * 中身がテキストか（バイナリか）は、ワーカーが、中身を見て判断する（#196）。
 * @returns {{ok: true} | {ok: false, message: string}}
 */
function checkOpenTarget(filePath, { statSync = fs.statSync } = {}) {
  if (typeof filePath !== 'string' || !filePath) return { ok: false, message: tr('開くファイルが指定されていません。', 'No file to open was given.') };
  const name = path.basename(filePath);
  let stat;
  try {
    stat = statSync(filePath);
  } catch {
    return { ok: false, message: tr(`ファイルが見つかりません: ${name}`, `File not found: ${name}`) };
  }
  if (stat.isDirectory()) {
    return { ok: false, message: tr(`フォルダは開けません: ${name}（文・図のファイルを、選んでください）`, `Cannot open a folder: ${name} (choose a text or diagram file)`) };
  }
  return { ok: true };
}

/**
 * コマンドライン引数から、開くファイルを探す。オプション（`-`で始まる）は、読み飛ばし、最初のファイルの指定を、
 * 絶対パスにして返す（存在の確認は、`checkOpenTarget`で行い、無ければ、案内を出す）。相対パスは、`cwd`が基準。
 */
function fileFromArgv(argv, { cwd = process.cwd() } = {}) {
  for (const arg of argv) {
    if (!arg || arg.startsWith('-')) continue;
    return path.resolve(cwd, arg);
  }
  return null;
}
/**
 * 文書の中のリンク・ドロップによる遷移を、どう扱うか。
 *   open: Viewerで開く（file: の、開けるファイル）
 *   external: 既定のブラウザ・メールで開く（http・https・mailto）
 *   ignore: 何もしない（アプリの表示を、他のページへ遷移させない）
 */
function classifyNavigation(url) {
  let parsed;
  try { parsed = new URL(url); } catch { return { type: 'ignore' }; }
  if (parsed.protocol === 'http:' || parsed.protocol === 'https:' || parsed.protocol === 'mailto:') {
    return { type: 'external', url: parsed.toString() };
  }
  if (parsed.protocol === 'file:') {
    try {
      const file = fileURLToPath(parsed);
      return { type: 'open', path: file };   // 開けるかは、開くときに、ワーカーが確認して、対象外なら、案内を出す（#196）
    } catch { /* 不正なfile URL */ }
  }
  return { type: 'ignore' };
}

/**
 * 文書内の相対リンク（`other.md`・`../a.md#見出し`）を、原稿のフォルダを基準に解決する（#361）。
 * 表示中のHTMLは、変換結果の置き場所（`.text-compositor`・アプリの領域）にあり、ブラウザに任せると、そこを基準に解決されてしまう。
 * スキーム付き（http・file など）と、文書内のアンカー（`#…`）は、ここでは扱わない（null）。
 * @returns {{path: string, fragment: string|null} | null}
 */
function resolveRelativeLink(href, markdownFile) {
  if (typeof href !== 'string' || !href || href.startsWith('#') || /^[a-z][a-z0-9+.-]*:/i.test(href)) return null;
  let parsed;
  try { parsed = new URL(href, pathToFileURL(markdownFile)); } catch { return null; }
  let file;
  try { file = fileURLToPath(parsed); } catch { return null; }
  let fragment = null;
  if (parsed.hash.length > 1) {
    try { fragment = decodeURIComponent(parsed.hash.slice(1)); } catch { fragment = parsed.hash.slice(1); }
  }
  return { path: file, fragment };
}

module.exports = { checkOpenTarget, fileFromArgv, classifyNavigation, resolveRelativeLink, openDialogFilters, openDialogDirectory, isOpenableFile };
