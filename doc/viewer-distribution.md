# Obunzu: Windows向けの配布物（#168）

Pythonをインストールしていない環境でも動く、Obunzu（Viewer。[#165](https://github.com/tokudiro/text-compositor/issues/165)）の配布物の、形式・同梱物・作り方・更新の方法をまとめる。

## 配布の形式

- **ポータブルなZIP**（`Obunzu-Markdown-Viewer-<バージョン>-win-x64.zip`）。展開して、`obunzu-markdown-viewer.exe`を起動する。インストーラは、作らない（インストールも、レジストリへの書き込みも、要らない。削除は、フォルダごと消すだけ）。
- ZIPの大きさは、**約349 MB**。展開後は、**約787 MB**（2026-12-08の手元のビルドの実測。`sysml`の同梱（[#687](https://github.com/tokudiro/text-compositor/issues/687)。展開後約62 MB）と、部品の更新を含む。以下の経緯の数値は、同梱前のもの）。Electron（Chromium）が、展開後の半分強を占める。この大きさは、許容する（[#180](https://github.com/tokudiro/text-compositor/issues/180)。削減は、行わない）。Typstを通す処理のための同梱（`typst`・フォント・パッケージ。[#263](https://github.com/tokudiro/text-compositor/issues/263)）で、約164 MBから約468 MBへ増え（ZIPで+35 MB）、PlantUML・D2・Structurizr・Mermaidの同梱（[#290](https://github.com/tokudiro/text-compositor/issues/290)・[#310](https://github.com/tokudiro/text-compositor/issues/310)）で、さらに展開後+約217 MB（Java・plantuml.jar・D2・structurizr-cli・mermaid.min.jsの合計。実測は下の表）、**ZIPで+約93 MB**（約200 MBから約293 MBへ）増えた。
- コード署名は、していない。そのため、Windowsの「SmartScreen」が、初回の起動で、警告を出す可能性がある（推測）。署名は、必要が出たときに、別に検討する。

```text
Obunzu-Markdown-Viewer-0.4.10-win-x64/
  obunzu-markdown-viewer.exe                 Electronのアプリ（アイコン・バージョン情報つき）
  resources/app.asar         Viewerのコード（src/・assets/）
  python-embed/              組込版Python（python.orgのembeddable package）
    Lib/site-packages/       必要最小限のパッケージ + typst + text_compositor
  fonts/                     Noto Sans JP・Noto Sans Mono CJK JP（それぞれ、Regular・Bold）と、そのライセンス
  typst-packages/            Typstのパッケージ（preview/<名前>/<版>/。diagraph・kip・cetz・fletcher・timeliney・finite・mitex・note-me・oxifmt）
  jre/                       Eclipse Temurin JRE（PlantUML・Structurizrが使うJava。#290）
  plantuml/plantuml.jar      PlantUML本体（MIT版。#290）
  d2/d2.exe                  D2公式CLIバイナリ（#290）
  sysml/sysml.exe            OpenSysMLの公式の実行ファイル（SysML v2の図。#687）
  structurizr-cli/lib/       Structurizr CLI（絞り込み版。#290）
  mermaid/mermaid.min.js     Mermaid公式配布の単一バンドルJS（#310）
  vega/vega.min.js, vega-lite.min.js   Vega・Vega-Lite公式配布の単一バンドルJS（#351）
  wavedrom/wavedrom.min.js, default.js   WaveDrom公式配布のJSとスキン（#392）
  bytefield/lib.js           Bytefield-svg公式配布のJS（EPL-2.0。#300）
  vscode/obunzu-preview.vsix VS Codeの拡張（#699。scripts/build-vsix.jsで作り、メニューから入れる）
  licenses/                  サードパーティのライセンス表記
  LICENSE, LICENSES.chromium.html   ElectronとChromiumのライセンス
```

## 同梱するもの・しないもの

方針は、「Viewerの動作に必要なものだけを、事前に入れる。それ以外は、必要になったときに、取得または案内する」（利用者の要望）。**Mermaid・PlantUML・D2・Structurizrの図を同梱した（下記）ことで、初回起動時の追加ダウンロードは、無くなった**（`playwright`だけは、方針どおり同梱しない。下の「Mermaidについて」）。

| 種類 | 扱い | サイズ（展開後） |
|------|------|------------------|
| Electron（Chromium） | 同梱 | 約367.5 MB |
| Viewerのコード（`resources/`） | 同梱 | 0.1 MB |
| 組込版Python 3.14.10 | 同梱 | 約23.5 MB |
| Pygments（`site-packages/pygments`。BSD-2-Clause） | **同梱**（[#218](https://github.com/tokudiro/text-compositor/issues/218)）。設定ファイル・ソースコード・Markdownのコードブロックの、シンタックスハイライトに使う。純粋なPython | 展開後に約8.6 MB。ZIPでは、約3.3 MBの増加（実測。294.5 MB → 297.8 MB） |
| Pythonのパッケージ（`markdown-it-py`・`mdurl`・`mdit-py-plugins`・`PyYAML`・`platformdirs`・`truststore`）と、`text_compositor` | 同梱 | 約2.3 MB（`text_compositor`は0.6 MB、`markdown_it`は0.4 MB、`yaml`は0.7 MB） |
| **`typst`**（Typstのコンパイラ。Pythonのパッケージ） | **同梱**（[#263](https://github.com/tokudiro/text-compositor/issues/263)。[#237](https://github.com/tokudiro/text-compositor/issues/237)で決めた） | 約59.6 MB（ZIPで約27 MB） |
| Noto Sans JP（`fonts/`。RegularとBold） | **同梱**（#263） | 8.8 MB |
| Noto Sans Mono CJK JP（`fonts/`。RegularとBold。コードブロック用の等幅フォント。[#511](https://github.com/tokudiro/text-compositor/issues/511)） | **同梱**（OFL-1.1。Noto Sans JPと同じリリース） | 約32 MB（Regular 15.7 MB・Bold 16.2 MB。実測） |
| Typstのパッケージ（`typst-packages/`。`diagraph` 0.3.8・`kip` 0.1.0（Pikchr。#213）・`cetz` 0.5.3と0.4.2と0.4.1と0.3.4・`fletcher` 0.5.8・`timeliney` 0.4.0（#294）・`finite` 0.5.1（#292。`diagraph-layout` 0.0.1・`t4t` 0.4.3を含む）・`oxifmt` 0.2.1と1.0.0（CeTZ・Fletcher。#236）・`mitex` 0.2.7（数式。#183）・`note-me` 0.6.0） | **同梱**（#263） | 約7 MB（`kip`は、WASMを含み、約1.4 MB。CeTZ・Fletcher・timeliney・finiteと、その依存は、約3.8 MB。`diagraph-layout`は、約1.1 MB） |
| Java（Eclipse Temurin JRE 21。`jre/`。PlantUML・Structurizrが使う） | **同梱**（[#290](https://github.com/tokudiro/text-compositor/issues/290)） | 約144.5 MB |
| PlantUMLの`plantuml-mit-1.2026.10.jar`（`plantuml/`） | **同梱**（#290） | 約17.4 MB |
| D2のCLI v0.9.0（`d2/`） | **同梱**（#290） | 約40.8 MB |
| Structurizr CLI（絞り込み版。`structurizr-cli/`） | **同梱**（#290） | 約13.5 MB |
| OpenSysMLの`sysml` v0.13.0（`sysml/`。SysML v2の図） | **同梱**（[#687](https://github.com/tokudiro/text-compositor/issues/687)）。公式の実行ファイルを、改変せずに入れる。本体はApache-2.0で、EPL-2.0の標準ライブラリと、LGPL-2.1以降のlibavoidを含む。各ライセンス全文（`licenses/sysml/`。Goの依存の分を含む）と、ソースの入手先・差し替え方（`THIRD-PARTY-NOTICES.md`）を添える | 約62.2 MB |
| `mermaid.min.js`（`mermaid/`） | **同梱**（[#310](https://github.com/tokudiro/text-compositor/issues/310)） | 約5.5 MB |
| `vega.min.js`・`vega-lite.min.js`（`vega/`。BSD-3-Clause） | **同梱**（[#351](https://github.com/tokudiro/text-compositor/issues/351)）。Vega・Vega-Liteは、Mermaidと同じく、Electronで描画する | 約0.7 MB |
| `wavedrom.min.js`・`default.js`（`wavedrom/`。MIT） | **同梱**（[#392](https://github.com/tokudiro/text-compositor/issues/392)）。WaveDromは、Vegaと同じく、Electronで描画する | 約0.1 MB |
| `lib.js`（`bytefield/`。**EPL-2.0**） | **同梱**（[#300](https://github.com/tokudiro/text-compositor/issues/300)）。Bytefield-svgは、Vegaと同じく、Electronで描画する。EPL-2.0は、ライセンス全文（`licenses/Bytefield-svg-LICENSE.txt`）と、ソースの入手先（`THIRD-PARTY-NOTICES.md`）を添える。改変しない | 約0.9 MB |
| ライセンス表記 | 同梱 | 0.1 MB未満 |
| **`playwright`**（Mermaid用のブラウザ操作） | **同梱しない**。Mermaidは、Electronで描画する（下記） | 約106 MB（外した分。うち、Node.jsのドライバが約88 MB） |

### Typstを通す処理のための同梱（#263。#237で決めた）

- **なぜ同梱するか**: Typstを通す図・機能（Graphviz・Pikchr・CeTZ・数式など。[#237](https://github.com/tokudiro/text-compositor/issues/237)）を、Obunzuでも、PDFと同じ経路で扱えるようにするため。ツール群の方針3（配布物に、可能な限り、全部入り）に沿って、ネットワークなしで動くようにする。Typstを通す機能は、Graphvizが最初である（[#264](https://github.com/tokudiro/text-compositor/issues/264)。下の「Graphvizについて」）。その後、Pikchr（#213）・CeTZ・Fletcher（#236）・timeliney（#294）・finite（#292）を加えた。数式（#183。`mitex`）も、同じ仕組みで描く。
- **フォント**: `fonts/`に、Noto Sans JP（RegularとBold。CLIと同じ版・SHA256）と、そのライセンス（OFL-1.1）。Typstは、`ignore_system_fonts=True`と`font_paths`で、このフォントだけを使う（CLIのPDFと同じ見た目）。
- **パッケージ**: `typst-packages/preview/<名前>/<版>/`に、**実際に使う版だけ**（`text_compositor/templates/_common.typ`が`@preview/...`で読む版と、Pikchrの`kip`＝`text_compositor/pikchr_render.py`の`KIP_VERSION`と、`cetz`・`fletcher`・`timeliney`・`finite`＝`text_compositor/cetz_render.py`の`CETZ_VERSION`・`FLETCHER_VERSION`・`TIMELINEY_VERSION`・`FINITE_VERSION`）。Fletcherが内部で使う`cetz` 0.3.4と`oxifmt`、timelineyが内部で使う`cetz` 0.4.1（`TIMELINEY_CETZ_VERSION`）、finiteが内部で使う`cetz` 0.4.2（`FINITE_CETZ_VERSION`）・`diagraph-layout`・`t4t`も、推移的な依存として、同梱する（欠けると、初回の取得が、必要になる）。Typstの`package_cache_path`で指すため、初回のダウンロードは要らない。**CeTZ（LGPL-3.0以降）は、同梱する**（[#236](https://github.com/tokudiro/text-compositor/issues/236)で決めた。LGPLの条件は、再配布する側にかかる）。改造せず、別のフォルダ（`typst-packages/preview/cetz/<版>/`）のまま入れるため、利用者は、フォルダごと、差し替えられる。LGPLの全文と著作権表示は、そのフォルダの`LICENSE`。ソースの入手先（Typst Universe・GitHub）は、`licenses/THIRD-PARTY-NOTICES.md`に書く。方針①（商用利用が無償）と、両立する。
- **ワーカーへの伝え方**: Electronが、ワーカーを起動するとき、`fonts/`と`typst-packages/`があれば、環境変数`TEXT_COMPOSITOR_FONT_DIR`・`TEXT_COMPOSITOR_TYPST_PACKAGES`で教える（`viewer/src/python.js`）。ワーカー（Python）は、`ensure_fonts()`が、そのフォルダのフォントを使い（ダウンロードしない）、Typstのコンパイルが、そのフォルダを`package_cache_path`に渡す。CLIは、この環境変数を使わず、従来どおり（取得して、キャッシュ）。
- **ライセンス**: `typst`（Apache-2.0）は、Pythonのパッケージのライセンスとして、`licenses/`に入る。Noto Sans JPは`fonts/LICENSE`、Typstのパッケージは、それぞれのフォルダの`LICENSE`（MIT。CeTZは、LGPL-3.0以降）。`licenses/THIRD-PARTY-NOTICES.md`が、一覧にする。
- **確認**（`check-dist.js`）: 使い捨ての空のユーザーフォルダと、遮断したネットワーク（使えないプロキシ）で、同梱の`typst`が、同梱のフォントとパッケージだけで、`diagraph`と`kip`（Pikchr）と`cetz`・`fletcher`・`timeliney`・`finite`と`mitex`と`note-me`と日本語を使った文書を、コンパイルできる。CeTZの`LICENSE`が、LGPLの全文であることも確かめる。対照として、パッケージのフォルダを教えないと、同じ環境で失敗する（ユーザーのキャッシュに頼っていない証拠）。`check-embed-dependencies.py`は、`typst`の拡張モジュール（`_typst.pyd`）も調べる（Windows標準の`bcryptprimitives.dll`・`combase.dll`・`secur32.dll`を、許可リストに加えた）。
- **`typst`の`import`**: `build.py`は、`typst`を、初めて使うとき（Typstのコンパイル）に、`import`する（`_LazyTypst`。#168。今は`typst_runtime.py`）。そのため、Typstを通す図（Graphviz・Pikchr・CeTZ・Fletcher・timeliney・finite）と数式を含まないHTML出力は、`typst`を`import`しない（起動が速い）。これらは、Typstのパッケージで描くため（#264・#213・#236・#294・#292・#183）、`typst`が要る。pipで入れる場合も、`typst`は必須の依存である。`typst`なしで、Typstを通さない文書のHTML出力が動くこと（`tests/test_distribution.py`）は、変わらない。
- 配布物の依存は、`viewer/dist-requirements.txt`に、版を固定して書く。`pyproject.toml`の依存と、ずれていないことを、テストで確認する。フォントとパッケージの版が、ツール本体（`deps.py`・テンプレート）と、ずれていないことも、テストで確認する（`tests/test_bundled_typst_assets.py`）。

### PlantUML・D2・Structurizr・Mermaidのための同梱（#290・#310）

- **なぜ同梱するか**: もともとPlantUML・D2・Structurizr（Java含む）・Mermaidは、初回の描画時に、`text_compositor`が、ユーザーキャッシュ（`%LOCALAPPDATA%\text-compositor\Cache\`）へ取得していた（Structurizrは、既定で無効。#212）。「ZIPを展開して起動するだけで、別のインストールなしに、対応する図を描ける」という目標（仕様書2章）に対して、これが唯一残っていた未同梱物だった。Typstを通す処理の同梱（#263）と同じ考え方（ツール群の方針3。ネットワークなしで動くようにする）で、残りをすべて同梱した。これにより、**Obunzuの初回起動時の追加ダウンロードは、ゼロになった**（Mermaid自身は、常にElectronの描画のため、Chromiumのダウンロードにはならない。下の「Mermaidについて」）。
- **中身**: `jre/`（Eclipse Temurin JRE。PlantUML・Structurizrが共用）、`plantuml/plantuml.jar`、`d2/d2.exe`、`structurizr-cli/lib/`（公式配布は約99 MBだが、DSLの解析・PlantUMLへの書き出しに要るjarだけ約13.5 MBまで絞り込んだ。使わないのは、Kotlin/JRuby/Groovyのスクリプト形式ワークスペース定義向けと、ソースコードからのコンポーネント自動検出＝javaparser向けのjar。除いても、`export -format plantuml`の出力が変わらないことを、手元で確認した）、`mermaid/mermaid.min.js`。いずれも、CLIと同じ版・URL・SHA256（`text_compositor/deps.py`）を使う。
- **ワーカーへの伝え方**: Typstのフォント・パッケージ（#263）と同じ仕組み。Electronが、ワーカーを起動するとき、上のフォルダがあれば、環境変数（`TEXT_COMPOSITOR_JAVA_BIN`・`TEXT_COMPOSITOR_PLANTUML_JAR`・`TEXT_COMPOSITOR_D2_BIN`・`TEXT_COMPOSITOR_STRUCTURIZR_CLI_LIB`・`TEXT_COMPOSITOR_MERMAID_JS`）で教える（`viewer/src/python.js`）。ワーカー（Python）側は、`_ensure_plantuml_tools()`・`_ensure_structurizr_tools()`・`_ensure_d2_bin()`・`ensure_mermaid_js()`が、この環境変数のパスを、システムの検出・自動ダウンロードより先に使う。CLIは、この環境変数を使わず、従来どおり（システムを探し、無ければ取得して、キャッシュ）。
- **Structurizrは、Obunzuでは常に有効**: text-compositor本体（PDF）では、Structurizrは既定で無効（`structurizr-cli`が重いため。#212）で、`plugins: { structurizr: true }`と明示する必要がある。Obunzuは、同梱しているため、`viewer/src/main.js`が、常にこれを指定する（他の図と同じ扱いになる）。
- **ライセンス**: PlantUML・D2・Java（JRE）は、それぞれのライセンス全文を`licenses/`に入れる（PlantUML・MermaidはGitHub上のLICENSEを別途取得・固定、D2・JRE自身が同梱するものをそのまま使う）。**`trove4j`（structurizr-cliが使う、LGPL-2.1以降のライブラリ）は、改造せず、別のjarファイル（`structurizr-cli/lib/trove4j-*.jar`）のまま入れる**（CeTZと同じ考え方。#236）。ソースの入手先（GitHub）は、`licenses/THIRD-PARTY-NOTICES.md`に書く。
- **確認**（`check-dist.js`）: PlantUML・D2・Structurizrの図を含む文書が、`runCase`の最小環境（システムのJava・D2への手がかりが、そもそも無い）のまま、エラーなく表示され、画像として読み込まれること。
- 配布物が同梱するURL・SHA256が、ツール本体（`deps.py`）と、ずれていないことを、テストで確認する（`tests/test_bundled_diagram_tools.py`）。同梱した版は、他の同梱物と同じく、`check-pins.py`の週次確認の対象にする（Structurizr CLIは、これを機に、確認の対象へ加えた）。

### Mermaidについて（Electronで描画する。#207）

**Mermaidは、Electron自身のChromiumで描画する**。Pythonの`playwright`（約106 MB）と、システムのChrome・Edgeは、要らない。

- **仕組み**: Pythonのワーカーが、Mermaidのフェンスに出会うと、標準出力（JSON行）で、描画をElectronに依頼する。Electronは、非表示のウィンドウに、`mermaid.min.js`を読み込み、`mermaid.render()`でSVGにして、標準入力で返す（プロトコルは、仕様書14章）。`mermaid.min.js`は、同梱の`mermaid/mermaid.min.js`を使う（#310。ダウンロードしない）。描画用のウィンドウは、最初の図で、1回だけ作る（起動を遅くしないため）。
- **速さ**（実測。2回目以降は、SVGが、キャッシュされる。実測したときは、原稿の隣の`.text-compositor/cache/`。今のViewerの既定は、アプリの領域の`cache/`。[#258](https://github.com/tokudiro/text-compositor/issues/258)）:

| | 従来（Python + `playwright` + Chrome・Edge） | Electronで描画 |
|---|---|---|
| 最初のMermaidの図を含む変換（`check-auto-reload.js`。図を1つ変えた場合） | 1.6〜1.8秒 | **約0.47秒**（描画用のウィンドウの準備を含む） |
| 配布物で、Mermaidの図を2つ含む文書の、初回の変換 | （配布物では、動かなかった） | 約0.31〜0.35秒 |
| 2回目以降（図を変えた場合） | 約0.2秒 | 約0.2秒（変わらない） |

- **配布物での確認**: `check-dist.js`が、`playwright`もシステムのブラウザもない配布物で、2つのMermaidの図が表示されること、構文エラーが原稿の行つきで帯・一覧に出ること、組込版Pythonが、HTTPSで`mermaid.min.js`を取得できること（SHA256が一致）を、確認する。
- **Electronの外**（CLI・Python API）は、従来どおり、`playwright`を使う（環境変数`TEXT_COMPOSITOR_MERMAID_HOST=1`でワーカーを起動したときだけ、Electronに任せる）。
- **配色**は、従来と同じ設定（`htmlLabels: false`。Mermaidの既定のテーマ）にした。そのため、ダークの文書では、図の線・矢印・ラベルが、暗い背景に溶けて、読みにくい（従来から同じ。#207の確認で気づき、[#209](https://github.com/tokudiro/text-compositor/issues/209)にした）。

### Graphvizについて（同梱のtypstと`diagraph`で描く。#264）

**Graphvizは、Typstのパッケージ`diagraph`で描く**。PDFと同じ経路のため、Obunzu・PDF・CLI（Python API）で、同じ図になる。システムの`dot`は、要らない。以前は、Electronの非表示のウィンドウで、Viz.js（GraphvizのWebAssembly版。約1.3 MB。初回に取得）を動かしていた（[#181](https://github.com/tokudiro/text-compositor/issues/181)）。

- **仕組み**: ワーカー（Python）が、同梱の`typst`で、`diagraph`を実行して、SVGにする（`text_compositor/graphviz_render.py`）。Electronには、依頼しない（`render_graphviz`のイベントは、ない）。`typst.Compiler`は、ワーカーの間、使い回す。フォントとパッケージは、同梱の`fonts/`・`typst-packages/`を使うため、ネットワークは要らない。
- **取得**: なし。Viz.jsの取得（`viz-global.js`）は、なくなった。配布物の大きさも、変わらない（`typst`・フォント・`diagraph`は、#263で同梱済み）。
- **速さ**（実測。開発機。[#264](https://github.com/tokudiro/text-compositor/issues/264)）: `Compiler`の準備は、最初の1回だけ約40〜60 ms。図1つは、14〜29 ms（25ノード・約40辺で59 ms）。実アプリで、Graphvizの単体ファイルを開いてから、表示までは、約120〜170 ms（`check-open-files.js`）。
- **日本語のラベル**: 箱の幅が、文字に合う。文字幅の補正の処理（`viewer/src/graphviz-host.js`）は、要らなくなり、削除した。
- **SVGの扱い**: 文字は、輪郭（`<use>`）で、フォントに依存しない。ライト・ダークの両方で、`<img>`として表示できる（ダーク配色の反転も、効く。#209）。大きさは、`pt`。
- **ライセンス**: `diagraph`は、MIT。`typst-packages/`に、`LICENSE`つきで同梱している（#263）。Viz.js・Graphviz・Expatの表記は、同梱しなくなったため、`THIRD-PARTY-NOTICES.md`に、載せていない。
- **制限**: `diagraph`は、Graphvizの一部の記法を、描けない（`shape=record`・`Mrecord`、図全体の`label`、HTMLラベルのはみ出し、ラテン文字のノード名の字体）。PDFも同じ。`record`と図全体の`label`は、警告する（仕様書14章。使い方は、`doc/usage/08_diagrams.md`）。
- **構文エラー**: `diagraph`の`Diagraph error: syntax error in line N`を、原稿の行（フェンスの開始行＋N）にして、診断にする。Viz.jsより、位置の情報が、少ない。
- **環境変数`TEXT_COMPOSITOR_MERMAID_HOST`**: Mermaidだけの意味になった（Graphvizは、Electronに任せない）。名前は、互換のため、据え置いた。

## ZIPの展開時間の調査（[#335](https://github.com/tokudiro/text-compositor/issues/335)。改善は見送り）

一般的なノートPCで、展開が遅いという指摘を受けて調べた。**結論は、改善を見送る。Full版・Lite版の分け方や、追加パック方式、7z形式の配布は、インストーラーを作成するときに、あわせて検討する。** 次は、そのときの材料である（v0.4.1。計測は、性能の高い開発機。ウイルス対策などの影響が大きい一般的なノートPCでは、再現できていない）。

- **ファイル数は、主因ではない。** 全体で1,109ファイル: `python-embed/` 454（88 MB）、`jre/` 315（146 MB）、`typst-packages/` 207（5 MB）、`locales/` 55（49 MB）、その他78（約400 MB。`obunzu-markdown-viewer.exe` 235 MB、D2 41 MB、PlantUML 17 MBなど）。容量が支配的である。
- **展開時間**（ZIP 293.5 MB → 展開後 687 MB）: `tar` 4秒、.NETの`ZipFile` 4秒、`Expand-Archive` 7秒、7-Zip 7秒、エクスプローラーと同じ処理 15秒（Mark of the Web付きのZIPで 17秒）。エクスプローラーと同じ処理は、展開後の全ファイルに、Mark of the Webを引き継ぐ（`tar`・.NETは引き継がない）。
- **圧縮**: ZIPは、Deflateで、206ファイルは無圧縮（Store）。7z形式（LZMA2）では、206.8 MB（ZIPの約7割）で、展開は12.6秒。ただし、Windows標準のエクスプローラーは、7zを開けない。
- **一般的なノートPCで遅い原因**（推測。未確認）: ファイルごとのウイルス対策の検査、遅い記憶装置、エクスプローラーの展開の遅さ。
- **削減候補**（いずれも、実施していない）:

| 案 | 削減量 | 備考 |
| --- | --- | --- |
| `locales/`を、`en-US`と`ja`だけにする | 約47.6 MB（測定） | 低リスク |
| JREの`classes_nocoops.jsa`を削る | 約11.9 MB（測定） | 低リスク（32 GB超のヒープ用の起動高速化ファイル） |
| JREを`jlink`で絞る | 約50〜60 MB（見積もり。未検証） | ビルド時にJDK 21の取得が要る。PlantUMLが`java.desktop`を使う |
| Java・PlantUML・Structurizr・D2を、別パックにする | 約230 MB | 「追加のダウンロードなしで、全部の図が使える」（#290）という方針の変更 |

## ライセンス表記

- 配布物の`licenses/`に、`THIRD-PARTY-NOTICES.md`（一覧）と、各ライセンスの全文を入れる。ビルドが、パッケージのメタデータ（`*.dist-info`）から、自動で作る。
- 内訳: 本体（MIT）、Python（PSF）、OpenSSL（Apache-2.0。全文を同梱）、`markdown-it-py`・`mdit-py-plugins`・`mdurl`・`platformdirs`・`PyYAML`・`truststore`（MIT）。ElectronとChromiumは、`LICENSE`と`LICENSES.chromium.html`（Electronの配布物に含まれるもの）。
- **`text_compositor`の`dist-info`**（[#235](https://github.com/tokudiro/text-compositor/issues/235)）: ビルドが、同梱の`text_compositor`に、最小の`text_compositor-<版>.dist-info/METADATA`（`Metadata-Version`・`Name`・`Version`だけ）を書く。版は、`pyproject.toml`から読む。これがないと、`text_compositor.__version__`（`importlib.metadata`で読む）が`0+unknown`になり、ワーカーの`ready`の版も同じになる。`pip install`でリポジトリを入れる方法は、ビルド用のパッケージの取得に依存し、`Scripts/`などの不要なファイルも入るため、採らない。ライセンスの一覧では、この`dist-info`を飛ばし、`Obunzu / text-compositor`の行を、二重にしない。`check-dist.js`が、ワーカーの`ready`の版が`package.json`と一致することを、確認する。
- **未完の点**: 組込版Pythonに含まれる`libffi`・`expat`・`SQLite`・`LibTomMath`・Zstandardのバインディング（3.14で追加）・Microsoftの実行時ライブラリは、名前・ライセンス・参照先の記載に留め、全文は付けていない（python.orgの配布物と、同じ扱い）。厳密に全文を付ける必要があるかは、未確認。

## 作り方

前提: Windows、Node.js 22.12以上、インターネット接続、pipが使えるPython（ビルド用。どの版でもよい。組込版Pythonの版と、配布物のパッケージは、`--platform`の指定で、決まる）。CIでも、同じ手順で作る（下の「CIとリリース」）。

```bash
cd viewer
npm ci
npm run build-dist
```

- `dist/Obunzu-Markdown-Viewer-<バージョン>-win-x64.zip`と、展開済みの`dist/stage/Obunzu-Markdown-Viewer-<バージョン>-win-x64/`ができる。ビルドの終わりに、同梱物のサイズの内訳を表示する。
- ビルド用のPythonは、環境変数`PYTHON_FOR_BUILD`、なければ`TEXT_COMPOSITOR_PYTHON`、なければ`PATH`の`python`。
- 取得するもの（組込版Python・Apache-2.0の全文）は、SHA256を確認し、`dist/.cache/`に置く。Electronは、`@electron/packager`が取得する（ユーザーのキャッシュに置く）。
- バージョンは、`viewer/package.json`の`version`（text-compositorと同じ。[#194](https://github.com/tokudiro/text-compositor/issues/194)）。

### 検証

配布物の起動確認は、毎回は行わない。依存ライブラリや同梱物の変更など、起動して確かめる必要がある時だけ実行する。

```bash
cd viewer
node scripts/check-dist.js
```

まっさらな環境で確かめたい時は、同じ確認を、Windows Sandboxの中で実行する（[#552](https://github.com/tokudiro/text-compositor/issues/552)）。

```bash
cd viewer
node scripts/check-dist-sandbox.js
```

- 事前に、Windows Sandboxの機能を有効にする（管理者のPowerShellで`dism.exe /Online /Enable-Feature /FeatureName:Containers-DisposableClientVM /All`。再起動が要る）。
- 配布物と、手元の`node.exe`を共有し、配布物は、Sandboxの中にコピーしてから起動する。Sandboxは、確認が終わると閉じる（`--keep`で残す）。
- 結果と所要時間を、手元の画面に表示する。ログは、`viewer/dist/sandbox/out/`に残る。
- ObunzuのウィンドウはSandboxの中に出る。手元には、Sandboxのウィンドウが1つ開く。
- 実測（2026-12-26、開発機、0.4.10）: 起動から結果まで約2分（配布物のコピー2秒、確認106秒）。手元では60秒。機能を有効にした直後の初回は、起動に時間がかかった（合計3分。確認は途中で中断）。
- 「組込版Pythonが、HTTPSで`mermaid.min.js`を取得できる」の項目は、まっさらな環境で意味を持つ（[#741](https://github.com/tokudiro/text-compositor/issues/741)）。まっさらなWindowsは、ルート証明書を必要になった時に取り込むため、Pythonの既定の検証（OpenSSL）では、`CERTIFICATE_VERIFY_FAILED`で失敗する。取得の処理は、Windowsでは`truststore`で検証をWindowsに任せるので、成功する。Obunzuは`mermaid.min.js`を同梱するので、通常は取得しない。pip版と同じ取得の処理を確かめるために、残している。

展開した配布物を、**Pythonへの手がかり（`PATH`・`TEXT_COMPOSITOR_*`・`PYTHON*`）を、すべて外した環境**で起動して、確認する。

- 文書が表示される。
- ワーカーが、同梱の`python-embed/python.exe`で動いている。
- 日本語のフォルダ名・ファイル名の原稿が、表示できる。
- Mermaidの図が、Electronで描画され、表示される。構文エラーは、原稿の行つきで、一覧に出る。組込版Pythonが、HTTPSで、`mermaid.min.js`を取得できる。
- Vega-Lite・Vegaの図が、同梱のjsだけで、Electronで描画され、表示される。外部データ（`url`）の参照は、原稿の行つきで、一覧に出る（[#351](https://github.com/tokudiro/text-compositor/issues/351)）。
- WaveDromの図が、同梱のjsだけで、Electronで描画され、表示される。描けない仕様は、原稿の行つきで、一覧に出る（[#392](https://github.com/tokudiro/text-compositor/issues/392)）。
- Bytefieldの図が、同梱のjsだけで、Electronで描画され、表示される。構文の誤りは、行・桁つきで、一覧に出る。EPL-2.0の全文と、ソースの入手先が、同梱されている（[#300](https://github.com/tokudiro/text-compositor/issues/300)）。
- Graphviz（`dot`・`graphviz`）の図が、システムのGraphvizなしで、同梱の`typst`と`diagraph`で描画され、表示される。構文エラーは、原稿の行つきで、一覧に出る（ネットワークは、使わない）。

実測（2026-09-19、開発機）: すべて成功。起動（プロセスの開始から、文書の表示まで）は、5回で、0.82〜0.90秒。開発時（`npm start`）の0.86秒と、同じ範囲である。

### クリーンなWindowsでの確認

**開発機とは別のPCで、Pythonをアンインストールした環境でも、起動を確認した**（下の3）。ただし、Pythonが入ったことのないPCではない。当時は、Windows Sandboxを使っていなかった（いまは、上の`check-dist-sandbox.js`で使える）。次の3つで、確認した。

1. **環境から、Pythonへの手がかりを外して起動した**（上の`check-dist.js`）。開発機には、Pythonがインストールされているが、`PATH`・`TEXT_COMPOSITOR_*`・`PYTHON*`を外しても、ワーカーは、同梱の`python-embed/python.exe`で動く。組込版Pythonは、`python314._pth`で、`sys.path`が固定され、環境変数や、インストール済みのPythonの影響を受けない。
2. **組込版Pythonが、必要とするDLLを、すべて解析した**（`scripts/check-embed-dependencies.py`。`pefile`が要る）。`python.exe`・`python314.dll`・`*.pyd`が読み込むDLLは、**フォルダに同梱のもの**（`vcruntime140.dll`・`libcrypto-3.dll`など）か、**Windowsに標準で入っているもの**（`kernel32`・`advapi32`・`ws2_32`・`crypt32`など、と、Universal CRTを含むAPIセット）だけだった。Microsoft Visual C++の再頒布可能パッケージを、別にインストールする必要は、ない。
3. **別のPCで、Pythonをアンインストールした環境で、Obunzuが動いた**（2026-09-21。Windows 11。Obunzu v0.3.8。Mermaidの図が、表示された。Mermaid以外に確認した機能は、記録していない）。Mermaidの図は、組込版Pythonが、HTTPSで`mermaid.min.js`を取得し、Electronが描画するため、ネットワークへの接続と、描画も、この環境で確認できたことになる。1は、開発機で環境変数を外しただけだった。開発機とは別のPCで、Python本体を消した状態でも動くことは、これで確かめられた。

残る不確かさは、Electron本体（Chromium）の動作環境（Windows 10以降）と、ウイルス対策ソフトや、SmartScreenの挙動である（どちらも、この環境では、確認できない）。クリーンな環境で問題が出た場合は、報告を受けて、直す。
## CIとリリース（[#172](https://github.com/tokudiro/text-compositor/issues/172)）

### リリースの方針: text-compositor本体と、同時に出す

Obunzuは、**同じバージョンのtext_compositorを同梱**する（`build-dist.js`が、ビルドしたときのリポジトリの`text_compositor`を、ZIPに写す）。バージョンも、text-compositorと同じ値にそろえる決まりがある（`tests/test_viewer_version.py`）。そのため、**`v<バージョン>`のタグを1つだけpushして、両方を同時にリリースする**。利用者からは、「v0.3.5」が1つのReleaseにあり、使い方ガイドのPDFと、Obunzuの ZIPが、同じ版とすぐ分かる。

Obunzuだけの修正を出したいときも、原則は、**両方のパッチ版を上げる**（例: 0.3.5 → 0.3.6）。text-compositorは、中身が同じでも、新しい版がPyPIに出る（害は小さく、番号が1つで済む）。どうしても、Obunzuだけを出す場合の例外の道として、`obunzu-markdown-viewer-v<バージョン>`のタグも、残してある（下）。

### ワークフロー

text-compositor本体のテスト（`test.yml`）とは、別のワークフローにする。ツールも、成果物も違うため（[gui-viewer-design.md](gui-viewer-design.md)）。

| ファイル | 起動 | 内容 |
|---|---|---|
| `.github/workflows/viewer.yml` | `viewer/`・`text_compositor/`・`pyproject.toml`の変更を含むPR・`master`へのpush。ほかのワークフローからの呼び出し | Windowsで`npm test`（Node.jsのテスト）と、実際のPythonワーカーとの結合テストを実行する。権限は、読み取りだけ |
| `.github/workflows/viewer-release.yml` | 呼び出し（`release.yml`から）、`obunzu-markdown-viewer-v*`のタグのpush、手動実行 | テスト → 配布物（ZIP）のビルド。`obunzu-markdown-viewer-v*`のときだけ、Releaseの作成と添付まで行う（例外の道） |
| `.github/workflows/release.yml` | `v*`のタグのpush | 使い方ガイドのPDF（Releaseを作る）、PyPIへの公開、`build-viewer`（上の`viewer-release.yml`を呼び出す）、`attach-viewer`（ZIPを、同じReleaseに添付する） |

- **順序**: Releaseは、`build-usage-guide`が作る。`build-viewer`は、これを待ち（`needs`）、`attach-viewer`が、そのあとで、ZIPを添付する。同じタグに、2つのジョブが同時にReleaseを作って、競合しないため。
- **失敗したとき**: PDFとPyPIへの公開は、`build-viewer`を待たない。Obunzuのビルドが失敗しても、影響しない。失敗したジョブだけを、Actionsの「Re-run failed jobs」で、再実行できる。
- **CIで確認するもの**: Node.jsのテストと、実際のPythonワーカーとの結合（`viewer/test/worker-integration.test.js`。Markdown・CSV（`csv_header`）・存在しないファイルの`render_html`の往復と、ワーカーの常駐）。ワーカーとの結合テストは、Pythonの準備がない手元では、飛ばし、CIでは（`REQUIRE_WORKER_INTEGRATION=1`）、飛ばさず、失敗にする。
- **CIで確認しないもの**: ElectronのGUIの起動と、展開した配布物の起動（`check-dist.js`）。画面が要り、不安定になりやすいため、手元で行う。Mermaid・PlantUML・D2・Structurizrの実際の描画も、対象外（外部のツール＝Java・D2 CLIの実際の起動や、GUIでの表示確認が要るため）。
- **バージョンの確認**: タグは、`viewer/package.json`の`version`と、そろえる（`v<バージョン>`か、`obunzu-markdown-viewer-v<バージョン>`。そろっていなければ、ビルドの前に失敗する）。
- **PyPIとの分離**: PyPIのTrusted Publishingは、`release.yml`と`pypi`環境に紐づいている。`id-token`の権限は、`publish-pypi`だけが持つ。Viewerのビルド・添付のジョブ（`build-viewer`・`attach-viewer`）にも、`viewer-release.yml`にも、与えない。
- **「Latest」・本文**: `v*`のReleaseの本文と「Latest」は、`build-usage-guide`が決めた結果のまま（`attach-viewer`は、ファイルを添付するだけ。**未検証**。初回のリリースで、確認する）。例外の道（`obunzu-markdown-viewer-v*`）は、`make_latest: false`で作り、text-compositor本体のReleaseの「Latest」表示を、奪わない。

### リリースの手順（通常）

1. 版を上げる。次の**10か所**を、同じ値にする（旧版の数字は、`git grep`で探す。`pyproject.toml`と`viewer/package.json`・`viewer/package-lock.json`の一致は、`tests/test_viewer_version.py`が確認する）。
   - `pyproject.toml`
   - `viewer/package.json`、`viewer/package-lock.json`（2か所）
   - `text_compositor/worker.py`（先頭の説明にある、起動時のイベントの例）
   - `doc/spec.md`（起動時のイベント）、`doc/usage/13_python_api.md`（同じイベント）
   - `doc/viewer-distribution.md`（配布物のフォルダ名の例）、`doc/obunzu-guide/01_about.md`（説明書が基準にした版）
   - `vscode/package.json`（VS Codeの拡張。`viewer/test/vscode-extension.test.js`が、一致を確認する）
   - `sample/arc42-text-compositor/`（対象の版を書いている4ファイル）

   版上げだけのPRでも、`viewer/package.json`を触るため、Viewerのワークフローは動く。一方、`test.yml`は動かない（`development.md`）。ローカルで`pytest`を実行する。
2. 事前に、Actionsの「Viewer release」を、手動で実行する（`gh workflow run "Viewer release" --ref master`）。テストと、配布物のビルドが通り、成果物（`obunzu-markdown-viewer-win-x64`）として、ZIPを取得できる。Releaseは、作られない。
3. text-compositor側の事前の確認を行う。**PyPIは、同じ版を再アップロードできない**ため、タグを打つ前に、必ず行う。
   - `pytest`を実行する。
   - wheelは、`pyproject-build --wheel`で作る（`python -m build`は使わない。リポジトリ直下の`build.py`と、名前が衝突するため）。含まれるファイル（`templates/*.typ`など）を確認する。
   - 新しいvenvに、wheelをインストールして、主要な機能（表・layers・コードブロックなど、その版で入れたものを含む文書）を、HTMLとPDFで作ってみる。
4. 公開の前に、確認を取る。タグ`v<バージョン>`の`push`で、`release.yml`が、PyPIへ、**自動で公開する（取り消せない）**。`pypi`環境には、承認の保護が付いていない。
5. タグ`v<バージョン>`を、`master`に打って、pushする。`release.yml`が、PDFとPyPIと、Obunzuの ZIPを、順に、同じReleaseへ集める。ワークフローの成功を確認する。
6. Releaseの本文は、自動生成されたたたき台になる。公開後に、`gh release edit`で、英語と日本語の両方に、書き直す（次の「Releaseの本文」）。

#### Releaseの本文

英語と日本語の両方を書く（v0.3.0以降の形式）。直前のReleaseの本文（`gh release view v<前の版>`）を、雛形にする。

- 先頭に、言語の切り替えリンク（`[English](#english) | [日本語](#日本語)`）を置く。続けて、`# English`と`# 日本語`の2節を置き、各節に、同じ見出し構成（機能のカテゴリ・注意点）を書く。日本語の節は、[development.md](development.md)の書き方に従う。
- 末尾の`What's Changed`（マージ済みPRの一覧）と`Full Changelog`は、言語共通で、1回だけ置く。
- **本文をつなぐときは、改行を保つ。** PowerShellで、`gh release view --jq .body`の出力（行の配列）を、`+`でつなぐと、改行が空白に変わり、`What's Changed`の一覧が、1つの段落に崩れる（v0.4.5で実際に起きた）。一覧は、`gh api repos/<owner>/<repo>/releases/generate-notes -f tag_name=v<版> -f previous_tag_name=v<前の版>`で作り直し、ファイル（Python）で、改行を保って連結する。`gh release edit --notes-file`のあと、取得し直して、1PR1行になっていることを確認する。
- ZIPの大きさは、Releaseに添付された、ファイルの`size`（10進のMB）を書く。手動実行（Viewer release）の成果物は、約2 MB小さい。
- セキュリティ更新（同梱した部品の更新を含む）があれば、その旨と、更新した部品・版を書く（「利用者への知らせ」）。

### Obunzuだけを出す（例外）

1. Obunzuだけの修正を入れ、`pyproject.toml`と、`viewer/package.json`・`viewer/package-lock.json`の`version`を、同じ値に上げる（バージョンを、そろえる決まりは、この場合も同じ）。`pyproject.toml`の版は、上がるが、PyPIには、公開されない（次の`v`のタグのときに、公開される）。
2. タグ`obunzu-markdown-viewer-v<バージョン>`を、`master`に打って、pushする。`viewer-release.yml`が、テスト → ビルド → Releaseの作成と添付を、行う。

ビルドで使う`tar`は、Windows標準の`System32\tar.exe`を、明示する。GitHub ActionsのWindowsのランナーは、PATHの先頭に、Gitに付属のGNU tar（zipを扱えない）があることがあるため。

## 更新の方法

- **新しいZIPを取得して、展開し直す**（フォルダごと置き換える）。自動更新は、行わない（署名と、配布の基盤が要るため。必要になったら、別に検討する）。
- **wingetに登録した後は、`winget upgrade`で更新できる**（下の「wingetでの配布」。登録は、まだ行っていない）。
- 設定・ウィンドウの状態は、`%APPDATA%\Obunzu\settings.json`に、図のキャッシュ等は、`%LOCALAPPDATA%\text-compositor\`にあり、アプリのフォルダの外のため、置き換えても、残る。
- **Chromium（Electron）の更新**は、Electronの版を上げて、Obunzuの新版を出すことで、行う。組込版Pythonと、パッケージも、同様（版は、`build-dist.js`と`dist-requirements.txt`で固定している）。セキュリティ更新が出たときは、新版を出す。

## wingetでの配布（[#334](https://github.com/tokudiro/text-compositor/issues/334)）

ZIPだけでは、更新が、手動の取得・展開し直しになる。そのため、**同じZIPを、wingetの`portable (zip)`として配る**。自前のインストーラーは、作らない（ZIPの配布も、そのまま残す）。アプリ内の更新確認は、ツール群の方針2（外部通信を起こさない）と衝突するため、行わない。

状態: **マニフェストの雛形と、生成の手順を用意した。`microsoft/winget-pkgs`への登録は、まだ行っていない。**

### 手元の検証（v0.4.5のZIP）

| 確認 | 結果 |
|---|---|
| インストール | ユーザー単位（管理者権限は不要）。約1,890ファイル（約700 MB）を、`%LOCALAPPDATA%\Microsoft\WinGet\Packages\`の下に展開 |
| コマンド名 | `obunzu`が、`%LOCALAPPDATA%\Microsoft\WinGet\Links`に登録される |
| 登録情報 | `HKCU`に、削除の情報を、1つだけ書く（「アプリと機能」に出る） |
| 起動 | 成功 |
| 削除 | 展開先・コマンド名・登録が、すべて消える。設定（`%APPDATA%\Obunzu`）とキャッシュ（`%LOCALAPPDATA%\text-compositor\Cache`）は、残る（ZIPと同じ） |

### マニフェストの作り方

`packaging/winget/make_manifest.py`が、版ごとの3つのファイルを、`winget-pkgs`の配置（`manifests/t/tokudiro/ObunzuMarkdownViewer/<版>/`）で出す。

```text
python packaging/winget/make_manifest.py --version 0.4.6 --out temp/winget
```

- ZIPのSHA256は、省略すると、Releaseの添付ファイルのダイジェストを、`gh`で読む（ZIPは、取得しない）。`--zip <パス>`か、`--sha256 <値>`でも渡せる。
- 内容の要点: `InstallerType: zip`、`NestedInstallerType: portable`、展開したフォルダの`obunzu-markdown-viewer.exe`を、コマンド名`obunzu`として登録する。
- ZIPの名前と、展開したフォルダの名前は、`viewer/scripts/build-dist.js`と同じ。`tests/test_winget_manifest.py`が、そろっていることを確かめる。

### 検証の手順

1. `winget validate --manifest <フォルダ>`（スキーマの検証。管理者権限は、不要）。
2. インストールの試験（任意）: ローカルのマニフェストを使うには、管理者が、`winget settings --enable LocalManifestFiles`を実行する必要がある。試験が終わったら、`winget settings --disable LocalManifestFiles`で、元に戻す。ローカルのマニフェストからのインストールでは、wingetのクライアントが、アーカイブの検査を行うため、環境によっては、止まる場合がある。

### 登録の手順（最初の1版は、手動）

1. Releaseが公開され、ZIPが添付されていることを確認する（URLが、取得できること）。
2. `microsoft/winget-pkgs`を、フォークする。
3. 上のスクリプトで作ったマニフェストを、フォークの`manifests/t/tokudiro/ObunzuMarkdownViewer/<版>/`に置き、PRを出す。
4. 自動の検証（Azure Pipelines）と、レビューの指摘に、対応する。

登録の後は、版ごとに、同じ形のPRを出す（版・URL・SHA256だけが変わる）。自動化（`winget-releaser`などのGitHub Actions。classic形式のトークンを、シークレットに置く必要がある）は、登録が通ってから、検討する。

## 更新の方針

同梱した部品の更新は、こちらの責任になる（ツール群の方針3。[#240](https://github.com/tokudiro/text-compositor/issues/240)）。同梱した部品の脆弱性の修正は、こちらが新しい版を出すまで、利用者に届かない。

### 検知（自動）

| 対象 | 仕組み | 知らせ方 |
|---|---|---|
| Electron（Chromium）・npmのパッケージ（`viewer/`） | Dependabot（`.github/dependabot.yml`。週次・月曜） | PR |
| PyPIのパッケージ（`pyproject.toml`・`requirements*.txt`・`viewer/dist-requirements.txt`） | Dependabot（1つのPRにまとめる） | PR |
| GitHub Actions | Dependabot | PR |
| 既知の脆弱性 | Dependabotのアラート・セキュリティ更新（リポジトリの設定で有効） | アラート・PR |
| コードに直接書いた版（Mermaid・PlantUML・D2・Structurizr CLI・Temurin JRE・Noto Sans JP・組込版Python・Typstのパッケージ） | `.github/workflows/check-pins.yml`（週次・火曜）が、`.github/scripts/check-pins.py`で、上流の最新版と比べる | issue「[週次チェック] 同梱した部品の更新確認」（差があるときだけ。すべて最新になると、自動で閉じる） |

- `check-pins.py`は、固定した版を、`text_compositor/deps.py`・`viewer/scripts/build-dist.js`・`text_compositor/templates/_common.typ`から、読み取る。読み取れなかったときは、ワークフローが失敗する（ソースの書き方を変えて、確認が空振りになるのを防ぐ。`tests/test_check_pins.py`が、読み取りを確かめる）。
- 上流の最新版を取得できなかった部品は、報告に「確認できず」と書き、差には数えない。
- **上の表に載らないもの**: 同梱した部品を、新しく加えたときは、`check-pins.py`にも加える。

### 対応

- **重大な脆弱性の修正が出たとき**: 早めに、パッチ版を出す。text-compositorとObunzuは、同じ版で出すため、両方のパッチ版になる（リリースの手順は、上の「CIとリリース」）。
- **通常の更新**: 月1回程度、まとめて確認する（Dependabotのグループ化されたPRと、`check-pins`のissue）。
- **メジャー更新**（`check-pins`が「メジャー更新」と示すもの、DependabotのメジャーのPR）: 互換性を確認してから、取り込む。図の描画が変わりうるもの（Mermaidなど）は、`check-dist.js`と、実際の文書での表示を確かめる。
- **Electron**: 最新の安定版に追従する（Chromiumの修正が、最も頻繁なため）。
- **組込版Python**: バイナリの配布が続く版に置く（次の節）。

### 同梱部品を更新する手順

週次チェック（[#255](https://github.com/tokudiro/text-compositor/issues/255)）の差を、解消するときの手順と、落とし穴。1件ずつ、別のPRにする。図の描画が変わりうるものは、新旧を、同じ入力で描いて比べてから上げる。

1. **版の書き換え先**: `text_compositor/deps.py`、`viewer/scripts/build-dist.js`（版・URL・SHA256。ライセンスのURLも）、`viewer/scripts/check-dist.js`、文書（版の数字・ファイルの大きさ）。旧版の数字を、`git grep`で探して、漏れを防ぐ。
2. **SHA256**: 自分で取得して計算し、公表値（GitHubのdigest・`.sha256.txt`・npmのtarball）と突き合わせる。python.orgのMD5は、空の場合がある。Python 3.14は、Sigstoreだけで検証できる（`sigstore verify identity --cert-identity hugo@python.org --cert-oidc-issuer https://github.com/login/oauth`。専用のvenvで実行する）。
3. **見た目の比較**: 実際の描画の入口（`RENDER_SCRIPT`など）を、新旧のJSで動かして、比べる。Mermaidは、SVGのキャッシュのキーが、固定したSHA256のため、キャッシュを通さずに比べる。
4. **配布物の確認**: `npm run build-dist`のあと、`node scripts/check-dist.js`（54項目）を実行する。環境変数は、`TEXT_COMPOSITOR_PYTHON`・`PYTHON_FOR_BUILD`。
5. **落とし穴**:
   - **Temurin JRE**: Adoptiumは、21.0.13.1+2のWindows ARM（aarch64）向けJREを配布していない。`deps.py`の`TEMURIN_JRE_RELEASE_OVERRIDES`で、ARMだけ、21.0.12.1+1のままにしている。ARM向けが出たら、この例外を外す。`check-pins.py`は、この例外を報告しない。
   - **図のJSのキャッシュ**（[#597](https://github.com/tokudiro/text-compositor/issues/597)）: キャッシュのファイル名に、固定したSHA256の先頭12文字を含め、使う前に、一致を確認する。以前は、固定名で、確認なしに使っていたため、版を上げても、古い版が使われた。`build-dist.js`の`fetchVerified`も、一致しない古いキャッシュを取り直す。
   - **diagraph 0.3.8**: 構文エラーのメッセージが、2行になった。`graphviz_render.py`で、1行に整えている。
   - **不安定なテスト**: `worker-integration`の「watch reports a changed config file」（[#595](https://github.com/tokudiro/text-compositor/issues/595)）は、同じサイズの2回の書き込みが原因と推測して、サイズを変えて直した。再発したら、別の原因を疑う。

### 被害を小さくする設計

- 文書のHTMLでは、スクリプトを無効にし（CSP）、サンドボックスを使う。
- 外部の画像（`https://...`等）は、既定で読み込まない（設定で許可できる）。CSPの`img-src`に加え、メインプロセスの`session.webRequest`で、`http`・`https`のリクエストそのものも拒否する、二重の防御にしている（[#238](https://github.com/tokudiro/text-compositor/issues/238)。詳細は`spec.md`7章）。

### 利用者への知らせ

- Obunzuは、自動更新をしない。READMEに、「セキュリティ修正は、新しい版として出す。最新版を使う」と書く。
- **Releaseノート**には、セキュリティ更新（同梱した部品の更新を含む）があれば、その旨と、更新した部品・版を書く。
- 起動時の更新の確認は、外部への通信になるため、今は入れない。入れる場合は、**既定で無効、利用者が有効にする**形にする（方針2との整合）。

### 組込版Python

- **現在の版**: 3.14.10（[#239](https://github.com/tokudiro/text-compositor/issues/239)で、3.12.10から移した）。
- **移した理由**: 3.12.10は、3.12系の最後のバイナリ配布で、以降の3.12.xは、ソースだけの配布になった。Windows用の組込版に、公式のセキュリティ更新が出ない。
- **3.14を選んだ理由**: バイナリの配布が続いている版（3.13・3.14）のうち、サポートの終わり（EOL）が、より遠い。依存パッケージ（`PyYAML`のC拡張を含む）は、3.12・3.13・3.14のすべてで、wheelが取得できた（2026-09-20に確認）。
- **サポートの終わり**: EOLは、2030-10（Python Developer's Guideによる）。ただし、**バイナリの配布は、通常のバグ修正の期間だけ**である。3.12の実績（2023-10に公開、2025-04に最後のバイナリ）から、3.14のバイナリの配布は、**2027年の後半に終わる**と見込む（推測）。
- **次の移行**: バイナリの配布が終わる前に、次の版（3.15以降）へ移す。`check-pins`は、固定した系のパッチ版が、ソースだけの配布になると、報告に注記する。移行の手順は、#239の完了条件と同じ（`build-dist.js`の`PYTHON`、CIの`python-version`、`check-embed-dependencies.py`によるDLLの再確認）。

## 関連

- [#165](https://github.com/tokudiro/text-compositor/issues/165) Viewer（親）、[#172](https://github.com/tokudiro/text-compositor/issues/172) CI（配布物のビルドと添付）、[#171](https://github.com/tokudiro/text-compositor/issues/171) 配布環境での図の描画の実機検証、[#207](https://github.com/tokudiro/text-compositor/issues/207) Mermaidの描画をElectronで行う（実装済み）
- [gui-viewer-spike.md](gui-viewer-spike.md) 組込版Pythonの同梱方式のスパイク（#99・#102）

## 名前の変更（Obunzu → Obunzu Markdown Viewer、#394）

0.4.4から、名前を「Obunzu Markdown Viewer」にした（略称はObunzu）。用途が、名前から伝わるようにするためである。

- **変えたもの**: 表示名（ウィンドウのタイトル・Windowsでのアプリ名）、ZIP名（`Obunzu-Markdown-Viewer-<バージョン>-win-x64.zip`）、exe名（`obunzu-markdown-viewer.exe`）、`package.json`の`name`、AppUserModelId、Releaseの添付名（使い方ガイドのPDFを含む）、Viewerだけのタグ（`obunzu-markdown-viewer-v<バージョン>`）、CIの成果物名。
- **変えなかったもの**: 内部のURLスキーム（`obunzu://`。利用者に見えない）、リポジトリの中のフォルダ名（`doc/obunzu-guide/`）、確認スクリプトの一時フォルダの接頭辞。変えても、利用者に利点がなく、履歴をたどりにくくなるだけのため。
- **設定の引き継ぎ**: Electronのユーザーデータは、アプリ名で置き場所が決まるため、改名で、新しいフォルダになる。新しいフォルダに`settings.json`がなく、旧名（`Obunzu`）のフォルダにあるときだけ、初回起動時に、1回だけ写す（`viewer/src/legacy-settings.js`）。旧名のフォルダは、消さない。キャッシュ（`%LOCALAPPDATA%\text-compositor\Cache\viewer`）は、アプリ名に依らないため、そのまま使える。
- **既知の影響**: AppUserModelIdが変わるため、タスクバーに固定していた場合は、固定し直しが要る。旧版のZIPは、別のフォルダに展開されたままである。
