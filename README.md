# text-compositor

[日本語](#日本語) | [English](#english)

![3種類の図を1つの原稿に混ぜたPDFの例 / Example PDF mixing three kinds of diagrams](https://raw.githubusercontent.com/tokudiro/text-compositor/master/doc/images/mixed-demo.png)

## 日本語

図入りのMarkdownを1冊のPDFにするtext-compositorと、すばやく見る閲覧ビューアObunzuです。

### 特徴

- **図入りのMarkdownを、1冊のPDFに**: Mermaid・PlantUML・D2・Graphviz・SysML v2などの図を、混ぜて書けます。
- **環境構築が要らない**: 必要なツールは自動で取得します。Mermaidなど、ブラウザで描く図だけは準備が要ります。
- **同じ入力から、同じPDF**
- **PDFを作らずに、すぐ見る**: Windows用の[Obunzu](https://github.com/tokudiro/text-compositor/blob/master/viewer/README-ja.md)は、Pythonが要りません。`.sysml`などの図のファイルも開けます（画面は日本語のみ）。
- **VS Codeでも同じ表示**: Obunzuの設定画面から、[拡張](https://github.com/tokudiro/text-compositor/blob/master/vscode/README-ja.md)を入れられます。
- **図に注釈**: SVGの図形や文字を重ねて、注目してほしい所を示せます。
- **SysMLの図をGitHubで表示**: `--github`で、図をMermaidにしたMarkdownを書き出します。

### 始め方

- **見るだけ**: [Releases](https://github.com/tokudiro/text-compositor/releases/latest)からObunzuのZIPを取得して、展開します。
- **PDFを作る**（Python 3.12以上）:

```bash
pipx install text-compositor
text-compositor design.md
```

WindowsのMicrosoft Store版Pythonは使えません。[python.org](https://www.python.org/downloads/)版を使ってください。

**[詳しい説明を読む](https://github.com/tokudiro/text-compositor/blob/master/doc/guide-ja.md)**

## English

text-compositor turns Markdown with diagrams into one PDF. Obunzu is a viewer for reading it quickly.

### Features

- **Markdown with diagrams into one PDF**: mix Mermaid, PlantUML, D2, Graphviz, SysML v2 and more.
- **No toolchain setup**: tools are fetched automatically. Only browser-drawn diagrams such as Mermaid need a setup step.
- **Same input, same PDF**
- **View without building a PDF**: [Obunzu](https://github.com/tokudiro/text-compositor/blob/master/viewer/README.md), a viewer for Windows, needs no Python and also opens diagram files such as `.sysml` (the UI is currently Japanese only).
- **The same preview in VS Code**: install the [extension](https://github.com/tokudiro/text-compositor/blob/master/vscode/README.md) from Obunzu's settings.
- **Annotations**: lay SVG shapes and text over a diagram.
- **SysML diagrams on GitHub**: `--github` writes Markdown with them converted to Mermaid.

### Getting started

- **Just viewing**: download the Obunzu ZIP from [Releases](https://github.com/tokudiro/text-compositor/releases/latest) and extract it.
- **Building a PDF** (Python 3.12+):

```bash
pipx install text-compositor
text-compositor design.md
```

The Microsoft Store version of Python on Windows is not supported; use the one from [python.org](https://www.python.org/downloads/).

**[Read the full guide](https://github.com/tokudiro/text-compositor/blob/master/doc/guide.md)**

## License / ライセンス

[LICENSE](https://github.com/tokudiro/text-compositor/blob/master/LICENSE)
