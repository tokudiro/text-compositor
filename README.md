# text-compositor

図入りのMarkdownを1冊のPDFにするtext-compositorと、すばやく見る閲覧ビューアObunzuです。
Turn Markdown with diagrams into one PDF with text-compositor, and preview it with the Obunzu viewer.

**詳しい説明 / Full guide: [日本語](https://github.com/tokudiro/text-compositor/blob/master/doc/guide-ja.md) | [English](https://github.com/tokudiro/text-compositor/blob/master/doc/guide.md)**

## 特徴 / Features

- **図入りのMarkdownを、1冊のPDFにする。** Mermaid・PlantUML・D2・Graphviz・SysML v2などの図を、1つの原稿に混ぜて書けます。
  Turns Markdown with mixed diagrams (Mermaid, PlantUML, D2, Graphviz, SysML v2 and more) into one PDF.
- **環境構築が要らない。** 必要なツールは自動で取得します。同じ入力からは、同じPDFができます。Mermaidなど、ブラウザで描く図だけは準備が要ります。
  No toolchain setup: tools are fetched automatically, and the same input gives the same PDF. Only browser-drawn diagrams such as Mermaid need a setup step.
- **PDFを作らずに、すぐ見る。** Windows用の[Obunzu](https://github.com/tokudiro/text-compositor/blob/master/viewer/README-ja.md)は、Pythonのインストールが要りません。`.sysml`などの図のファイルも開けます（画面は日本語のみ）。
  [Obunzu](https://github.com/tokudiro/text-compositor/blob/master/viewer/README.md), a viewer for Windows, needs no Python and also opens diagram files such as `.sysml` (the UI is currently Japanese only).
- **VS Codeでも同じ表示。** Obunzuの設定画面から、[拡張](https://github.com/tokudiro/text-compositor/blob/master/vscode/README-ja.md)を入れられます。
  The same preview in VS Code: install the [extension](https://github.com/tokudiro/text-compositor/blob/master/vscode/README.md) from Obunzu's settings.
- **図に注釈を重ねる。** SVGの図形や文字で、注目してほしい所を示せます。
  Annotate diagrams with SVG shapes and text.
- **SysMLの図をGitHubでも見せる。** `--github`で、図をMermaidにしたMarkdownを書き出します。
  Show SysML diagrams on GitHub: `--github` writes Markdown with them converted to Mermaid.

![3種類の図を1つの原稿に混ぜたPDFの例 / Example PDF mixing three kinds of diagrams](https://raw.githubusercontent.com/tokudiro/text-compositor/master/doc/images/mixed-demo.png)

## 始め方 / Getting started

**ビューア / Viewer**: [Releases](https://github.com/tokudiro/text-compositor/releases/latest)からZIPを取得して展開します。
Download the ZIP from Releases and extract it.

**PDFを作る / Build a PDF**（Python 3.12以上 / Python 3.12+）

```bash
pipx install text-compositor
text-compositor design.md
```

> WindowsのMicrosoft Store版Pythonは使えません。[python.org](https://www.python.org/downloads/)版を使ってください。
> The Microsoft Store version of Python on Windows is not supported; use the one from python.org.

## ライセンス / License

[LICENSE](https://github.com/tokudiro/text-compositor/blob/master/LICENSE)
