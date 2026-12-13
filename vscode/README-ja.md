# Obunzu Preview

[English](README.md)

Obunzu Markdown Viewerと同じ表示のプレビューを、VS Codeで出す拡張です（Windowsのみ）。

## 入れ方

1. Obunzu Markdown Viewerの配布版（ZIP）を展開して、起動します。
2. 設定画面（`Ctrl+,`）の「VS Codeの拡張」で、「拡張を入れる」を押します。
3. VS Codeで原稿を開き、コマンド「Obunzu: プレビューを開く」を実行します。

設定画面から入れられない場合は、VS Codeの拡張機能ビュー（`Ctrl+Shift+X`）の右上の「…」から「VSIXからのインストール」を選び、Obunzuのフォルダの`vscode\obunzu-preview.vsix`を指定します。

Python・Playwrightを、別にインストールする必要はありません。拡張は、Obunzuに同梱されたPythonと図のツールを使います。

## 外し方

1. VS Codeの拡張機能ビュー（`Ctrl+Shift+X`）を開きます。
2. 「インストール済み」の「Obunzu Preview」で、「アンインストール」を押します。
3. 再起動を促された場合は、従います。

Obunzuのフォルダを削除しても、拡張は残ります。不要になったら、上の手順で外してください。

## 使い方

- エディタ右上のアイコンのほか、エディタやファイル一覧の右クリックから開けます（Markdownと図の単体ファイル）。
- 右クリックの「Obunzu: GitHub用に書き出す」で、SysMLの図を`mermaid`にした`名前.github.md`を書き出せます（Markdownと`.sysml`）。原稿は変わりません。
- プレビューは、ファイルを保存すると更新します。
- エディタをスクロールすると、プレビューも追随します。
- プレビューをダブルクリックすると、エディタの対応する行へ移動します。
- 警告とエラーは、「問題」パネルに出ます。

## Obunzuが見つからない場合

Obunzuは、起動するたびに自分の場所を`%LOCALAPPDATA%\text-compositor\obunzu.json`に記録します。Obunzuのフォルダを移したときは、一度起動してください。設定`obunzu.directory`でも指定できます。

## 制限

- PDFの出力はできません。
- プレビューは1つです。別の原稿でコマンドを実行すると、切り替わります。
- 保存していない変更は、プレビューに反映されません。
- Obunzuを更新したら、設定画面から拡張を入れ直してください。
