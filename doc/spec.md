# text-compositor: 複数のテキストから文書を組み上げるツール 仕様書

## 1. 目的
テキストファイルを、1つ1つ独立した断片として扱うツールである。複数の断片を、人間の手作業によるレイアウト調整なしに、1つの人間可読なPDF文書へ決定論的に組み上げる（compose）。AIが生成し人間が加筆・修正した原稿はもちろん、既存の手作成ドキュメントを持ち込んで整理・統合する用途にも使える。これにより「Docs as Code」の概念と「書き手からのデザイン権限の剥奪」を実証する。

このツールの核となる考え方は、Text（Model）とPDF（View）の分離である。原稿ファイル（Markdown等）は文書の内容そのもの、すなわちModelである。テンプレート（Typst）とレイアウト規則は見た目、すなわちViewである。原稿の書き手は、見た目のためのレイアウト調整を一切行わない。

Viewの既定値はテンプレートが持つ。個々の文書で既定値と異なる見た目にしたいときだけ、`config.yaml`側で明示的に上書きする。この「テンプレートの既定値を基本とし、`config.yaml`で上書きできる」という優先順位は、`cover`/`toc`/`header`/`footer`等、`document:`配下の各設定に共通する設計方針である。設定の優先順位全体は6章を参照。

入力となるテキストファイルはMarkdownに限らない。プレーンテキスト、コードコメント、YAML、JSON、CSVなど、あらゆるテキストファイルが対象になり得る。`chapters`のファイルは拡張子で扱いが分かれる： `.md`/`.markdown`はMarkdownとして変換し（7章）、`.yaml`/`.yml`/`.json`はシンタックスハイライト付きの等幅表示、`.dot`/`.gv`/`.mmd`/`.puml`/`.plantuml`/`.pu`/`.d2`/`.pikchr`/`.flow`/`.dsl`は図表ソースファイルとして1章分描画し（11章、[#53](https://github.com/tokudiro/text-compositor/issues/53)）、`.csv`はTypstのテーブルとして構造化して描画し（後述、[#36](https://github.com/tokudiro/text-compositor/issues/36)）、それ以外（プレーンテキスト・コードファイル等）は素の等幅表示にする。いずれもMarkdown以外の拡張子ではmarkdown-itを一切通さないため、行頭の`#`や`-`等がMarkdown構文として誤解釈されることはない（[#15](https://github.com/tokudiro/text-compositor/issues/15)）。HTMLを入力フォーマットとして本格対応することは検討のうえ見送った（8章）。

もう1つの要件は「書いている場所で、そのままPDFにできること」。ドキュメントの置き場所をツールの都合に合わせさせない。

## 2. 実行環境の要件
実行環境に関する要件は本章に一本化する。他章で個別の依存関係（Typst、Mermaid等）に触れる際も、方針はここを参照する。

### ツール群の方針

text-compositor（PDF）とObunzu（Viewer）は、営利目的ではなく、世の中のドキュメント作業を軽減するためのツールである。次の3つを、ツール群共通の方針とする。依存や図表ツールを足すときは、この3つに照らして判断する。

1. **商用利用が無償で可能である。**
   * 利用者は、商用を含めて、無償で使える。登録・利用回数・利用地域・出力への制限や課金を、設けない。
   * 依存（同梱するもの、実行時に使うもの）は、この条件を妨げないライセンスのものに限る。商用利用の禁止・有償・利用の制限がつくものは、使わない。
   * 同梱するときは、そのライセンスの条件（全文・著作権表示・ソースの入手先の明記など）を、配布する側が満たす。本体（MIT）に、同じライセンスを課すもの（GPL・AGPLなどの強いコピーレフト）は、取り込まない。
2. **ローカルで動作し、読み込む情報と出力する情報は、すべてローカルPC内に閉じる。**
   * 原稿・図・設定・生成物は、ローカルPC内だけで処理し、外部へ送らない。外部API・SaaS・テレメトリ・利用状況の送信は、行わない。
   * 文書を開く・ビルドするだけで、原稿や出力の内容が、外部へ出る通信（画像のURLの読み込みなど）が起きないようにする。ツールやフォントを取得するための通信は、方針（3）で扱う。
3. **可能な限り、配布ファイルの中に全部入っており、ネットワークへ接続してインストールしなくてよい。**
   * 配布物（ObunzuのZIP）に、動作に必要なものを、できる限り、すべて入れる。展開したあとに、追加の取得が要らない。
   * 大きさ・ライセンス・プラットフォームの違いで、入れるのが難しいものは、例外として、取得が要ることを明記する。
   * **Obunzuは、ZIPを展開して起動するだけで、別のインストールなしに、対応する図を描けることを目標にする。** 別にインストールするものは、できるだけ減らす。
   * **pip版（PyPIのパッケージ）は、例外とする。** `pip install`は、導入のためのネットワーク接続を前提とする利用者（開発者・CI）が対象であり、パッケージを小さく保つことを優先して、フォント・図表ツールなどは、初回に取得してよい（取得したものは、キャッシュして、以後は取得しない）。
   * **CIは、例外とする。** GitHub Actionsなど、毎回まっさらな、使い捨ての環境（CI）では、実行時に取得してよい。取得するのは、必要なものだけにし、取得物は、`actions/cache`で保存して、取得する量と回数を、できるだけ減らす（下の「取得の再試行」）。方針（2）（原稿を外へ送らない）は、CIでも保つ。

**現状と方針の差**（2026-09-29時点、外部の画像の扱い（#238）を実装後に更新。pip版とCIでの取得は、例外なので、差に含めない。ObunzuのZIPの実行時の取得は、Mermaid用のブラウザ（Electron自身のChromiumのため、そもそも不要）を除き解消し、外部の画像（下表）も、既定で読み込まない扱いにしたため、差はない）:

| 対象 | 現状 | 方針との差 |
|---|---|---|
| 日本語フォント（Noto Sans JP、約9.2 MB。PDF） | 初回のビルドで取得する（9章） | 例外（pip版は、取得してよい） |
| コードブロック用の等幅フォント（Noto Sans Mono CJK JP。RegularとBold、約32 MB。PDF。[#511](https://github.com/tokudiro/text-compositor/issues/511)） | 初回のビルドで取得する（Noto Sans JPと同じ仕組み・同じ置き場所） | 例外（pip版は、取得してよい） |
| Typstのパッケージ（`@preview/...`。`diagraph`など） | 初回のコンパイルで、Typstが取得する | 例外（pip版・CI） |
| PlantUML（JRE 約50 MB＋jar 約17.6 MB） | 初回の描画で取得する（11章） | 例外（pip版・CI）。Obunzuは、下の行のとおり同梱済み |
| D2（バイナリ 約13 MB） | 初回の描画で取得する（11章） | 例外（pip版・CI）。Obunzuは、下の行のとおり同梱済み |
| Structurizr（JRE 約50 MB＋structurizr-cli一式 約99 MB） | 既定オフ（`plugins.structurizr`）。有効時、初回の描画で取得する（11章8） | 例外（pip版・CI）。既定オフのため、有効化しない限り取得は起きない。Obunzuは、下の行のとおり同梱済み・常時有効 |
| Mermaid（PDF・CLI） | `playwright`（任意の依存）と、システムのChrome/Edge。なければ、Chromium（約700 MB）を取得する。`mermaid.min.js`（約5.5 MB）も取得する | 例外（pip版・CI。ブラウザが要るため、原理的にも難しい） |
| Obunzuの図（Mermaid・PlantUML・D2・Structurizr） | すべてZIPに同梱済み（Java・`plantuml.jar`・D2本体・structurizr-cli絞り込み版・`mermaid.min.js`。[#290](https://github.com/tokudiro/text-compositor/issues/290)・[#310](https://github.com/tokudiro/text-compositor/issues/310)）。Graphviz・Pikchr・フローチャート・CeTZ・Fletcher・timelineyは、同梱のtypstと、そのパッケージ（`diagraph`・`kip`・`diagraph-layout`・`cetz`・`fletcher`・`timeliney`）で描くため、そもそも取得しない（[#264](https://github.com/tokudiro/text-compositor/issues/264)・[#213](https://github.com/tokudiro/text-compositor/issues/213)・[#236](https://github.com/tokudiro/text-compositor/issues/236)・[#294](https://github.com/tokudiro/text-compositor/issues/294)） | **差はない**（方針（3）を達成。Obunzuの初回起動時の追加ダウンロードは、ゼロになった） |

取得するときも、原稿の内容は、外部へ送らない（ツールやフォントのダウンロードだけである）。取得したものは、SHA256で確認する（該当するもの）。

他章と`viewer-distribution.md`にある、「同梱しない」「初回に取得する」という記述は、現状の実装の説明である。方針（3）との差は、上の表にある。

* **Python中心・最小限のダウンロード（現状の実装）**: コアはPython（`text_compositor/`）のみで完結する。追加が必要なものは、その場でのダウンロードで賄い、常駐サーバーやコンテナは要求しない。上の方針（3）に向けて、この取得を減らしていく（現状と方針の差は、上の表）。
  * Typstコンパイラ: バイナリを同梱せず、PyPIのホイール経由で取得する（3章）。
  * オプトインの図表プラグイン: Mermaidは`pip install playwright`とシステムにインストール済みのChrome/Edge（新規ダウンロードはしない）、PlantUMLはJREを、D2はD2公式CLIバイナリをその場取得する（11章、[#35](https://github.com/tokudiro/text-compositor/issues/35)、[#90](https://github.com/tokudiro/text-compositor/issues/90)）。
  * 日本語CJKフォント: リポジトリに同梱せず取得（ダウンロード）する方式とする。コードブロック用の等幅フォント Noto Sans Mono CJK JP（Regular/Bold。#511）も、同じ仕組み・同じ場所に取得する（SHA256は、ファイルごとに固定）。Noto Sans JP（Regular/Bold）を初回ビルド時にOS標準のユーザーキャッシュ領域（`platformdirs`経由。Windows: `%LOCALAPPDATA%\text-compositor\Cache`、Linux: `~/.cache/text-compositor`、macOS: `~/Library/Caches/text-compositor`）へダウンロード・キャッシュし、以降はキャッシュを使う（9章）。`tool_dir`（ツール本体のインストール場所）を使わないのは、「クローンして直接叩く」「pipインストール」いずれの実行方式でも同じ場所にキャッシュを置くため（[#50](https://github.com/tokudiro/text-compositor/issues/50)、[#110](https://github.com/tokudiro/text-compositor/issues/110)）。
* **取得の再試行**（[#189](https://github.com/tokudiro/text-compositor/issues/189)）: フォント・Mermaid用のJS・JRE・PlantUML・D2のダウンロードは、一時的な失敗（HTTPの5xx・408・429、接続エラー、時間切れ、途中で切れた転送）を、間隔を空けて（1秒、3秒）、合計3回まで再試行する。404などの恒久的な失敗、ディスクへの書き込みの失敗、チェックサムの不一致は、再試行せず、従来どおりエラー終了する。取得中は`.part`ファイルへ書き、成功したときだけ置き換える（途中で切れた書きかけが、取得済みとして使われない）。CIでは、取得物（`~/.cache/text-compositor`）とTypstのパッケージ（`~/.cache/typst`）を`actions/cache`で保存し、2回目以降は、ネットワーク取得をしない。Typstのパッケージ（`@preview/...`）の取得は、Typstコンパイラの内部で行われ、再試行はできないため、キャッシュで軽減する。
* **外部サーバー・SaaS非依存**（上の方針（2））: どこかの外部サーバーやSaaSに依存しない。図表描画を含め、外部APIへの通信によるコンテンツ生成は一切行わず、常に完全ローカルで完結させる。これは絶対要件であり、11章のプラグインにも適用される。
* **GitHub Actions上での完結**: 「Python中心・最小限のダウンロード」と「外部サーバー・SaaS非依存」の帰結として、GitHub Actions（`ubuntu-latest` などのGitHub-hosted runner）上だけで、セルフホストサーバーなしに完結してビルドできる。
* **ローカル環境（Windows/Linux/macOS）**: 同じ理由で、Python（および必要に応じてJRE等の軽量ランタイム）さえ用意すれば、Windows/Linux/macOSいずれでも同一の手順でビルドできる。

## 3. ツールとドキュメントの分離
ツール本体とドキュメントは役割を分離する。原稿は通常、章ごとに分割された複数のテキストファイル（それぞれが1つの独立した断片。1章）として、ツール外の任意の場所に存在する。原稿をツール側へコピーする運用は行わない。

* **ツール本体（このリポジトリ）**: 変換エンジン（`text_compositor/`）とテンプレート。書き換えずに使えるものだけを置く（フォントはリポジトリ・pip版に同梱せず、初回のビルドで取得する方式。2章・9章）。
* **ドキュメント（任意の場所）**: テキストファイル群（Markdownのほか、YAML・JSON・CSV・図表ソースなど。1章）、画像、設定ファイル。ツールのディレクトリ構成に従う必要はない。
  * 設定ファイルの推奨名は `text-compositor.config.yaml`。
  * `--config` で明示するか、省略時はカレントディレクトリ（ドキュメント側）直下のこのファイルを自動的に探す。ツール本体のディレクトリ（`tool_dir`）は探索しない。

クローンして直接叩く場合のディレクトリ構成は以下のとおり（pipインストールした場合は、これらのファイルの代わりに`text-compositor`コマンドが使える。4章）。

```text
<ツール本体>                                <ドキュメント（任意の場所・複数可）>
text-compositor/                         my-project/
 ├── build.py            # 後方互換ラッパー  ├── 01_intro.md
 ├── text_compositor/                     ├── 02_features.md
 │   ├── build.py        # CLIの入口         ├── 03_architecture.md          # 複数ファイルを1冊に結合
 │   ├── *.py            # 実装（下記）      ├── text-compositor.config.yaml # --config で指定（既定推奨名）
 │   └── templates/      # 既定テンプレート
 └── doc/spec.md                             ├── images/
                                              └── manual.pdf                  # 既定の出力先
```

* **実装のモジュール構成**（[#157](https://github.com/tokudiro/text-compositor/issues/157)）: `text_compositor/`の実装は、責務ごとに次のモジュールへ分かれている。依存は下から上へ一方向で、循環しない。
  * `build.py`: CLIの入口（引数の解析、`--clean`、`--watch`）。`text-compositor`コマンドと、リポジトリ直下の`build.py`ラッパーは、ここの`build()`を呼ぶ。
  * `project.py`: 1つのconfigのビルド本体（`_build_one`・`_build_project`）。Python API（`api.py`）もこれを呼ぶ。
  * `config.py`（configの読み込み・変数展開）、`document.py`（プリアンブル・改訂履歴・用語集・テンプレート）、`chapters.py`（章の展開と、章ごとのTypstコード）、`compiler.py`（Typstのコンパイルとエラー位置の対応づけ）、`changes.py`（`--watch`・`--if-changed`の変更検出）。
  * `renderer.py`: Markdown（markdown-it-pyのAST）をTypstへ変換する`TypstRenderer`（[#225](https://github.com/tokudiro/text-compositor/issues/225)。入口（`render_chapter`・`render`）と、状態・設定・front-matter・変数の展開を持つ）。責務ごとに、ミックスインへ分けてある。`TypstRenderer`が全ミックスインの状態（`self`の属性）を持つため、ミックスインの間は、`self`のメソッドとして呼び合い、モジュールの依存は、ミックスインから`renderer.py`へは向かわない。
    * `renderer_tokens.py`（`TokenMixin`）: markdown-itのトークン列（ブロック要素）の走査`render_tokens`と、行番号・警告・HTMLトークン・ソース位置の対応づけ（`@srcmap`）。
    * `renderer_inline.py`（`InlineMixin`）: インライン要素`render_inline`・文字のエスケープ・用語索引・文字色。
    * `renderer_tables.py`（`TableMixin`）: Markdownの表と`.csv`。
    * `renderer_layout.py`（`LayoutMixin`）: `:::`のレイアウトブロック。
    * `renderer_diagrams.py`（`DiagramMixin`）: 図のフェンス（Mermaid・PlantUML・D2・Structurizr・Graphviz・Pikchr・CeTZ・Fletcher・timeliney・finite・Vega-Lite・Vega・WaveDrom・Bytefield・svg）の描画と、SVGのキャッシュ（`_diagram_cache_key`）。外部ツールの取得・検出を呼ぶ名前（`ensure_mermaid_js`・`find_system_d2`・`ensure_structurizr_cli`など）は、このモジュールにある。テストで差し替える（`monkeypatch`）ときは、`text_compositor.renderer_diagrams`を対象にする。
    * `renderer_options.py`（[#488](https://github.com/tokudiro/text-compositor/issues/488)）: プラグインの有効・無効の表（`PLUGIN_FLAGS`: configのキー・`TypstRenderer`の引数名・既定値）と、configから読む`plugin_flags_from_config()`、フラグをレンダラーの属性にする`apply_plugin_flags()`。PDFのビルド（`project.py`）と、Python API・HTML出力（`api.py`）が、同じ表を使う。`TypstRenderer.__init__`は、プラグインのフラグを`**plugin_flags`で受け（名前は、表で検証する。表にない名前は`TypeError`）、`base_dir`・`typst_root`以外の引数は、キーワード専用。プラグインを足すときは、表に1行足すだけでよい（属性名は、引数名と同じ。`cetz`・`fletcher`・`timeliney`・`finite`だけは、`figure_enabled`の辞書）。`config.py`の`plugins:`の許可キーとの一致は、`tests/test_renderer_options.py`が調べる。
    * `html_output.py`の`HtmlRenderer`は、`TypstRenderer`を継承する。
    * `typst_literal.py`は、Typstの文字列リテラルの補助関数。
  * `deps.py`（外部ツール・取得物の検出とダウンロード）、`env_check.py`（`--check-env`）、`mermaid.py`（Mermaid・Vega・WaveDrom・Bytefield用ブラウザ）、`vega_render.py`（Vega・Vega-Liteの仕様の検査と、ブラウザで実行する描画スクリプト）、`wavedrom_render.py`（WaveDromの仕様の検査と、描画スクリプト）、`bytefield_render.py`（Bytefieldの入力の検査と、描画スクリプト）、`host_renderers.py`（Viewerのような呼び出し元へ図の描画を任せるフック）、`log.py`（ログの詳細度）。
* **サンプル（`sample/`）の方針**（[#641](https://github.com/tokudiro/text-compositor/issues/641)）: サンプルは、ツールの能力を示す、実際の文書の例である。図や機能を並べただけでは、その文書を「書けた」とは言えないため、次を守る。
  * **具体的に書く**: 次の4つを、すべて満たす。(1) 数値・名前・値が書かれている（「上限を設ける」ではなく「3秒」）。(2) 入力・出力・失敗したときの動作が書かれている。(3) 他の章の項目（品質目標・制約・決定の番号など）への参照がある。(4) 図や表の言い換えではなく、図に出ない情報（内部の決まり・理由）がある。例は、arc42の12章に沿ったC4サンプル（`sample/c4-structurizr/`・`sample/c4-plantuml/`。[#625](https://github.com/tokudiro/text-compositor/issues/625)）。
  * **省くときは、構造上の理由を、文書に書く**: ページ数や図の枚数を理由に、内容を省かない。省くのは、別の章に書いた内容や、同じ構造の繰り返しに限り、その理由を、文書の中に書く（例: 6章の冒頭に、書かなかったシナリオと理由を書いた）。章の長さに、上限は設けない。
  * **作りながら、ツールの課題を探す**: 実際に文書を書くと、ツールの課題が見つかる（改ページ・図の大きさ・表紙・用語索引・目次など。#629〜#633・#636）。見つかった課題は、サンプルの側で回避して済ませず、issueにする。
  * **見やすさを確かめる**: ページの割り付け（表の孤立行・見出しだけがページの末尾に残る、など）は、PDFを実際に見て確かめる。
* **Typstコンパイラの入手方法**: バイナリを同梱しない（2章）。PyPIの `typst` パッケージ（[typst-py](https://github.com/messense/typst-py/)、`requirements.txt` で版固定）がOSごとのホイールにコンパイラ本体を含むため、`pip install -r requirements.txt` だけで済む。`compiler.py` は `typst.compile(input, output=, root=)` というPython APIを直接呼び出すだけで、バイナリの配置やOS判定コードを持たない。

## 4. 使い方（CLI 仕様）
実行方法は2通りある（[#111](https://github.com/tokudiro/text-compositor/issues/111)、2章・3章参照）。どちらも同じ`build.py`のロジック（実体は`text_compositor/build.py`）を呼び出す。

* **pipインストール方式**: `pipx install text-compositor`（推奨）または`pip install text-compositor`でインストールし、`text-compositor`コマンドを使う。
* **クローンして直接叩く方式**: リポジトリをクローンし、トップレベルの`build.py`（`text_compositor/build.py`への薄いラッパー）を直接実行する。

```bash
text-compositor --config <path/to/text-compositor.config.yaml>
# または（クローンして直接叩く場合）
python build.py --config <path/to/text-compositor.config.yaml>
```

* **`FILE.md`（位置引数）・`-o/--output`・`-t/--template`**（[#179](https://github.com/tokudiro/text-compositor/issues/179)）: 単一のMarkdownファイルを、`config.yaml`なしでPDFにする。`text-compositor FILE.md`。Python API（`Session.build`。[#167](https://github.com/tokudiro/text-compositor/issues/167)）と同じ、単一Markdownのconfigの組み立て（`_single_markdown_config`）と、ビルド本体（`_build_project`）を呼ぶ薄いラッパーである（`text_compositor/build.py`の`_build_single_markdown`）。詳細は、下の「単一ファイルの直接指定（#179）」。
* **`--config <path>`**: 設定ファイル（yaml/json）へのパス。省略した場合はカレントディレクトリ直下の `text-compositor.config.yaml`/`text-compositor.config.json` を探す（5章）。どちらも指定・発見できなければエラー終了する。
* **`--config-list <path>`**: ビルド対象のconfigファイルパスを1行1件で列挙したテキストファイルを渡し、1回の実行で複数PDFをビルドする（[#73](https://github.com/tokudiro/text-compositor/issues/73)）。`--config`とは同時指定できない。
* **`--check-env`**: 実行環境の前提（隔離環境（venv/pipx）の使用有無、依存パッケージ、Typstバージョン、キャッシュ済みアセット、Mermaid/PlantUML/D2の前提条件）を、ビルドを実行せずに確認する（[#37](https://github.com/tokudiro/text-compositor/issues/37)、[#113](https://github.com/tokudiro/text-compositor/issues/113)）。
* **`-q`/`--quiet`・`-v`/`--verbose`**（[#52](https://github.com/tokudiro/text-compositor/issues/52)）: 実行時のログの詳細度を制御する。既定は`[Info]`まで表示、`[Warning]`/`[Error]`/`[Success]`は常に表示する。`-q`は`[Info]`を抑制し、`-v`は処理中の章・キャッシュ再利用状況などの`[Verbose]`ログも追加表示する。同時指定は不可。
* **GitHub Actions上での警告・エラーのアノテーション**（[#29](https://github.com/tokudiro/text-compositor/issues/29)）: 環境変数`GITHUB_ACTIONS=true`を検出したときだけ、既存の`[Warning]`/`[Error]`行に加えて`::warning file=...,line=...::message`形式のワークフローコマンドも出す。GitHub側がこれをPull Requestの差分上へのアノテーションとして表示する。新しいCLIフラグ・config.yamlの項目は無く、実行環境による自動切り替えのみ。対象は警告・エラーのみ（`[Hint]`/`[Info]`に対応するGitHub側の注釈種別が無いため対象外）。ファイルパスは`GITHUB_WORKSPACE`（チェックアウト先）相対に変換する必要があるため、`GITHUB_WORKSPACE`の外を指す原稿（3章の「ツールとドキュメントの分離」により起こり得る）は、ファイル・行番号無しの`::warning::message`にフォールバックする。
* **`--lang <ja|en>`**（[#715](https://github.com/tokudiro/text-compositor/issues/715)）: `--help`の説明と、引数の誤りのメッセージの言語。ビルドの進み具合とエラーの文も、文の一覧表（`messages.py`）に移したものは、この言語で出す（[#722](https://github.com/tokudiro/text-compositor/issues/722)。移したモジュールは、`tests/test_i18n.py`の`TRANSLATED_MODULES`）。省略すると、OSの言語に合わせる（判定できなければ`ja`）。環境変数・configでは指定しない。Python APIの`lang=`、ワーカーの`params.lang`と同じ考え方で、優先順位は「リクエストの項目・API引数 ＞ コマンドライン引数 ＞ OSの言語」。
* **`--keep-temp`**（[#52](https://github.com/tokudiro/text-compositor/issues/52)）: ビルド成功時も中間ファイル（`temp_build.typ`等、12章）を削除せずに残す。既定では失敗時のみ残る。
* **`--watch`**（[#30](https://github.com/tokudiro/text-compositor/issues/30)）: 初回ビルド後も終了せず、保存を検知して自動で再ビルドする。`--check-env`とは同時指定できない。`--config-list`と併用した場合は、config単位で監視し、変更があったconfigだけを再ビルドする。
  * **監視対象**: config自身、`project_dir`配下、`inputs.dir`配下、`.typ`パス指定のテンプレート。ツール同梱テンプレート（名前指定）は対象外。`.`で始まるディレクトリ・ファイル（`.git`・`.text-compositor`・エディタのスワップファイル等）、末尾`~`のファイル、出力先（`output.dir`配下）は無視する。`project_dir`の外にある画像などを`--root`経由で参照している場合、その変更は検知しない。
  * **検知方式**: 標準ライブラリのみで、0.5秒間隔にファイルの更新日時・サイズを走査する（2章の依存最小化方針に沿い、`watchdog`等は導入しない）。変更を検知したら、変化が止まる（0.3秒間隔の再走査で一致する）のを待ってからビルドする。エディタの「一時ファイルへ書いてリネーム」等の複数回の更新で、途中状態をビルドしないため。
  * **失敗時の挙動**: 初回を含め、ビルドが失敗しても終了せずエラーを表示して次の保存を待つ（編集→保存→確認の繰り返しが用途のため）。修正して保存すれば再ビルドされる。`Ctrl+C`で終了する。
  * **再ビルドのたびに監視対象を解決し直す**: configの編集で`inputs.dir`やテンプレートが変わっても追従するため。configが壊れている間は、configと`project_dir`のみを監視する。
* **`--if-changed`**（[#151](https://github.com/tokudiro/text-compositor/issues/151)）: makeのように、出力PDFが依存物より新しければビルドをスキップする（`[Info] Skipped (up to date): <PDF>`を出力して正常終了）。`--config-list`と併用した場合は、config単位で判定する。`--clean`・`--watch`とは同時指定できない。以下の決定事項に沿う。
  * **既定はオプトイン**: `--if-changed`を付けない限り、従来どおり毎回全章を再生成する。既定を変えると「入力は変えたのにPDFが古いまま」という事故を既存の利用者に起こし得るため。
  * **判定方法は更新日時のみ**（make方式。内容ハッシュは採用しない）: 出力PDFの更新日時が、依存物の最新の更新日時より**厳密に新しい**ときだけスキップする。出力PDFが無ければ再生成する。ハッシュ方式は、判定のたびに全入力を読む必要がある。しかも図表SVGのキャッシュキー（[#26](https://github.com/tokudiro/text-compositor/issues/26)）と違い、出力PDFに対応するハッシュの保存先という状態を新たに持つことになり、得られる利点に見合わないと判断した。
  * **依存物**: `--watch`と同じ解決処理（`_watch_targets`/`_watch_snapshot`）を共有する。config自身、`project_dir`配下（`inputs.dir`が外にあればそれも）、`.typ`パス指定のテンプレートに加え、ツール自身（`text_compositor/`直下の`.py`）と同梱テンプレートを含める。text-compositor本体の更新（`pip upgrade`等）で、入力が同じでも出力が変わり得るため。`.`で始まるディレクトリ・ファイル（`.text-compositor`等）と、出力先（`output.dir`配下）は含めない。`.pdf`ファイルは（`.typ`テンプレート等として個別に指定されたものを除き）依存物から除外する。`project_dir`を共有する別configの出力PDFを入力とみなすと、`--config-list`で互いに常に再生成となるため。
  * **判定に含まれないもの**: (1)Typstのバージョン（更新日時では検出できない。Typstを更新した後に再生成したいときは`--if-changed`を外して実行する）。(2)`project_dir`の外にある画像等（`--watch`と同じ制約）。(3)`variables`の`env`参照先の環境変数の値（環境変数を変えても、ファイルが変わらなければスキップされる）。
  * **CIでの扱い**: `actions/checkout`は全ファイルの更新日時を取得時刻にするため、`--if-changed`を付けるだけではCIでは常に再生成になる（PDFが無いか、入力より古いため）。CIで効果を出すには、出力先を`actions/cache`等で復元する必要がある。ただし復元されたPDFも復元時刻の更新日時になるので、`checkout`より後に復元した場合に限りスキップされる。実運用での有効性は未検証。CIでは、更新日時の代わりに`actions/cache`のキー（入力ファイルのハッシュ）でキャッシュの命中を判断する運用のほうが確実な可能性がある（推測）。
* **`--clean`・`--clean-cache`**（[#151](https://github.com/tokudiro/text-compositor/issues/151)）: ビルドせず、生成物を削除して終了する（`make clean`相当）。Typstやフォントの取得は行わないため、環境不備があっても実行できる。`--config-list`と併用した場合は、全configを対象にする。`--check-env`・`--watch`・`--if-changed`とは同時指定できない。
  * **`--clean`の削除対象**: 出力PDF（`output.dir`/`output.filename`）と、`.text-compositor/`直下の中間ファイル（`temp_build.typ`・`_template.typ`・`_common.typ`。ビルド失敗時やデバッグ用の`--keep-temp`で残ったもの）。`.text-compositor/`が空になれば、そのディレクトリも削除する。入力ファイル・configは削除しない。
  * **`--clean-cache`**: 上記に加えて、図表SVGのキャッシュ（`.text-compositor/cache/`）も削除する。再生成コストが高い（Mermaid・PlantUML・D2の描画）ため、`--clean`とは別オプションにした。単独で指定しても`--clean`を含む。キャッシュキーの仕様変更（#26）で残った古いキーのファイルの掃除にも使える。
  * ユーザーキャッシュ（フォント・`mermaid.min.js`・PlantUML・JRE・D2。2章）は対象外。ツール全体で共有される資産で、プロジェクト単位の生成物ではないため。図のJS（Mermaid・Vega・Vega-Lite・WaveDrom・Bytefield-svg）のキャッシュのファイル名には、固定したSHA256の先頭12文字を含める（`mermaid.min-a8a6a6f805b0.js`）。固定した版を上げると別のファイルになり、取得済みの古い版は使われない。同じ名前のファイルも、使う前にSHA256の一致を確認し（プロセスごとに1回）、一致しなければ取得し直す（[#597](https://github.com/tokudiro/text-compositor/issues/597)。PlantUMLのjarは、#240で、版を含むファイル名にしている）。
* **Python APIと常駐ワーカー**（[#167](https://github.com/tokudiro/text-compositor/issues/167)）: 単一のMarkdownを、config.yamlなしでPDFにするAPI（`text_compositor.Session`・`build_markdown`）と、標準入出力のJSON行で依頼を受ける常駐ワーカー（`python -m text_compositor.worker`）がある。GUI版Viewer（[#165](https://github.com/tokudiro/text-compositor/issues/165)）が使う。CLIの`text-compositor FILE.md`（#179）は、このAPIと同じ関数を呼ぶ。詳細は14章と、下の「単一ファイルの直接指定（#179）」。
* 上記以外のオプション（用紙設定等の、文書内容に関わる上書き）は存在しない。出力先とテンプレートの指定（`-o`・`-t`）は、`FILE.md`を指定したときだけ使える（上の`FILE.md`の項目）。`config.yaml`を使うビルドには、出力先・テンプレートの上書きオプションは無い。`config.yamlが単一の正`という方針との相性を優先し、実行時の振る舞いに関するオプションのみをCLI引数として持つ（#52での検討）。
* **終了コード**: 成功 `0` / 失敗 `1`。入力欠損・画像欠損・コンパイルエラーは即時失敗する（Fail-fast、10章）。`--check-env`はNGが1件でもあれば`1`。引数の指定誤り（`-q`と`-v`の同時指定等）は`argparse`標準の`2`。

複数ファイル/ディレクトリの直接指定、追加オプション等のさらなる拡張は構想段階であり、実装するかどうかも含めて未定（[#25](https://github.com/tokudiro/text-compositor/issues/25)）。

## 5. パス解決規則
パスの基準点は次のとおり一意に定める。

| 対象 | 基準ディレクトリ |
| --- | --- |
| `config.yaml` 内のすべての相対パス（`chapters`, `inputs.dir`, `output.*`, `aggregate`） | その `config.yaml` が置かれたディレクトリ（`project_dir`） |
| Markdown 内の画像・リンク先ファイル | その Markdown ファイルのディレクトリ |
| `template.path` | 値が`.typ`で終わらない「名前」（同梱は`template`・`slide`・`paper`）はツール同梱`tool_dir/templates/<名前>.typ`基準。`.typ`で終わる「パス」（例: `my_template.typ`, `custom/my_template.typ`）は他の相対パスと同じ`project_dir`基準（プロジェクト独自テンプレート、[#23](https://github.com/tokudiro/text-compositor/issues/23)）。 |

* **ドキュメントルート（`--root`）**: `project_dir`・実際の `inputs_dir`/`outputs_dir`・`work_dir`（`project_dir/.text-compositor`）の共通の親ディレクトリを動的に計算する。`tool_dir`（ツール本体のディレクトリ）は含めない。テンプレートは`tool_dir`配下・`project_dir`配下いずれの場合も、`build.py`がビルドのたびに`work_dir`へコピーしてからそのコピーを参照するため、`--root`を元のテンプレートの置き場所まで広げる必要がない（8章のサンドボックス要件）。この結果、Markdown内の画像等が`project_dir`の外を参照している場合はビルドエラーになる（テンプレート自体はPythonのファイルコピーで読むため、`project_dir`の外に置いても構わない）。
* **設定ファイルの指定**: `--config` で明示するか、省略時はカレントディレクトリ直下の `text-compositor.config.yaml`/`text-compositor.config.json` を探す（`tool_dir` は探索しない）。どちらもなければエラーで終了する。
* **出力先**: `config.yaml` の `output.dir`/`output.filename` に従い `project_dir` 基準で決まる。`FILE.md`を直接指定したとき（#179）だけは、`-o`で出力先を決める（既定は原稿と同じフォルダ。4章）。`config.yaml`を使うビルドでの、入力パスからの出力先自動判定やCLIオプションでの上書きは未実装で、構想段階（[#25](https://github.com/tokudiro/text-compositor/issues/25)）。

## 6. 設定ファイル (Configuration as Code)
* `config.yaml` / `config.json` のどちらでも書ける。内部では単一のスキーマ（正規化された辞書構造やPydantic等）に統合して扱い、パース処理の破綻を防ぐ。パスの基準は5章に従う。
* ファイル順序、ページ設定、出力メタデータ、データ集約ディレクトリ（aggregate）を一元管理する。
  * `plugins:`（Graphviz/Pikchr/フローチャート/CeTZ/Fletcher/timeliney/finite/Vega/WaveDrom/Bytefield/PlantUML/Mermaid/D2/Structurizrの有効・無効切り替え）。`graphviz`/`pikchr`/`flowchart`/`cetz`/`fletcher`/`timeliney`/`finite`/`vega`/`wavedrom`/`bytefield`/`mermaid`/`plantuml`/`d2`はいずれも既定`true`（未指定時は常時有効）。`false`にすると該当フェンス（```` ```dot ````/```` ```graphviz ````/```` ```pikchr ````/```` ```flowchart ````/```` ```cetz ````/```` ```fletcher ````/```` ```timeliney ````/```` ```finite ````/```` ```vega-lite ````・```` ```vega ````/```` ```wavedrom ````/```` ```bytefield ````/```` ```mermaid ````/```` ```plantuml ````/```` ```d2 ````/```` ```structurizr ````）は描画せず、未対応言語と同じ素のコード表示にフォールバックする（[#21](https://github.com/tokudiro/text-compositor/issues/21)、[#22](https://github.com/tokudiro/text-compositor/issues/22)、[#90](https://github.com/tokudiro/text-compositor/issues/90)）。`structurizr`のみ既定`false`（内部で使う`structurizr-cli`一式が約99MBあるため、明示的な有効化を要求する。[#212](https://github.com/tokudiro/text-compositor/issues/212)、11章8）。
  * `plugins.mermaid_auto_download`（既定`false`）/`plugins.plantuml_auto_download`（既定`true`）/`plugins.d2_auto_download`（既定`true`）/`plugins.structurizr_auto_download`（既定`true`）: 描画に必要なツール（ブラウザ/Java/D2/structurizr-cli）がシステムに見つからない場合の振る舞いを別軸で制御する。`true`なら自動取得、`false`ならFail-fast。既定値が非対称なのは、Playwright自身のChromium（約700MB）とEclipse Temurin JRE（約49.7MB）でダウンロード量が一桁違うため（11章、#22の設計議論）。
  * **未知のキーの検証（[#309](https://github.com/tokudiro/text-compositor/issues/309)）**: `config.yaml`のトップレベル・`document:`・`output:`・`template:`・`inputs:`・`plugins:`の各キーは、許可された名前の一覧と照合する。綴りミスや置き場所の間違い（例: `plugins:`の外に置いてしまう）があると、`deep_update()`が黙って無視して既定値のままフォールバックしてしまうため、9章のFail-fast方針に従いエラー終了する。近い既知キー名があれば、その提案もあわせて表示する（`difflib.get_close_matches()`）。1ファイル内の複数の未知キーはまとめて報告する（`variables:`の未定義キー検証と同じ考え方）。`chapters`（章ごとにfile/aggregate/sectionでスキーマが分岐する）と`variables`（既にキー自体の形を検証している）は対象外。
* **`lint:`（原稿の警告のON/OFF、[#271](https://github.com/tokudiro/text-compositor/issues/271)）**: 原稿を調べて出す警告（lint）を、名前ごとに切り替える。`lint: {bold: false}`のように、`plugins:`と並べて、トップレベルに書く。書かなかったlintは、既定（すべてON）。
  * **名前**: `bold`（効かなかった太字の警告、[#215](https://github.com/tokudiro/text-compositor/issues/215)）。名前・既定値・設定画面の表示名・説明は、`text_compositor/lints.py`の`LINTS`に、1か所だけ書く。
  * **指定の口**: `config.yaml`の`lint:`、`Session.build`・`Session.render_html`の引数`lint`、ワーカーの`params.lint`は、どれも同じ形（`{名前: 真偽値}`）で、同じ検証（`check_lint_overrides`）を使う。未知の名前・真偽値でない値は、`config.yaml`・Session（エラーの診断）・ワーカー（`bad_request`）のそれぞれの形で、エラーにする（`config.yaml`の未知の名前は、近い名前の提案つき、#309）。Sessionで`config`（上書き）にも`lint`を書いたときは、`config`が後に重なる。
  * **OFFのとき**: 検出の処理自体を飛ばす（速さのため）。本文は、変わらない。PDFとHTML出力で共通。
  * **lintを足す手順**: (1) `LINTS`に`Lint(名前, 既定値, 表示名, 説明)`を1件足す。(2) 検出の入口で`self.lints[名前]`を見て、OFFなら飛ばす（`TypstRenderer.__init__`の引数`lint`を、`resolve_lints()`で検証した値が、`self.lints`になる。#488）。(3) テストを足す。config・Session・ワーカーは、一覧から検証するため、変えなくてよい。Obunzuの設定画面の行は、`viewer/src/settings.js`の`LINTS`（名前・既定値・表示名・説明）に1件足すと、作られる（手順(4)）。名前と既定値が、`lints.py`と合っていることは、契約テスト（`viewer/test/lints-contract.test.js`）が調べる。
  * **Obunzu（[#271](https://github.com/tokudiro/text-compositor/issues/271)）**: 設定画面の「太字のチェック」（既定「出す」）で、lintごとに切り替える。設定は、`settings.json`の`lint`（`{名前: 真偽値}`。知らない名前・真偽値でない値は、既定値に戻る）に保存し、変換の依頼のたびに、ワーカーの`render_html`の`params.lint`へ、そのまま渡す。設定を変えても、表示中の文書は、そのまま。次の変換（開く・更新）から効く。実機の確認は、`viewer/scripts/check-lint-settings.js`。
* **`variables:`（テキストの置換機構、[#72](https://github.com/tokudiro/text-compositor/issues/72)）**: Markdown本文中の`{{KEY}}`をビルド時に実値へ置換する。バージョン番号やビルド番号を、前処理スクリプトなしで差し込むための機構。
  * **定義**: `variables:`にキーと値を書く。値はスカラー（文字列・数値・真偽値。文字列化して使う）か、`{env: 環境変数名, default: 既定値}`（ビルド時の環境変数から取得。未設定で`default`も無ければエラー）。キーは英数字とアンダースコア（先頭は数字不可）。値は1行に限る（複数行を許すと、#27の行番号による診断が元のMarkdownの行とずれるため）。YAMLでは`1.10`が数値`1.1`になるため、バージョン番号は文字列として引用符で囲む。
  * **コマンド実行による取得は設けない**: configの記述だけで任意コマンドが動くのは安全性の面で望ましくない（8章）。コマンドの出力は環境変数に入れて渡す。
  * **適用範囲**: `.md`/`.markdown`の章のみ。パース前の文字列として置換するため、見出し・表・コードフェンス・図の中、front-matterの値にも一律に効く。`config.yaml`自身の値（`document.title`等）、Markdown以外の章（コード・CSV等）には適用しない。
  * **構文**: `{{KEY}}`（KEYは上記の形）。`{{ message }}`のように空白を含む形（Vue/Jinja等の記法）は対象外で、そのまま書ける。先頭に`\`を付けた`\{{KEY}}`は、置換せず`{{KEY}}`をそのまま出力するエスケープ。置換は1回だけで、値の中の`{{...}}`は展開しない。
  * **未定義のキー**: 9章のFail-fast方針に従い、綴りミスのまま出力されないよう、ファイル名と行番号を報告して即エラー終了する。同じファイル内の未定義キーはまとめて報告する。
  * **既定**: `variables:`キー自体が無ければ機構を無効にし、`{{...}}`に一切触れない。既存のプロジェクトの出力は変わらない。
* **`fonts.dir:`（追加のフォント、[#376](https://github.com/tokudiro/text-compositor/issues/376)）**: PDFは、Noto Sans JPと、コードブロック用の等幅フォント（Noto Sans Mono CJK JP。[#511](https://github.com/tokudiro/text-compositor/issues/511)。ともに初回のビルドで取得。2章）と、Typst内蔵のフォントだけを使う（システムのフォントは使わない。環境で見た目を変えないため）。絵文字などは、どのフォントにも無く、警告なしに空の四角で出ていた。等幅フォントは、日本語だけでなく、ハングル・簡体字も持つ（字数は、Noto Sans JPの16,732に対して、44,810。実測）ため、本文中のハングル・簡体字は、Typstの自動の代替で、等幅の字形で出る（#511で、空の四角ではなくなった）。`config.yaml`の`fonts.dir`（文字列、または、文字列のリスト。`config.yaml`の場所が基準）のフォルダの`.ttf`・`.otf`・`.ttc`・`.otc`を、Typstの`font_paths`に足す。テンプレートは変えない（Typstが、指定フォントに無い文字を、使えるフォント全体から自動で探すため）。
  * **警告**: 原稿のうち、どのフォントにも無い文字を、ハングル・CJKの漢字・絵文字に限り、種類ごとに1つの警告にする（最初の行と例つき）。Typst内蔵のフォントが持つ記号（`☐`など）は、誤警告を避けるため、対象にしない。フォントのcmapは、標準ライブラリだけで読む（`text_compositor/fonts.py`）。
  * **キャッシュ**: 図のSVGのキャッシュキーに、追加のフォントの目印を入れる（フォントを変えると、描き直す）。
  * **範囲**: PDF出力だけ。HTML出力は、ブラウザのフォントを使う。ダウンロードを伴う`fonts.packs`は、需要を見て、あとで判断する。
* **設定の優先順位**: `config.yaml` の章別設定 ＞ グローバル設定 ＞ 内蔵デフォルト。CLIオプションによる文書内容の上書き（用紙設定等）は、4章で述べたとおり方針上見送っており存在しない（`FILE.md`指定時の`-o`・`-t`は、configが無い場合の指定であり、この優先順位とは別）（[#52](https://github.com/tokudiro/text-compositor/issues/52)）。`-q`/`-v`/`--keep-temp`等、既存のCLIオプションはいずれも実行時の振る舞いのみを制御し、この優先順位には関与しない。
* **設定ファイル自体は必須**: `--config`、またはカレントディレクトリからの自動検出（5章）で、いずれかの設定ファイルが必要。中身は最小限でよい。ただし、`chapters` は現状ここで指定する以外の方法がない（入力パスからの自動導出は未実装。[#25](https://github.com/tokudiro/text-compositor/issues/25)）。
* YAML パーサ（PyYAML）が未導入のまま `config.yaml` を無視して既定値でビルドを続行してはならない。サイレントに誤った成果物が出るため即エラーとする。
* **Typst Universeのテンプレート**（[#63](https://github.com/tokudiro/text-compositor/issues/63)）: `template.path`に、Universeのテンプレートを包む**アダプタ**（`.typ`）を指定して使う。専用のconfigキー（`template.package`等）は設けない。Universeのテンプレートは、それぞれ独自の引数を持つ（例: `ilm.with(title:, authors:, ...)`）。汎用の対応表をconfigに持たせると、テンプレートごとのアダプタより保守が重くなるためである。
  * **アダプタの責務**: (1)`build.py`が生成するコードが呼ぶ補助関数（`fit-image`・`render-graph`・`render-header`・`render-footer`・`render-background`・`callout`）をエクスポートする。(2)`conf()`の引数を、Universe側の引数へ翻訳する。(1)の実装は、下記の`_common.typ`から取り込む。
  * **`_common.typ`**: 上記の補助関数を`templates/_common.typ`に置く。`build.py`はビルドのたびに、テンプレートのコピー（`.text-compositor/_template.typ`）の隣へ`.text-compositor/_common.typ`をコピーする。アダプタは`#import "_common.typ": ...`と相対パスで読み込める。同梱の`template.typ`・`slide.typ`も同じファイルを読み込む（4つの関数が両者で同一実装だったため、重複も解消した）。`render-header`/`render-footer`はテンプレートごとに見た目が違うため、`slide.typ`は自前の実装を持つ。`_common.typ`のものは`template.typ`と同じ既定の実装である。独自テンプレートが`_common.typ`を読み込まなくても、影響はない。
  * **バージョンは`@preview/name:x.y.z`で固定する**: アダプタ内に、バージョンを含めて書く（`import "@preview/ilm:2.1.1": ilm`）。configには持たない。バージョン固定はアダプタの利用者が行い、更新はアダプタの書き換えで行う。Typstの`compiler`要件（パッケージ側の最低バージョン）が、固定した`typst`（`requirements.txt`）を超えると、コンパイルエラーになる。
  * **ライセンス**: `@preview`参照は、コードをこのリポジトリへ同梱しない（ビルド時にTypstが取得する）。Universeのテンプレートの複製は同梱しない。サンプル（`sample/universe-ilm/`）が同梱するのはアダプタだけで、`ilm`（MIT-0）のコードは含まない。
  * **表紙・目次・章送り**: 複数のMarkdownを章として結合する動作は、Universe側の単一文書向けの設計と衝突しなかった（`ilm`で確認。章のH1は`ilm`の章見出しになる）。ただし`document.cover`の既定は`none`のため、Universeの表紙を使うには`cover: template`を明示する必要がある。`none`のままだと、`conf(cover: false)`が渡されて表紙が出ず、先頭章のH1も落ちる。
  * **アダプタで吸収できないもの**: 章単位の`header`/`footer`/`logo`/`background`の上書きは、`build.py`がページ設定を出し直す形で実現している。Universe側のページ設定と衝突し得るため、対応しないテンプレートでは、アダプタで無視するのを基本とする（`ilm`では無視して、`ilm`自身のフッタが保たれた）。`ilm`以外のテンプレートでの挙動は未検証。`landscape`・`subtitle`・`revision_history`も、対応するかどうかはテンプレート次第である。`date`は、`conf()`が`"YYYY-MM-DD"`形式の文字列で渡す一方、`datetime`を要求するテンプレートがある。アダプタで変換する（`sample/universe-ilm/ilm-adapter.typ`の`to-datetime`）。
  * **ネットワーク**: パッケージは初回のビルド時にTypstが取得し、ローカルにキャッシュする（`templates/template.typ`が使う`@preview/diagraph`と同じ扱い）。オフライン環境では、事前にキャッシュしておく必要がある。
  * **検証**: `sample/universe-ilm/`（`ilm@2.1.1`、Typst 0.15.0）で、表紙・目次・章・表・Graphviz図・callout・ページ番号のビルドを確認した。
* **論文形式テンプレート（`paper`）**（[#64](https://github.com/tokudiro/text-compositor/issues/64)）: 2段組みの論文・査読レポート・特許明細書向けに、`templates/paper.typ`を同梱する。
  * **新テンプレートとした理由**: 段組みの数は、Viewの構造そのものを変える。`template.typ`に`document.columns`のような設定を足す形にすると、表紙・目次・章ごとの改ページなど、単一段組みを前提とした処理と両立させる必要が出る。媒体が違うときに新テンプレートを作るという基準（[独自テンプレートを使う](usage/10_custom_template.md)）に従い、`slide.typ`と同じく別テンプレートにした。
  * **実現方法**: Typstの標準機能（`set page(columns: 2)`と、`place(float: true, scope: "parent")`による全幅のタイトルブロック）だけで実現する。外部パッケージは使わない。補助関数は`_common.typ`から読み込む（#63）。
  * **`cover`の意味**: このテンプレートでは、`cover`は表紙ページではなく、1ページ目上部のタイトルブロック（タイトル・副題・著者・日付・概要）の有無を指す。論文には独立した表紙ページを設けないため。`document.cover`の既定が`none`である点は他のテンプレートと同じで、タイトルブロックを出すには`cover: template`を明示する必要がある。副題は、`subtitle`が空でなければ出す。未指定時は設定の既定値（`自動生成ドキュメント`）が入るため、消すには`subtitle: ""`と書く。
  * **`document.abstract`**（文字列、既定は未指定）: タイトルブロックの下に「概要」として全幅で出す。`conf()`の任意引数`abstract`として、指定されたときだけ渡す（`toc`・`revision_history`と同じ方針で、この引数を持たない既存の独自テンプレートとの互換を保つ）。値は生成するTypstコードにデータとして埋め込み、改行は`\n`で渡す（`revision_history`と共通の`_typst_multiline_literal`）。文字列以外はエラー終了する。`template.typ`・`slide.typ`は、引数を受け取るだけで何も出力しない（no-op）。
  * **章をまたいで連続して流す**: 論文は章ごとに改ページしない。`build.py`は、章の末尾ごとに弱い改ページ（`#pagebreak(weak: true)`）を出す。`paper.typ`は`show pagebreak: none`で、これを無効にする。`<!-- pagebreak -->`（#92）も同じコードを生成するため、区別できず、明示の改ページも効かなくなる。この代償を、章単位で改ページしないことの引き換えとして受け入れた。区別が要るようになれば、`build.py`側で章末の改ページを別の記法にする変更が要る。
  * **範囲外**: (1)参考文献・引用（Typstの`bibliography()`との連携。Markdown側の引用記法が未定義のため）。(2)段幅より広い表・コードを、段をまたいで全幅に置く機能（折り返されるか、はみ出す）。(3)章や図表の全幅配置。`toc`・`toc_depth`・`cover_page_number`・`revision_history`は、論文に無い要素のため受け取って何も出力しない。
  * **サンプル**: `sample/paper/`。

## 7. Markdown 方言と Marp/Pandoc 互換
本章は、ディレクティブ・front-matter・改ページ規則等の専用の変換規則を持つ唯一のフォーマットであるMarkdownの扱いを規定する（1章）。他フォーマット（YAML/JSON/プレーンテキスト等）は専用の変換規則を持たず、拡張子に応じて等幅表示にフォールバックするのみ（1章、[#15](https://github.com/tokudiro/text-compositor/issues/15)）。フォーマットごとに専用の変換規則を追加していく場合も、本章のMarkdown固有の扱いは維持する設計とする。

**対応するMarkdown記法のスコープ**（[#48](https://github.com/tokudiro/text-compositor/issues/48)）: CommonMark（`markdown-it-py`の`commonmark`プリセット）を土台に、GFM (GitHub Flavored Markdown) の一部とGitHub Wikiの記法を対応範囲とする。**（実装済み）**
* GFM拡張: テーブル・取り消し線（`~~text~~`、`.enable("strikethrough")`）・タスクリスト（`- [ ]`/`- [x]`、`mdit-py-plugins`の`tasklists_plugin`）に対応。山括弧付き自動リンク（`<https://example.com>`）はCommonMark標準機能で、`link_open`/`link_close`という通常のリンクと同じトークンとして出力されるため追加実装なしで動く。山括弧なしの裸URL自動リンク化（GFMの拡張自動リンク）は`linkify-it-py`という追加依存が要るため非対応とする（対応する場合は別途検討）。
* タスクリストのチェックボックスは、`tasklists_plugin`が生HTML（`<input class="task-list-item-checkbox" ...>`）として出力するため、他のHTMLタグと同じ「未対応HTML」警告で消えてしまう問題があった。このパターンだけを`render_inline`内で特別に認識し、Unicodeのチェックボックス記号（☐/☑）に変換する。それ以外のHTMLは従来どおり警告のみ（HTMLは「対応した」のではなく、狭い許可リストへの1パターン追加として扱う方針。[#46](https://github.com/tokudiro/text-compositor/issues/46)で議論・記録）。
* GitHub Wiki拡張: `[[用語]]`によるMarkdown内リンク記法。用語索引機能（[#47](https://github.com/tokudiro/text-compositor/issues/47)、**実装済み**。10章を参照）で利用する。
* このスコープに含まれないもの: Obsidian固有の拡張（コールアウト・埋め込み・`==ハイライト==`等）。文字色指定（[#46](https://github.com/tokudiro/text-compositor/issues/46)、**実装済み**、10章）はGFM/GitHub Wikiどちらにも属さない例外として個別に採用した。それ以外のPandoc記法・生HTML全般は非対応のまま。
* **数式記法（LaTeX）**（[#183](https://github.com/tokudiro/text-compositor/issues/183)、**実装済み**）: GitHub標準のLaTeX数式記法に対応する。
  * **インライン数式**: `$x + y$`。前後に空白がある`$ a + b $`は数式にならない（CommonMark/GitHub準拠、`dollarmath_plugin(allow_space=False)`）。
  * **ブロック数式（ディスプレイ数式）**: `$$...$$` または ```` ```math ```` コードブロック。
  * **ドル記号・金額との衝突防止**: `$100`や`10$`のように数字と隣接するドル記号は数式デリミタとして認識しない（`dollarmath_plugin(allow_digits=False)`）。地の文で生の`$`を出力したい場合は`\$`とエスケープする。
  * **PDF出力**: Typst Universeのパッケージ`@preview/mitex:0.2.7`（Apache-2.0、WASMベースのLaTeX→Typst数式トランスレータ）を用いて、インライン数式は`#mi(...)`、ブロック数式は`#mimath(...)`として変換する。数式内の日本語（`\text{...}`）も利用可能（フォントはNoto Sans JP）。
  * **HTML出力**: PDFと同じく`mitex:0.2.7`を用いて、Typstコンパイラ経由で透過背景のSVG画像として事前レンダリングし、`<img>`タグとして埋め込む。JavaScriptやMathJax/KaTeX等の外部CDNスクリプトを一切使用せず、CSP（`script-src 'none'`）を完全に維持する。ダークモード時はCSSフィルタ（`filter: invert(1) hue-rotate(180deg); mix-blend-mode: lighten;`）により自動的に反転表示される。
  * **エラー検出**: LaTeX数式の文法に誤りがある場合は、該当する行番号付きで診断エラーを出力する（9章のFail-fast方針）。

**効かなかった太字の警告**（[#215](https://github.com/tokudiro/text-compositor/issues/215)、**実装済み**）: AIが書いたMarkdownでは、`これは**「重要」**です。`のように、`**`の内側の端が句読点・括弧で、外側に空白がない書き方が多い。CommonMarkの規則では、この`**`は、太字の開始・終了になれず、`**`が、そのまま本文に出る（エラーにならない）。そこで、パーサーの結果を調べ、`text`のトークンに`**...**`の対が残っているとき（＝太字が効かなかったとき）、警告する（`emphasis_lint.py`。PDF・HTML出力（Obunzu）で共通。行は、段落の中の行まで、原稿の行にする）。検出の対象は、`**`だけである。`__`は、識別子に現れやすく、誤検出が多いため、対象にしない。コードスパン・エスケープ（`\*\*`）・文字参照（`&ast;`）・開きの直後や閉じの直前が空白の`**`（`a ** b ** c`）は、対象外。本文は、直さない（`**`が、そのまま出る）。太字が入れ子に誤って解釈される場合（`**「A」**と**「B」**`）は、`**`が残らないため、検出できない。この警告は、lint `bold`として、ON/OFFできる（[#271](https://github.com/tokudiro/text-compositor/issues/271)。6章の`lint:`）。

原稿は Marp 形式（`<!-- header: ... -->` ディレクティブ、`---` によるスライド区切り）で書かれている実績があるため、同一の Markdown が Marp でもこのツールでも通ることを要件とする。

**方針の限界（意図的なスコープ）**: 「Marpでも通る」とは、Marp原稿を`chapters`にそのまま流し込んでもビルドが失敗したり不要な警告が出たりしない、という意味に限る。**インラインHTMLコメント形式のディレクティブ**（`<!-- header: X -->`等）や、`title`/`subtitle`/`author`/`date`といった一部front-matterキーの**値を実際に反映する**ことは要件にしていない（[#41](https://github.com/tokudiro/text-compositor/issues/41)）。Marpの`theme:`/`class:`/`backgroundColor:`やカスタムCSS等の見た目に関わる指定も`MARP_ONLY_KEYS`として同様に無視する。一方、front-matterの`header`/`footer`/`paginate`キー、および`config.yaml`の`chapters[].header`/`footer`/`paginate`は、ディレクティブとは別の仕組みとして値を反映する（[#42](https://github.com/tokudiro/text-compositor/issues/42)、10章）。

反映機能は`header`/`footer`/`paginate`ディレクティブ（[#16](https://github.com/tokudiro/text-compositor/issues/16)）とfront-matterの`title`/`subtitle`/`author`/`date`（[#38](https://github.com/tokudiro/text-compositor/issues/38)）について一度実装した。しかし、撤回した（[#41](https://github.com/tokudiro/text-compositor/issues/41)）。理由は2つある。1つは、Marpの見た目はCSS前提でありTypstの組版モデルとは根本的に異なるため、変換の労力に対して得られる価値が薄いこと。もう1つ（こちらがより本質的）は、Marpが「1ファイル=1デッキ」を前提に「ディレクティブは以降のページに適用され、次の同種ディレクティブまで持続する」というスコープ規則を持つのに対し、このツールは「複数ファイル=1文書」を核の設計にしており（1章）、**章の並べ替えを安全に行えることが価値の核**である、という点である。ディレクティブがチャプター（ファイル）をまたいで持続する実装は、この並べ替えの安全性と正面から衝突する（あるチャプターを並べ替えると、意図しないヘッダーが別のチャプターに混入しうる）。この経緯を踏まえた「本当はどうあるべきか」の再検討の結論が、10章の`chapters[].header`/`footer`/`paginate`（[#42](https://github.com/tokudiro/text-compositor/issues/42)）である。既存の安全なパターン（`chapters[].landscape`/`paper_size`）をそのまま流用し、「ファイル内の任意の位置から持続する」性質を持たせないことで、この経緯の反省を反映している。

* **ディレクティブコメントの解釈**: `<!-- header: X -->` `<!-- footer: X -->` `<!-- paginate: true -->` は認識する。ただし、値は反映しない（読み捨てる）。認識しているため、他の生のHTMLタグ（`<div>`等）と違って警告は出さない（改行の`<br>`も、警告しない。下の「ディレクティブ以外の HTML タグ」）。未知のディレクティブ・その他の生のHTMLタグは、従来どおり行番号付きの警告にとどめ、ビルドは継続する。**この扱いは、同じキー名を使うfront-matter/`chapters[]`側の`header`/`footer`/`paginate`（10章、[#42](https://github.com/tokudiro/text-compositor/issues/42)）とは独立している**。前者はファイル内の任意位置から持続する危険な性質を持つため意図的に無視し続け、後者はファイル全体に対する1回きりの明示指定なので反映する、という区別。
  * `<!-- pagebreak -->`（[#92](https://github.com/tokudiro/text-compositor/issues/92)）は例外で、値を読み捨てずその場で`#pagebreak(weak: true)`として実際に反映する。その場1回だけ効くアクションで状態を持ち越さないため、上記の「ファイル内の任意位置から持続する危険な性質」には該当しない。`document.marp_compat`の値に関わらず常に使える。
* **front-matter**: 冒頭の `---` ブロックは水平線ではなく設定として扱う。認識済みキーは `title`/`subtitle`/`author`/`date`/`paper_size`/`landscape`/`font_size`/`header`/`footer`/`paginate`（Marp固有キーの`marp:`/`theme:`等は無視、それ以外の未知キーは警告）。
  * `paper_size`/`landscape`/`header`/`footer`/`paginate`は、`config.yaml`のチャプター個別設定（10章）より弱い優先順位で適用する。`chapters`の該当エントリに明示指定が無い場合のみ、front-matterの値を使う（`paper_size`/`landscape`は[#17](https://github.com/tokudiro/text-compositor/issues/17)、`header`/`footer`/`paginate`は[#42](https://github.com/tokudiro/text-compositor/issues/42)）。
  * `title`/`subtitle`/`author`/`date`は認識する。ただし、値は反映しない（読み捨てる）。文書全体の表紙（`document.title`等、6章）は常に`config.yaml`側のみが正であり、front-matterはここには一切影響しない。
* **`---`/`***`/`___`（水平線・hr）の扱いは`document.marp_compat`で切り替える**（既定`false`、[#92](https://github.com/tokudiro/text-compositor/issues/92)）。
  * `false`（既定、CommonMark準拠）: `---`/`***`/`___`はいずれも単なる水平線（`#line(length: 100%)`）として描画する。改ページが必要な場合は上記の`<!-- pagebreak -->`を明示的に書く。
  * `true`（Marp互換）: `---`/`***`/`___`はいずれも改ページ（`#pagebreak(weak: true)`）として扱う。実際のMarpit（[marpit/docs/markdown.md](https://github.com/marp-team/marpit/blob/main/docs/markdown.md)）も3種の記法を区別なくスライド区切りに使うため、記法による差は付けない。テンプレート側の「見出し直前で改ページ」と二重に効いて空ページが発生する既知の不具合があるため、`weak: true`を用いて連続する改ページを1つに畳む。
* **表紙の二重化を避ける**: Marp のタイトルスライド（先頭の H1 と直後の H2）とテンプレートの表紙は同じ役割のため、両方出すと 1 枚目が重複する。`document.cover` で扱いを選べる。
  * `template`: テンプレートの表紙のみを出す。Markdown 側には手を入れない。
  * `replace`: テンプレートの表紙を出し、Markdown 先頭のタイトルスライドを取り除く。Marp と共用の Markdown を書き換えずに重複を解消できる（著者・日付を持つテンプレート表紙を活かす場合の推奨）。
  * `markdown`: テンプレートの表紙を出さず、Markdown 先頭のスライドをそのまま表紙にする。
  * `none`（既定）: どちらも出さない。
  * `replace` / `none` で取り除いた見出しは、サイレントな脱落を避けるため必ずログに出力する。テンプレートには `cover` 引数を追加する。ただし、既定値のときは引数自体を渡さず、`cover` を持たない既存テンプレートとの互換を保つ。
* **見出しの前の改ページ**（[#629](https://github.com/tokudiro/text-compositor/issues/629)）: `document.pagebreak_before`（見出しレベルの整数、またはそのリスト）で、指定したレベルの見出しの前に`#pagebreak(weak: true)`を出す。レベルは、`heading_offset`・`section`で下げた後のPDF上の値（`toc_depth`と同じ）。`chapters[]`・`section`にも指定でき、優先順位は「章＞section＞`document:`」。空のリストは、その章だけ打ち消す。`TypstRenderer.pagebreak_before`が`render_tokens`の見出しの出力に反映するため、テンプレートの変更は要らず、独自テンプレートでも効く。`paper`は`show pagebreak: none`のため効かない。整数以外・0以下・真偽値は、描画の前にエラー終了する。
* **見出しの導入の段落と図**（[#629](https://github.com/tokudiro/text-compositor/issues/629)）: 見出しのstickyは直後の1ブロックにしか効かず、「見出し→短い段落→図」では、段落が前のページに残り、図だけが次のページへ行った。そのため、見出しの直後の1段落の次が図のフェンスのとき、その段落を`#block(sticky: true)[…]`で出し、図と同じページへ送る。対象をこの並びに絞るのは、他の段落の組版を変えないため。表のはみ出し（最後の1行だけが次のページへ行く）は、対象外。
* **目次に載せる見出しの深さ**（[#633](https://github.com/tokudiro/text-compositor/issues/633)）: `document.toc_depth`（1以上の整数）で、目次に載せる見出しの深さを限る。深さはTypstの見出しレベル（`section`・`heading_offset`で下げた後の値）で数え、同梱の`templates/template.typ`は`outline(depth: toc_depth)`に渡す。未指定なら、すべての深さを載せる（従来どおり）。`toc`等と同じく、未指定時は引数自体を渡さず、この引数を持たない既存の独自テンプレートとの互換を保つ。真偽値・文字列・0以下は、エラー終了する。`paper.typ`・`slide.typ`は、受け取って何も出力しない（no-op）。
* **表紙のページ番号表示**: `document.cover_page_number`（真偽値）で、表紙（1ページ目）にページ番号を出すかどうかを切り替えられる。未指定時はテンプレート自身の既定値に従う（`templates/slide.typ`・`templates/template.typ` とも非表示。`templates/paper.typ` は表紙ページが無いため、受け取って何も出力しない）。本文側のページ番号表示には影響しない。`cover` 引数と同様、未指定時は引数自体を渡さず既存テンプレートとの互換を保つ。
* **改版履歴ページ**（[#56](https://github.com/tokudiro/text-compositor/issues/56)）: `document.revision_history`に版数・日付・改版内容（任意で担当）のリストを書くと、表紙と目次の間に、改版履歴を表にした独立した1ページを挿入する。
  * **記法**: `revision_history:`は`version`/`date`/`description`/`author`のキーを持つ辞書のリスト。すべて省略可能で、省略した項目は空欄。1行に少なくとも1つの値が必要。未知のキーは、綴りミスが黙って無視されるのを避けるためエラーにする（9章のFail-fast方針）。値は文字列として扱い、YAMLの日付・数値は文字列化する。`author`の列は、いずれかの行に値があるときだけ出す。
  * **なぜconfigに直接書くか**: 表として整形して表示する構造化データであり、Markdownの章とは役割が異なる。別ファイル（Markdown等）で自由に書きたい場合は、通常の章として運用できる。今回は「表紙と目次の間」という位置を持つ専用ページを対象とし、別ファイル指定は設けない。
  * **位置とページ番号**: 位置は表紙と目次の間に固定し、`revision_history`を書いたときだけ挿入する。表示・非表示の別キーは設けない。ページ番号は目次と同じローマ数字で、目次へ続ける（改版履歴がi、目次がii。改版履歴だけがあり目次が無い場合はi）。本文のページ番号は、従来どおり1から始まる。
  * **テンプレートの契約**: `conf()`の任意引数`revision_history`（辞書`(version:, date:, description:, author:)`の配列、値はすべて文字列）として渡す。値は生成するTypstコードにデータとして埋め込むため、`#`や`*`等はMarkup記法として解釈されない。`description`内の改行は文字列中の`\n`で渡し、テンプレートが`linebreak()`へ変換する。未指定なら引数自体を渡さず、この引数を持たない既存テンプレートとの互換を保つ（`toc`等と同じ方針）。同梱の`slide.typ`は、引数を受け取るだけで何も出力しない（no-op。10章の独自テンプレートの契約どおり）。
  * **範囲外**: Gitのタグ・コミットからの版数の自動生成は行わない（ビルドの決定論、9章と衝突するため）。`variables:`（#72）は`document:`の値には適用しない。
* **ディレクティブ以外の HTML タグ**（`<div>`・`<b>`等）は行番号付きで警告する（8章のフェイルファスト方針）。ディレクティブ構文に合致するもののみを解釈し、それ以外は無害化しない。**例外は、改行の`<br>`**（[#489](https://github.com/tokudiro/text-compositor/issues/489)）。表のセルの中で改行する書き方は、GitHubでは`<br>`が事実上の標準（表の1行は、1行に書く必要があり、セルの中に改行を書けないため）で、AIが書くMarkdownにも多い。GitHubで正しく見える原稿が、PDFで`<br>`を無視されて崩れる（セルの文が、つながる）のを避けるため、`<br>`・`<br/>`・`<br />`（大文字小文字は区別しない）を、改行として扱い、警告を出さない。`<span style="color:...">`・タスクリストのチェックボックスと同じ、「閉じた許可リスト」（#46・#48）への1パターン追加である（HTML出力の許可リスト（#184）の、最初の1件と、整合する）。
  * **対象**: 段落・見出し・リスト項目・表のセル（`aggregate`の`markdown: true`のセルを含む）の中の`<br>`は、改行（PDFは`#linebreak()`、HTML出力は`<br />`）。行に`<br>`だけを書いたもの（`html_block`）も、改行として扱う（GitHubでは、空行のように見える。前後を空行で区切ること。`<br>`の次の行に文を続けて書くと、その塊全体が、1つのHTMLブロックになり、警告して捨てる）。`<br>`の直後の文頭は、行頭として扱い、`-`・`#`等をエスケープする。
  * **対象外**: 属性つきの`<br class="x">`は、従来どおり警告して無視する。コードスパン・コードブロックの中の`<br>`は、HTMLトークンではないため、文字のまま出る。

**Pandoc互換の目標もMarpと同じレベルに設定する**（[#84](https://github.com/tokudiro/text-compositor/issues/84)）: Pandocでよく使われる主要拡張（fenced divs・属性付きフェンスコードブロック・footnote・citation・definition list）を`chapters`にそのまま流し込んでも、ビルドが失敗したり大量の警告が出たりしないことを目標とする。Marpと同様、値を実際に反映する（footnoteを脚注として組版する、citationを参考文献として解決する等）ことは対象外とする。

`:::`によるfenced divs構文自体は、Pandoc固有の発明ではなく`markdown-it-container`等の複数ツールが採用する慣習的パターンである。このツール独自の`layout-right`等の`:::`ブロック（本章冒頭「対応するMarkdown記法のスコープ」参照）とは別物であり、`layout-*`/`align`のいずれの名前にも一致しない汎用のPandoc fenced divs（`::: {.class}`）は、素の地の文としてそのまま表示される（[#84](https://github.com/tokudiro/text-compositor/issues/84)で検証済み）。

検証の結果、ビルド失敗こそ無いものの、値が意図せず壊れる不具合が2箇所で見つかり、修正した（`tests/test_pandoc_compat.py`に回帰テストとして追加）。
* **属性付きフェンスコードブロック**（`` ```{.python .numberLines} ``）: 言語名の抽出処理が空白区切り前提だったため、`{`から始まるinfo string全体を単純に空白分割すると`lang: "{.python"`という壊れた文字列になり、シンタックスハイライトが黙って効かなくなっていた。`{...}`全体をPandoc属性ブロックとして認識し、先頭の`.クラス名`を言語名として取り出すよう修正した（Pandocの慣習に倣う。他の属性は#82のwidth/height以外の属性と同様に読み捨てる）。
* **footnote定義行**（`[^1]: 本文`）: 本文が空白を含まない1語だけの場合、CommonMarkの通常のリンク参照定義（`[label]: destination`）と構文上区別できず、`markdown-it-py`に定義として飲み込まれ、本文中の`[^1]`が実在しないリンクに化けていた（警告もエラーも出ない「見た目の崩れ」）。`^`始まりのラベルの定義行に限り、行頭の`[`をエスケープして無害化し、他の未対応記法と同じ「地の文としてそのまま表示」に倒すよう修正した。

citation（`[@key]`）とdefinition list（`Term\n: Definition`）は、いずれもCommonMarkの標準構文の範囲外であるため元々素の地の文として表示され、追加の対応は不要だった。

## 8. 複数の書き手による協調執筆
本システムは「複数の書き手（AIも人間も問わない）が原稿を持ち寄り、人間が直接Markdownをレビュー・加筆修正してGitにコミットする」という協調ワークフローを前提とする。レビュー担当者の介入に伴う例外処理として「Raw Typstパススルー」を許容する。ただし、書き手からのデザイン権限剥奪とセキュリティを担保するため、以下のガバナンス設計を設ける。

* **Raw Typstの専用タグとガバナンス**: 人間が高度な数式やTypst固有のレイアウト機能を使いたい場合のみ、Markdown内で ```` ```typst-exec ```` ブロックとして記述することで生のTypstコードとしてPDFに注入する（単なるコード表示用の ```` ```typst ```` とは区別する）。
  * **ホワイトリスト方式のガードレール**: 既定を禁止とし、`reviewed/` 配下に置かれたファイルでのみ許可する。ドラフトから本番への昇格は必ず人間のPR承認を必須とする。
  * **ディレクトリ非依存の運用への対応**: ドキュメントがツール外の任意の場所に置かれるため、`reviewed/` 規約に加えて `config.yaml` での明示的な許可（例 `security.allow_typst_exec: [ "appendix/*.md" ]`）を将来的な代替手段として想定する。許可の意思表示は必ずコミット対象のファイルに残ること（CLI オプション一発で許可できてはならない）を原則とする。
  * **残存リスクの明記**: 「レビュー担当者が持ち込まれた原稿（AI出力に限らない）を無検証でcommitする」ケースは、技術的な仕組みだけでは防げない残存リスクであり、チームのレビュー文化に依存することを前提とする。
* **ファイルアクセス制限 (セキュリティ)**: `typst-exec` ブロック経由で意図せぬローカルファイルがPDFに埋め込まれる事故を防ぐため、`typst compile` 実行時は常に `--root` にドキュメントルート（5章）を指定し、アクセス範囲をサンドボックス化する。ツール本体のディレクトリを `--root` にしてはならない。
* **`cetz`・`fletcher`・`timeliney`・`finite`フェンスは、`reviewed/`に限らず、範囲を絞って許す**（[#236](https://github.com/tokudiro/text-compositor/issues/236)・[#294](https://github.com/tokudiro/text-compositor/issues/294)）: 中身はTypstのコードだが、コードを、`eval`に文字列として渡し、次の3つで制限する。(1)`eval`の`scope`で、ファイルを読む関数（`read`・`json`・`csv`・`yaml`・`toml`・`xml`・`cbor`・`bibliography`・`plugin`・`pdf.embed`）と、`eval`・`std`（`std.read`での迂回を防ぐ）を、呼ぶとエラー（`panic`）になる関数にする。(2)`import`・`include`は、文字列・コメント・raw・マークアップの本文を除いて検出し、実行の前に、エラーにする（ローカルのファイルや、別のパッケージの読み込みを防ぐ。CeTZ・Fletcher・timelineyの描画関数は、あらかじめ使える）。(3)`--root`による制限（上）。ここに書いた以外の、ファイルを読む手段が、Typstに残る可能性は、否定できない（未確認）。`image("...")`は、原稿の`--root`の中の画像を読めるが、Markdownの画像と同じ範囲であり、禁じない。`typst-exec`と違い、任意のTypstを動かせないため、`reviewed/`配下には、限らない。
* **HTMLタグのフェイルファスト**: 無意識に混入したHTMLタグ（`<div>`等）をサイレントに無視すると事故につながるため、AST解析時にHTMLタグを検出した場合は行番号付きの警告（またはエラー）を出す（7章のディレクティブと、改行の`<br>`（#489）を除く）。
* **HTMLを入力フォーマットとして本格対応することは見送った**（1章）: Pandocのように任意のHTMLファイルをそのまま読み込んで変換する機能を持たせたい、という発想は検討した。しかし、実装・方針の両面で見送った。
  * **実装面**: 現在の変換パイプラインは「Markdown → markdown-it-pyのAST → Typst」というMarkdownの単純な構造に特化した変換器である。HTML対応にはDOM木を作るパーサーと、そこから別のTypst変換ロジック（見出し・段落・リスト・テーブル・`<div>`/`<span>`のネスト・インラインstyle・CSSクラス等）を一から書く必要があり、既存のMarkdown変換器と同規模かそれ以上の別実装になる。
  * **方針面（より本質的）**: このツールは「HTMLは基本非対応、例外は狭い許可リストに1パターンずつ慎重に追加する」という立場を一貫して取っている（`<span style="color:...">`のみを特別扱いした[#46](https://github.com/tokudiro/text-compositor/issues/46)が代表例）。HTML入力への本格対応は、この方針を正面からひっくり返すことになる。Pandocは「あらゆる形式間の汎用コンバータ」として何年もかけて各形式のリーダー/ライターを作り込んでいる。一方、text-compositorは「レビュー可能なMarkdown→安全なPDF」に絞ったツールであり、doc/diff-ja.mdでもその価値は機能の広さではなくガバナンスにあると位置づけている。
  * **代替案**: HTMLで持っているコンテンツを取り込みたい場合は、`html2text`やPandoc自体等の既存ツールでツールの外側でHTML→Markdownに変換してから、通常どおり`chapters`に渡すことを推奨する。
  * 「どうしても必要になったときに再検討する」という結論で、現時点でissue化はしていない。

## 9. 変換パイプラインの基本方針
* **Unixフィルタとしての設計は意図的に採用していない**: `build.py`は標準入力/標準出力で連鎖する小さなフィルタ群ではなく、`config.yaml`というマニフェストを読んで複数ファイルをオーケストレーションする単一プロセスである。これは複数の断片を1つの文書へ集約するという1章の核である目的そのものが、全入力を同時に見る必要がある（目次・章番号等）ためで、Pandocの複数ファイル結合や`make`と同様、集約系ツールでは一般的な形である。図表レンダリング（Mermaid/Graphviz、11章）やTypstコンパイル自体は専門ツールへの委譲（Playwright経由のCDP直接操作・`diagraph`・`typst`パッケージ）という形でフィルタ的な境界を保っている。
  * かつてMarpディレクティブ（7章、`<!-- header: X -->`等）がチャプター（ファイル）をまたいで持続する機能を実装したことがあったが（[#16](https://github.com/tokudiro/text-compositor/issues/16)）、これは「1つのファイルだけを見て1つのTypst断片を返す」という純粋な変換から外れるだけでなく、このツールの核である**章の並べ替えの安全性**（並べ替えると意図しないヘッダーが混入しうる）とも衝突したため撤回した（[#41](https://github.com/tokudiro/text-compositor/issues/41)）。今後同種の「チャプターをまたいで持続する状態」を持つ機能を検討する際は、この失敗を踏まえること。代わりに採用した安全な設計（`chapters[].header`/`footer`/`paginate`、状態を持続させず各章が毎回自分の値を独立に解決する）は10章、[#42](https://github.com/tokudiro/text-compositor/issues/42)を参照。
* **ASTベースの変換**: Markdownを単なる文字列置換（正規表現等）で処理するとテーブル等で破綻しやすいため、`markdown-it-py` でAST（抽象構文木）を生成し、そこからTypst構文へ決定論的にマッピングする。
* **特殊文字のエスケープ**: AI出力テキスト内のTypstマークアップと衝突する文字（`#`, `$`, `@`, `_`, `*`, `<`, `>`, `[`, `]` 等）は専用のエスケープ処理で必ず無害化する。数式（`$...$`・`$$...$$`・```` ```math ````）は専用トークンとしてパースされ、Typstの文字列リテラルとして安全に`#mi`・`#mimath`へ渡されるため、地の文のTypstマークアップ衝突やエスケープ破壊は生じない。
  * **行頭ブロック記法のエスケープ**: 行頭の `=` `-` `+` `/` `1.` は Typst の見出し・リスト等として解釈され、地の文が勝手に見出し化して目次にまで混入する。改行直後のテキストは行頭記号をエスケープする（実測で確認済みの実害）。
* **リスト構造の忠実な再現**: markdown-it はタイトなリストの段落トークンに `hidden` を立てる。これを無視すると Typst 側が loose list と解釈し、箇条書きが間延びする。リストの入れ子はスタックの深さに応じたインデントで出力し、階層を保持する。
* **決定論的出力とバージョン固定**: `requirements.txt` のパーサーライブラリに加え、Typstコンパイラ本体および利用する全プラグイン（例: `diagraph:0.3.8`）のバージョンを厳密固定する。Typstコンパイラ自体はPyPIパッケージ（3章）で版固定されているため、同梱バイナリとの食い違いは構造的に起きない。
  * **実行時のバージョン整合性チェック**（[#49](https://github.com/tokudiro/text-compositor/issues/49)）: `requirements.txt`にピン留めされたTypstのバージョンと、実際にインストールされているバージョンが一致するかを毎回のビルド時に自動確認する。不一致でも警告のみでビルドは継続する（Fail-fastにはしない）。同じチェックは`--check-env`（4章）でも実行できる。`requirements.txt`が同梱されないpipインストール環境（[#111](https://github.com/tokudiro/text-compositor/issues/111)）では、比較対象が無いため何もしない。
* **日本語フォントの指定**: OSのデフォルトフォントに依存せず、CJK対応のオープンソースフォントを`font_paths`（Typst Python APIの`typst.compile(..., font_paths=[...])`、CLIの`--font-path`に相当）で明示的に指定する。テンプレート側で`Yu Gothic`等のOSフォントを直接指定してはならない。**（実装済み）** 採用フォントは Noto Sans JP（[SIL Open Font License](https://github.com/notofonts/noto-cjk/blob/main/Sans/OFL.txt)、再配布可）。取得方法は2章、実装は`build.py`の`ensure_fonts()`を参照。`templates/template.typ`・`templates/slide.typ`とも`set text(font: "Noto Sans JP", ...)`のみを指定し、OSフォント名は書かない。Noto Sans JPに無いグリフは、Typst内蔵のフォントにあればそれで描かれる。どのフォントにも無い字（ハングル・絵文字等）は、システムのフォントへはフォールバックせず、空の四角（□）になる（環境で見た目を変えないため。6章の`fonts.dir`で足せる）。

## 10. 動的ページレイアウトとデータ駆動型アグリゲーション
* **章ごとのページ設定 (Dynamic Layout)**: ドキュメント全体または特定の章（Markdownファイル単位）に、独立して用紙サイズ（例: A4, A3）と用紙の向き（Landscape/Portrait）を指定できる。設定は `config.yaml` のグローバル設定および章ごとのローカル設定（上書き）として定義する。
  * テンプレートは受け取った `paper_size` / `landscape` を必ず `set page` に反映すること。**（実装済み、[#18](https://github.com/tokudiro/text-compositor/issues/18)）** `templates/slide.typ` は当初 `landscape` を引数に取りながら `set page` に渡しておらず、グローバル指定が無視される既知のバグがあった。表紙・本文いずれの `set page` にも `flipped: landscape` を渡すよう修正済み。`templates/template.typ` の表紙も、当初は `paper: "a4", flipped: false` に固定されていたため、A4横の文書で表紙だけが縦になった。表紙にも `paper_size` / `landscape` を渡すよう修正済み（[#636](https://github.com/tokudiro/text-compositor/issues/636)。`tests/test_cover_orientation.py`）。
* **データ駆動型アグリゲーション (Data-driven Aggregation)**: 「1テストケース＝1ファイル」の原則（Gitでのコンフリクト回避・並行作業の容易化）を守るため、指定ディレクトリ内の大量のYAML/JSONファイルを読み込み、AST変換を経由してTypstのネイティブなテーブル（マトリクス）として出力する。集約ディレクトリのパス基準は5章に従う。
  * **列の設定（`columns`、[#65](https://github.com/tokudiro/text-compositor/issues/65)）**: `aggregate`の章に`columns`（`key`・`title`・`width`・`align`・`markdown`のリスト）を書くと、表の列を決められる。省略時は従来の5列（ID・Title・Priority・Steps・Expected）で、出力は変わらない。`title`の既定は`key`、`width`は`auto`か`<数>fr`（既定`1fr`）、`align`は`left`/`center`/`right`（既定`left`）、`markdown`は真偽値（既定`false`）。
  * **値の扱い**: 各ファイルのトップレベルの`key`を出す。キーが無い（またはnull）なら空欄で、エラーにしない。`markdown: false`は、Typstの特殊文字をエスケープした文字として出し、リストは読点で連結する。`width`が`auto`以外の列には、ソフト改行点を入れる（#269）。`markdown: true`は、Markdownとして描画し、リストは各要素を改行で連結する（`- `は付けない。#65以前のsteps/expectedと同じ）。
  * **仕様と結果の結合表（`join`、[#66](https://github.com/tokudiro/text-compositor/issues/66)）**: `aggregate`の章に`join`を書くと、結果のディレクトリ（`join.aggregate`、`inputs.dir`基準）を、テストの`id`（`join.key`、既定`id`。7と"7"は同じ）で突き合わせ、仕様の列に結果の列（`join.columns`、必須）を続けた1つの表にする。`join.runs`は`latest`（既定。テストごとに最新の1件を1行で出す）か`all`（実施の数だけ行を出し、仕様の列は最初の行にだけ出す）。`join.missing`は、結果が無いテスト（未実施）の結果の列に入れる文字列（既定は空欄）。
  * **結果の書き方**: 1回の実施＝1ファイル（書き方1）と、1テスト＝1ファイルで`runs`に実施を並べる書き方（書き方2）の、どちらも受け付け、1つのディレクトリに混在してよい。`runs`の外側のキーは全回の共通値で、各回に同じキーがあれば各回の値が優先する。同じ`id`の記録は`tested_at`の昇順（YAMLの日付はISO形式の文字列で比べる）に並べ、無い・同じときはファイル名順、`runs`内の並び順とする。最後の1件が「最新」。書き方2は、2人が同時に追記するとGitでコンフリクトし得る。
  * **突き合わせの扱い**: 結果が無いテストはエラーにせず`missing`で埋める。仕様が無い結果は警告し、仕様の列を空欄にして表の最後に足す（黙って捨てない）。`id`が無い結果ファイルと、`id`が無い仕様ファイルは警告する（前者は飛ばし、後者は結果の列を`missing`で埋める）。仕様の`id`の重複と、`id`と`tested_at`が同じ結果記録（`tested_at`が両方無い場合も含む）も警告する。`join`のキーは`aggregate`・`key`・`runs`・`missing`・`columns`・`skip_missing`・`summary`・`retired`・`rev`のみで、未知のキーはエラー。結果のディレクトリが無ければFail-fast。`join`も、`columns`と同じく`_expand_chapters()`で描画前に検証する。実装は`aggregate_join.py`。
  * **最新の選択（`join.skip_missing`、[#66](https://github.com/tokudiro/text-compositor/issues/66)）**: テスト（id）ごとの「最新の1件」を選ぶ関数を、`runs: latest`の表と集計が共有する（2つの数が食い違わない）。`skip_missing: true`（既定`false`）のときは、`summary.by`（既定`status`）の値が`summary.missing_label`（既定「未実施」）と等しい記録（再実施の予定を先に書いたもの）を除いてから選ぶ。記録が「未実施」だけのテストは、結果が無いテストと同じ。`runs: all`の表は影響を受けない。
  * **集計（`join.summary`、#66）**: `true`（既定値で出す）・`false`・マッピング。表の下（`position: top`なら上）に、別の小さな表と、太字1行の見出し（`title`、既定「集計」、空文字で見出しなし。目次に載せない）を出す。省略・`false`・`show: false`は、出力が変わらない。キーは`show`・`position`・`title`・`by`・`order`・`missing_label`・`rate`・`classes`・`group_by`。
    * **数え方**: 単位はテスト（id）の数で、テストごとに最新の1件だけで数える（再実施・`runs: all`で水増ししない）。結果が無いテストと、明示の「未実施」は`missing_label`の区分にまとめる。`by`の値が無い結果は「（未記入）」。仕様が無い結果は含めない。重複したidの仕様は1件に数える。列は`order`の値、続いて出てきた順（`missing_label`は最後）。
    * **区分（`classes`）**: `pass`・`fail`・`pending`・`excluded`に値のリストを書く。`pass`・`fail`は合計と合格率の分母に含める。`pending`・`missing_label`（`classes`に書かなければ`pending`）は、合計に含め、分母に含めない。`excluded`は、合計に含めず、1つの「対象外」列に件数だけ出す。書かない値は、区分なしとして列に出し、分母に入れない。合格率 ＝ pass ÷ （pass＋fail）で、`75%（12/16）`のように出し、分母が0なら「-」。同じ値を2つの区分に書くとエラー。
    * **`group_by`**: 仕様側のキーごとの行（出てきた順）と、最後の「全体」の行を出す。
    * **検証**: `rate: true`で`classes.pass`が無い、未知のキー・区分、型の誤りは、`_expand_chapters()`で描画前にFail-fastで止める。`by`・`missing_label`の既定は、`summary`を書かなくても`skip_missing`が使う。
  * **廃止したテスト（`join.retired`、#66）**: `retired: {key, values, show}`。仕様の`key`の値が`values`に含まれるテストを廃止とみなす。`show: false`（既定）は、表（`runs: all`も）と集計から除く。`true`は、表には行を出し、集計には含めない。廃止したテストに結果が残っていても、警告せず、末尾にも足さない。
  * **版の確認（`join.rev`、#66）**: `rev: {spec, result, label}`（既定は`rev`・`spec_rev`・`要再実施`。`rev: true`で全て既定）。最新の1件の`result`が、仕様の`spec`と等しくなければ、判定を`label`にする。結果に`result`が無い場合も同じで、ビルド時に該当テストを警告で一覧にする。仕様に`spec`が無いテスト、結果が無いテストは、確認しない。比較は文字列（`3`と`"3"`は同じ）。表では、`summary.by`の列の値が`label`に置き換わる（`runs: all`の表は履歴なので置き換えない）。集計では、`classes`に書かなければ`pending`（合計に含め、分母に含めない）。
  * **適用の順番**: 廃止の除外 → 最新の選択（`skip_missing`）→ 版の確認（`rev`）→ 区分（`classes`）。
  * **文字の大きさ（`font_size`、[#484](https://github.com/tokudiro/text-compositor/issues/484)）**: `aggregate`の章に`font_size: 8pt`のように書くと、表と集計の文字の大きさを変えられる（`#set text(size: ...)`で、表と集計だけを囲む。章の見出しは変えない）。書式は、front-matterの`font_size`と同じ（数値＋`pt`）。誤りと、`aggregate`でない章への指定は、`_expand_chapters()`で描画前にFail-fastで止める。省略時は本文と同じで、出力は変わらない。
  * **検証**: `key`なし・`key`の重複・`width`/`align`/`markdown`の不正・未知のキー・空のリスト、および`aggregate`でない章の`columns`は、`_expand_chapters()`で、描画の前にFail-fastで報告する。トップレベルがマッピングでないファイルは、警告して飛ばす（構文エラーのファイルと同じ）。`chapters`は9章のとおり`config.py`のキー検証の対象外のため、`columns`の検証は`chapters.py`の`_parse_aggregate_columns()`が担う。
* **綴じ代**（[#321](https://github.com/tokudiro/text-compositor/issues/321)）: `document.binding_margin`（単位つきの長さ。`mm`/`cm`/`pt`/`in`）と`document.binding_side`（`left`/`right`、既定`left`）で、見開き印刷で綴じる側（内側）の余白だけを広げる。**（実装済み）** Typstの`#set page(margin: (inside: .., outside: .., y: ..), binding: ..)`で表現する。未指定なら`conf()`へ引数自体を渡さず、従来の出力を変えない。`binding_side`だけの指定や、単位のない値は、エラーにする。
  * 効く範囲は、`document:`のグローバルだけである（章ごとの上書きは持たない）。余白は`#set page`の再発行（章ごとの`paper`/`flipped`/`header`等）で消えないため、`_page_set_fragment()`には載せていない。本文・目次・改版履歴に効き、表紙（1枚ものの`margin: 2.5cm`）には効かない。`slide.typ`は受け取って何もしない（no-op）。
  * 指定したときの本文の余白は、`template.typ`が左右2.5cm（A4でのTypstの既定と同じ）、`paper.typ`が1.8cmである。`template.typ`は、指定がないときだけ、Typstの既定（用紙サイズに比例）のままにする。
  * **対応しない項目**: 裁ち落とし（塗り足し）とトンボ。Typstに標準の機能がなく、用紙を大きくして余白を塗る方式になり、ページ構成とヘッダー・フッターの位置の設計が重くなる。用途は、商業印刷に出す表紙のフルブリード画像などで、このツールの主な用途（PDFの閲覧と、通常のプリンターでの印刷）の外にある。需要が出たときに、別のissueで検討する。
* **CSVのテーブル変換**（[#36](https://github.com/tokudiro/text-compositor/issues/36)）: `chapters`に`.csv`ファイルを指定すると、1行目をヘッダー行とみなしてTypstの`#table()`へ変換する（図表ソースファイルの直接指定、本章4と同じ「1ファイル＝1章」パターン）。**（実装済み）** `aggregate`との役割分担は、`aggregate`が「YAML/JSONのテストケース専用スキーマ（id/title/priority等の固定列）」を前提にした専用機能であるのに対し、CSV対応は任意の表形式データを対象にした汎用機能という違いがある。
  * **1行目をヘッダー行にするか**（[#220](https://github.com/tokudiro/text-compositor/issues/220)）: `document.csv_header`（真偽値、既定`true`）と、`chapters[].csv_header`（章の指定が優先）で、切り替える。`false`のときは、すべての行がデータ行で、`table.header`も`table_header`のスタイルも使わず、列数は1行目が決める（列数が不揃いの行は、従来どおりエラー）。`true`・`false`以外の値は、設定のエラー。HTML出力（`render_html`）にも、同じ意味のパラメータ`csv_header`（既定`true`）がある。ワーカーの`render_html`の`params`にも加わり、真偽値以外は`bad_request`（プロトコルのバージョンは、1のまま）。Viewerは、ツールバーのボタンと「表示」メニューの項目で切り替え、設定（`csvHeader`）として覚える。
  * **区切り文字**: カンマ固定。タブ区切り等の自動判定（sniffing）は行わない。このツールが一貫して採る「明示性優先・魔法をしない」方針（サイズ指定・alert記法等と同じ）に合わせた設計判断。
  * **クォート処理**: RFC 4180準拠（セル内カンマ・改行、`""`によるクォート文字自体のエスケープ）は、Python標準ライブラリの`csv`モジュールにそのまま委譲する。`splitlines()`で先に行分割すると、クォートされたセル内の改行が失われる（`csv.reader`が行をまたいだクォートを復元する前に改行文字自体が消える）ため、`io.StringIO`で生テキストのまま渡す。
  * **列数不揃いの行**: 他の描画失敗（mermaid等の構文エラー）と同様、フォールバックせずFail-fastで即エラー終了する（9章の方針）。エラーメッセージにはファイル名と行番号を含める。
  * **セルの内容**: Markdownとしては解釈しない（本章冒頭の通り、`.md`以外はmarkdown-itを一切通さない方針）。Typstの特殊文字のみエスケープしたプレーンテキストとして埋め込む。既存のMarkdownテーブルと同じ`table_header`スタイル（本項目の次の箇条書き参照）を適用する。
* **`table`フェンス**（[#554](https://github.com/tokudiro/text-compositor/issues/554)）: 標準の表（GFM）の弱点（セル内の改行が`<br>`だけ、見出し列を指定できない、Excelの貼り付けに向かない）を補う、CSV形式のフェンス。**（実装済み。lintとViewerの確認は残り）** 標準の表は、そのまま残す。
  * **名前を`csv`にしない理由**: ` ```csv `は、CSVを例として見せる用途で使われる。タブ区切りも受ける。出力は、セルをインライン記法として解釈した表で、CSVの表示ではない。`.csv`ファイルの表示は、セルを解釈しない。
  * **記法**: 開始行の属性`{...}`と、CSVの本文。オプションと本文を分ける区切り（`---`）は、置かない。属性は、既存の`FENCE_ATTR_RE`の形（`名前=値`、値に空白なし）。名前は、アンダースコア（ハイフンは、読めない）。
  * **オプション**: `header_rows`（既定1、0以上、行数以下）、`header_cols`（既定0、0以上、列数以下）、`delimiter`（`comma`か`tab`、既定`comma`）。区切り文字の自動判定はしない（`.csv`と同じ「明示性優先」）。未知のオプションは、誤りにする（綴りの誤りを見逃さない）。**値の囲み（[#569](https://github.com/tokudiro/text-compositor/issues/569)）**: 値は、`"…"`・`'…'`で囲むと、空白を含められる（`{delimiter="tab"}`。図の`alt="…"`と同じ書き方）。囲まない値は、これまでどおり、空白・`{}`・引用符を含まない。囲みの中には、`{}`と、同じ種類の引用符は、書けない。囲みが閉じていないとき（`{x="a b}`）は、読めなかった属性を黙って捨てないよう、誤りにする。いま、空白を含む値が要るオプションは無い（列の幅や表の説明文を足すときに使う）。読み取りは、`table_fence.py`の`_ATTR_RE`・`parse_table_attrs`。
  * **解析**（`table_fence.py`）: PDFとHTMLで共通。`csv.reader`にRFC 4180を委譲し、空行は読み飛ばす。誤りは`TableFenceError`（本文の行番号つき。複数行のセルがあっても、その行の開始行）。列数は、1行目が決め、不一致は誤り。
  * **セルの中身**: `parseInline`で、インライン記法として解釈する。クォート内の改行は、`<br>`にしてから通す。標準の表のセルと同じ処理に通るため、`[text]{bg=...}`のセル装飾・数式も使える。
  * **PDF**（`renderer_tables.py`の`_render_table_fence`）: `#table()`を直接組み立てる。見出し行は`table.header()`に入れ（ページをまたぐと再掲）、見出し行・見出し列のセルに`table_header`の太字・文字色を付ける。背景色は、`fill:`の条件（`row < header_rows or col < header_cols`）で付ける。既定（見出し行1・見出し列0）の出力は、標準の表と同じ。誤りは、Fail-fastで止める（9章の方針）。
  * **HTML**（`html_output.py`の`_table_fence_html`）: markdown-itの表のトークン列を作り、既存の変換ルールに通す。見出し行は`<th scope="col">`（`<thead>`）、見出し列は`<th scope="row">`。`data-line`は、フェンスの変換が`<table>`に付ける。誤りは、警告を出して、ソースをコードブロックで見せる（図の失敗と同じ）。
  * **範囲外**: セルの結合（[#566](https://github.com/tokudiro/text-compositor/issues/566)）、数式、セル内のブロック要素（箇条書き・段落）。
* **表の中の文字の大きさ**: `document.table_font_size`（`9pt`・`8.5pt`の形。省略は本文と同じ）で、表の中の文字だけを小さくする。実装は、プリアンブル（`conf()`の呼び出しの直後）に`#show table: set text(size: ...)`を1行出す（`document.py`の`_table_font_size_rule`）。表のすべての出力経路（Markdownの表・`table`フェンス・CSV・aggregate）に、Typstの側で一括して効く。aggregateの`font_size`は、表にも同じ大きさのshowルールを重ねて、この設定より優先させる。誤りは、Fail-fastで止める。章・sectionごとの上書きとHTML出力は、未対応。
* **テーブルヘッダのスタイル**（[#45](https://github.com/tokudiro/text-compositor/issues/45)）: 通常のMarkdownテーブル（```` | a | b | ````構文）のヘッダ行の太字・背景色・文字色を、`document.table_header`（グローバル）と`chapters[].table_header`（章ごとの上書き。landscape/paper_sizeと同じ優先順位パターン）で指定できる。**（実装済み）** 未指定のキーは装飾なし（後方互換）。front-matterでの上書きは非対応（`_render_markdown_chapter`がfront-matter解決前に`table_header`を確定させる必要があるため）。aggregate（YAML/JSONテストケース集約）テーブルは別コードパスであり対象外（既存の固定スタイルのまま）。実装は`TypstRenderer.table_header_style`（章ごとに`_render_markdown_chapter`が設定）を`render_tokens`の`table_open`/`th_open`/`th_close`が参照し、`#table(..., fill: ...)`と`#strong[]`/`#text(fill: ...)`のTypstコードを生成する。
* **本文ページのヘッダー・フッター・ページ番号**（[#42](https://github.com/tokudiro/text-compositor/issues/42)）: `document.header`/`footer`/`paginate`（グローバル）と`chapters[].header`/`footer`/`paginate`（章ごとの上書き、landscape/paper_sizeと同じ優先順位パターン。front-matterも同じ弱さで拾う）で指定できる。**（実装済み）** `header`未指定時の既定値は`document.title`（テンプレート側のフォールバック挙動を`build.py`側でも`effective_global_header`として再現し、章の解決ロジックが常に具体的な値を起点にできるようにしている）。`footer`未指定時はページ番号のみ、`paginate: false`でページ番号自体を非表示にできる。
  * `state()`は使わない（[#16](https://github.com/tokudiro/text-compositor/issues/16)の反省点）。landscape/paper_sizeと全く同じ「値が変化した章でだけ`#set page(...)`を出し直す」パターンを踏襲し、`build.py`の`_page_set_fragment()`が`paper`/`flipped`/`header`/`footer`をまとめて1つの`#set page(...)`呼び出しに統合する。各章は自分の値を`config.yaml`/front-matterから毎回独立に解決するため、章を並べ替えても他の章の値が漏れ出さない（実測で確認済み）。
  * テンプレート（`templates/template.typ`・`templates/slide.typ`・`templates/paper.typ`）は、この機能のために`render-header(header_text, logo)`/`render-footer(footer_text, paginate)`という2つの関数をモジュールレベルでエクスポートする。`build.py`はチャプターごとに`header: render-header("...", logo)`のようなTypstコードを直接生成して呼び出す（`header`がNone、すなわちchapters[]/front-matterで明示的に`null`を指定した場合のみheader自体を非表示にする。テンプレートの`render-header`は常に非None文字列を受け取る前提）。
  * Marpの`<!-- header: X -->`等のインラインHTMLコメント形式のディレクティブ（7章）とはキー名が同じだが別の仕組みであり、意図的にこちらは値を反映しない（ファイル内の任意の位置から「以降に持続する」という#16と同種の危険な性質を持つため）。
* **章（section）グルーピングと見出しレベルのオフセット**（[#68](https://github.com/tokudiro/text-compositor/issues/68)、[#43](https://github.com/tokudiro/text-compositor/issues/43)を統合）: `chapters:`に`- section: 見出し`と、入れ子の`chapters:`を書くと、複数の章をひとつの章としてまとめられる。「3編構成で、目次を『編 → 章』の2階層にしたい」用途を想定する。
  * **見出し**: sectionの見出しはH1として自動生成する。配下の章の見出しは`heading_offset`段（既定1）だけ下がり、MarkdownのH1がH2になる。目次はテンプレートの`outline(indent: auto)`が見出しレベルで階層化するため、テンプレートの変更は要らない。`heading_offset`は0〜5の整数で、章側（`file:`/`aggregate:`エントリ）にも指定でき、その場合は所属sectionの値より優先する。フラットな章に指定すれば、section無しで見出しをずらせる。
  * **設定の継承（#43の要求）**: sectionには`header`/`footer`/`paginate`/`landscape`/`paper_size`/`background`/`logo`/`table_header`を指定でき、配下の全章の既定値になる。優先順位は「章の指定 ＞ front-matter ＞ section ＞ `document:`のグローバル」。`table_header`は他の階層と同じくキー単位でマージする。sectionの設定はそのsection内にだけ効き、次のsectionやフラットな章には持続しない（[#16](https://github.com/tokudiro/text-compositor/issues/16)の反省点と同じく、`state()`ではなく「値が変化した所でだけ`#set page(...)`を出し直す」方式）。
  * **実装**: `_expand_chapters()`が`chapters`をsectionの見出しを含むフラットな描画順に展開し、設定ミスは描画（重い処理）の前にFail-fastで報告する。各章には、section適用後の値をまとめた`ChapterDefaults`を渡し、従来の「グローバル」引数の位置へ差し込む。見出しのずらしは`TypstRenderer.heading_offset`が担い、`render_tokens`が`=`の数に加算する。
  * **制約**: sectionの入れ子は非対応（2階層の目次に限る）。sectionと`file:`/`aggregate:`は併記できない。`cover: replace`/`none`で先頭の章のタイトルを落とす挙動は、先頭がsectionの場合は適用しない（sectionの見出しが先頭に残り、配下の最初の章のタイトルは落とさない）。sectionが無い既存のconfigは、出力が従来と変わらない。
* **巻末用語索引**（[#47](https://github.com/tokudiro/text-compositor/issues/47)、GitHub Wiki拡張、7章）: `document.glossary: true`のとき、本文中の`[[用語]]`を検出し、巻末に用語と出現ページ番号の一覧（索引型。定義文は持たない）を自動生成する。**（実装済み）** 同一用語が複数ページに出現した場合は全ページ番号を重複除去のうえ昇順・カンマ区切りで列挙する。並び順は文字コード順（Pythonの`sorted()`）。`[[表示|用語]]`のような区切り記法は使い方が分かりにくいため不採用（[#48](https://github.com/tokudiro/text-compositor/issues/48)）。
  * **実装**: `[[用語]]`はAST上の`text`トークンの中身のみを正規表現（`WIKILINK_RE`）で走査して検出する（生テキスト全体への正規表現置換ではない）。これにより`code_inline`/フェンス内の`[[...]]`は対象トークンが異なるため巻き込まれない（実測で確認済み）。検出のたびに一意なTypstラベル（`gloss-0`, `gloss-1`, ...）を発行し、`#metadata(none)<gloss-N>`という不可視要素として用語テキストの直後に埋め込む。`TypstRenderer.glossary_terms`（用語→ラベルID一覧のdict、全チャプターを跨いで蓄積）に登録する。
  * 全チャプター処理後、`_build_glossary_section()`が`glossary_terms`から巻末ページのTypstコードを生成する。目次（`outline()`）と同じ「`context`+`query()`でレイアウト後にラベルの実際のページ番号を取得する」パターンを、`outline()`を使わず手動の`context { query(label(...)) }`ループで実装している（Typst公式ドキュメントが索引機能の実装例として案内する標準的な手法）。ページ番号の重複除去には`array.sorted().dedup()`を使う（`dedup()`単体は隣接要素のみの除去ではなく全体の重複除去であることを実機で確認済み。ただし、`sorted()`してから`dedup()`する順序の方が意図が明確なためこちらを採用）。
* **文字色指定**（[#46](https://github.com/tokudiro/text-compositor/issues/46)、7章）: `[text]{color=...}`（Pandoc由来のブラケット+属性記法）と`<span style="color:...">`（HTML特別扱いの1パターン）の2記法を、config.yamlでの切り替えなしに常に両方サポートする。**（実装済み）** どちらの記法を使うかで同じ原稿の意味がconfig次第で変わる事態を避けるための設計判断（Marpディレクティブ持続機能を撤回した理由と同種の問題）。
  * **実装**: `[text]{color=...}`は`mdit-py-plugins`の`attrs_plugin`を`spans=True, allowed=["color"]`で有効化して実現する（`spans`は既定`False`で、初回調査時にこれを見落として「対応していない」と誤判定した経緯がある。`allowed`でcolor以外の属性を解析段階で除去し、render_inline側の判定を単純化している）。`span_open`/`span_close`トークンとして出力され、`color`属性があれば`#text(fill: ...)`でラップする（無ければ何もラップしない。スタックで開閉を対応させる）。
  * `<span style="color:...">`はHTML側の開始・終了が独立した`html_inline`トークンとして出てくるため、`render_inline`内でスタック（`html_span_depth`）を使って対応させる。段落が終わるまでに閉じられなかった場合、壊れたTypstコード（閉じ角括弧の不足によるコンパイルエラー）を生成しないよう自動的に閉じたうえで警告を出す。
  * 色の値は、Typstの`rgb()`関数が`"#rrggbb"`のようなhex文字列は受け付けるが`"red"`のような色名文字列は受け付けない（コンパイルエラーになる）という仕様上の制約があり、`_color_to_typst()`（#45で新設、本機能でも再利用）が単純な英数字+ハイフンの識別子（`red`等）ならTypstの色定数名としてそのまま渡し、それ以外（hex形式や不正な値）は`rgb("...")`の文字列引数として渡す、という判定を行う。
* **テーブルの本文セル単位の背景色・枠線**（[#89](https://github.com/tokudiro/text-compositor/issues/89)、7章）: `| [text]{bg="#eeeeee" border=dashed} |`のように、セルの中身全体を包むブラケット+属性記法で、セルの背景色（`bg`）と枠線（`border`: `solid`/`dashed`/`dotted`/`none`）を指定できる。**（実装済み）**
  * **案A（ブラケット属性の拡張）を採用し、案B（Pandoc風のraw Typstブロック）は見送った**: 案Aは、`[text]{color=...}`（#46）・`{size=...}`（#93）と同じ記法・`attrs_plugin`の延長で、決定論的な変換のまま実現できる。案Bは、原稿にTypst構文が混ざり、AIが書く原稿という前提（#46）と合わないうえ、サンドボックス化の論点（#5）が生じる。汎用の逃げ道としての案Bは、本件の範囲外で、必要になった時点で別のIssue（#84の方向性）として扱う。
  * **実装**: `attrs_plugin`の`allowed`へ`"bg"`・`"border"`を加える。`th_open`/`td_open`の時点で、直後の`inline`トークンの子が「1つの`span_open`〜対応する`span_close`だけ」（`_whole_cell_span`。入れ子のspanも深さで数える）で、`bg`/`border`のいずれかを持つ場合に、セルの開きを`table.cell(fill: ..., stroke: ...)[`にする（`_table_cell_open`）。閉じは通常どおり`]`。この`span_open`には`meta['cell_style']`の印を付け、`render_inline`が警告の対象から外す。`color`/`size`は、従来どおりセル内の文字への`#text(...)`になる。
  * **セル全体を包むときだけ有効**: 文字の一部を包んだspanの`bg`は、セルの装飾か文字の装飾（ハイライト）か曖昧になる。曖昧さを避けるため、警告を出して無視する。文字のハイライトは、必要になれば別の属性名で扱う。表の外に書いた`bg`/`border`も同様に警告して無視する（サイレントに捨てない）。
  * **`border`の値**: `solid`（`1pt + black`）・`dashed`・`dotted`（いずれも`(paint: black, thickness: 1pt, dash: ...)`）・`none`。Typstの表の既定の枠線（1pt・黒）に揃えた。不正な値は警告して無視し、`bg`は生かす。枠線の色・太さの指定（`border-color`等）は、必要になれば追加する。
  * **`#`始まりの値は引用符が必要**: `{bg=#f5f5f5}`は、`attrs_plugin`が属性として解釈しない（実機確認）。`{color="#0000ff"}`と同じく、`{bg="#f5f5f5"}`と書く。Issue本文の例（引用符なし）とは異なる。
  * **隣接セルとの競合**: Typstは、2つのセルが共有する辺の枠線が競合したとき、下・右のセルの指定を優先する（実機確認）。`border=none`も、隣のセルが引く辺は消せない。
  * **ヘッダ行**: `th`にも同じ記法が使え、`table_header.background`（#45）より優先される。CSV（#36）とaggregateの表には、この記法は無い。
* **本文中の一部フォントサイズ指定**（[#93](https://github.com/tokudiro/text-compositor/issues/93)、7章）: `[text]{size=10pt}`（文字色指定と同じブラケット+属性記法）で、本文中の一部テキストだけフォントサイズを変えられる。**（実装済み）** `document.font_size`/`chapters[].font_size`はページ単位の指定であり、脚注・出典のようにページ内の一部だけを小さく見せたいケースをカバーできなかったための追加。
  * **実装**: `attrs_plugin`の`allowed`に`"size"`を追加し（`allowed=["color", "size"]`）、`span_open`で`color`と同様に`size`属性を読む。`color`・`size`のどちらか一方でも両方でも、`#text(...)`呼び出し1つに`fill:`/`size:`をまとめて出力する（`[text]{color=... size=...}`のように同時指定した場合に`#text`の二重ネストを避けるため）。
  * サイズの値は front-matterの`font_size`（#41）と同じ`"10pt"`/`"10.5pt"`形式のみ許可する（`FONT_SIZE_RE`として正規表現を共通化）。不正な値は警告を出したうえでサイズ指定なし（`size`属性を無視）として扱い、ビルドは止めない（`color`が無効値の場合にコンパイルエラーで止まる仕様とは異なる。単位や書式の間違いは実務上ありふれており、フォントサイズ1箇所のミスでビルド全体を止めるほどではないという判断）。

## 11. プラグイン（図表描画アドイン）の設計方針
2章の実行環境の要件は本章のプラグインにもそのまま適用される。重い依存関係を持つ図表描画ツールは、コアパイプライン（テキスト→PDF化）とは別に「プラグイン」として分離する（有効・無効の既定は6章。重いStructurizrだけ既定オフ）。外部APIへの通信による図表生成を行わない（完全ローカル完結）という2章の絶対要件は、プラグインであっても緩めない。

なぜ「自動取得・SHA256固定・キャッシュ」という設計を選んだかは、比較対象を見ると分かりやすい。Asciidoctor Diagramのような既存の広範囲対応ツールは、各バックエンドの実行環境（Graphvizバイナリ、Java+`plantuml.jar`等）を利用者が事前にインストール済みであることを前提とする、純粋なディスパッチ層である（[#308](https://github.com/tokudiro/text-compositor/issues/308)）。本章の各プラグインは、この前提を採らない。実行環境が無い場合の取得・固定・キャッシュまでを、ツール自身の責務として引き受ける。

1. **Graphviz (dot)**: コミュニティ製Wasmプラグイン（`diagraph`）で、追加環境なしにローカル描画する。**（実装済み）** テンプレート側の `show raw.where(lang: "dot"/"graphviz")` が ```` ```dot ```` フェンスを自動的にレンダリングする。
2. **PlantUML**: ローカルJava環境を要求し、純Javaレイアウトエンジン「Smetana」（`-Playout=smetana`）を採用してGraphviz(dot)等の外部バイナリへの依存を避ける。**（実装済み）**
   * **ファイルとURLへのアクセスの遮断**（[#622](https://github.com/tokudiro/text-compositor/issues/622)）: `plantuml.jar`は、環境変数`PLANTUML_SECURITY_PROFILE=ALLOWLIST`で起動する（`_plantuml_env()`、`renderer_diagrams.py`）。既定（LEGACY）のままだと、図のコードの`!include`が、プロジェクトの外のファイルや公開URLを読めてしまう（実機で確認）。ALLOWLISTは、標準ライブラリ（`!include <C4/C4_Container>`・`!theme`。jar同梱）を使えるまま、ファイルとURLの取り込みを拒否する。呼び出し元の`PLANTUML_SECURITY_PROFILE`は上書きし、許可の範囲を広げる`PLANTUML_ALLOWLIST_PATH`・`PLANTUML_INCLUDE_PATH`は取り除く（原稿の書き手も、実行する人も、設定で緩められない）。StructurizrもPlantUMLへ変換して同じjarで描くため、同じ設定になる。
   * **`!include`を、原稿のフォルダ基準で解決する**（[#622](https://github.com/tokudiro/text-compositor/issues/622)）: ファイルを取り込む図には、`PLANTUML_INCLUDE_PATH`として、その原稿のフォルダだけを渡す（ALLOWLISTは、`include.path`のフォルダの中のファイルを許可し、`../`で外へ出るものは拒否する。実機で確認）。`plantuml_include.py`が、図のコードの`!include`（`!include`・`!include_once`・`!include_many`・`!includesub`）を拾い、取り込まれるファイルを集める（入れ子は、取り込んだファイルのあるフォルダを先に、次に原稿のフォルダを探す。深さは8まで）。URL・絶対パス・原稿のフォルダの外・見つからないものは、PlantUMLの分かりにくいエラー画像になる前に、理由つきのエラーにする。取り込んだファイルの相対パスと中身を、キャッシュのキー（`:inc=<ハッシュ>`）に含める（直すと描き直す。フォルダごと動かしても、同じキーになる）。HTML出力では、変更の検知（`dependencies`）にも加える。ファイルを取り込まない図は、キャッシュのキーが、これまでと同じ。`include.path`はJVM全体の設定で、複数のフォルダを並べると、同名のファイルを取り違える（実機で確認）ため、バッチ描画（#307）は、ファイルを取り込む図だけ、原稿のフォルダごとに、起動を分ける（取り込まない図は、これまでどおり1回の起動）。Structurizrの`!include`（#618）は、プロジェクトのルートの中なら`../`も許すが、PlantUMLは、原稿のフォルダの中だけにする。
   * **ライセンス**: 本体は`plantuml-mit-*.jar`（MIT）を採用する。`mit-light`版（DITAA等ごく一部を除き機能同等、約7.4MB）も検討した。しかし、jarの中身を比較した結果、差分は`stdlib/`配下のクラウドアイコン素材と絵文字データのみだった。原稿（Markdown、GitHub管理）には絵文字が含まれ得るため、フル機能の`mit`版（約17.6MB）を採用する（[#22](https://github.com/tokudiro/text-compositor/issues/22)）。
   * **実行環境の前提**: `find_system_java()`（`deps.py`）でシステムのJava（11以上。PlantUML最新版のクラスファイル要件）を検出して再利用する（2章）。GitHub-hosted runner（`ubuntu-latest`）にはJavaが標準搭載されているため、そのまま動く。見つからない場合の挙動は`plugins.plantuml_auto_download`（既定`true`）で制御する。`true`ならEclipse Temurin JRE（Adoptium配布、GPLv2+Classpath Exception。OpenJDK本体と同じライセンス系統）をバージョン・プラットフォーム別にURL・SHA256を固定して自動取得し（9章の決定論的出力。Adoptiumが21.0.13.1+2のWindows ARM向けを配布していないため、そのプラットフォームだけ、前のリリース21.0.12.1+1を使う。`deps.py`の`TEMURIN_JRE_RELEASE_OVERRIDES`、[#255](https://github.com/tokudiro/text-compositor/issues/255)）、`false`なら本章3のMermaid/Chrome（[#35](https://github.com/tokudiro/text-compositor/issues/35)）と同じFail-fastになる。既定を自動取得側にしたのは、Chromeと違いJavaは手元環境への標準搭載率が低く、「Java 11以上を入れて」という指示だけでは行き止まりになりやすい（配布元の選択肢が多く迷いやすい）ため、ローカル開発時の利便性を優先する設計判断による。ダウンロードされる実体が約49.7MB（Chromiumの約700MBの1桁下）に収まることも判断材料にした。
   * **実装**: `plantuml.jar`をコンテンツのSHA256込みでOS標準のユーザーキャッシュ領域（2章のフォントと同じ`platformdirs`経由の場所）へ取得・キャッシュし、`java -jar plantuml.jar -tsvg -pipe -Playout=smetana`へ図のソースを標準入力で渡し、標準出力のSVGをそのまま使う。常駐プロセスを持つMermaidのヘッドレスブラウザとは異なり、図ごとにsubprocessを都度起動する（描画コストがMermaidほど大きくないため）。図の種別・`plantuml.jar`のSHA256・入力テキストの複合ハッシュをキー名として`project_dir/.text-compositor/cache/`にSVG結果をキャッシュする点（#26）、描画失敗（構文エラー等、終了コード非0）でテキストへフォールバックせず即エラー終了する点はMermaidと同じ方針。`@startuml`/`@enduml`の自動補完は行わない（明示性を優先）。
   * **JVM自体の文字コード（[#306](https://github.com/tokudiro/text-compositor/issues/306)）**: `subprocess.run(..., encoding="utf-8")`はPython側がstdin/stdoutをUTF-8として扱う指定に過ぎず、JVM側がそれをどの文字コードとして解釈するかは制御しない。JEP 400（JDK18）で`file.encoding`の既定はUTF-8になったが、`stdin`/`stdout`/`stderr`の既定はプラットフォームのネイティブエンコーディングに従う場合があり、`plugins.plantuml_auto_download`を使わずシステムJava（バージョン不問でよいとする2章の方針）を再利用する環境では、日本語ラベルが文字化けし得る。`java`起動コマンドに`-Dfile.encoding=UTF-8`/`-Dstdin.encoding=UTF-8`/`-Dstdout.encoding=UTF-8`/`-Dstderr.encoding=UTF-8`を常に明示することで、JDKバージョン・プラットフォーム・ロケールに依存させない（`_JAVA_UTF8_ENCODING_OPTS`、`renderer_diagrams.py`）。後述のStructurizr（本章8）がPlantUMLへ変換する際のstructurizr-cli呼び出しにも同じオプションを付ける（DSL→PlantUML→SVGの2段階とも影響を受けるため）。
3. **Mermaid**: ヘッドレスブラウザでの描画を要するため、別途環境構築（`playwright`とChrome/Edge）を伴う機能として扱う（`plugins.mermaid`の既定は`true`）。**（実装済み）**
   * **実行環境の前提**: `find_system_browser()`（`deps.py`）でシステムにインストール済みのChrome/Edgeを検出して再利用する（2章）。GitHub-hosted runner（`ubuntu-latest`）には標準搭載のChromeがあるため、そのまま動く。見つからない場合の挙動は`plugins.mermaid_auto_download`（既定`false`）で制御する。既定ではFail-fastでエラー終了する（[#35](https://github.com/tokudiro/text-compositor/issues/35)。npm/npxに依存しなくなったため、npm経由の代替ダウンロードという選択肢が無い）。`true`にした場合のみ、`playwright install chromium`相当の呼び出しでPlaywright自身のChromium（実測約700MB）を取得し、`connect_over_cdp()`ではなく`chromium.launch()`で起動する。この約700MBはまさに#34/#35で避けた規模であるため既定はfalseのままとし、PlantUML側の`plugins.plantuml_auto_download`（既定`true`、JREは約49.7MB）とは意図的に非対称にしている（#22の設計議論）。
   * **実装**: Mermaid公式配布の単一バンドルJS（`mermaid.min.js`、UMD形式、全図種込み。実測約5.5MB）をOS標準のユーザーキャッシュ領域（2章のフォントと同じ`platformdirs`経由の場所）へバージョン・SHA256を固定してダウンロード・キャッシュし（9章）、Playwright（Python版）の`connect_over_cdp()`でシステムブラウザにCDP接続してブラウザ内で`mermaid.render()`を直接呼び出す（`mermaid-cli`丸ごとの導入は不要、Node.js自体が不要になった）。1回のビルドでヘッドレスブラウザ・ページは1つだけ起動し、複数のMermaid図で使い回す。図の種別・`mermaid.min.js`のSHA256・入力テキストの複合ハッシュをキー名として `project_dir/.text-compositor/cache/` にSVG結果をキャッシュする（[#26](https://github.com/tokudiro/text-compositor/issues/26)。レンダラが変わったときに古いSVGを使い回さないため）。mermaid既定のHTMLラベル（`<foreignObject>`）はTypstのraw SVGレンダラーが描画できないため、`flowchart.htmlLabels`とトップレベルの`htmlLabels`両方を`false`に指定し通常のSVG `<text>` 要素で出力する（トップレベルのみでは効かないことを実測で確認済み）。
   * **図とテキストのレイアウト**: `::: layout-right ... :::`（テキスト左・図右の2カラム）、`::: layout-compare ... :::`（2つの図を左右に並べる）という独自のMarkdown拡張記法を用意した。ASTの通常フローに入る前の生テキスト段階で正規表現により切り出し、個別にTypstの`grid`へ変換している。横長の図をlayout-compareで並べると縮小されすぎて読めなくなることを実測で確認済み。正方形に近い図でのみ使うこと。
   * **`layout-left`と比率指定（[#81](https://github.com/tokudiro/text-compositor/issues/81)）**: `layout-right`の左右反転版として`layout-left`（図を左・テキストを右）を追加した。共通の`_render_layout_block(inner_text, flip, ratio)`に統合し、`flip`で列の並び順（`[image, text]`か`[text, image]`）と`align`の左右を切り替える。数値の合計が100である必要はなく（`fr`は相対比率のため`{left=3 right=7}`と`{left=30 right=70}`は同じ見た目）、それ以上のバリデーションは行わない（`layout-columns`の`n`が列数の妥当性チェックをしていないことと方針を揃えた）。省略時の既定比率は`layout-right`がテキスト35:図65、`layout-left`が図65:テキスト35と左右対称にしている。
     * **記法の変更（[#83](https://github.com/tokudiro/text-compositor/issues/83)）**: 当初は`layout-right-30:70`のような末尾`-左:右`サフィックス方式（`layout-columns-N`と同じパターン）だった。`:::`ブロック自体がPandocのfenced divsに似た記法であること、#82でフェンスに`{width=50%}`という中括弧属性記法を導入したことを踏まえ、`layout-right {left=30 right=70}`という中括弧属性方式に統一した（このツールはまだ利用者が限定的なため破壊的変更を許容した）。属性名を`width`/`height`ではなく`left`/`right`にしたのは、#82の「画像1枚の物理サイズ」（Typst寸法値）という意味とlayout-rightの「2カラムの相対比率」が衝突するのを避けるため。ブロック名自体は中括弧の外（`layout-right {...}`）に置き、Pandoc標準の`::: {.layout-right ...}`という書き方（ブロック名も中括弧内に`.クラス名`として書く）には寄せていない。このツールの原稿がPandocでもそのまま動くことは目標にしておらず（[#84](https://github.com/tokudiro/text-compositor/issues/84)は逆方向の話）、フェンス側の`{width=50%}`との内部一貫性を優先した。
   * **対応する図の種類**（[#77](https://github.com/tokudiro/text-compositor/issues/77)）: 当初はmermaid専用だった。mermaid/plantuml/dot/graphvizフェンスに加え、単独行のMarkdown画像（`![alt](path)`）も置けるように一般化した。**（実装済み）** フェンスの種類ごとの実際の描画方法（mermaid/plantumlはPythonが事前にSVG化、dot/graphvizはTypstテンプレート側の`show`ルールがコンパイル時に描画）は本章1〜3と共通で、layoutブロック側は新しい描画ロジックを持たず、通常のMarkdownフロー（`render_tokens`）と同じ`_render_diagram_fence()`ディスパッチャーに委譲するだけ。画像は`render_inline`の通常の画像処理（`alt|width=/height=`構文込み）にそのまま委譲する。`layout-compare`は2つの図の種類が混在してもよい（例: 片方はmermaid図、もう片方は写真）。
   * **画像サイズの自動調整**: `templates/_common.typ`（#63で`template.typ`・`slide.typ`から集約）の `fit-image()` が幅・高さそれぞれの縮小率を計算し、小さい方を採用する。高さの上限は固定値`MAX_IMG_HEIGHT`（現在12cm）。Typstの`layout()`が返す`size`は「ページの残りスペース」ではなく「コンテナ全体のサイズ」で、見出しや本文が使った分を考慮できないため、動的計算ではなく安全側の固定値にしている。
   * **サイズの明示指定（[#82](https://github.com/tokudiro/text-compositor/issues/82)）**: フェンスのinfo stringに`{width=50% height=8cm}`のようなPandoc風の属性を書くと、上記の自動縮小をバイパスしてそのサイズをそのまま反映できる（拡大も含む）。`DIAGRAM_OR_IMAGE_RE`と、通常のMarkdownフロー（`render_tokens`の`fence`トークン処理）双方でinfo stringから`(lang, width, height)`を切り出し、`_render_diagram_fence(lang, code, width, height)`へ渡す形に統一した。Mermaid/PlantUMLはwidth/height指定時に`fit-image()`ではなく画像トークンと同じ`#image(path, width:, height:)`を直接生成する（`_render_sized_image()`）。Graphviz/dotは元々Python側で`_render_raw_text`に素通しし、Typst側の`show raw.where(lang: "dot")`ショールールに描画を委ねていた。しかし、ショールールは`it.text`（コード文字列）しか受け取れずwidth/heightを渡す経路が無いため、`render-graph(code, width:, height:)`をconf()のローカル関数からモジュールのトップレベル定義へ移動してエクスポートし（独自テンプレートの必須関数に追加。`doc/usage/10_custom_template.md`）、明示指定時はbuild.py生成コードから`#render-graph(...)`を直接呼び出す形にした（width/height未指定時は従来どおりraw()経由でショールールに委ねる）。
   * **図の代替テキスト（[#398](https://github.com/tokudiro/text-compositor/issues/398)）**: フェンスのinfo stringに`{alt="ログインの流れ"}`と書くと、スクリーンリーダー向けの説明になる。値は、`"…"`・`'…'`・空白なしの語のどれか。`alt=""`は、装飾の図（読み上げから外す）。書かれていないときは、HTMLは、従来どおり`<種類> diagram`（図の内容は、推測しない）で、PDFは、`alt`を付けない。HTML出力では、すべての図の`<img alt>`に入る。PDF出力では、画像として入る図（Mermaid・PlantUML・D2・Structurizr・`svg`・Vega・WaveDrom・Bytefield）の`#image`の`alt`（Typstのset rule`set image(alt: ...)`。`fit-image`にも効くため、`fit-image`の引数を増やさず、独自のテンプレートが、壊れない。実測）に入り、PDFの`/Alt`になる。Typstが直接描く図（Graphviz・Pikchr・CeTZ・Fletcher・timeliney・finite）は、画像でないため、PDFでは、まだ使えない（PDF/UAの対応は、[#319]で扱う）。`alt`の値に`}`は書けない（属性の終わりと、区別できないため）。`width=`などが、値の中にあっても、別の属性とは、取り違えない（`alt`を、先に取り除いてから、読む）。実装は、`renderer_diagrams.py`の`_parse_alt_attr`・`_render_sized_image`（描画の間だけ`_pending_alt`に入れて、渡す）と、`html_output.py`の`_diagram_html`。
   * **HTML出力の図の大きさ（[#743](https://github.com/tokudiro/text-compositor/issues/743)）**: `width`を%で書いたSVG（Mermaidの出力は`width="100%"`）は、`<img>`で読むとルートの`max-width`が効かず、本文の幅まで引き伸ばされる。`width=`・`height=`の指定が無いときは、`<img>`にviewBoxの幅を`width`属性で付けて、原寸より大きくしない。本文より広い図は、CSSの`max-width: 100%`で縮む。PDF出力は、変わらない。
   * **`layout-feature`（[#78](https://github.com/tokudiro/text-compositor/issues/78)）**: 写真（または図）をフルブリードで敷き、下部に半透明の帯とキャッチコピーを重ねる。図/画像の抽出は`layout-right`/`layout-compare`と同じ`DIAGRAM_OR_IMAGE_RE`を再利用する。ただし、表示方法は専用（Markdown側の`alt|width=`指定は無視し、`width`/`height`とも100%＋`fit: "cover"`で枠いっぱいに敷き詰める）。写真の縦横比に関わらず枠の高さを`FEATURE_IMG_HEIGHT`（現在70%）に固定しているのは、`width: 100%`のみだと縦長写真で大幅に高さがはみ出すことを実機確認で確認したため（CSSの`background-size: cover`と同じ考え方）。キャッチコピーは`gradient.linear(angle: 90deg)`（透明→黒、上から下）を背景に敷いた`block`の上に白文字で重ねることで、写真の明暗に関わらず可読性を確保する。`fit: "contain"`＋`measure()`で写真の実寸に合わせて帯を配置する（トリミングなしで全体を表示する）案も検討した。しかし、想定用途（スライド自体と同じ横長〜正方形に近い写真）では`cover`と`contain`の見た目にほぼ差が出ない一方、縦長写真は元々が想定外の使い方（異常系）であり、そのためだけに実装を複雑化する価値は無いと判断し`cover`のままとした。縦長写真は上下がトリミングされる旨を利用者向けドキュメントに明記している。
   * **`layout-columns`（[#78](https://github.com/tokudiro/text-compositor/issues/78)）**: 中身（任意のMarkdown、種類のバリデーションなし）をN列（省略時2列、`layout-columns {n=3}`のように指定可能。当初は`layout-columns-3`という末尾サフィックス方式だった。[#83](https://github.com/tokudiro/text-compositor/issues/83)でlayout-right等と同じ中括弧属性方式に統一した）に分割する。素朴に`#columns(N)[...]`と書くだけでは、Typstの`columns()`は「1列の高さを超えて初めて次列へあふれる」実装のため、スライドのように本文が短く1列に収まってしまう内容では分割されない（実機確認で判明）。`measure()`で中身の自然な高さを測り、その1/N（+わずかな余裕）をコンテナの高さとして明示的に指定することで、あふれを強制してN列に均等分割している。
   * **`align`（[#87](https://github.com/tokudiro/text-compositor/issues/87)）**: 本文（段落）を中央寄せ・右寄せにする手段が無かったため、`layout-columns`と同じ「中身は任意のMarkdown、バリデーションなし」という枠組みを流用し、`::: align {align=center}` / `::: align {align=right}` ... `:::` ブロックを追加した。`{n=N}`（layout-columns）や`{left=N right=M}`（layout-right/left）と同じ中括弧属性方式で`align=`の値を受け取り、`FENCE_ATTR_RE`をそのまま再利用する。中身全体を`#align(値)[...]`でラップするだけの薄い実装。画像の`align`属性（#75、`![alt|align=center](path)`）と同様、指定しない場合の既定の見た目（左寄せ）は変わらない。`align=`の値自体（`left`/`center`/`right`以外を弾く等）の妥当性チェックは、他の独自属性（`layout-columns`の`n`、`layout-right`/`left`の比率）と同じ方針で行わない。
   * **`layout-takahashi`（[#95](https://github.com/tokudiro/text-compositor/issues/95)）**: 高橋メソッド（1スライドに短い言葉を大きな文字だけで見せるプレゼン手法）向けに、中身（任意のMarkdown）を画面の上下左右中央・大きな文字で表示するブロックを追加した。`align`ブロックが水平方向の寄せのみ（垂直方向の中央揃えは非対応）だったのに対し、こちらは`#align(center + horizon)[#text(size: ...)[...]]`で水平・垂直の両方向を中央揃えする。文字サイズは`TAKAHASHI_DEFAULT_SIZE`（96pt。本文既定の10.5pt比で十分大きい値を実機確認のうえ採用）を既定とし、`{size=...}`（`FENCE_ATTR_RE`を再利用）で上書きできる。他の独自属性と同じ方針でサイズ値の妥当性チェックは行わない（不正値は`#text()`呼び出しがコンパイルエラーになる）。中身の種類を判別する必要が無い点は`layout-columns`/`align`と同じで、Fail-fastのバリデーションは設けていない。
   * **`layers`（[#560](https://github.com/tokudiro/text-compositor/issues/560)。部品の解析（`text_compositor/layers.py`）と、`layout-*`の中に入れ子にしたときのブロックの切り出し（`text_compositor/layout_blocks.py`）に加え、最上位の`layers`のHTML出力（`text_compositor/layers_html.py`）とPDF出力（`text_compositor/layers_pdf.py`）が実装済み。`layout-*`の中の`layers`の描画と、Viewerの合成保存、画像としてのコピーも実装済み）**: 画像や図を、互いに重ねて1つの部品にする。`::: layers 全体の代替テキスト` ... `:::` の中に、部品を上から順に書く。先に書いたものが下、後に書いたものが上になる。土台という区別は設けない（Mermaidなどは描画するまで大きさが決まらないため、どの部品も基準にしない）。
     * **部品**: PNG・JPEG・SVGの画像（単独行の`![alt|x=40|y=20](photo.png)`）と、SVG・Mermaidなどの図フェンス（```` ```mermaid {x=240 y=140} ````）を、同じ扱いにする。画像の属性は、既存の画像と同じ規則（最初の`|`までがalt、残りが`key=値`）で書き、各層のaltは読み上げない。
     * **位置**: すべての部品を、左上の同じ点（原点）に原寸で置く。拡大縮小はしない。ずらすときは`x=`・`y=`（ピクセル。負の値も可）を指定する。
     * **大きさ**: 重ね全体の大きさは、全部品を包む最小の長方形とする。はみ出した部分も表示し、切らない。ページ幅に収めるときは、この長方形全体を同じ比率で縮める（部品ごとには縮めない）。
     * **代替テキスト**: 見出し行の文字列を、重ね全体の代替テキストとする（HTMLはインラインSVGの`role="img" aria-label`、PDFは`alt`）。各層は読み上げから外す。
     * **保存**: Viewerで右クリックして保存するときは、合成した1枚（SVG/PNG）にする（#327）。右クリックの「画像をコピー」も、同じ合成した1枚を、PNG（2倍。透明な背景）として、クリップボードへ入れる。
     * **ダークの表示と拡大（HTML・Viewer。[#560](https://github.com/tokudiro/text-compositor/issues/560)）**: 通常の図（フェンス）はダークで反転し、通常の画像は反転しない（#209）。重ねも同じ規則にする。部品がすべて図のフェンスなら、`<svg>`に`layers-invert`のクラスを付け、ダークのとき、全体を反転する（`LayersStack.diagram_only`）。画像のファイル（PNG・JPEG・SVGのロゴなど。`.svg`のファイルも含む）が1つでも混じれば、反転しない。反転は、画面表示だけで、保存・コピー・PDFには掛けない。属性での指定は設けない（記法を増やさず、既存の規則に揃えるため）。Viewerでは、重ねをクリックすると、図と同じ拡大表示が開く（`content-preload.js`。SVGごと複製するため、反転のクラスも残り、右クリックの保存・コピーも使える）。
     * **`layout-*`との関係**: `layout-right`・`layout-left`・`layout-compare`・`layout-feature`の中に置ける。`align`・`layout-columns`・`layout-takahashi`の中の地の文にも置ける（断片の変換の前に切り出す。`renderer.py`の`_layers_blocks`）。`layers`全体を1枚の画像として扱うため、`DIAGRAM_OR_IMAGE_RE`が中身を個別に拾わないよう、`layers`を先に1つの部品として切り出す。
     * **フォント**: SVG内のテキストは、既存の`svg`フェンスに揃える（PDFはTypstが解決するフォント、HTMLはブラウザのフォント）。
     * **安全**: 外部URLの参照は許さない（2章の方針）。HTML出力は、部品を`<image>`で読み込む1つのインラインSVGにするため、部品の中のスクリプトは動かない（`<img>`で読む既存の図と同じ）。
     * **HTML出力の実装（[#560](https://github.com/tokudiro/text-compositor/issues/560)）**: 各部品の原寸（PNG・JPEG・GIF・SVG。`text_compositor/image_size.py`）を、ファイルの先頭から読み、`<svg viewBox="全部品を包む長方形"><image x y width height>…</svg>`にする。縮小は、ブラウザがこのSVG全体に同じ比率でかける。見出し行が空のときは、`aria-hidden="true"`にする。ファイルが無い・外部URL・`data:`・原寸が読めない・無効なプラグインの部品は、警告してその部品だけ飛ばす。
     * **PDF出力の実装（[#560](https://github.com/tokudiro/text-compositor/issues/560)）**: 置き場所と全体の大きさは、HTMLと共通（`text_compositor/layers_stack.py`）。図をSVGにする振り分け（`diagram_svg.py`）も、HTMLと共通で、どの図種も、SVGにして原寸を読む。部品の長さは、HTMLと同じピクセルで読み、Typstの`pt`へ`1px = 0.75pt`で換算する。全部品を包む箱の中に、`place`で重ね、全体を`scale(…, reflow: true)`で、幅と高さの上限（通常の画像と同じ12cm。Typstは、箱をページをまたいで割れないため）に収まる比率で縮める（拡大はしない）。生成するコードに上限の値を直接書くため、独自のテンプレートに、新しい定義は要らない。重ね全体の代替テキストは、先頭の部品の`image(alt:)`に付け、残りの部品は、装飾（`alt: none`）にする。画像のファイルが無いときは、PDFの方針（9章のFail-fast）どおり、エラーにする（HTMLは、警告して、その部品を飛ばす）。
     * **`layout-*`の中の実装（[#560](https://github.com/tokudiro/text-compositor/issues/560)）**: `layout-right`・`layout-left`・`layout-compare`・`layout-feature`は、中の図・画像を`renderer.py`の`_diagram_matches`で探す。`layers`は、`layout_blocks.py`の`LayersMatch`（`DIAGRAM_OR_IMAGE_RE`のマッチと同じ位置の読み方を持つ）として、中の画像・フェンスを個別に拾わず、全体で1つの図として返す。描画は、最上位の`layers`と同じ関数（PDFは`_render_layers_block`、HTMLは`_layers_html`）に渡す。`layout-feature`の中では、写真のような`cover`のトリミングは行わず、重ね全体を図として置く。
     * **Viewerの合成保存の実装（[#560](https://github.com/tokudiro/text-compositor/issues/560)）**: 重ねは、1つのインライン`<svg class="layers">`で、Electronは画像として扱わない（`mediaType`が`none`）。右クリックの位置から`svg.layers`を探し（`image-save.js`の`layersAtPointScript`）、`buildStandaloneLayersSvg`が、各`<image href>`を取得して`data:`のURIに置き換える（ラスター画像もSVGの部品も）。画面用の`max-width`のstyleは、外す。部品を1つでも読めなければ、欠けた1枚を保存せず、エラーにする。保存は、既存の`executeSaveImage`に、SVGの文字列をそのまま渡す（`inlineSvg`）。PNGは、既存のラスタライズ（`rasterizeSvg`）を通す。ファイル名の既定は、見出し行の文字列、次に文書名。コピー（`copyLayersImage`）は、同じSVGをラスタライズしたPNGを、クリップボードへ書く。Electron 45の`clipboard`は、Promise形式（`write`と`ClipboardItem`）で、`writeImage`は無い。右クリックの判定は、`mediaType`が`image`でも、重ねを先に調べる（Chromiumは、重ねの中の`<image>`を画像として報告するため。調べる順を逆にすると、一番上の部品1枚だけを保存する）。
     * **範囲外**: スライド（Marp互換）のページ背景に重ねる使い方、アニメーション、ホバーで出る注釈。
4. **D2**（[#90](https://github.com/tokudiro/text-compositor/issues/90)）: PlantUMLと同じ「ローカルの外部実行ファイルへsubprocessでソースを渡し、SVGを受け取る」方式を採る。**（実装済み）**
   * **検討経緯**: 当初PythonパッケージのD2ビルダーライブラリを検討した。しかし、これは「PythonオブジェクトからD2言語のコードを組み立てる」ためのものであり、原稿の```` ```d2 ````フェンス内にすでにD2言語で書かれたテキストをSVG化する（レンダリングする）機能を持たず、目的に合わないと判明した。Graphvizの`diagraph`のようなTypstパッケージ（Wasm等でローカル完結する描画）が無いかもPreviewレジストリで確認した。該当は無かったため、D2公式CLIバイナリを直接使う方式に決めた。
   * **ライセンス**: D2本体はMPL-2.0（Terrastruct Inc.）。PlantUMLのjar同梱と異なり、ツールのPyPI配布物には一切含めず、ユーザーの実行時に公式GitHub Releasesから取得するだけ（ソースの再配布は行わない）。
   * **実行環境の前提**: `find_system_d2()`（`deps.py`）でシステムの`d2`コマンドを検出して再利用する（2章）。PlantUMLのJavaと異なりバージョン下限のチェックは設けていない（D2側に相当する制約が無いため）。GitHub-hosted runner（`ubuntu-latest`）にはD2が標準搭載されていないため、CI上でも`plugins.d2_auto_download`（既定`true`）による自動取得が毎回発生する。ダウンロードされる実体は約13MB（Go製の単一実行ファイル、外部ランタイム不要）とPlantUMLのJRE（約49.7MB）よりさらに小さいため、既定を自動取得側にした（#22の設計議論と同じ判断基準）。
   * **実装**: D2公式のGitHub Releases（バージョン`v0.9.0`固定）から、プラットフォーム別のtar.gzアセットをURL・SHA256込みで取得・キャッシュする（OS標準のユーザーキャッシュ領域、Eclipse Temurin JREと同じプラットフォーム判定ロジック`_temurin_platform_key()`を共用）。`d2 - -`（D2公式のstdin/stdout規約。ステータスメッセージは標準エラーへ出るため標準出力のSVGと混ざらない）へ図のソースを渡し、標準出力のSVGをそのまま使う。PlantUMLと同様、図ごとにsubprocessを都度起動し、図の種別・d2のバージョン・入力テキストの複合ハッシュをキー名として`project_dir/.text-compositor/cache/`にSVG結果をキャッシュし（d2のバージョンは、システムのd2があれば`d2 --version`の出力、無ければ自動取得対象の`v0.9.0`を使う。キャッシュヒット時にバイナリの取得は起こさない。#26）、描画失敗（終了コード非0）でテキストへフォールバックせず即エラー終了する。
   * **width/height・レイアウトブロックへの組み込み**（[#82](https://github.com/tokudiro/text-compositor/issues/82)、[#77](https://github.com/tokudiro/text-compositor/issues/77)）: Mermaid/PlantUMLと全く同じ`_render_sized_image()`を共用するため、既存の`DIAGRAM_OR_IMAGE_RE`・`_render_diagram_fence()`ディスパッチャーに`d2`を加えるだけで、`layout-right`/`layout-left`/`layout-compare`/`layout-feature`のいずれでも他の図種と同列に使える。
5. **図表ソースファイルの直接指定**（[#53](https://github.com/tokudiro/text-compositor/issues/53)）: Graphviz・Mermaid・PlantUML・D2・Pikchr・フローチャート・Structurizrの図表ソースファイルそのものを`chapters`に直接指定できる（`.dot`/`.gv`→Graphviz、`.mmd`→Mermaid、`.puml`/`.plantuml`/`.pu`→PlantUML、`.d2`→D2、`.pikchr`→Pikchr、`.flow`→フローチャート（14）、`.dsl`→Structurizr。`.iuml`は`!include`で取り込む断片ファイル用の慣習であり単体の図として使われないため対象外）。**（実装済み）** 新しい描画ロジックは書かず、上記1〜4の既存の描画機構（Graphvizはテンプレート側の`show raw.where(lang: "dot")`、Mermaid/PlantUML/D2は`_render_mermaid()`/`_render_plantuml()`/`_render_d2()`）をそのまま呼び出すだけで実現している。1ファイル＝1章（見出しなし、図だけのページ）として扱われ、`plugins.*`の有効・無効判定もそれぞれの既存ロジックがそのまま適用される。
6. **Pikchr**（[#213](https://github.com/tokudiro/text-compositor/issues/213)）: Typstのパッケージ`kip`（PikchrのWASM版）で、ローカル完結で描画する。**（実装済み）** SVGを作り（`kip`が公開するプラグインを直接呼び、Pikchr自身のメッセージ（行・位置・原因）を、原稿の行つきで出す）、キャッシュして、画像として埋め込む。HTML出力と、同じSVG・同じキャッシュを使う（[#474](https://github.com/tokudiro/text-compositor/issues/474)の最初の載せ替え。登録簿`text_compositor/plugins/pikchr.py`）。Typstが書き出す「入れ物」のSVGは、PDFへ埋め込むと、入れ子の中の文字が描かれないため、中のPikchrのSVGを取り出して使う。テンプレートの`show`ルールや補助関数には頼らない（既存のカスタムテンプレートを壊さないため）。自動縮小（`fit-image`）と`{width= height=}`は、Mermaidなどと同じ。`plugins.pikchr`（既定`true`）で無効にできる。HTML出力・Obunzuとの共通の実装・エラーの扱い・ZIPへの同梱は、14章。
7. **CeTZ・Fletcher**（[#236](https://github.com/tokudiro/text-compositor/issues/236)）: Typstの描画ライブラリ`cetz`（幾何図形・木構造・グラフ）・`fletcher`（ノードと矢印の図）で、ローカル完結で描画する。**（実装済み）** ```` ```cetz ````・```` ```fletcher ````フェンスの中身は、Typstのコードである。任意のファイルの読み込みを防ぐため、`eval`に文字列として渡し、ファイルを読む関数と`import`・`include`を禁じる（8章）。生成コードが、パッケージを直接`import`する点、`plugins.cetz`・`plugins.fletcher`（既定`true`。別々）で無効にできる点は、Pikchrと同じ。Fletcherは、`diagram(...)`の引数として書く。`{width= height=}`は、縦横比を保つ（両方を指定すると、その枠に収める）。CeTZは、LGPL-3.0以降で、ZIPに、改造せず、同梱する（2章の方針・14章）。実装の詳細は、14章。
8. **Structurizr**（C4モデルのDSL、[#212](https://github.com/tokudiro/text-compositor/issues/212)）: 新しい描画コードは持たず、公式`structurizr-cli`（Apache-2.0）でDSLをPlantUMLへ書き出し、既存のPlantUML+Smetanaパイプライン（上記2）へそのまま流す「変換の橋渡し」として実装した。**（実装済み）**
   * **既定は無効**（`plugins.structurizr`、既定`false`）: 内部で使う`structurizr-cli`一式が約99MBあり、他のプラグイン（PlantUML約17.6MB・D2約13MB）と一桁違うため、Mermaidの自動ダウンロード（既定`false`、約700MB）と同じ「重いので既定オフ」の位置づけにした。公式配布物（約99MB）の内訳を調べたところ、実際にDSLテキスト形式の解析・書き出しに要るのは約14MBで、残りはKotlin/JRuby/Groovyスクリプト形式のワークスペース定義（`.kts`/`.rb`/`.groovy`。本ツールでは使わない）向けだった。Maven Centralから個別に取得し直すと十数個のSHA256を別途固定する必要があり保守コストが増えるため、既存のplantuml.jar/D2と同じ「1URL・1SHA256」の単純な形を優先し、公式zipをそのまま1つの取得物として固定している。
   * **Javaの自動取得は`plugins.structurizr_auto_download`（既定`true`）で制御し、`plugins.plantuml_auto_download`とは独立させる**: structurizrを使うプロジェクトが常にPlantUMLも有効とは限らないため。`plantuml.jar`自体は、内部実装として`plugins.plantuml`の値に関わらず常に必要（`ensure_plantuml_jar()`を共有）。
   * **1フェンス=1ビューに限定する（Fail-fast）**: `structurizr-cli export`は、ワークスペースが定義するビューの数だけファイルを分けて書き出す仕様で、CLI引数で1つだけ選ぶ方法が無い（実機確認）。他の図表と同じ「1フェンス=1図」の原則を保つため、ビューは1つに限定し、0または2つ以上ならエラーにする（どれかを黙って選ぶ、複数を1枚に押し込める、はいずれも避けた）。複数ビューを1つのモデルから使い回したい場合は、DSLの`!include`で共通モデルを別ファイルへ切り出し、フェンスごとに`views`ブロックだけ変えるよう案内する。`!include`は、フェンスの中身を一時フォルダへ書き出す都合で、そのままでは原稿のフォルダを見られない。そこで、取り込まれる`.dsl`ファイルを集め、プロジェクトと同じフォルダ構造で一時フォルダへコピーしてから、structurizr-cliを呼ぶ（`structurizr_include.py`、[#618](https://github.com/tokudiro/text-compositor/issues/618)）。取り込めるのは、プロジェクトのルートの中の`.dsl`ファイルだけで、URL・絶対パス・ルートの外へ出るもの・`.dsl`以外は、失敗クローズにする（vega-liteのデータと同じ方針）。取り込んだファイルの中身は、図のキャッシュのキーに含める。
   * **実装**: フェンスの内容を一時ファイル（`workspace.dsl`）に書き出し、`java -cp <structurizr-cliのlib>/* com.structurizr.cli.StructurizrCliApplication export -workspace ... -format plantuml -output ...`を実行する。出力先の`*.puml`（凡例用の`*-key.puml`を除く）がちょうど1つであることを確認し、その内容を`_run_plantuml_jar()`（PlantUMLと共用の、plantuml.jarへ標準入力で渡す小さなヘルパー）へそのまま渡す。キャッシュキーには、`structurizr-cli`・`plantuml.jar`両方のSHA256を含める（どちらの更新でも、同じ入力の古いSVGが使い回されないようにするため）。`.dsl`拡張子のファイルを`chapters`に直接指定することもできる（上記5）。
9. **timeliney**（Typstのパッケージで描くガントチャート、[#294](https://github.com/tokudiro/text-compositor/issues/294)）: `#291`の対応表を作る過程で、Mermaid/PlantUMLのガントチャートに対して「本文と同じフォント・配色で描ける」という明確な利点（見た目）と、見た目の好みで選びたい利用者がいる、という理由で採用した（書きやすさでは、日付の自動計算・タスクの依存関係の自動連結が無く、Mermaid/PlantUMLに劣る。実機比較の記録は#294のissueコメント）。**（実装済み）** CeTZ・Fletcherと同じ枠組み（`cetz_render.py`。`eval`への文字列渡し、`import`・`include`の禁止）で実装するが、次の1点だけ異なる。
   * **`measure()`が使えない**: 他のkind（cetz・fletcher）は、生成した図（`fig`）を`measure(fig)`で測ってから`scale()`で縮小する（PDFの自動縮小・`{width= height=}`の両方で使う共通の仕組み）。timelineyは、`layout(size => ...)`で自分の置かれたコンテナの幅を読み、列の幅をその幅に対する割合で決める作りのため、`measure()`（測定用に、もう一度内部でレイアウトを走らせる）を通すと、アンカーの解決に失敗する（実機確認: `Element 'titles' does not have a border for anchor '...'`というassertion failedになる）。そのため、timelineyだけ、`measure()`+`scale()`を使わず、`box`/`block`の`width:`にコンテナの幅を渡した上で、その中で`timeline()`を呼ぶ（`_timeliney_source()`）。timelineyは常にその幅いっぱいに描くよう作られているため、拡大・縮小という概念がそもそも要らない。`{height=...}`は、timeliney自身が受け取らない値（高さは行数で決まる）のため、`box`/`blockのheightへそのまま渡すだけ（内容がそれより大きければ、あふれる）。
   * **依存する`cetz`の版が、他のkindと別**: timeliney 0.4.0は、内部で`cetz` 0.4.1に依存する（fletcher 0.5.8が使う0.3.4、cetz直接利用の0.5.3とは別の、3本目のcetzの版。ZIPへの同梱は14章）。
10. **Vega-Lite・Vega**（JSONの仕様で描くグラフ・チャート、[#211](https://github.com/tokudiro/text-compositor/issues/211)）: Mermaidの`xychart-beta`は、棒グラフと折れ線グラフだけで、対数軸・散布図・ヒストグラム・ファセット分割（同じ軸で複数のグラフを並べる）を描けない。この空白を、Vega-Liteで埋める。
   * **判断の経緯**: 判断軸は、「対応の有無」ではなく、「Mermaidの組み込みチャートより、明確に勝る場面があるか」に置いた（#211のコメント）。試作で、ファセット3分割・対数軸・日本語ラベルの図を、実際に描画して確認した。記述量は、Mermaidの`pie`などより多いため、単純な図は、Mermaidのままでよい。
   * **描画方式**: 新しい外部ツールは持たず、Mermaidと同じヘッドレスブラウザ（システムのChrome/Edge。`mermaid.py`の`MermaidBrowser`）に、別のタブとして`vega.min.js`と`vega-lite.min.js`を読み込ませ、`vegaLite.compile`（Vega-Liteのみ）→`vega.View`→`toSVG()`でSVGにする（実測: JS読み込み0.5秒、初回の描画0.07秒、2回目以降0.016秒）。Node.jsやvega-cliは要らない。ブラウザの起動は、Mermaidと共有する（`plugins.mermaid_auto_download`も共通）。
   * **ライセンス・サイズ**: Vega・Vega-Liteとも、BSD-3-Clause。`vega.min.js`が約521KB、`vega-lite.min.js`が約258KB（合わせて約779KB。`mermaid.min.js`は約5.5MB）。`deps.py`が、バージョン（vega 6.4.0・vega-lite 6.4.3）とSHA256を固定して取得し、ユーザーキャッシュに置く。`.github/scripts/check-pins.py`の対象にも加えた。
   * **Vega本体も対応する**: Vega-LiteはVegaへコンパイルされるため、`vega.min.js`だけで、Vega本体の仕様も描ける。追加のJS・依存・ライセンスの負担はなく、フェンスが`vega`と`vega-lite`の2つになるだけ。Vega-Liteで表現できない図（力学レイアウト・ワードクラウドなど）の逃げ道になる。第一選択は、記述量の少ないVega-Lite。
   * **外部リソースの参照は、Fail-fastで禁止する**: Vega・Vega-Liteの既定のloaderは、`data.url`で、実際にネットワーク要求を送る（実測）。しかも、失敗しても例外にならず、空のチャートが返る。外部画像を既定でブロックする方針（[#238](https://github.com/tokudiro/text-compositor/issues/238)）と衝突するため、次の二重の防御にした。(1) 描画の前に、仕様の中の`url`キーを再帰的に探して、エラーにする（`vega_render.parse_spec`。`image`マークの`url`も、同じキー名で止まる。`values`・`datasets`の中の行は、原稿のデータのため、対象外）。(2) ブラウザ側は、loaderをすべて拒否するものに差し替え、ロガーで集めたエラーを例外にする（`RENDER_SCRIPT`）。1つ目をすり抜けた経路があっても、ネットワークへは出ず、エラーで止まる。
   * **外部データファイル（CSV・TSV・JSON）の参照**（[#350](https://github.com/tokudiro/text-compositor/issues/350)）: データ定義（`data`キーの下）の`url`を、ローカルのファイルに限って許す。案は2つ（(a)標準の`data.url`のまま、ローカルに限る。(b)専用のフェンス）あり、(a)にした。Vega-Liteの標準の書き方のまま使え、他のツールで作った仕様も流用できるため。
   * **ブラウザには、ファイルを読ませない**: ワーカー（Python）が、ファイルを読み、中身の文字列を`data.values`へ、形式を`data.format.type`へ入れてから、ブラウザ（またはViewer）へ渡す（`vega_render.inline_data_files`）。Vega・Vega-Liteは、文字列の`values`を、`format`に従って自分で解釈する（CSV・TSV・JSON。`format.property`つきも。数値・日付の型の判定も、そのまま働く。実測した）。そのため、上の二重の防御（`url`の検査と、loaderの全拒否）は、緩めない。Viewerも、埋め込み済みの仕様が、これまでと同じ経路で渡るため、変更が要らない。
   * **読める範囲**: プロジェクトのルート（`base_dir`。configのあるフォルダ。単体のMarkdownやViewerでは、原稿のフォルダ）の中の、`.csv`・`.tsv`・`.json`だけ。相対パスは、原稿の場所が基準（画像と同じ）。`realpath`で確かめ、ルートの外へ出るもの（`../`・シンボリックリンク）、絶対パス、URL、他の拡張子、10 MB超、UTF-8でないもの、存在しないものは、原稿の行つきのエラーにする。画像の参照には、ルートの外を止める処理がない。データは、複数の書き手が、原稿の外のファイルを、図へ取り込めないように、より厳しくした。
   * **キャッシュと更新の検知**: 読んだファイルの内容のハッシュを、図のキャッシュキーに含める（データを変えたら、描き直す）。`url`を使わない図のキーは、変えない（既存のキャッシュを、無効にしない）。HTML出力は、読んだファイルを`dependencies`に加える（無いファイルも入れ、あとから作られたときに、更新できるようにする。画像と同じ）。PDFの`--if-changed`・`--watch`は、`project_dir`配下のファイルを見るため、データファイルの変更も、検知する（実測した）。
   * **`data`の外の`url`は、今までどおりエラー**: `image`マークなどの`url`は、置き換えの対象にしない。
   * **diffの見やすさ**: 実際に書いて、`git diff`で確かめた。データを1行1件、それ以外を1キー1行で書けば、タイトル変更・エンコーディング追加・データ値の変更は、それぞれ、変更した行だけが差分になる（Mermaidの`xychart`は、数値の配列が1行のため、値を1つ変えると、系列全体が差分に出る）。末尾の要素を足すと、直前の行が、末尾カンマの分だけ差分に巻き込まれる（1行の影響）。データの1件を5行に展開すると、差分が読みにくくなる。
   * **Obunzu（Viewer）は、ElectronのChromiumで描画する**（[#351](https://github.com/tokudiro/text-compositor/issues/351)）: Viewerは、Pythonのブラウザ（playwright）を持たず、Mermaidの描画をElectronに任せている（[#207](https://github.com/tokudiro/text-compositor/issues/207)）。Vegaも、同じ仕組みにした（下の「Vega・Vega-Liteの描画を、呼び出し元に任せる」）。`vega.min.js`・`vega-lite.min.js`（合わせて約0.7 MB）は、ZIPの`vega/`に同梱するため、追加の取得はない。
   * **`width`・`height`・`trim`**: 図の大きさは、仕様の`width`・`height`で決まる。フェンスの`{width=...}`・`{height=...}`も使える。`{trim=...}`は、mermaid・plantuml・d2・structurizrにだけ効くため、Vega・Vega-Liteでは無視される。
   * **実装**: `renderer_diagrams.py`の`_render_vega`（PDF）・`_vega_svg_path`（PDF・HTML共通。キャッシュキーは、vega・vega-liteのSHA256から作る）。レイアウトブロック（`::: layout-right`等）・`plugins.vega: false`（素のコード表示）は、他の図と同じ扱い。

11. **finite**（Typstのパッケージで描く、有限オートマトン、[#292](https://github.com/tokudiro/text-compositor/issues/292)）: 受理状態の二重丸・開始状態の矢印・添字など、オートマトン理論の標準の記法が、Mermaid・PlantUMLの状態遷移図では再現できないため、専用の記法として採用した（一般の状態遷移図は、Mermaid・PlantUMLのほうが、配置が読みやすい。実機比較の記録は、#292のissueコメント）。**（実装済み）** CeTZ・Fletcher・timelineyと同じ枠組み（`cetz_render.py`。`eval`への文字列渡しと、8章の制限）で描く。
   * **記法**: ```` ```finite ````フェンスの中身を、`automaton(...)`の引数として書く（遷移表の辞書と、`initial:`・`final:`など）。スコープには、`automaton`・`layout`（`layout.circular`など。Typstの`layout`関数は、この`eval`の中でだけ隠れる）・`finite`（モジュール）がある。
   * **`measure()`が使える**: timelineyと違い、CeTZ・Fletcherと同じ、`measure()`+`scale()`による自動縮小と、`{width= height=}`の指定が動く（PDFで、指定なし・幅の割合・幅の長さ・高さの4通りを、実機で確認した）。
   * **依存する`cetz`の版が、他のkindと別**: finite 0.5.1は、内部で、`cetz` 0.4.2・`diagraph-layout` 0.0.1・`t4t` 0.4.3・`oxifmt` 1.0.0に依存する（4本目のcetzの版。ZIPへの同梱は、`doc/viewer-distribution.md`）。
   * **ライセンス**: finite・diagraph-layout・t4tは、MIT。cetz 0.4.2は、LGPL-3.0以降で、CeTZ（上）と同じ扱い。
   * **既知の制限**: 状態・遷移が増えると、遷移のラベルが、重なる場合がある（日本語の5状態の例で確認した）。配置は、`layout:`の引数で変えられるが、図によって、向き不向きがある。開始状態の矢印の文字は、英語の「Start」である。

12. **WaveDrom**（JSONの仕様で描く、デジタルのタイミング図とレジスタ図、[#299](https://github.com/tokudiro/text-compositor/issues/299)）: Mermaid・PlantUML・D2のうち、PlantUMLだけがタイミング図を描ける。WaveDromは、Markdown Preview Enhancedが標準で対応している実績があり、採用した。
   * **描画方式**: Vega（上の10）と同じ型。Mermaid・Vegaと同じヘッドレスブラウザに、別のタブとして`wavedrom.min.js`とスキン`default.js`を読み込ませ、`WaveDrom.RenderWaveForm`を呼ぶ（`mermaid.py`の`ensure_wavedrom_page`）。Node.jsは、要らない（npm版は、Node.js単体でも、ブラウザなしでSVGにできることを確認済み）。
   * **ライセンス・サイズ**: WaveDrom本体と依存（onml・json5・tspan・logidrom・bit-field）は、すべてMIT。`wavedrom.min.js`が約55KB、スキンが約43KB。`deps.py`が、バージョン（3.8.0）とSHA256を固定して取得し、検証する（`check-pins.py`の監視対象）。
   * **仕様は、厳密なJSONだけ**: WaveDrom本家は、入力を`eval`で読む。ここでは、Pythonで`json.loads`し、ブラウザには、値（dict）だけを渡す。原稿の文字列を、ブラウザの中で、コードとして実行しない。`signal`・`reg`のどちらも無い仕様は、描く前に止める（WaveDromは、描けない入力でも、例外にせず、空の図を返すため）。
   * **`reg`も使える**: WaveDrom 3.xに、bit-fieldが同梱されており、`reg`でレジスタ図（ビットフィールド図）も描ける。
   * **Obunzu（Viewer）は、ElectronのChromiumで描画する**（[#392](https://github.com/tokudiro/text-compositor/issues/392)）: Vegaの#351と同じ仕組み。`render_wavedrom`イベントで、ワーカーが、検査済みの仕様と、描画スクリプト（`wavedrom_render.RENDER_SCRIPT`）を渡し、`WaveDromHost`（`viewer/src/wavedrom-host.js`）が、非表示のウィンドウで実行する。`default.js`（スキン）と`wavedrom.min.js`（合わせて約98KB）は、ZIPの`wavedrom/`に同梱し、環境変数`TEXT_COMPOSITOR_WAVEDROM_JS_DIR`で、ワーカーに教える。
   * **実装**: `renderer_diagrams.py`の`_render_wavedrom`（PDF）・`_wavedrom_svg_path`（PDF・HTML共通。キャッシュキーは、本体・スキンのSHA256から作る）。レイアウトブロック（`::: layout-right`など）の中でも使える。テストは、`tests/test_wavedrom_render.py`。

13. **Bytefield**（Bytefield-svgで描く、プロトコルのパケット構造などのビット/バイトフィールド図、[#300](https://github.com/tokudiro/text-compositor/issues/300)）: WaveDromの`reg`は、レジスタ図向けで、パケットの図（32ビット幅の行を重ね、オフセット・列番号・ギャップを添える）には、合わせにくい。Bytefield-svgは、その用途に向く。
   * **描画方式**: WaveDrom（上の12）と同じ型。Mermaid・Vega・WaveDromと同じヘッドレスブラウザに、別のタブとして`lib.js`（約1.1MB。ClojureScriptをコンパイルした、単一のUMD）を読み込ませ、`window.returnExports(source)`を呼ぶ（`mermaid.py`の`ensure_bytefield_page`）。Node.jsは、要らない。
   * **入力は、Clojureの記述**: JSONではなく、SCIのインタプリタが評価するDSLのため、Pythonでは、構文を検査しない。構文・仕様の誤りは、Bytefield-svgが、行・桁つきのメッセージで、例外にする（`bytefield_render.RENDER_SCRIPT`が、`message`を取り出す）。空の入力だけは、空の図になるため、描く前に止める。
   * **記述が、ブラウザやネットワークに触れない**: インタプリタが、`js/`の記号を解決しない（実測: `Could not resolve symbol: js/fetch`）。`tests/test_bytefield_render.py`の`test_javascript_interop_is_not_available_to_the_source`が、確かめる。
   * **ライセンス（EPL-2.0）**: 弱いコピーレフト（ファイル単位）。`lib.js`を、改変せずに、別のファイルとして使うため、このツールのMITには及ばない。pip（PyPI）の配布物には含めず、実行時に取得する（SHA256を固定）。**Obunzuの配布物（ZIP）には、同梱する**。EPL-2.0が、再配布に求める、(1)ライセンス全文（`licenses/Bytefield-svg-LICENSE.txt`）と、(2)ソースの入手先（`THIRD-PARTY-NOTICES.md`の「Bytefield-svg (EPL-2.0)」。GitHubのタグとnpmパッケージ）を、添える。`lib.js`を改変した場合は、改変部分のソースを、EPL-2.0で公開する義務が生じるため、改変しない。`viewer/scripts/check-dist.js`が、全文と入手先の同梱を確かめる。
   * **Obunzu（Viewer）は、ElectronのChromiumで描画する**: WaveDromの#392と同じ仕組み。`render_bytefield`イベントで、ワーカーが、記述と、描画スクリプトを渡し、`BytefieldHost`（`viewer/src/bytefield-host.js`）が、非表示のウィンドウで実行する。`lib.js`は、ZIPの`bytefield/`に同梱し、環境変数`TEXT_COMPOSITOR_BYTEFIELD_JS_DIR`で、ワーカーに教える。
   * **実装**: `renderer_diagrams.py`の`_render_bytefield`（PDF）・`_bytefield_svg_path`（PDF・HTML共通。キャッシュキーは、`lib.js`のSHA256から作る）。レイアウトブロックの中でも使える。テストは、`tests/test_bytefield_render.py`。
14. **フローチャート（`flowchart`）**（JIS X 0121に準じた独自の記法、[#536](https://github.com/tokudiro/text-compositor/issues/536)。親は[#474](https://github.com/tokudiro/text-compositor/issues/474)）: Mermaidの`flowchart`を置き換えるのではなく、JIS X 0121（ISO 5807と対応）の図記号（ループ端・書類など）を書ける、字下げ型の記法を、自作の変換器で描く。**（実装済み）** 記法・図記号・規格との照合の結果は`doc/flowchart-notation.md`、使い方は使い方ガイドの30章にある。Mermaidのフローチャートは、従来どおり`mermaid`フェンスで書き、ブラウザ版のMermaidが描く（この記法とは、別の図種）。
   * **記法**: 1行に図記号を1つ書く。キーワードは英語の小文字だけで、`start`・`end`・`terminal`（端子）、`process`（処理。キーワードのない行も処理）、`judge`（判断）、`data`（データ）、`sub`（定義済み処理）、`prep`（準備）、`doc`（書類）、`loop`〜`endloop`（ループ端の対）。分岐は、`judge`の下に、1段深く字下げした`ラベル:`の行で書き、全部の分岐は、次の行で合流する。処理の文が、たまたまキーワードで始まるときは、`process`を付けるか、`"`でくくる。字下げは半角の空白だけ（タブは誤り）。
   * **ループ端は規格どおり**（JIS X 0121 8.2.2(6)）: 始端と終端は同じ名前をもち（`loop 名前: 条件`。終端は`endloop`が引き継ぐ）、終了条件は、始端か終端の、どちらか一方にだけ書く（`endloop: 条件`）。戻る矢印は描かない。入れ子の名前は、外側と重ねない。
   * **登録簿**（`plugins/flowchart.py`）: バックエンドは自作の変換器（`native`）の1つで、出力は`svg`。ほかの描き手がないため、従来のブラウザ版へ戻す分岐（フォールバック）はない。フェンスは`flowchart`、章ファイルは`.flow`、`plugins.flowchart`（既定`true`）で無効にでき、無効なら素のコード表示にする。
   * **処理の流れ**: `flowchart_notation.py`が字下げとキーワードを読み（誤りは`FlowchartError`。原稿の行つき）、`flowchart_render.py`が、記号の大きさをTypstで測り、`diagraph-layout`（Graphviz `dot`）で位置を求め、自作のSVGで描く。`flowchart_ortho.py`が、線を水平と垂直だけで引き直す。位置だけを`dot`に任せるのは、`dot`が、線を曲線で返し、記号の形を知らないため。
   * **線の引き方**（JIS X 0121 9.2.1）: 判断の出口は、行き先が左右の頂点の外にあれば、その頂点から水平に出て、行き先の真上から垂直に入る。内側にあれば、下の頂点から出す。次の記号に入る線が2本以上のときは、その少し上で水平にまとめ、1本にして入れ、矢じりは1つだけ付ける。前後の記号が一本道でつながるときは、中心を横にそろえる（動かした先で、ほかの記号にぶつかる、または図の外に出るときは、そのまま）。Mermaidの試作の図は、`dot`の曲線のまま。
   * **PDFとHTML**: PDFもHTML出力も、同じSVGと同じキャッシュを使い、画像として埋め込む（登録簿の`pikchr`と同じ経路）。図の中の文字は、PDFの文字として残る。構文エラーは、PDFもHTMLも、フェンスの開始行＋N−1の、原稿の行つきで示す。
   * **キャッシュ**: キーには、変換器の版（`FLOWCHART_VERSION`。見た目を変えたら上げる）・`diagraph-layout`・Typst・フォントの版を含める。
   * **`typst`が要る**: 記号の大きさの計測と配置に、Typstを使う。Obunzuは、同梱の`typst`と、Typstのパッケージ`diagraph-layout 0.0.1`（`finite`の依存として、すでに同梱）で描くため、ネットワークも、ブラウザも、要らない。`.flow`は、Obunzuの単体のファイルとして開ける。
   * **見送り**: ラベルへ飛ぶ書き方（`goto`型）、向きの指定、サブグラフ、スイムレーン、色・線の個別の装飾、規格にある、ほかの記号（手作業・手操作入力・表示・結合子など）。大きさの比率（角を落とす大きさ、波の高さ）は、規格に寸法の規定がなく、図に合わせた近似。
15. **SysML v2（`sysml`）**（[#665](https://github.com/tokudiro/text-compositor/issues/665)。構想は[#656](https://github.com/tokudiro/text-compositor/issues/656)）: OpenSysML（v0.13.0固定）の`sysml`コマンドで、フェンスのモデルのビューをD2にし、D2 CLIでSVGにする。**（第1段階を実装済み）** 既定は無効（`plugins.sysml`）。モデルは一時フォルダに書いて読ませる（原稿の隣のモデルが、自動で読み込まれないようにするため）。ビューは1フェンスに1つ。終了コードが0以外、または`error[...]`の診断が出たら停止する。キャッシュの鍵には、モデル・`sysml`の版・出力形式・D2の版を含める。外部のモデルは、`inputs.sysml_model`で指し、フェンスの属性`view`でビューを選ぶ（[#670](https://github.com/tokudiro/text-compositor/issues/670)。プロジェクトの外は読まず、順はパス順に固定し、中身のハッシュをキャッシュの鍵に含める）。図の向きは、属性`direction`で指定できる。出力形式は、今はD2だけで、将来は設定で切り替えられるようにする。`sysml`は再配布せず、実行時に取得する（SHA256を固定）。

## 12. ビルド成果物と一時ファイル
* 中間 Typst ファイルは `project_dir` 直下の `.text-compositor/temp_build.typ` に生成する（Mermaidのキャッシュも同じ `.text-compositor/cache/` 配下）。テンプレートは同じ `.text-compositor/_template.typ` へコピーしてから参照する（5章・8章のサンドボックス要件）。共通の補助関数`templates/_common.typ`も、テンプレートの隣（`.text-compositor/_common.typ`）へコピーする（6章、[#63](https://github.com/tokudiro/text-compositor/issues/63)）。画像はコピーせず、`--root` 起点のルート絶対パス（`/...`）で参照して解決する。
* ビルド成功後、`temp_build.typ`・`_template.typ`・`_common.typ` は使い捨ての中間ファイルとして削除する。`cache/`（Mermaid等の描画結果）は次回以降のビルドで再利用するため削除しない。ビルド失敗時はデバッグに使えるよう `temp_build.typ` 等を残したまま終了する（[#20](https://github.com/tokudiro/text-compositor/issues/20)）。`.gitignore` への追加を推奨する。
* これらの生成物は`--clean`（出力PDF・中間ファイル）と`--clean-cache`（加えて`cache/`）で削除できる（4章、[#151](https://github.com/tokudiro/text-compositor/issues/151)）。
* 出力 PDF が既に開かれている等で書き込めない場合は、部分的な破損ファイルを残さず明確なエラーで終了する。
* **行番号マッピング**（[#27](https://github.com/tokudiro/text-compositor/issues/27)）: `document.diagnostics.line_mapping: "block"`（既定）のとき、Typstのコンパイルエラーが「Markdownの何行目に起因するか」をエラーメッセージに付記する。**（実装済み）**
  * **実装**: `TypstRenderer.render_tokens`がトップレベルのブロック（見出し・段落・引用・リスト全体・テーブル全体・hr・fence。リストの中は対象外）を出力する直前に、`// @srcmap {mdファイル}:{md行番号}`という行コメントを生成コードへ挿し込む（`_emit_srcmap`）。front-matter除去処理が既に「行数がずれないよう空行を残す」設計（7章）になっているため、`markdown-it-py`のトークンが持つ`t.map[0]`はそのまま元ファイルの行番号として使える。
  * 全チャプター結合後、`_compile_and_cleanup`が`temp_build.typ`書き出し前にこの目印行を1回スキャンし、`[(typstコード上の行番号, mdファイル, md行番号), ...]`という対応表（`_build_srcmap`）を作る。`typst_lib.TypstError`を捕捉した際、位置情報を含む`e.diagnostic`（`codespan_reporting`が整形する`┌─ temp_build.typ:12:5`形式の文字列。`str(e)`が返す`e.message`には位置情報が無く、実機確認で判明した）から`temp_build.typ:行:列`を対応表で逆引きし、`[Hint] temp_build.typ:N corresponds to around {mdファイル}:{md行}`という行を追記する（`_annotate_typst_error`）。
  * `"off"`を指定すると目印行を挿し込まず、従来どおりTypst側の生の行番号のみになる。リスト項目・テーブル行単位まで踏み込む`"fine"`は将来課題（Typstのリスト継続判定はリスト項目の物理的な列位置で決まり行コメントはトリビアとして無視される、という設計調査は済んでいる。ただし、実機検証はまだのため）。
  * **テスト**: `tests/test_line_mapping.py`（pytest。`pip install -r requirements-dev.txt`後に`pytest tests/`で実行）に、`_resolve_line_mapping`/`_build_srcmap`/`_resolve_srcmap`/`_annotate_typst_error`の単体テストと、`TypstRenderer.render()`が実際にマーカーを挿し込む統合テストを用意している。CIでは、`.github/workflows/test.yml`が`pytest tests/`を実行する（テスト対象を変更したpush・PRのみ）。

## 13. FAQ（よくある疑問）

**Q. Typstコンパイラを直接使えばよいのでは？**

A. 両者はレイヤーが異なるため比較の対象にならない。Typstはタイプセッティングエンジンであり、text-compositorはそのTypstに依存する側のツールである。原稿をMarkdownで書けること、複数ファイルを`config.yaml`駆動で1冊に合成できること、書き手にレイアウトの決定権を渡さないことの3点が、Typst単体には無い価値である。詳細は[doc/diff-ja.md](diff-ja.md)「Typst自体との違い」を参照。

**Q. AIにMarkdownとTypst構文の両方を書かせて、以後はMarkdownだけ更新すればよいのでは？　それならこのツールは要らないのでは？**

A. 要らなくなるのではなく、このツールが解決している2つの問題がそのまま再発する。

* **非決定性**: markdown-it-pyによる変換は決定論的処理であり、同じMarkdownからは常に同じTypstコードが生成される（1章）。AIにTypstを書かせる（生成させる）と、同じMarkdownでも実行のたびに出力が変わり得る。レイアウトが実行のたびにブレる文書は、レビューをやり直すコストが際限なく発生する。
* **AIへのデザイン権限**: 「Markdownだけ更新する」運用にしても、そのMarkdownをTypstへ反映する処理自体をAIにやらせる限り、AIはレイアウト生成の立場から抜けられない。設計の核心は、レイアウトの決定権を「人間が書き・レビューするテンプレート」側に固定し、AIを内容執筆だけに限定することにある（1章「書き手からのデザイン権限の剥奪」）。

加えて、ビルドのたびにAI API呼び出しが必要になる点は、2章の「外部APIへの通信によるコンテンツ生成は一切行わない」という絶対要件に単純に反する。markdown-it-pyによる決定論的な変換は、実装上の都合による妥協ではなく、このツールの存在意義そのものである。

**Q. 見積書・請求書・申請書のような帳票（フォーム）にも使えるか？**

A. 対象外である。技術的な難しさが理由ではない。帳票は宛先欄・金額欄・印鑑欄のような固定位置の記入欄が主構造であり、「文章が連続して流れる」通常の文書とは構造が異なる。より本質的な理由は目的（1章）とのズレにある。帳票はデータをフィールドへ流し込む対象であり、AIと人間が協業して「書く」対象ではない。このツールの核心はテキスト（Model）とレイアウト（View）の分離にあり、帳票対応まで範囲を広げると、この核心が薄まる。

## 14. Python APIと常駐ワーカー

GUI版Viewer（[#165](https://github.com/tokudiro/text-compositor/issues/165)）から、単一のMarkdownを繰り返しPDFにするための、Pythonの公開APIと常駐ワーカーである（[#167](https://github.com/tokudiro/text-compositor/issues/167)）。連携方式は、GUIがPythonを常駐サブプロセスとして起動し、標準入出力のJSON行で依頼する（[#166](https://github.com/tokudiro/text-compositor/issues/166)、`doc/gui-viewer-design.md`）。

### 公開API（`text_compositor.api`）

```python
from text_compositor import Session, build_markdown, BuildResult, Diagnostic

with Session() as session:                      # 常駐する間、使い回す
    result = session.build("doc.md", "out/doc.pdf")
    if result.ok:
        print(result.pdf_path)
    for d in result.diagnostics:                # 警告・エラー・ヒント・情報
        print(d.severity, d.message, d.file, d.line)

result = build_markdown("doc.md", "out/doc.pdf")   # 1回だけなら
```

`import text_compositor`自体は軽く、`Session`等は、使うまで読み込まない（`markdown-it`や`typst`を、ここでは読み込まない）。

* **`Session.build(markdown_path, output_pdf=None, *, template="template", plugins=None, document=None, variables=None, config=None, lint=None, keep_temp=False, lang=None) -> BuildResult`**:
  * **設定は既定値で動く**: 単一のMarkdownを1章とするconfigを、メモリ上で組み立てる。`template`は同梱テンプレートの名前（`template`・`slide`・`paper`）か、Markdownの隣からの`.typ`ファイルのパス。`plugins`（例: `{"mermaid": False}`）・`document`（例: `{"toc": True}`）・`variables`は、config.yamlの同名の設定と同じ形式で上書きする。`config`は、config全体への上書きで、最後に重ねる（上級者向け）。
  * **既定の`document`**: `title`はファイル名（拡張子なし）、`subtitle`・`author`・`date`は空、`toc`は`false`、`cover`は **`markdown`** （テンプレートの表紙を出さず、Markdownの先頭のH1もそのまま出す）。CLIの既定の`cover: none`は、先頭のタイトルを落とすため、プレビューには向かない。
  * **出力先**: `output_pdf`を指定する。省略時は、原稿の隣の`.text-compositor/preview.pdf`。
  * **副作用**: 原稿の隣に、作業用の`.text-compositor/`（図表のキャッシュ・中間ファイル）を作る。`outputs/`は作らない。成功すると、中間ファイル（`temp_build.typ`・`_template.typ`・`_common.typ`）は削除される。
  * **標準出力へは何も書かない**: ビルド中の標準出力への書き込みは、標準エラーへ回す。診断は、`BuildResult.diagnostics`で返す。
  * **失敗しても例外は出さない**: `ok=False`の結果を返す。想定外の例外も、エラーの診断（`detail`にトレースバック）にして返す。`sys.exit()`で止まる既存の処理は、この中で捕まえる。
  * **PDFの書き出し**: 同じディレクトリの一時ファイルへ書いてから、置き換える（原子的）。読む側が、書きかけのPDFを見ない。失敗したビルドは、既存のPDFを壊さない。**Windowsでは、開いたままのPDFへは置き換えられない**（0.1秒間隔で10回再試行してから、エラーにする）。読む側は、PDFを全体を読んで閉じるか、ビルドごとに別の出力先を指定する。
* **`BuildResult`**: `ok`（成否）・`pdf_path`（成功時のPDFの絶対パス）・`diagnostics`（出た順の診断）・`timings_ms`（`total`・`render`・`compile`。`render`はMarkdown→Typstコード（図表の描画を含む）、`compile`はTypstコンパイル・PDFの書き出し・中間ファイルの削除。失敗した段階以降は入らない）。`errors`・`warnings`・`to_dict()`（JSONにできる辞書）を持つ。
* **`Diagnostic`**: `severity`（`error`・`warning`・`hint`・`info`）・`message`（要約）・`file`・`line`（元のMarkdownの位置。**分かる場合だけ**入る）・`detail`（Typstが整形したコンパイルエラー全文など、長い補足）。
* **`Session`**: スレッドセーフだが、ビルドは1つずつ直列に実行する。`close()`（または`with`）で、使い回している資源を片付ける。閉じた後の`build()`は、エラーを返す。

### 診断の構造化

* **図の描画の失敗の診断**（[#202](https://github.com/tokudiro/text-compositor/issues/202)）: Mermaid・PlantUML・D2の描画に失敗したとき、`message`は短い要約（`mermaidの図を描画できませんでした`、英語では`mermaid diagram failed to render`など。[#722](https://github.com/tokudiro/text-compositor/issues/722)）、ツールの出力は`detail`、位置は`file`・`line`（HTML出力では、原稿でのフェンスの行）で返す。Mermaidの出力からは、ブラウザ内部のスタック（`    at ...`の行）を省く。CLIの表示は、`[Error] mermaidの描画に失敗しました（<原稿>）:`（英語では、従来どおりの`[Error] mermaid rendering failed for <原稿>:`）と、ツールの出力である（`cli_text`）。
* **診断の受け皿**（`text_compositor.diagnostics`）: `build.py`の`[Error]`・`[Warning]`・`[Hint]`の出力は、`_error()`・`_warn()`・`_hint()`を通す。`collect()`の外（CLI）では、従来どおり標準出力へ`[Error] ...`の形式で出す（**CLIの出力は変わらない**。全ページ画像の一致で確認した）。中（Python API）では、標準出力へは出さず、`Diagnostic`として集める。`contextvars`で持つため、スレッドをまたいでも混ざらない。
* **`file`・`line`が入る場合**: (1)Typstのコンパイルエラーと警告: `temp_build.typ`の行を、#27のsrcmapで元のMarkdownの位置へ逆引きする（最初の位置を`file`・`line`にし、整形済みの全文を`detail`に入れる）。(2)レンダラーが出す、原稿に紐づく警告とエラー: `file`は処理中の原稿。`line`は、トークンの行、またはインライン要素（HTML等）では、直近のブロックの開始行（近似）。(3)それ以外（環境の不備等）: どちらもNone。
* **CLIの警告の位置**: 上記の近似を取り入れたため、インラインHTMLの警告の位置表示が、`:?`から、直近のブロックの行番号に変わった（唯一のCLI出力の変更。原稿の位置が分かる場合だけ）。
* **`info`**: `[Info]`の出力（図表の描画の開始等）も、`info`として集める。`-q`の影響は受けない（呼び出し側が重大度で絞る）。`[Verbose]`と`[Success]`は、CLI専用で、集めない。

### 使い回す状態（常駐）

`Session`は、呼び出しをまたいで、次の2つを使い回す。

* **Mermaid用のヘッドレスブラウザ**（`mermaid.MermaidBrowser`）: CLIは、ビルドごとに起動・終了するため、図1つあたり約1.3秒かかる。使い回すと、2回目以降は約18 msになる。使い回している間にブラウザが落ちた（ページが閉じた・接続が切れた）場合は、片付けてから、起動し直す。ビルドが途中で失敗して、起動が中途半端に残った場合も、ビルドの直後に片付ける。`Session.close()`で、ブラウザのプロセスが終了する（ゾンビを残さない。実機のテストで確認した）。`TypstRenderer`は、外から`mermaid_browser=`を渡されない限り、自分で持ち、ビルドの終わりに片付ける（CLIの従来の動作）。
* **`typst.Compiler`**: (コンパイル対象, `--root`, フォント)ごとに作り、使い回す。内容を書き換えても、更新は反映される（テストで、画像を同じパスで差し替えた場合も含めて確認した）。

**効果**（`benchmarks/api_latency.py`、Windows 11、2回目以降の平均。値は、実行のたびに、10〜30%程度ばらつく）:

| シナリオ | `Session`（常駐） | 参考: CLIの`_build_one`（#166の計測） |
| --- | --- | --- |
| 最小 | 43 ms | 31 ms |
| 標準（5節・表・dot図） | 43〜66 ms | 35 ms |
| 大きな文書（約30ページ） | 87 ms | 62 ms |
| Mermaid・図を毎回変更 | **71 ms**（初回は約1.9秒） | 1,815 ms |

* **Mermaidの常駐化は、大きく効く**（1.8秒 → 71 ms）。
* **通常の文書は、CLIより数十ms遅い**: 常駐APIは、`typst.Compiler`を使い回すが、その効果は、単体の計測（23 msから7 ms）より小さかった。中間ファイル（`_template.typ`・`_common.typ`）を毎回作り直す流れでの、コンパイルの実測は、使い回しで約34 msから約11〜20 msだった（ばらつきが大きい）。それ以上に、次のものが上乗せされる: 診断の集約、PDFの原子的な書き出し（一時ファイルへ書いてから置き換え）、Typstの警告の取得（`compile_with_warnings`）。**標準的な文書で50 ms以内という目標は、達成していない**（平均43〜66 ms）。数十msの差は、GUI側のデバウンス（100 ms程度）に比べて小さいため、現時点では、追加の最適化はしない。
* **`render`の内訳**: `_build_project`の開始から、コンパイルの直前まで。Markdown→Typstコードの変換のほか、テンプレートのコピー・`TypstRenderer`の生成（正規表現の準備等）を含む。

### GitHub向けの書き出し（#704）

* **`Session.export_github(path, output=None) -> ExportResult`**: `.md`・`.markdown`の`sysml`フェンスを`mermaid`に置き換えた（`.sysml`は、ビューごとの`mermaid`を並べた）Markdownを書き出す。`ExportResult`は、`ok`・`output_path`・`diagnostics`。出力先の既定は、原稿と同じフォルダの`名前.github.md`。原稿への上書きは、エラー。図にできないものが1つでもあれば、何も書かない。
* **変換**: `sysml`フェンスの行だけを置き換える（字下げ・引用・箇条書きの中も保つ）。`view="…"`は、隣の設定ファイルの`inputs.sysml_model`を読む。Mermaidには、`look: classic`を足す。`variables`の展開は、しない。
* **CLI**: `text-compositor FILE --github [-o 出力先]`。`-t`・`--keep-temp`は、併用できない。
* **常駐ワーカー**: メソッド`export_github`（`params`は、`path`（必須）・`output`）。応答は、`{"id", "ok", "output", "diagnostics"}`。

### 常駐ワーカー（`python -m text_compositor.worker`）

標準入力へ、1行に1つのJSONオブジェクトを書く。標準出力へ、1行に1つのJSONオブジェクトが返る（UTF-8）。依頼は、1つずつ順に処理する。

* **起動時のイベント**: `{"event": "ready", "protocol": 1, "version": "0.4.10"}`。
* **依頼**: `{"id": <任意。応答に返る>, "method": <名前>, "params": {...}}`。
  * `build`: `params`は、`path`（必須）・`output`・`template`・`plugins`・`document`・`variables`・`config`・`keep_temp`・`lang`（`Session.build`と同じ意味）。`lang`は`ja`／`en`で、省略時はOSの言語（判定できなければ`ja`）。`render_html`・`export_github`も同じ。未知のキーは、プロトコルエラー。
  * `render_html`: MarkdownをHTMLにする（実験的、#161。前節）。`params`は、`path`（必須）・`output`・`plugins`・`variables`・`config`。
  * `list_chapters`: 設定ファイルの`chapters`を、ファイルの一覧にする（Viewerのサイドバー用、[#373](https://github.com/tokudiro/text-compositor/issues/373)）。`params`は、`path`（必須。設定ファイル）。応答は、`{"ok": true, "result": {"items": [...], "warnings": [...]}}`。`items`は、書いた順序の、`{"kind": "file", "name", "path"}`（`path`は絶対パス。基準は`inputs.dir`。未指定なら`inputs`）と、`{"kind": "section", "name", "children"}`（2階層まで）。`aggregate`の章は、`{"kind": "aggregate", "name", "path"}`（`name`は`title`、無ければフォルダ名。`path`はフォルダの絶対パス。基準は`inputs.dir`）で、書いた順序の位置に出す（[#478](https://github.com/tokudiro/text-compositor/issues/478)）。1つのファイルではなく、Obunzuは、表を出さない（PDFで確認する。方針は#478）ため、Viewerは、名前に「（表）」を付けた、薄い色の、押せない項目（`type: note`。ツールチップで案内。右クリックのメニューも無い）として、章の一覧に出す。章が、黙って消えて、抜けたように見えるのを、避けるため。新しい`kind`は、プロトコルのバージョンを変えない（古い呼び出し側は、知らない`kind`を読み飛ばす）。誤った章は、警告にして飛ばす。読めない設定（存在しない・構文の誤り・`chapters`が無い）は、`error.code`が`bad_config`。ビルドの解析（`sys.exit(1)`で終了する）は流用せず、`text_compositor/chapter_list.py`が、別に持つ（常駐のワーカーが、終了しないため）。章のファイルの中身は読まない（実測: 500章で約10 ms）。
  * `open`・`close_doc`・`watch`・`set_auto_reload`: 開いている文書の変更を検知して、自動で変換し直す（[#284](https://github.com/tokudiro/text-compositor/issues/284)）。設計は、[doc/viewer-engine-architecture.md](viewer-engine-architecture.md)の4章。
    * `open`: `params`は、`doc`（必須。呼び出し側が決める文書の識別子。Viewerではタブ）と、`render_html`と同じ`params`。応答も、`render_html`と同じ。`doc`ごとに、直近の`params`と参照ファイル（`dependencies`）を覚え、変換の前から、原稿と参照ファイルを監視する。同じパスの変換に失敗しても、原稿の監視は続ける。別のパスへの切り替えが失敗したときは、記憶と監視を、直前の成功した文書のままにする（呼び出し側が、直前の表示を残すため）。同じ`doc`の`open`が、変換中に重なったときは、最後の1件だけを処理し、古い依頼には`error.code`が`superseded`の応答を返す。
    * `close_doc`: `params`は、`doc`（必須）。その`doc`の記憶と監視を捨てる。応答は、`{"ok": true, "result": {}}`。無い`doc`でも、エラーにしない。
    * `watch`: `params`は、`name`（必須）と`files`（絶対パスの配列。名前の監視対象を置き換える。空配列で解除）。文書として変換しないファイル（プロジェクトの設定ファイル）の監視で、変更を検知すると`changed`イベントだけを出す。
    * `set_auto_reload`: `params`は、`value`（必須。真偽値）。ワーカー全体の自動更新のON/OFFで、既定はOFF。OFFの間は、イベントを出さず、基準も動かさない。ONに戻したとき、OFFの間の変更も検知する。
    * 監視は、0.5秒ごとに、更新時刻とサイズを比べ（CLIの`--watch`と同じ`_watch_snapshot`）、0.3秒変化が止まるのを待って確定する。原子的な保存（一時ファイルからの名前の付け替え）も、後から作られる参照先も、検知できる。原稿（`watch`では先頭のファイル）が、一時的に無いときは、現れるまで知らせない。
  * `ping`: 生存確認。`{"id": ..., "ok": true, "result": {"pong": true}}`。
  * `shutdown`: 応答の後、Mermaidのブラウザ等を片付けて、終了する（終了コード0）。標準入力が閉じられた場合も、同じく片付けて終了する。
* **変更のイベント**（応答を待たない、一方向の通知。`id`は無い。[#284](https://github.com/tokudiro/text-compositor/issues/284)）: 自動更新がONの間だけ出る。
  * `{"event": "rendered", "doc": ..., "path": ..., "ok": true|false, "html": ..., "diagnostics": [...], "timings_ms": {...}, "dependencies": [...]}`: `doc`の原稿または参照ファイルの変更を検知し、変換し直した結果。`open`の応答と同じ形。
  * `{"event": "changed", "name": ..., "paths": [...]}`: `watch`した対象の変更。変換はしない。
  * 依頼の処理が終わるまでは、イベントも出ない（依頼とイベントは、同じ列で、1つずつ処理される）。`close_doc`より前に始まった変換の`rendered`は、`close_doc`の応答より先に届き得るため、呼び出し側は、閉じた`doc`のイベントを無視する。
* **`build`の応答**: `{"id": ..., "ok": true|false, "pdf": "...", "diagnostics": [{"severity", "message", "file", "line", "detail"}, ...], "timings_ms": {...}}`。`ok`はビルドの成否で、**失敗（`ok: false`）でも、`error`キーは付かない**。
* **プロトコルエラー**（JSONでない・JSONオブジェクトでない・未知のメソッド・`path`の欠落・未知の`params`）: `{"id": ..., "ok": false, "error": {"code": "bad_json|bad_request|unknown_method|internal_error", "message": "..."}}`。**`error`キーがあれば、依頼は処理されていない**。ワーカーは、次の依頼を受け付ける。
* **通信路の保護**: 標準出力は、通信専用にする。起動時に、元の標準出力を複製して通信に使い、標準出力そのもの（fd 1）は、標準エラーへ付け替える。ビルド中にライブラリが`print`しても、外部プロセス（`playwright install`等）がfd 1へ書いても、通信路は壊れない（テストで確認した）。文字コードは、Windowsの既定（cp932等）に左右されないよう、UTF-8で読み書きする。
* **取り消し・並行実行**: プロトコル1にはない。最新の1件だけを依頼する（途中の依頼は、GUI側で捨てる）のは、GUI側の責務（#170）。

### HTML出力（実験的、[#161](https://github.com/tokudiro/text-compositor/issues/161)）

単一のMarkdownを、HTMLと図の画像にする。GUI版Viewerの表示の材料と、ドキュメントのWeb公開の土台にする。**実験的な機能**で、HTMLの構造（クラス名など）やAPIは、Viewer（#165）と公開の用途が固まるまで、変わる可能性がある。

```python
from text_compositor import Session, render_html

result = render_html("doc.md", "out/doc.html")          # 1回だけなら
with Session() as session:                              # 繰り返すなら（Mermaidのブラウザを使い回す）
    result = session.render_html("doc.md")
    print(result.ok, result.html_path)                  # 既定の出力先: 原稿の隣の .text-compositor/preview.html
```

* **`Session.render_html(markdown_path, output_html=None, *, plugins=None, variables=None, config=None, csv_header=True, cache_dir=None, lint=None, lang=None) -> HtmlResult`**: `plugins`・`variables`・`config`・`lint`は、`build`と同じ。`cache_dir`は、図のSVGのキャッシュのフォルダ（省略時は、原稿の隣の`.text-compositor/cache/`）。`output_html`とともに指定すると、**原稿のフォルダには、何も書かない**（Viewerが使う。[#258](https://github.com/tokudiro/text-compositor/issues/258)）。`template`・`document`・`keep_temp`は、意味がないため、無い。失敗しても例外は出さず、`ok=False`で返す。標準出力へは何も書かない。
* **`HtmlResult`**: `ok`・`html_path`（成功時のHTMLの絶対パス）・`diagnostics`・`timings_ms`（`total`・`render`）・`dependencies`（原稿が参照している、ローカルのファイル（画像など）の絶対パス。昇順。成功時のみ。存在しないファイルも含み、原稿自体は含まない。変更を検知して、自動で更新する側（Viewer、[#170](https://github.com/tokudiro/text-compositor/issues/170)）が使う）。`errors`・`warnings`・`to_dict()`を持つ（`to_dict()`は、`html_path`を`html`キーにする）。Typstを通す図（Graphviz・Pikchr・フローチャート・CeTZ・Fletcher・timeliney・finite）と数式を含まない文書は、Typstもフォントも使わないため、`build`より、初回が速い（含む文書は、初回に、Typstの準備（約40〜60 ms）が要る）。
* **対象のファイル**: `.md`・`.markdown`と、図の単体ファイル（`.mmd`・`.puml`・`.plantuml`・`.pu`・`.d2`・`.dot`・`.gv`・`.pikchr`・`.flow`・`.sysml`）。それ以外は、エラー。`.sysml`（[#700](https://github.com/tokudiro/text-compositor/issues/700)。`plugins.sysml: true`が必要。無効なら、ソースをコードブロックで見せる）は、ファイルが宣言するビューを、書かれた順にすべて描き、2つ以上なら、ビューの名前の見出しを付ける。ビューが無ければ、警告して、ソースを見せる。`import`先は、同じフォルダ（直下）の`.sysml`から読む。
* **出力**: 外部のCSS・JavaScriptを使わない、1ファイルで完結したHTML文書。`<title>`は、最初の見出し（無ければ、ファイル名）。HTMLは、一時ファイルへ書いてから置き換える。図・画像は、HTMLの置き場所からの相対URLで参照する（別のドライブなど、相対にできないときは、`file:`のURL）。図のSVGは、既定では、PDFと同じキャッシュ（`.text-compositor/cache/`）に置く。`cache_dir`を指定すると、そこに置く。
* **常駐ワーカー**: メソッド`render_html`（`params`は、`path`（必須）・`output`・`plugins`・`variables`・`config`・`csv_header`・`cache_dir`・`lint`。`output`と`cache_dir`は、文字列で、それ以外は`bad_request`。`lint`は、`{lintの名前: 真偽値}`で、誤りは`bad_request`）。応答は、`{"id", "ok", "html", "diagnostics", "timings_ms", "dependencies"}`。プロトコルのバージョンは、1のまま（メソッドの追加）。

**Markdown記法の扱い**（PDFとは別の変換処理。Markdownの解釈は、`TypstRenderer`の部品を共有する。実装は`html_output.py`）:

| 分類 | 記法 | HTMLでの扱い |
| --- | --- | --- |
| そのまま | CommonMark・表・取り消し線・タスクリスト（無効なチェックボックス）・リンク・コード | 標準の変換。コードブロックの構文の色付けは、Pygmentsで行う（下の「シンタックスハイライト」） |
| 図 | Mermaid・PlantUML・D2・Structurizr・Graphviz（`dot`・`graphviz`）・Pikchr・フローチャート（`flowchart`）・CeTZ・Fletcher・timeliney・finite・Vega-Lite・Vega・WaveDrom・Bytefield・`svg`フェンス | PDFと同じ仕組みでSVGにし、`<img>`で参照する（Graphviz・Pikchr・CeTZ・Fletcher・timelineyは、Typstのパッケージ`diagraph`・`kip`・`cetz`・`fletcher`・`timeliney`で描く。Structurizrは、`structurizr-cli`でPlantUMLへ書き出し、PlantUMLと同じ経路で描く。下記）。`{width= height=}`は、`style`にする。プラグインが無効なら、コードブロックにする（警告なし） |
| 置き換え | `[text]{color= size=}`・`<span style="color:...">`・表のセルの`{bg= border=}`・画像の`alt\|width=\|height=\|align=`・alert（`> [!NOTE]`等） | CSSの`style`や、`<div class="alert alert-note">`にする。値は、CSSとして安全な形だけを通し、それ以外は、警告して無視する |
| 近似 | `:::`のレイアウトブロック | CSS 2.1の表・`position`と、`column-count`で近似する。`layout-feature`は、写真の下部にキャッチコピーを重ねる。`layout-takahashi`のサイズは、そのまま`font-size`にする。PDFの見た目とは一致しない |
| 無視（`info`） | 改ページ（`<!-- pagebreak -->`）・front-matterの`paper_size`・`landscape`・`header`・`footer`・`paginate`・`font_size` | HTMLには意味がないため無視し、`info`の診断にする（警告にしない）。Marpのディレクティブは、PDFと同じく黙って無視する。`---`は、常に`<hr>`（`marp_compat`は、config側の設定のため、範囲外） |
| 未対応（警告） | `typst-exec` | 内容を消さずに、コードブロックで表示し、警告する。`typst-exec`は[#182](https://github.com/tokudiro/text-compositor/issues/182)で、HTMLでは実行しない（`reviewed/`の制限は、不要） |
| 一部が描けない（警告） | Graphvizの`shape=record`・`Mrecord`、図全体の`label` | `diagraph`の制限。描画は続け、警告する（下記） |
| 未対応（警告） | 生のHTML | PDFと同じく、捨てて警告する。許可リスト方式は、[#184](https://github.com/tokudiro/text-compositor/issues/184) |

* **PDFとの違い**: (1)画像が見つからないとき、PDFはFail-fastで止まるが、HTMLは警告して、他の部分を表示する（確認用の表示のため）。(2)`:::`ブロックの中身が不正（図が無い等）なときは、PDFと同じくエラーで止まる。(3)Typstにない単位（`px`）も、CSSとして通す。
* **Markdown・図以外のファイル**（[#196](https://github.com/tokudiro/text-compositor/issues/196)）: `render_html`は、Markdown・図の単体ファイルのほかに、`.txt`（等幅の素のテキスト。Markdownとしては解釈しない）・`.csv`（1行目を見出しにした表）・`.svg`（ファイルそのものを`<img>`で参照する画像。中身は、ページに入れず、スクリプトは実行されない。ファイルは`dependencies`に入り、保存し直すと更新される）を開く。画像ファイル（`.png`・`.jpg`・`.jpeg`・`.gif`・`.webp`・`.avif`・`.bmp`。[#413](https://github.com/tokudiro/text-compositor/issues/413)）も、`.svg`と同じく、ファイルそのものを`<img>`で参照する（Pythonは、画像の中身を読まない）。ページは、本文の幅（860px）に縛られず、窓の幅いっぱいまで使い、ダークでも明暗を反転しない（図のSVGと違い、写真・スクリーンショットの色を保つため）。クリックで、窓の幅に収める表示と、原寸を切り替える（ページはscriptを持てないため、`content-preload.js`が、`<img>`にクラス`actual-size`を付け外しする）。収める表示では、ズームが効かない（ズームすると、窓のCSS上の幅も、同じ比率で狭まり、画面上の幅は変わらない。実測）。原寸にすると、ズームが効く（実測: 2000pxの画像が、ズーム2段階で2400px）。巨大な画像は、上限を設けない（実測: 36 MB（4000x3000）・162 MB（9000x6000）のPNGが、約1秒で表示され、止まらない）。`.txt`・`.csv`は、UTF-8（BOMなし）だけに対応し、BOMつき・UTF-16・UTF-8として読めないもの・NUL文字を含むもの（バイナリ）は、案内つきのエラー（`message`は英語の要約、`detail`は、対応するファイルの案内）にする。先頭の512 KB（`TEXT_MAX_BYTES`）より大きいファイルは、先頭だけを読み（末尾の切れた文字・行は捨てる）、ページの先頭に案内を出し、警告の診断も出す（1 MBの描画に約2秒、2 MBで約10秒かかったため）。設定ファイル・ソースコード（`highlight.SOURCE_FILE_LANGS`の拡張子。[#218](https://github.com/tokudiro/text-compositor/issues/218)）は、シンタックスハイライトつきの等幅表示にする（下記）。それ以外の拡張子（拡張子なし・未知の拡張子など）は、`the file type ... is not supported`のエラーで、開けるファイルを案内する。
* **シンタックスハイライト**（[#218](https://github.com/tokudiro/text-compositor/issues/218)）: HTML出力の、設定ファイル・ソースコードの表示と、Markdownのコードブロック（```` ```python ````など）を、Pygmentsで色分けする（`highlight.py`）。PDF出力は、Typstが、従来どおりハイライトする。
* **PDFのコードブロックの装飾**（[#511](https://github.com/tokudiro/text-compositor/issues/511)）: コードブロック（`raw`の`block: true`）に、薄いグレーの背景（`#f6f8fa`。HTML出力の`--code-bg`と同じ）を付ける。枠線は、既定では付けない（HTML出力と同じ）。等幅フォントは、Noto Sans Mono CJK JP（取得は2章）で、コードブロックとインラインのコードの、どちらにも使う（取得できないときは、Typst内蔵のDejaVu Sans Mono）。背景・フォントは、Python（`code_block_style.py`の`wrap_code_block`）が、コードブロックを変換するとき（`_render_raw_text`）に、Typstのコードで包んで付ける。テンプレートの`show raw.where(block: true)`では付けない。理由: Typstのshowルールは、重ねがけされる（外側と内側のルールが、両方効く。実測）ため、章ごとの上書きを、章の中のルールで実現すると、テンプレートのルールと重なり、背景が二重になる。Pythonで包めば、独自テンプレートでも、同じに動く（独自テンプレートが、`raw`のブロックに、自分のshowルールを持つときは、重なる）。包まないもの: Graphviz（`dot`・`graphviz`で、プラグインが有効なとき。テンプレートのshowルールが図に置き換えるため）、ChordProの譜面（tab）、`typst-exec`の生のTypst。インラインのコードの等幅フォントだけは、同梱テンプレートの`show raw: set text(font: code-font)`（`_common.typ`）で付ける。設定`code_block`（`code_block_style.py`）: `document:`・section・`chapters[]`に書け、優先順位は「章 ＞ section ＞ `document:`」で、`table_header`と同じくキー単位で重ねる。値は、`false`（この範囲は、装飾しない）、`true`、または`font_size`（`8pt`のような「数値＋pt」。省略時は、Typstの既定）と`border`（`true`は、既定の色`#d1d9e0`・太さ`0.75pt`の枠線。`false`は、枠線なし＝既定。`color`・`width`のマッピングも書け、片方だけなら、もう片方は既定値）。`code_block`を書いた階層は、上の階層が`false`でも、有効にする。`border: true`は、上の階層の色・太さを、そのまま残す。色は、`#rgb`・`#rrggbb`などと、Typstの色の名前（`red`・`gray`など18個）。誤り（型・知らないキー・色・単位）は、描画の前に、エラーにして止める。章ごとの実効値は、`renderer.code_block_style`（`CodeBlockStyle`）で、`wrap_code_block`が、コードブロックを包むときに使う。`font_size`は、コードの`text(size:)`に、`border`は、枠の`stroke`（太さ＋色）に、反映する。`false`のときは、包まない（背景も、等幅フォントも付かない。同梱テンプレートのインラインのコードは、`show raw.where(block: false)`のため、等幅フォントのまま）。独自テンプレートにも、同じに効く（独自のshowルールと重なるときは、`code_block: false`）。HTML出力（Obunzu）は、`config.yaml`の`code_block`を読まない。コードブロックには、いつも背景（`--code-bg`）が付き、枠線は、Viewerの表示設定`showCodeBorder`（`FEATURES`の1行。既定は「付けない」）で切り替える。プリロード（`content-preload.js`）が、`<html>`の`tc-code-border`クラスを付け外しし、`<pre>`に、1pxの枠線（文書のCSSの`--line`）を付ける。ワーカーのプロトコルは、変えない。`config.yaml`の`code_block`を、HTMLにも効かせる案（Viewerが`config.yaml`を読む）は、需要が出てから。
  * **Pygmentsは、任意の依存**: `pip install text-compositor[highlight]`で入る（`pyproject.toml`の`highlight`エクストラ）。無いときは、等幅の素の表示に戻り、情報の診断を出す（最小の依存を、増やさないため）。ObunzuのZIPには、同梱する（`viewer/dist-requirements.txt`）。純粋なPython（BSD-2-Clause）で、展開後に約8.5 MB、wheelは約1.2 MB。
  * **色は、CSSで決める**: Pygmentsの出力は、`<span class="k">`の形のクラスだけで、色は持たない。スタイルは、ライトが`default`、ダークが`github-dark`で、`prefers-color-scheme`で切り替える（`highlight.css()`）。ハイライトした部分があるページにだけ、CSS（約5 KB）を足す。スクリプトは、含まない（コードの文字は、Pygmentsがエスケープする）。
  * **大きさの上限**: ハイライトすると、HTMLは、元の約8〜24倍になる（実測: 512 KBのYAMLで約10 MB、描画に約1秒）。そのため、約128 KB（`HIGHLIGHT_MAX_BYTES`）を超える内容は、色を付けずに、素の等幅で表示する（ファイルとして開く上限512 KBは、別）。
  * **`.html`は、ソースとして表示する**: 実行しない。以前は、エラーで案内していたが、ソースの表示は、安全なため、対象に加えた。
  * **拡張子の一覧の同期**: ワーカーの`SOURCE_FILE_LANGS`と、Viewerのファイルを開くダイアログの`SOURCE_EXTENSIONS`（`viewer/src/targets.js`）は、`tests/test_highlight.py`が、そろっていることを確かめる。
* **Mermaidの描画を、呼び出し元に任せる**（[#207](https://github.com/tokudiro/text-compositor/issues/207)）: 常駐ワーカーは、環境変数`TEXT_COMPOSITOR_MERMAID_HOST=1`（Mermaidだけの意味。Graphvizは、この仕組みを使わない）で起動されたときだけ、Mermaidの図を、Playwrightとシステムのブラウザではなく、呼び出し元（ViewerのElectron）に描画してもらう。`build`・`render_html`の処理中に、標準出力へ`{"event": "render_mermaid", "callback": N, "diagram_id": ..., "code": ..., "js": "<mermaid.min.jsのパス>"}`を1行出し、標準入力で、`{"callback": N, "ok": true, "svg": "..."}`（失敗は`"ok": false, "error": "..."`）を待つ。待つ間に届いた、番号の違う行は、読み捨てる。呼び出し元が標準入力を閉じたときは、その図の描画の失敗（診断のエラー）になる。`mermaid.min.js`の取得・SHA256の確認・キャッシュは、ワーカー（Python）が行う。描画したSVGは、`cache_dir`の指定がなければ、原稿の隣の`.text-compositor/cache/`に、キャッシュされる（Viewerは、既定で、アプリの領域を指定する。下記）。プロトコルのバージョンは、1のまま（呼び出し元が、環境変数で、選んだ場合の拡張）。
* **WaveDromの描画を、呼び出し元に任せる**（[#392](https://github.com/tokudiro/text-compositor/issues/392)）: Vegaと同じ仕組み（下）で、`wavedrom`の図を、呼び出し元に描画してもらう。標準出力へ`{"event": "render_wavedrom", "callback": N, "diagram_id": ..., "spec": {...}, "script": "...", "js": {"skin": "<default.jsのパス>", "wavedrom": "<wavedrom.min.jsのパス>"}}`を1行出し、応答は、`render_mermaid`と同じ。`script`は、`async ([spec]) => svg`という関数の式で、ページには、描画先の`<div id="WaveDrom_Display_0">`が要る。
* **Bytefieldの描画を、呼び出し元に任せる**（[#300](https://github.com/tokudiro/text-compositor/issues/300)）: WaveDromと同じ仕組み（下）で、`bytefield`の図を、呼び出し元に描画してもらう。標準出力へ`{"event": "render_bytefield", "callback": N, "diagram_id": ..., "source": "...", "script": "...", "js": {"bytefield": "<lib.jsのパス>"}}`を1行出し、応答は、`render_mermaid`と同じ。`script`は、`async ([source]) => svg`という関数の式（asyncにするのは、Electronが、同期の例外のメッセージを捨てるため）。
* **Vega・Vega-Liteの描画を、呼び出し元に任せる**（[#351](https://github.com/tokudiro/text-compositor/issues/351)）: Mermaidと同じ仕組み（上）で、同じ環境変数`TEXT_COMPOSITOR_MERMAID_HOST=1`のときに、`vega-lite`・`vega`の図を、呼び出し元（ViewerのElectron）に描画してもらう。`build`・`render_html`の処理中に、標準出力へ`{"event": "render_vega", "callback": N, "diagram_id": ..., "lang": "vega-lite"|"vega", "spec": {...}, "script": "...", "js": {"vega": "<vega.min.jsのパス>", "vega_lite": "<vega-lite.min.jsのパス>"}}`を1行出し、応答は、`render_mermaid`と同じ。
  * **描画の処理は、Pythonに1つだけ持つ**: `script`は、ブラウザで実行する描画スクリプト（`vega_render.RENDER_SCRIPT`。loaderの全拒否と、エラーの例外化を含む）を、ワーカーが、依頼に載せて渡す。呼び出し元は、両方のjsを読み込んだ非表示のウィンドウで、`(script)([lang, spec])`を実行して、SVGを返すだけ（`viewer/src/vega-host.js`）。PDF出力・Pythonのブラウザ版と、同じ処理になり、外部リソースの遮断の作りを、二重に持たない。`spec`は、ワーカーが、検査（`parse_spec`）した後の仕様のため、`url`を含む仕様は、呼び出し元に届かない。
  * **jsの場所**: 同梱の`vega/`のフォルダを、環境変数`TEXT_COMPOSITOR_VEGA_JS_DIR`で、ワーカーに教える（`TEXT_COMPOSITOR_MERMAID_JS`と同じ仕組み）。フォルダに2つのファイルがなければ、ユーザーキャッシュへ取得する（バージョンとSHA256は、固定）。
  * **実測**（Electron 実機）: 初回のVega-Liteの描画は、ウィンドウとjsの準備を含めて約0.55秒。Vegaは、2回目以降で約2ミリ秒。配布物で、Vega-LiteとVegaを1つずつ含む文書の初回の変換は、約0.33秒。
* **行番号の表示**（[#328](https://github.com/tokudiro/text-compositor/issues/328)、表示方式の変更は[#357](https://github.com/tokudiro/text-compositor/issues/357)）: Obunzuで表示しているブロックが、元のMarkdownの何行目かを、ツールバーのファイル名の右横に出す（`check.md:14`のように、`:14`を続ける）。決めたことは、次のとおり。
  * **対象は、すべてのブロック要素**: 段落・見出し・リスト項目・表・フェンス（コード・図）・数式のブロックに、`data-line`（ブロックの最初の行。1始まり）を付ける。長い文書を戻って直す、という目的には、図だけでなく地の文全般が対象になっている方が合うため。診断（エラー・警告）が既に使っている`_abs_line(token)`（`token.map[0] + 1 + _line_base`）を、そのまま使う。
  * **入れ子は、いちばん内側**: 引用（`blockquote`）と、ゆるいリストの項目には付けず、中の段落が、自分の行を持つ（外側の要素が、中の段落と同じ行を、二重に持たない）。緊密なリスト（段落が隠れている）は、項目が持つ。マウスを乗せた場所の行は、`event.target.closest('[data-line]')`（いちばん内側）で決める。
  * **ツールバーに出す理由（バッジをやめた経緯）**: 最初は、ブロックの右上に、疑似要素（`::after`）のバッジを出した（#356）。実機で確認したところ、数字だけでは、何の数字か分かりにくい／表のセルの文字に重なる／クリック判定が、疑似要素の大きさの計算になり、複雑、という課題があった。そのため、`ファイル名:行`の形で、診断（`file:line`）と同じ表記になる、ツールバーの表示へ変え、バッジは、廃止した（設定の選択肢としても残さない）。文書のCSSに、行番号の見た目は持たない。
  * **文書側は、`data-line`だけ**: 文書自身は、CSP（`script-src 'none'`）で、スクリプトを持てない。内容のビューのプリロード（`content-preload.js`）が、`mouseover`で、乗せたブロックの`data-line`を、ブロックが変わったときだけ、IPC（`content-line`）で、メインプロセスへ送る。メインプロセスは、値が正の整数で、送り元が内容のビューのときだけ受け付け、状態（`state.line`）に入れて、ツールバー（`#line-ref`）へ伝える。ブロックの外（余白）に乗ったときは、送らない。
  * **保持と消去**: マウスが外れても、最後の行を保つ（余白に乗っても、表示が消えない）。文書を表示し直したとき（自動更新を含む。行が、ずれているかもしれない）と、設定をオフにしたときは、消す。
  * **コピーは、右クリックのメニュー**: ツールバーの行番号は、表示だけで、クリックしても何も起きない。最初は、ツールバーの行番号のクリックでコピーする実装にしたが、マウスの位置から、ツールバーまでが遠く、コピーしにくいため、右クリックへ変えた（[#357](https://github.com/tokudiro/text-compositor/issues/357)）。内容のビューを右クリックすると、メニューに、`行番号をコピー（check.md:14）`という項目が出て、押すと、`ファイル名:行`（フォルダは付けない）を、クリップボードへ入れる。ラベルに、コピーする文字列を入れるのは、押す前に、値を確かめられるようにするため。
    * **行は、右クリックの位置から、その場で求める**: ホバーで保持している最後の行（`state.line`）ではなく、メニューを出す直前に、`document.elementFromPoint(x, y).closest('[data-line]')`で、いちばん内側のブロックの行を求める（`viewer/src/line-ref.js`の`lineAtPointScript`）。余白では、古い行が出ないよう、ブロックの外では、項目を出さない。位置は、ページのズームの倍率で割る（DIPからCSSのピクセルへ）。数値でない位置は、式に入れない。
    * **画像の保存（#327）とは、共存する**: 画像の上では、「画像を保存…」の下に、区切り線をはさんで並ぶ。設定「行番号の表示」がオフのときは、出さない。
    * **確認の範囲**: 行を求める処理は、Electron実機（入れ子の項目・見出し・表・コード・余白・ズーム1.5倍）で確かめた。ネイティブのメニューは、自動操作で画面に出せないため、項目の内容（ラベル・コピーする文字列）は、単体テスト（`viewer/test/line-ref.test.js`）で確かめた。
  * **オン・オフは、設定**（`viewer/src/settings.js`の`showLineNumber`。既定`true`。設定画面の「行番号の表示」）: メインプロセスが、内容のビューへ、IPC（`line-indicator`）で伝える。表示し直すたび、`did-finish-load`で伝え直す。
  * **`:::`のレイアウトブロックの中**: 行番号は、ブロックの中身の先頭で近似する（診断と同じ。上の`_line_base`）。
* **見出しのリンク**（[#337](https://github.com/tokudiro/text-compositor/issues/337)）: 見出しに、GitHubと同じ規則の`id`を付け（`html_output.py`の`_heading_id`。小文字・空白は`-`・記号は除く・重複は`-1`、`-2`）、Obunzuで、ホバーしたときだけ、見出しの右に「#」を出す。クリックで、`ファイル名#id`（フォルダは付けない。`link-info.js`の`headingLinkRef`）を、クリップボードへ入れる。文書は、`script-src 'none'`でスクリプトを持てないため、「#」は、内容のビューのプリロードが、DOMに足し（`tc-ui`クラス）、コピーは、メインプロセス（IPC `copy-heading-link`）が行う。「#」は、検索の対象から外す。オン・オフは、設定`showHeadingAnchor`（既定`true`）。`id`は、文書内リンク（`#見出し`）と、`other.md#見出し`のリンク（[#361](https://github.com/tokudiro/text-compositor/issues/361)）の飛び先にもなる。
* **コードのコピーボタン**（[#336](https://github.com/tokudiro/text-compositor/issues/336)）: `<pre>`（フェンスの中身・`.txt`の表示）に、ホバーしたときだけ、右上に「コピー」を出す。クリックで、`<pre>`の文字（足した部品を除く）を、クリップボードへ入れる（IPC `copy-code`。5 MBを超えるときは、コピーしない）。仕組みは、見出しのリンクと同じ。オン・オフは、設定`showCodeCopy`（既定`true`）。
* **Graphvizは、Typstの`diagraph`で描く**（[#264](https://github.com/tokudiro/text-compositor/issues/264)。以前は、呼び出し元のElectronが、Viz.jsで描いていた（[#181](https://github.com/tokudiro/text-compositor/issues/181)）。[#237](https://github.com/tokudiro/text-compositor/issues/237)で決めた）: HTML出力のGraphviz（`dot`・`graphviz`のフェンスと、`.dot`・`.gv`のファイル）は、PDFと同じ経路（`graphviz_render.py`）で、Typstのパッケージ`diagraph`（`DIAGRAPH_VERSION`）を`typst`で実行して、SVGにする。そのため、Obunzu・PDF・CLI（Python API）で、同じ図になる。`plugins.graphviz: false`のときは、警告なしで、コードブロックにする。
  * **描画**: DOTは、Typstのコードに埋め込まず、`sys.inputs`で渡す（原稿のDOTが、Typstのコードとして解釈されない）。ページは、余白なし・大きさは図に合わせ、フォントは、同梱の`fonts/`（Noto Sans JP）だけを使う。`typst.Compiler`は、プロセスの間、使い回す（初回は約40〜60 ms。以後は、図1つ14〜59 ms）。SVGの文字は、輪郭（`<use>`）で、フォントに依存しない。キャッシュのキーには、`diagraph`の版・`typst`の版・上のTypstコードのハッシュを含める（どれかが変われば、描き直す）。`typst`と、同梱のパッケージ・フォントを使うため、ネットワークは要らない（pip版・CLIは、初回に、パッケージとフォントを取得する）。
  * **構文エラー**: `diagraph`が返す`Diagraph error: syntax error in line N`を取り出し、原稿の行（フェンスの開始行＋N。`.dot`・`.gv`のファイルは、N）を付けて、エラーの診断にする（`detail`に、`diagraph`のメッセージ）。Viz.jsのような、詳しい位置は、出ない。
  * **描けない記法（制限）**: 次は、エラーにならず、黙って、見た目が変わる（PDFも同じ）。(1)`shape=record`・`Mrecord`: 仕切りの記号が、そのまま文字で、1つの箱に出る。(2)図全体の`label`（`labelloc`）: 表示されない。(3)HTMLラベル（`<table>`）: 文字が、セルからはみ出す（Viz.jsも同じ）。(4)ラテン文字のノード名: 斜体の明朝系の字体になる。(1)(2)は、`find_unsupported()`が、DOTを字句分解して検出し、警告にする（文字列・HTMLラベル・コメントの中は見ない。ノードの`label`・クラスタの`label`は、描かれるため、対象外）。警告の行は、原稿の行にする。警告は、SVGのキャッシュがあっても、変換のたびに出す。(3)(4)は、検出しない。
* **Pikchrは、Typstの`kip`で描く**（[#213](https://github.com/tokudiro/text-compositor/issues/213)）: HTML出力のPikchr（```` ```pikchr ````のフェンスと、`.pikchr`のファイル）は、Graphviz（上）と同じ仕組みで、PDFと同じ経路（`pikchr_render.py`。Typstのパッケージ`kip`＝PikchrのWASM。`KIP_VERSION`）を、`typst`で実行して、SVGにする。コードは、`sys.inputs`で渡す。`typst.Compiler`は、Graphvizと共有する仕組み（`graphviz_render.compiler_for`）で、使い回す。背景は敷かない（ダークの文書で、白い四角にならない）。キャッシュのキーには、`kip`・`typst`の版と、Typstコードのハッシュを含める。`plugins.pikchr: false`のときは、警告なしで、コードブロックにする。
  * **エラー**: `kip`の`kip()`関数は、構文エラーで、原因の分からない`failed to parse SVG`になる。そこで、`kip`が公開するプラグイン（`pikchr-plugin`）を直接呼び、返り値がSVGでなければ、Pikchr自身のメッセージ（該当の行・位置・原因）を、`panic`で、そのまま出す。HTML出力は、この`panic`から、メッセージとPikchrのコードの行を取り出し、原稿の行（フェンスの開始行＋N−1。単体ファイルは、N）を付けて、エラーの診断にする。PDFは、同じ処理を、生成コードに直接書く。
  * **PDFの生成コード**: `render-graph`と違い、テンプレートの補助関数にしない。フェンスごとに、`#import "@preview/kip:..."`を含むコードを、生成する。生成コードが読み込むテンプレートの公開名を増やすと、既存のカスタムテンプレートが、`unknown variable`で壊れるため。自動縮小（ページ幅を超えたときだけ）と、`{width= height=}`の扱いは、`render-graph`と同じ。
  * **ZIPへの同梱**: `kip`（MIT。約125 KB）を、`typst-packages/`に同梱する（`build-dist.js`の`TYPST_PACKAGES`）。`typst`とWASMだけで動くため、ネットワークも、ブラウザも、要らない。**Obunzuの、`pikchr-wasm`（npm）を使う案は、採らなかった**（#213の調査）。PDFと同じ実装のため、見た目が変わる心配がなく、Electron側の依頼の処理も、要らない。
* **CeTZ・Fletcherは、Typstの`cetz`・`fletcher`で描く**（[#236](https://github.com/tokudiro/text-compositor/issues/236)）: HTML出力の```` ```cetz ````・```` ```fletcher ````のフェンスは、Graphviz・Pikchr（上）と同じ仕組みで、PDFと同じ経路（`cetz_render.py`。Typstのパッケージ`cetz`・`fletcher`。`CETZ_VERSION`・`FLETCHER_VERSION`）を、`typst`で実行して、SVGにする。PDFと同じ図になる。ページは、余白4 pt・背景なし・大きさは図に合わせる。キャッシュのキーには、パッケージ・`typst`の版と、Typstコードのハッシュを含める。`plugins.cetz: false`・`plugins.fletcher: false`のときは、警告なしで、コードブロックにする（2つは、別々に切り替える）。
  * **記法**: `cetz`は、CeTZの描画関数（`circle(...)`・`line(...)`・`content(...)`など。`cetz.draw`のすべて）を、1行に1つずつ書く。`import cetz.draw: *`は、書かない（書けない）。`cetz`（モジュール。`cetz.vector`・`cetz.tree`など）は、使える。`fletcher`は、`diagram(...)`の引数（`node(...)`・`edge(...)`・`spacing: 3em`など。`shapes`・`fletcher`も使える）を、コンマで区切って書く。日本語のラベルも、使える。`{width= height=}`で、大きさを指定できる（拡大も縮小も、縦横比を保つ。両方を指定すると、その枠に収まる大きさにする。文字が歪むため、引き伸ばさない）。指定がなければ、行の幅より広いときだけ、縮小する。
  * **実行**: コードは、`eval(コード, mode: "code", scope: ...)`に、文字列として渡す（セキュリティは、8章）。CeTZは、`cetz.canvas`の中で、Fletcherは、`diagram(...)`の引数として、評価する。HTML出力は、コードを、`sys.inputs`で渡す。PDFは、Typstの文字列リテラルに、埋め込む。どちらも、同じ生成関数（`figure_body`）から作る。
  * **エラー**: Typstの`eval`は、コードの中の位置を、返さない。そのため、Typstのエラーは、メッセージ（あれば、ヒント）をそのまま出し、行は、フェンスの開始行にする。`import`・`include`の検出は、コードの中の行が分かるため、原稿の行（フェンスの開始行＋N）を付ける。
  * **PDFの生成コード**: `pikchr`と同じく、テンプレートの補助関数にしない。フェンスごとに、`#import "@preview/cetz:..."`（または`fletcher`）を含むコードを、生成する。
  * **ZIPへの同梱**: `cetz` 0.5.3・`fletcher` 0.5.8と、その推移的な依存（`cetz` 0.3.4・`oxifmt` 0.2.1・`oxifmt` 1.0.0。Fletcher 0.5.8が、cetz 0.3.4とoxifmtを、cetz 0.5.3が、oxifmt 1.0.0を、使う）を、`typst-packages/`に同梱する（約1.5 MB）。ネットワークは、要らない。**CeTZ（LGPL-3.0以降）は、改造せず、別のフォルダのまま同梱し、LGPLの全文と著作権表示（各フォルダの`LICENSE`）と、ソースの入手先を、`licenses/THIRD-PARTY-NOTICES.md`に書く**（「利用者が差し替えられる形で入れる」条件を満たすため）。方針①（商用利用が無償）と、両立する。法的な解釈に、幅がある部分は、未確認（私は、法律の専門家ではない）。
* **timelineyは、Typstの`timeliney`で描く**（[#294](https://github.com/tokudiro/text-compositor/issues/294)）: HTML出力の```` ```timeliney ````フェンスは、CeTZ・Fletcher（上）と同じ仕組みで、PDFと同じ経路（`cetz_render.py`。`TIMELINEY_VERSION`）を、`typst`で実行して、SVGにする。PDFと同じ図になる。`plugins.timeliney: false`のときは、警告なしで、コードブロックにする。
  * **ページ幅がCeTZ・Fletcherと異なる**: CeTZ・Fletcherは、ページ幅`auto`（大きさは図に合わせる）で描くが、timelineyは、`layout(size => ...)`で自分の置かれたコンテナの幅を読むため、幅`auto`のページでは、その`layout`が受け取る幅が定まらず、列の幅の計算が壊れる（実機確認）。そのため、timelineyだけ、ページ幅を固定値（`600pt`）にする。timelineyは常にその幅いっぱいに描くため、余白のトリミングは要らない。
  * **記法**: `headerline(...)`・`taskgroup(...)`・`task(...)`・`milestone(...)`などの呼び出しを、1行に1つずつ書く。`{width= height=}`の扱いは、CeTZ・Fletcherと違う（縮小ではなく、コンテナの幅として渡す。上記9番の実装済み欄を参照）。
  * **実行**: コードは、`eval(コード, mode: "code", scope: ...)`に、文字列として渡す（セキュリティは、8章）。CeTZの`canvas`と同じ形で、`timeline(show-grid: true, { eval(...) })`のコードブロックの中で評価する。
  * **ZIPへの同梱**: `timeliney` 0.4.0と、その依存（`cetz` 0.4.1。fletcher・cetz直接利用とは別の3本目のcetzの版）を、`typst-packages/`に同梱する。CeTZ（LGPL-3.0以降）の扱いは、上と同じ。
* **finiteは、Typstの`finite`で描く**（[#292](https://github.com/tokudiro/text-compositor/issues/292)）: HTML出力の```` ```finite ````フェンスは、CeTZ・Fletcher・timeliney（上）と同じ仕組みで、PDFと同じ経路（`cetz_render.py`。`FINITE_VERSION`）を、`typst`で実行して、SVGにする。PDFと同じ図になる。ページ幅は、CeTZ・Fletcherと同じ`auto`（大きさは図に合わせる）。`plugins.finite: false`のときは、警告なしで、コードブロックにする。
  * **ZIPへの同梱**: `finite` 0.5.1と、その依存（`cetz` 0.4.2・`diagraph-layout` 0.0.1・`t4t` 0.4.3。`oxifmt` 1.0.0は、同梱済み）を、`typst-packages/`に同梱する。CeTZ（LGPL-3.0以降）の扱いは、上と同じ。
* **数式はLaTeX記法をTypst/mitexでSVG描画する**（[#183](https://github.com/tokudiro/text-compositor/issues/183)）: HTML出力のインライン数式（`$...$`）とブロック数式（`$$...$$`・```` ```math ````）は、PDFと同じTypstパッケージ`mitex`（`MITEX_VERSION: 0.2.7`）を用いてTypst経由でSVGに変換して埋め込む。外部JavaScript（MathJax/KaTeX等）を使わず、CSP（`script-src 'none'`）を保つ。ダークモード反転に対応する。
  * **ZIPへの同梱**: `mitex` 0.2.7（Apache-2.0、WASM含む約351 KB）を、`typst-packages/`に同梱する（`build-dist.js`の`TYPST_PACKAGES`）。オフライン環境でも完全動作する。
* **`typst`なしで動く**（[#168](https://github.com/tokudiro/text-compositor/issues/168)）: `typst`（PDF用のコンパイラ）は、Typstを通すときに、初めて`import`する。Typstを通す図（Graphviz・Pikchr・フローチャート・CeTZ・Fletcher・timeliney・finite）と数式を含まないHTML出力は、`typst`と`playwright`に、依存しない（`tests/test_distribution.py`が、この2つを`import`できない状態で、成功することを確認する）。Typstを通す図と数式（Graphviz・[#264](https://github.com/tokudiro/text-compositor/issues/264)ほか）は、`typst`が要る（`typst`は、pipの必須の依存）。`typst`がないときは、`typst`が要ることを示すエラーの診断になる。Viewerの配布物は、`playwright`を同梱しない。`typst`は、Typstを通す処理（Graphviz・[#237](https://github.com/tokudiro/text-compositor/issues/237)）のために、フォント・Typstのパッケージとともに、同梱する（[#263](https://github.com/tokudiro/text-compositor/issues/263)。[viewer-distribution.md](viewer-distribution.md)）。同梱のフォントとパッケージは、環境変数`TEXT_COMPOSITOR_FONT_DIR`・`TEXT_COMPOSITOR_TYPST_PACKAGES`で、ワーカーに教える（ワーカーは、ダウンロードしない）。`typst`がないままPDFを作ろうとしても、`typst`が要ることを示すエラーになる。
* **セキュリティ**: 原稿の文字は、すべてエスケープする。生のHTMLは通さず、`javascript:`のリンクはリンクにしない。`style`に入れる値（色・寸法・サイズ）は、CSSの構文を壊さない形だけを通す。JavaScriptは、出力しない。念のため、出力するHTMLに、スクリプトとプラグインを禁止するCSP（`script-src 'none'; object-src 'none'; base-uri 'none'; img-src 'self' data:`）を入れる（Viewerは、ドロップの受け口のために、JavaScriptを有効にしたビューで開くため。#190）。
  * **外部の画像**（`![](https://...)`・`C:\...`のようなOS絶対パス。`file:`のURI自体は、markdown-it-pyが危険なスキームとして拒否し、リンクにならない）は、方針（2章）「ローカルに閉じる」に従い、**既定では読み込まない**（[#238](https://github.com/tokudiro/text-compositor/issues/238)）。代わりに、altテキストとURLを、控えめな枠（`.blocked-image`）で示し、原稿の行つきの警告を出す。`data:`のURIは、ローカルで完結するため、常に読み込む。
  * 読み込むかどうかは、`render_html`の引数`allow_external_images`（既定`false`。`csv_header`と同じ位置づけの、第一級の引数）で切り替える。Obunzuは、設定画面のトグル（既定オフ）から、常駐ワーカーのプロトコル（`render_html`の`params.allow_external_images`）を経由して渡す。
  * **二重の防御**: 変換側の遮断に漏れがあっても、通信そのものを止めるため、CSPの`img-src`（上）に加え、Obunzuのメインプロセスが、内容のビューの`session.webRequest.onBeforeRequest`で、`http:`・`https:`のリクエストを、`allowExternalImages`が真のとき以外、すべて拒否する。
  * **PDF**: `https://...`等の外部URLは、従来どおりTypstが取得できずエラーになる（通信は起きない）。`data:`のURIは、以前は同様にエラーになっていたが、HTMLとの挙動をそろえるため、図のSVGと同じキャッシュフォルダへ一度書き出してから`#image()`に渡すようにした（`renderer.py`の`_resolve_data_uri_asset`）。
* **範囲外**: `config.yaml`由来の機能（章立て・目次・表紙・改版履歴・巻末用語索引など）と、複数ファイルの出力・ファイル間リンクの変換（[#185](https://github.com/tokudiro/text-compositor/issues/185)）。CLIの`--format html`は、単一ファイルのCLI（#179）の後に扱う。
* **レイアウトブロックのHTML**は、表示側のエンジン（[#180](https://github.com/tokudiro/text-compositor/issues/180)）が決まったあとに、見直す可能性がある。

### CLIとの関係（#25）

* `text-compositor file.md`のうち、**単一のMarkdownの直接指定は、#179で追加した**（下の「単一ファイルの直接指定（#179）」）。複数ファイル・ディレクトリの直接指定は、見送る（章の順序を決める手段が、configの他にない。ファイル名順にすると、意図しない並びになりやすい）。APIは、CLIから同じ関数を呼べる形（configなしで、単一のMarkdownからPDFを作る）にしてある。#179は、これを呼ぶ形で追加した。
* 既存のCLI（`--config`等）は、内部の`_build_project`を共有するが、動作は変えていない（全テストとサンプルの出力で確認した）。

### 単一ファイルの直接指定（#179）

`text-compositor FILE.md [-o OUTPUT] [-t TEMPLATE]`。決めたことは、次のとおり。

* **対象は、単一のMarkdown（`.md`・`.markdown`）だけ。** 他の拡張子は、`argparse`のエラー（終了コード2）。存在しないファイルは、`[Error] Markdownファイルが見つかりません`（英語では`Markdown file not found`）と、終了コード1（CLIの従来の失敗と同じ）。
* **既定は、Python APIと同じ規則にそろえる**（同じ関数を呼ぶため。CLIとAPIで、同じ原稿の出力が変わらない）: `document.cover: markdown`（テンプレートの表紙を出さず、先頭の見出しを落とさない）、タイトルはファイル名、目次なし、`template`テンプレート。画像などの相対パスは、原稿の場所が基準。
* **出力先の既定は、原稿と同じフォルダの`<ファイル名>.pdf`。** APIの`.text-compositor/preview.pdf`とは違う（APIは、GUIが出力先を必ず指定するため）。`-o`は、ファイルのパスか、既存のフォルダ（または区切り文字で終わる値）。フォルダなら、その中に`<ファイル名>.pdf`を作る。相対パスは、カレントディレクトリが基準（コマンドラインの一般的な慣習）。出力先のフォルダは、なければ作る。
* **`-t`は、同梱テンプレートの名前（`template`・`slide`・`paper`）か、`.typ`のパス**（相対パスは、カレントディレクトリが基準）。未知の名前は、エラー（終了コード1）。
* **`--paper`・`--landscape`等は、追加しない。** 「文書の内容は`config.yaml`に一本化する」という#52の方針を維持する。必要なときは、front-matterか、`config.yaml`を使う。
* **併用できるのは、`-q`・`-v`・`--keep-temp`・`-o`・`-t`・`--lang`だけ。** `--config`・`--config-list`・`--check-env`・`--watch`・`--if-changed`・`--clean`・`--clean-cache`と一緒に指定すると、`argparse`のエラー（終了コード2）。`-o`・`-t`だけを指定した場合も同じ。
  * **`--config`・`--config-list`**: どちらが正か、あいまいになるため。
  * **`--watch`・`--if-changed`**: 依存物の判定（`_watch_targets`・`_is_up_to_date`）が、configを起点に作られているため。単一ファイルでも使いたい場合は、`config.yaml`を使う（後から、必要になった時点で、判定を単一ファイルに広げる）。
  * **`--clean`・`--clean-cache`**: 削除対象（configの`output`）が決まらないため。出力PDFと、原稿の隣の`.text-compositor/`を、手で消せば足りる。
  * **`--check-env`**: ビルドをしないため、原稿の指定と意味が合わない。
* **出力先に既存のPDFがあれば、確認なしで上書きする**（既存のCLIと同じ）。
* **原稿の隣に、作業用の`.text-compositor/`を作る**（図表のキャッシュ・中間ファイル。configの場合の`project_dir`直下と同じ）。書き込めない場所の原稿は、`Permission denied`のエラー（終了コード1）で止まる。`-o`で出力先を変えても、作業用のフォルダは、原稿の隣にできる。

### 制約

* 作業ディレクトリ（`.text-compositor/`）は、既定では、原稿の隣に作る。読み取り専用の場所にある原稿は、`build`では扱えない。`render_html`は、`output`と`cache_dir`を指定すれば、原稿のフォルダに書かないため、扱える（[#258](https://github.com/tokudiro/text-compositor/issues/258)）。
* **Viewerの置き場所**（[#258](https://github.com/tokudiro/text-compositor/issues/258)）: Viewer（Obunzu）は、既定で、`render_html`に`output`（`<アプリの領域>/html/<原稿のパスのハッシュ>.html`）と`cache_dir`（`<アプリの領域>/cache/`）を渡す。アプリの領域は、Pythonのキャッシュ領域（フォント・図のツールの取得先。Windowsでは`%LOCALAPPDATA%\text-compositor\Cache`）の下の`viewer/`。設定`workLocation`で、「原稿の隣」（引数なし。ワーカーの既定）に切り替えられる。「原稿の隣」でも、書き込めない場所の原稿は、アプリの領域に切り替えて開き、警告を出す。設定画面の「キャッシュを削除」は、アプリの領域の`html/`と`cache/`だけを消す（原稿の隣の`.text-compositor/`と、フォント・図のツールは、消さない）。「ファイルを作らない」方式（カスタムプロトコル）は、未実装で、設定画面では選べない。
* `variables`が環境変数（`env`）を参照する場合、環境変数の値は、ワーカーの起動時のもの。
* 対象は、単一のMarkdownファイル。`config.yaml`対応（複数章）は、#165のフォローアップ候補。
