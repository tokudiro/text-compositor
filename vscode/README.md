# Obunzu Preview

A VS Code extension that shows the same preview as Obunzu Markdown Viewer (Windows only). [日本語](README-ja.md)

## Install

1. Unzip the Obunzu Markdown Viewer distribution and start it.
2. Open the settings (`Ctrl+,`) and press "拡張を入れる" (install the extension) under "VS Codeの拡張".
3. Open a Markdown file in VS Code and run the command "Obunzu: Open Preview".

If you cannot install it from the settings, open the Extensions view in VS Code (`Ctrl+Shift+X`), choose "Install from VSIX..." from the "..." menu, and select `vscode\obunzu-preview.vsix` in the Obunzu folder.

You do not need to install Python or Playwright. The extension uses the Python and diagram tools bundled with Obunzu.

## Language

The extension's commands, settings and messages are in Japanese when the display language of VS Code is Japanese, and in English otherwise. Conversion warnings and errors are not translated by the extension (some are in Japanese), and the Obunzu app itself is still Japanese only. In 0.4.9 and earlier the extension is Japanese only.

## Uninstall

1. Open the Extensions view in VS Code (`Ctrl+Shift+X`).
2. Under "Installed", press "Uninstall" on "Obunzu Preview".
3. Restart if VS Code asks you to.

Deleting the Obunzu folder does not remove the extension. Uninstall it as above when you no longer need it.

## Usage

- Besides the icon at the top right of the editor, you can open it from the right-click menu of the editor or the file list (Markdown and diagram files).
- "Obunzu: Export for GitHub" in the right-click menu writes `name.github.md`, with SysML diagrams converted to `mermaid` (Markdown and `.sysml`). The source is not changed.
- The preview updates when you save the file.
- The preview follows the editor when you scroll.
- Double-click in the preview to jump to the matching line in the editor.
- Warnings and errors are listed in the Problems panel.

## When Obunzu is not found

Obunzu records its location in `%LOCALAPPDATA%\text-compositor\obunzu.json` every time it starts. After moving its folder, start it once. You can also set `obunzu.directory`.

## Limitations

- No PDF output.
- There is one preview. Running the command on another file switches it.
- Unsaved changes are not shown.
- After updating Obunzu, install the extension again from the settings.
