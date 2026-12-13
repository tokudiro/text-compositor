'use strict';
// 画面の文の言語（#708）。日本語と英語の2つだけなので、鍵の表は持たず、使う場所に両方の文を並べて書く。
// 既定は日本語。Obunzuは、設定の「言語」（OSの表示言語に合わせる・日本語・English）で切り替える。
// VS Codeの拡張は、VS Codeの表示言語に合わせて切り替える。
// ElectronにもVS Codeにも依存しない（build-vsix.jsで、拡張にもコピーする）。
// メインプロセスでは`require`、画面（chrome/）では`<script>`で読む（`window.i18n`）。どちらも、同じ書き方で使えるよう、全体を関数で包む。

(function define(root) {
  let japanese = true;

  /** @param {string} language `ja`・`en-US`などの言語の指定。日本語以外は、英語にする。 */
  const setLanguage = (language) => { japanese = /^ja\b/i.test(String(language)); };
  const language = () => (japanese ? 'ja' : 'en');
  const tr = (ja, en) => (japanese ? ja : en);

  const api = { setLanguage, language, tr };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.i18n = api;
}(typeof window !== 'undefined' ? window : globalThis));
