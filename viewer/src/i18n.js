'use strict';
// 画面の文の言語（#708）。日本語と英語の2つだけなので、鍵の表は持たず、使う場所に両方の文を並べて書く。
// 既定は日本語。Obunzuは、まだ切り替えない。VS Codeの拡張が、VS Codeの表示言語に合わせて切り替える。
// ElectronにもVS Codeにも依存しない（build-vsix.jsで、拡張にもコピーする）。

let japanese = true;

/** @param {string} language `ja`・`en-US`などの言語の指定。日本語以外は、英語にする。 */
const setLanguage = (language) => { japanese = /^ja\b/i.test(String(language)); };
const language = () => (japanese ? 'ja' : 'en');
const tr = (ja, en) => (japanese ? ja : en);

module.exports = { setLanguage, language, tr };
