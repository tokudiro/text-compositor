# text-compositor

[日本語](#日本語) | [English](#english)

## 日本語

このリポジトリには、2つのツールがあります。

### text-compositor: Diagram as Code入りのMarkdownをPDFにする

- Mermaid・PlantUML・D2・Graphviz・SysML v2などの図を、1つの原稿に混ぜて書けます。
- 必要なツールは自動で取得します。Mermaidなど、ブラウザで描く図だけは準備が要ります。
- 同じ入力から、同じPDFができます。
- 図の上に、SVGの注釈を重ねられます。

```bash
pipx install text-compositor
text-compositor design.md
```

Python 3.12以上が必要です。WindowsのMicrosoft Store版Pythonは使えないため、[python.org](https://www.python.org/downloads/)版を使ってください。

**[text-compositorの詳しい説明](https://github.com/tokudiro/text-compositor/blob/master/doc/guide-ja.md)**

### Obunzu Markdown Viewer: Diagram as Code入りのMarkdownを見る

- Windows用の閲覧専用ビューアです。Pythonのインストールは要りません。
- Markdownと、`.sysml`などの図のファイルを開けます。保存すると、表示が更新されます。
- VS Codeの拡張でも、同じ表示ができます。
- 画面は、日本語と英語に対応しています（設定の「言語」で切り替えます。既定は、OSの表示言語です）。

[ZIPをダウンロード](https://github.com/tokudiro/text-compositor/releases/latest)して、展開します。

**[Obunzuの詳しい説明](https://github.com/tokudiro/text-compositor/blob/master/doc/obunzu-ja.md)**

## English

This repository has two tools.

### text-compositor: turn Markdown with Diagram as Code into PDF

- Mix Mermaid, PlantUML, D2, Graphviz, SysML v2 and more in one source.
- Tools are fetched automatically. Only browser-drawn diagrams such as Mermaid need a setup step.
- The same input gives the same PDF.
- Lay SVG annotations over a diagram.

```bash
pipx install text-compositor
text-compositor design.md
```

Requires Python 3.12+. The Microsoft Store version of Python on Windows is not supported; use the one from [python.org](https://www.python.org/downloads/).

**[More about text-compositor](https://github.com/tokudiro/text-compositor/blob/master/doc/guide.md)**

### Obunzu Markdown Viewer: view Markdown with Diagram as Code

- A read-only viewer for Windows. No Python installation needed.
- Opens Markdown and diagram files such as `.sysml`, and updates when you save.
- A VS Code extension shows the same preview, in English or Japanese.
- The UI is available in English and Japanese (switch it with "Language" in the settings; the default follows the display language of the OS).

[Download the ZIP](https://github.com/tokudiro/text-compositor/releases/latest) and extract it.

**[More about Obunzu](https://github.com/tokudiro/text-compositor/blob/master/doc/obunzu.md)**

## License / ライセンス

[LICENSE](https://github.com/tokudiro/text-compositor/blob/master/LICENSE)
