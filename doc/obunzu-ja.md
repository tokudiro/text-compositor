# Obunzu Markdown Viewer（お文図）

*[English version (英語版)](obunzu.md)* / *[README](../README.md)*

Obunzu Markdown Viewer（略称はObunzu）は、Markdownと図を表示する、閲覧専用のViewerです。text-compositorと同じ変換の仕組みで作っています。

## できること

- Markdownのファイルと、図の単体ファイル（Mermaid・PlantUML・D2・Graphviz・Vega-Lite・SVG・`.sysml`など）を開いて、絵にして表示します。
- ファイルを保存すると、表示が更新されます。お使いのエディタで書きながら、見た目を確かめられます。
- 変換に失敗したときは、原稿の何行目で問題が起きたかを示します。
- SysMLの図を含む原稿を、GitHubで表示できるMarkdownに書き出せます。

## できないこと

- 文書の編集と、PDFの出力は、できません。PDFが必要なときは、[text-compositor](guide-ja.md)を使ってください。
- 画面の言語は、日本語か英語です。設定の「言語」で選びます（既定は、OSの表示言語に合わせます）。VS Codeの拡張は、VS Codeの表示言語に合わせます。
- Windows（64ビット）向けです。Mac・Linux向けの配布物は、ありません。

## 始め方

1. [Releasesのページ](https://github.com/tokudiro/text-compositor/releases/latest)から、ZIPを取得します。
2. 好きな場所に展開して、`obunzu-markdown-viewer.exe`を起動します。

Pythonと図のツールは同梱しているため、先にインストールするものはありません。自動更新はありません。更新するときは、新しいZIPを取得して、展開し直してください。

## VS Codeで使う

1. Obunzuの設定画面（`Ctrl+,`）の「VS Codeの拡張」で、「拡張を入れる」を押します。
2. VS CodeでMarkdownを開き、「Obunzu: プレビューを開く」を実行します。

詳しくは、[VS Code拡張の説明](../vscode/README-ja.md)を参照してください。

## もっと詳しく

- 使う人向け: [Obunzu使い方ガイド](obunzu-guide/)（Releasesに、PDFを添付しています）
- 開発する人向け: [viewer/README-ja.md](../viewer/README-ja.md)
