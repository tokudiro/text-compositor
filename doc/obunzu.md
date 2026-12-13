# Obunzu Markdown Viewer

*[日本語版 (Japanese version)](obunzu-ja.md)* / *[README](../README.md)*

Obunzu Markdown Viewer (Obunzu for short) is a read-only viewer for Markdown and diagrams. It uses the same conversion engine as text-compositor.

## What it does

- Opens Markdown files and standalone diagram files (Mermaid, PlantUML, D2, Graphviz, Vega-Lite, SVG, `.sysml` and more) and shows them as pictures.
- Updates the view when you save the file, so you can write in your own editor and check the result.
- When a conversion fails, shows which line of the source went wrong.
- Exports a document with SysML diagrams as Markdown that GitHub can display.

## What it does not do

- It does not edit documents or produce a PDF. Use [text-compositor](guide.md) when you need a PDF.
- The UI is in English or Japanese. Choose it with "Language" in the settings (the default follows the display language of the OS). The VS Code extension follows the display language of VS Code.
- It is for Windows (64-bit). There is no build for Mac or Linux.

## Getting started

1. Download the ZIP from the [Releases page](https://github.com/tokudiro/text-compositor/releases/latest).
2. Extract it anywhere and run `obunzu-markdown-viewer.exe`.

Python and the diagram tools are bundled, so there is nothing to install first. There is no automatic update; to update, download the new ZIP and extract it again.

## Use it in VS Code

1. Open the settings in Obunzu (`Ctrl+,`) and press "拡張を入れる" (install the extension) under "VS Codeの拡張".
2. Open a Markdown file in VS Code and run "Obunzu: Open Preview" (in 0.4.9 and earlier, "Obunzu: プレビューを開く").

See the [VS Code extension](../vscode/README.md) for details.

## More

- For users: the [Obunzu usage guide](obunzu-guide/) (in Japanese; its PDF is attached to each release)
- For developers: [viewer/README.md](../viewer/README.md)
