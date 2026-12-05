# plugins: 図表プラグインの有効・無効

```yaml
plugins:
  graphviz: true               # 既定 true
  pikchr: true                 # 既定 true
  cetz: true                   # 既定 true
  fletcher: true               # 既定 true
  timeliney: true               # 既定 true
  finite: true                  # 既定 true
  vega: true                    # 既定 true（vega-lite・vegaフェンス）
  wavedrom: true                # 既定 true（wavedromフェンス）
  bytefield: true               # 既定 true（bytefieldフェンス）
  chordpro: true                # 既定 true（chordproフェンスと、.cho・.chordpro・.pro。27章）
  bizmodel: true                # 既定 true（bizmodelフェンスと、.bizmodel。28章）
  flowchart: true               # 既定 true（flowchartフェンスと、.flow。30章）
  mermaid: true                # 既定 true
  mermaid_auto_download: false # 既定 false
  plantuml: true                # 既定 true
  plantuml_auto_download: true  # 既定 true
  d2: true                      # 既定 true
  d2_auto_download: true        # 既定 true
  structurizr: false                    # 既定 false
  structurizr_auto_download: true       # 既定 true
  sysml: false                          # 既定 false（sysmlフェンス。8章）
  sysml_auto_download: true             # 既定 true
  diagram_trim: false                   # 既定 false
```

`graphviz`/`pikchr`/`flowchart`/`cetz`/`fletcher`/`timeliney`/`finite`/`vega`/`wavedrom`/`bytefield`/`mermaid`/`plantuml`/`d2`/`structurizr`を`false`にすると、該当する図表フェンス（`dot`/`graphviz`/`pikchr`/`flowchart`/`cetz`/`fletcher`/`timeliney`/`finite`/`vega-lite`・`vega`/`wavedrom`/`bytefield`/`mermaid`/`plantuml`/`d2`/`structurizr`言語のコードブロック）は描画せず、素のコード表示にフォールバックします。`mermaid: true`の場合は`playwright`パッケージが、`plantuml: true`/`structurizr: true`の場合はローカルのJava（11以上）が、`d2: true`の場合はD2 CLI本体が必要です。

**`structurizr`だけ既定`false`です。** 内部で使う`structurizr-cli`一式（公式配布物）が約99MBあり、他のプラグイン（PlantUML約17.6MB・D2約13MB）と一桁違うため、使う場合は明示的に`true`にする必要があります。

**`sysml`（SysML v2）も既定`false`です。** これまで`sysml`フェンスをコードとして載せていた原稿の見た目を、変えないためです。`true`にすると、OpenSysMLの`sysml`コマンドと、D2 CLIの両方が必要です。

`*_auto_download`は、これらの実行に必要なツール（ブラウザ／Java／D2／structurizr-cli）がシステムに見つからない場合の振る舞いを別軸で制御します。

| 設定 | trueの時 | falseの時 |
| --- | --- | --- |
| `mermaid_auto_download` | Playwright自身のChromiumをダウンロード（**約700MB**） | エラーで終了（システムのChrome/Edgeを自分でインストールする） |
| `plantuml_auto_download` | Eclipse Temurin JREをダウンロード（約50MB） | エラーで終了（Java 11以上を自分でインストールする） |
| `d2_auto_download` | D2公式CLIバイナリをダウンロード（約13MB） | エラーで終了（D2を自分でインストールする） |
| `structurizr_auto_download` | Java（未検出時、約50MB）とstructurizr-cli一式（約99MB）をダウンロード | エラーで終了（Java 11以上を自分でインストールする） |
| `sysml_auto_download` | OpenSysMLの`sysml`をダウンロード（約24MB） | エラーで終了（OpenSysMLを自分でインストールする） |

既定値が非対称（mermaidはfalse、plantuml・d2はtrue）なのは、ダウンロードされる実体のサイズが一桁以上違うためです。Mermaidの描画に失敗して`mermaid_auto_download: true`にしたくなった場合は、約700MBのダウンロードが実行されることを理解した上で設定してください（詳細は「図表（Mermaid / Graphviz / PlantUML / D2 / Structurizr / Pikchr / CeTZ / Fletcher / SVG）」の章、README）。

**`diagram_trim`だけ、他とは性質が違います。** mermaid/plantuml/d2/structurizrが生成したSVGの余白を、実際に描かれている範囲へ自動で縮める機能（トリミング、#315）の、グローバルな既定値です。`resvg_py`・`Pillow`という追加のpipパッケージが必要で（`pip install resvg_py Pillow`）、既定はまだ実績が少ないため`false`（opt-in）です。個別の図だけ有効・無効にしたい場合は、`{trim=true}`/`{trim=false}`をフェンス属性として書きます（「図表」の章の「余白のトリミング」を参照）。

**`plugins:`配下に、ここに載っていないキー（綴りミス等）を書くと、エラーで終了します。** 近い既知キー名（例: `plantuml_auto_downlaod` → `plantuml_auto_download`）があれば、その提案もあわせて表示されます。書いた設定が黙って無視され、原因の分からないまま既定動作にフォールバックすることを防ぐためです（`document:`/`output:`/`template:`/`inputs:`と、`config.yaml`のトップレベルのキーについても同様です）。

# inputs: 原稿ファイルの基準ディレクトリ

```yaml
inputs:
  dir: "."
```

`chapters` に列挙するファイル名は、この `dir`（`config.yaml` からの相対パス）を基準に解決されます。

# variables: 本文へ値を差し込む

Markdown本文中の `{{KEY}}` を、ビルド時に `config.yaml` の値へ置換します。バージョン番号やビルド番号を、前処理スクリプトなしで差し込めます。

```yaml
variables:
  VERSION: "1.2.0"                              # 文字列で直接指定
  BUILD: {env: CI_BUILD_NUMBER, default: local} # 環境変数から取得。未設定なら default
  RELEASE: {env: RELEASE_NAME}                  # default が無く、未設定ならエラー
```

```markdown
本書はバージョン {{VERSION}}（ビルド {{BUILD}}）です。
```

- 対象は `.md`/`.markdown` の章です。見出し・表・コードフェンス・図の中、front-matterの値にも効きます。`config.yaml` 自身の値（`document.title` 等）と、Markdown以外の章（コード・CSV等）は対象外です。
- キーは英数字とアンダースコアで、先頭は数字にできません。値は1行です。
- `1.10` のような値は、YAMLで数値 `1.1` として読まれます。バージョン番号は引用符で囲んでください。
- `{{ message }}` のように空白を含む形は置換の対象外で、そのまま書けます。`{{KEY}}` の形の文字列をそのまま出したいときは、`\{{KEY}}` と書きます。
- 定義していないキーを使うと、綴りミスに気づけるよう、ファイル名と行番号を表示してエラー終了します。
- `variables:` を書かない場合、`{{...}}` には一切触れません。
- コマンドの実行結果を使いたいときは、環境変数に入れて `env` で渡します（例: `CI_BUILD_NUMBER=$(git rev-parse --short HEAD) text-compositor`）。

# fonts: 追加のフォント

PDFで使うフォントは、Noto Sans JPと、コードブロック用の等幅フォント（Noto Sans Mono CJK JP）と、Typst内蔵のフォントだけです（環境で見た目が変わらないよう、システムのフォントは使いません。2つのフォントは、初回のビルドで取得します）。等幅フォントは、韓国語（ハングル）・簡体字の字も持つため、本文中のそれらも、等幅の字形で表示されます。絵文字などは、どのフォントにも無く、空の四角（□）で出ます。`fonts.dir`にフォントのフォルダを書くと、そのフォルダのフォントを足せます。

```yaml
fonts:
  dir: fonts            # 文字列、または、フォルダのリスト
  # dir: [fonts, ../shared-fonts]
```

- フォルダは、`config.yaml`の場所を基準にします。`.ttf`・`.otf`・`.ttc`・`.otc`が使えます。
- テンプレートを変える必要はありません。Typstは、指定したフォント（`Noto Sans JP`）に文字が無いとき、使えるフォント全体から、その文字を持つものを、自動で探します。
- 図（Mermaid・Graphviz等）の中の文字にも効きます。フォントを変えると、図は描き直されます。
- フォルダが無い、または、フォントファイルが1つも無いときは、警告を出します。
- どのフォントにも無い文字（ハングル・CJKの漢字・絵文字）があると、種類ごとに1つの警告を出します。警告には、最初の行（`ファイル名:行`）と、例の文字が付きます。
- PDF出力だけが対象です。HTML出力（Obunzu）は、ブラウザのフォントを使います。

# lint: 原稿の警告のON/OFF

text-compositorは、原稿を調べて、直したほうがよい箇所を警告で示します（lint）。意図した書き方がノイズになる原稿のために、lintごとに切れます。

```yaml
lint:
  bold: false           # 効かなかった太字（**...**）の警告を、出さない。省略時は、すべてON
```

- 名前は、`bold`（効かなかった太字の警告。「Markdownの基本」の「太字が効かないとき」を参照）です。lintが増えたときは、同じ書き方で、名前を足します。
- 書かなかったlintは、ONです。未知の名前や、`true`・`false`以外の値は、エラーになります。
- 切ると、検出の処理自体を飛ばします。本文は、変わりません。
- Python APIは、`build(..., lint={"bold": False})`・`render_html(..., lint={"bold": False})`です。

