# よくあるエラー

| メッセージ | 原因と対処 |
| --- | --- |
| `Config file not found` | `--config` のパスが誤っているか、カレントディレクトリに `text-compositor.config.yaml`/`.json` が無い |
| `Template not found` | `template.path` の値が同梱テンプレート名（`.typ`なし）でも独自テンプレートのパス（`.typ`あり）でも見つからない。綴りミスを確認 |
| `Chapter file not found` | `chapters` に書いたファイル名が `inputs.dir` 配下に存在しない |
| `Image not found` | Markdown内で参照している画像がそのMarkdownファイルからの相対パスで見つからない |
| `'typst-exec' is allowed only under a 'reviewed/' directory` | `typst-exec`ブロックを `reviewed/` 配下以外のファイルで使った |
| `The 'playwright' package is required for mermaid rendering` | Mermaid図があるのに`playwright`パッケージが未インストール（`pip install "text-compositor[mermaid]"`。クローンして使う場合は`pip install -e ".[mermaid]"`） |
| `No system Chrome/Edge found` | Mermaid図があるのにChrome/Edgeが未インストール |
| `N Hangul character(s) are not in any font, so the PDF shows an empty box`（ハングル・漢字・絵文字） | その文字を持つフォントが無く、PDFでは空の四角（□）になる。その文字を持つフォントを、`fonts.dir`で指定したフォルダに置く（[plugins: 図表プラグインの有効・無効](04_plugins_and_inputs.md)の「fonts」） |

## PDFが更新されない

`--if-changed` を付けていると、出力PDFが入力・config・テンプレートより新しい場合にビルドをスキップします（`Skipped (up to date)` と表示されます）。Typstのバージョンを更新した場合や、`project_dir` の外にある画像などを差し替えた場合は、変更を検知できません。`--if-changed` を外して実行してください。

## 生成物を作り直したい

`--clean` は、ビルドせずに出力PDFと `.text-compositor/` 直下の中間ファイルを削除します。図表のキャッシュ（`.text-compositor/cache/`）も消したいときは `--clean-cache` を使います。図表が古いまま更新されないときにも有効です。詳しくは[出力先とテンプレート](03_output_and_template.md)を参照してください。

## メッセージを英語で見たい場合

`--help`の説明、引数の誤り、ビルドの進み具合（PDFの生成・削除・監視）、ファイルが見つからない・コンパイルの失敗などのエラーのメッセージは、`--lang en`を付けると英語になります（`--lang ja`で日本語）。省略すると、OSの言語に合わせます（判定できなければ日本語）。環境変数や設定ファイルでは、指定できません。

```bash
text-compositor --lang en --help
```

Python APIでは`lang="en"`、ワーカーでは`params.lang`で指定します（[Python API](13_python_api.md)）。

Graphviz（diagraph）やPikchrなど、図のツール自身が出すエラーと、プラグインのメッセージは、英語のままです。環境の確認（`--check-env`）の結果と、ワーカーへの依頼の誤りの文は、まだ英語だけです。順に、日本語でも出せるようにしています（[#722](https://github.com/tokudiro/text-compositor/issues/722)）。

## 詳しい状況を見たい場合

エラーメッセージだけでは原因が分からない場合、`-v`/`--verbose`を付けて再実行すると、処理中の章やキャッシュの再利用状況など詳しいログが出ます。生成されたTypstコード自体を確認したい場合は`--keep-temp`を付けると、ビルド成功時も`.text-compositor/temp_build.typ`（中間生成物）が削除されずに残ります（失敗時は元々常に残ります）。
