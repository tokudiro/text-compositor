# 図表（Mermaid / Graphviz / PlantUML / D2 / Structurizr / Pikchr / CeTZ / Fletcher / timeliney / finite / Vega-Lite / Vega / WaveDrom / Bytefield / SVG）

通常のフェンスコードブロックとして書きます。

````markdown
```mermaid
graph TD
  A --> B
```

```dot
digraph { A -> B }
```

```plantuml
@startuml
Alice -> Bob: Hello
@enduml
```

```d2
A -> B
```

```structurizr
workspace {
    model {
        user = person "User"
        softwareSystem = softwareSystem "Software System"
        user -> softwareSystem "Uses"
    }
    views {
        systemContext softwareSystem "SystemContext" {
            include *
            autoLayout
        }
    }
}
```

```pikchr
box "開始" fit; arrow; circle "終了"
```

```vega-lite
{
  "data": {"values": [
    {"month": 1, "sales": 10},
    {"month": 2, "sales": 20}
  ]},
  "mark": "line",
  "encoding": {
    "x": {"field": "month", "type": "quantitative"},
    "y": {"field": "sales", "type": "quantitative"}
  }
}
```

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100">
  <rect x="10" y="10" width="180" height="80" fill="lightblue"/>
</svg>
```
````

`plugins:` で無効化していない限り自動でレンダリングされます（`graphviz`/`mermaid`/`plantuml`/`d2`/`pikchr`/`flowchart`/`cetz`/`fletcher`/`timeliney`/`finite`/`vega`/`wavedrom`/`bytefield`とも既定`true`）。**`structurizr`だけは既定`false`です。** 使うには`plugins: { structurizr: true }`と明示する必要があります（内部で使う`structurizr-cli`一式が約99MBあるため）。図をテキストと横並びにしたい場合や、2つの図を比較したい場合は独自のレイアウト記法が使えます。

### 記法ごとの対応

| フェンス | 種別 | Obunzu（HTML出力）での扱い |
| --- | --- | --- |
| `mermaid` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | ElectronのChromiumで描画します |
| `plantuml` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | PDF出力と同じ仕組みで、SVGにします |
| `d2` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | PDF出力と同じ仕組みで、SVGにします |
| `structurizr` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | PDF出力と同じ仕組みで、SVGにします（`structurizr-cli`でPlantUMLへ書き出してから描画）。PDF出力では既定で無効ですが、Obunzuは常に有効です（下の「Structurizr固有の注意点」） |
| `svg` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | そのまま画像として表示します |
| `dot` / `graphviz` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | PDF出力と同じ仕組み（Typstの`diagraph`）で、SVGにします。PDF出力と、同じ図になります。使えない記法があります（下の「Graphvizで使えない記法」） |
| `pikchr` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | PDF出力と同じ仕組み（Typstの`kip`。PikchrのWASM版）で、SVGにします。PDF出力と、同じ図になります。構文エラーは、Pikchr自身の説明（行・位置・原因）つきで示します |
| `flowchart` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | JIS X 0121に準じたフローチャートの記法です。自作の変換器で、SVGにします。PDF出力と、同じ図になります。構文エラーは、原稿の行つきで示します（30章「フローチャート」）。Mermaidのフローチャートではありません |
| `cetz` / `fletcher` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | PDF出力と同じ仕組み（Typstの`cetz`・`fletcher`）で、SVGにします。PDF出力と、同じ図になります。`import`・ファイルを読む関数は、使えません（下の「CeTZ・Fletcherについて」） |
| `vega-lite` / `vega` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | ElectronのChromiumで描画します（同梱の`vega.min.js`・`vega-lite.min.js`を使います。[#351](https://github.com/tokudiro/text-compositor/issues/351)） |
| `wavedrom` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | ElectronのChromiumで描画します（同梱の`wavedrom.min.js`・スキンを使います。[#392](https://github.com/tokudiro/text-compositor/issues/392)） |
| `bytefield` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | ElectronのChromiumで描画します（同梱の`lib.js`を使います。[#300](https://github.com/tokudiro/text-compositor/issues/300)） |
| `timeliney` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | PDF出力と同じ仕組み（Typstの`timeliney`）で、SVGにします。PDF出力と、同じ図になります。`import`・ファイルを読む関数は、使えません（下の「timelineyについて」） |
| `finite` | ![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg) | PDF出力と同じ仕組み（Typstの`finite`）で、SVGにします。PDF出力と、同じ図になります。`import`・ファイルを読む関数は、使えません（下の「finiteについて」） |

### 記法で描ける図の種類（対応表）

「この図を描きたいが、どの記法を使えばいいか」を判断するための対応表は、次の章「記法で描ける図の種類（対応表）」にあります（[29_diagram_matrix.md](29_diagram_matrix.md)）。表が横に長いため、その章だけA4横の用紙にしています。

### Graphvizで使えない記法

Graphvizは、PDF出力・Obunzu・Python APIのすべてで、Typstの`diagraph`で描きます。次の記法は、描けないか、見た目が変わります。

| 使えないもの | 何が起きるか |
| --- | --- |
| データ構造の図（`shape=record`・`Mrecord`） | 仕切りの記号（`{名前\|年齢}`など）が、そのまま文字で、1つの箱に出ます。Obunzu・Python APIでは、警告を出します（PDF出力は、警告なし） |
| 図全体のタイトル（`label="…"`・`labelloc`） | 表示されません。Obunzu・Python APIでは、警告を出します（PDF出力は、警告なし）。タイトルは、Markdownの本文に書くか、`cluster`の`label`（描けます）にしてください |
| 表を使ったラベル（HTMLラベル） | 文字が、セルからはみ出す場合があります（警告なし） |
| ラテン文字のノード名（`a`・`b`など） | 斜体の明朝系の字体になります。日本語のラベルは、普通の字体です（警告なし） |

警告は、DOTを簡易に調べて出します。ノードの`label`や`cluster`の`label`は、描けるため、警告しません。

### Pikchrについて

Pikchr（SQLiteの作者が作った、図を文章で書く言語。[公式](https://pikchr.org/)）は、`box`・`arrow`・`circle`などを並べて、図を書きます。

```pikchr
box "設定" fit
arrow
box "変換" fit
arrow
circle "PDF"
```

- 日本語のラベルも、使えます。`{width=...}`/`{height=...}`で、大きさを指定できます（下の「サイズ指定」）。
- 構文エラーがあると、ビルドは失敗し、Pikchr自身の説明（該当の行・位置・原因）が出ます。行は、原稿の行です。
- `.pikchr`ファイルも、`chapters`に指定できます（1ファイル＝1章）。Obunzuでも、単体のファイルとして開けます。
- PDF出力もObunzuも、同梱のPikchrのWASM版（Typstの`kip`）で描くため、同じ図になります。`plugins.pikchr: false`で、無効にできます。
- Pikchrの記法は、[公式のドキュメント](https://pikchr.org/home/doc/trunk/doc/userman.md)を参照してください。

### フローチャート（`flowchart`）について

`flowchart`は、JIS X 0121（ISO 5807と対応）の図記号に準じたフローチャートを、字下げの短いテキストから描きます。ループ端（始端と終端の対）や書類など、Mermaidの記法では書けない図記号を使えます。

```flowchart
start
judge 在庫がある?
  はい: 出荷する
  いいえ: 取り寄せる
end
```

- 記法・図記号・誤りの出方は、30章「フローチャート」にまとめています。
- `.flow`ファイルも、`chapters`に指定できます。Obunzuでも、単体のファイルとして開けます。`plugins.flowchart: false`で、無効にできます。
- Mermaidのフローチャート（` ```mermaid `に`flowchart TD`と書く図）とは、別です。

### CeTZ・Fletcherについて

`cetz`・`fletcher`は、Typstの描画ライブラリで、図を描きます。幾何図形・木構造・グラフは、CeTZ（[公式](https://typst.app/universe/package/cetz)）が得意です。ノードと矢印の図（フローチャート・状態遷移図・可換図式）は、Fletcher（[公式](https://typst.app/universe/package/fletcher)）が得意です。

`cetz`には、CeTZの描画関数（`circle`・`line`・`content`など）を、1行に1つずつ書きます。

````markdown
```cetz
circle((0, 0), radius: 1)
line((0, 0), (2, 1))
content((1, 0.5), [日本語のラベル])
```
````

`fletcher`には、`diagram(...)`の引数を、コンマで区切って書きます。

````markdown
```fletcher
node((0, 0), [開始]), edge("->"), node((1, 0), [処理]), edge("->"), node((2, 0), [終了])
```
````

- 日本語のラベルも、使えます。`{width=...}`/`{height=...}`で、大きさを指定できます（下の「サイズ指定」）。指定しなければ、行の幅より広いときだけ、縮小します。
- `import`・`include`は、書けません（書くと、原稿の行つきのエラーになります）。CeTZの描画関数は、最初から使えます（`cetz.draw`のすべて。`cetz.vector`・`cetz.tree`などは、`cetz.`をつけて使えます）。Fletcherは、`node`・`edge`・`shapes`（`shapes.diamond`など）・`fletcher`が使えます。
- ファイルを読む関数（`read`・`json`・`csv`など）も、使えません。原稿が、意図しないファイルを、読まないようにするためです。
- Typstの構文や関数名の間違いは、ビルドが失敗し、Typstのメッセージが出ます。行は、フェンスの開始行です（コードの中の位置は、出ません）。
- PDF出力もObunzuも、同梱のTypstのパッケージ（`cetz`・`fletcher`）で描くため、同じ図になります。`plugins.cetz: false`・`plugins.fletcher: false`で、それぞれ無効にできます。
- CeTZは、LGPL-3.0以降のライセンスです。Obunzuには、改造せずに、同梱しています（ライセンスの全文とソースの入手先は、配布物の`licenses/`にあります）。
- 記法は、それぞれの公式のドキュメント（[CeTZ](https://cetz-package.github.io/docs/)・[Fletcher](https://github.com/Jollywatt/typst-fletcher)）を参照してください。

レイアウトのブロック（`::: layout-...`・`::: align`）も、PDF出力とObunzuの両方で使えます。Obunzuでは、CSSで近似するため、見た目が、PDF出力と少し違う場合があります。

### timelineyについて

`timeliney`（[公式](https://typst.app/universe/package/timeliney)）は、Typstのパッケージで、ガントチャートを描きます（[#294](https://github.com/tokudiro/text-compositor/issues/294)）。Mermaid/PlantUMLのガントチャートと違い、本文と同じフォント・配色で、その場に描画されます。一方、日付の自動計算・タスクの依存関係の自動連結はありません（列の位置は、数値で指定します）。

`timeliney`には、`headerline`・`taskgroup`・`task`・`milestone`などの呼び出しを、1行に1つずつ書きます。

````markdown
```timeliney
headerline(group(([*2024*], 4)))
taskgroup(title: [開発], {
  task("設計", (0, 1))
  task("実装", (1, 3))
})
milestone(at: 3, align(center, [リリース]))
```
````

- 列（`0`・`1`など）は、日付ではなく、`headerline`で定義した見出しの並びに対する位置（インデックス）です。日付との対応づけは、自分で行います。
- 幅いっぱいに描くよう作られているため、`{width=...}`を指定しなければ、行の幅いっぱいになります（他の記法のような、行の幅を超えたときだけ縮小する動作ではありません）。`{height=...}`は、大きさの目安として使われるだけで、内容がそれより大きければあふれます（高さは、行の数で決まるため）。
- `import`・`include`・ファイルを読む関数（`read`・`json`・`csv`など）は、使えません。CeTZ・Fletcherと同じ理由です。
- PDF出力もObunzuも、同梱のTypstのパッケージ`timeliney`で描くため、同じ図になります。`plugins.timeliney: false`で、無効にできます。
- 記法は、[公式のドキュメント](https://github.com/pta2002/typst-timeliney)を参照してください。

### finiteについて

`finite`（[公式](https://typst.app/universe/package/finite)）は、Typstのパッケージで、有限オートマトン（状態遷移図）を描きます（[#292](https://github.com/tokudiro/text-compositor/issues/292)）。受理状態は二重丸、開始状態は矢印、状態名は添字つき（`q0`は、q₀）と、オートマトン理論の標準の記法で描きます。Mermaid・PlantUMLの状態遷移図では、二重丸を描けません。一方、複合状態・並行状態など、一般のUMLの状態遷移図には向きません（それらは、Mermaid・PlantUMLを使います）。

`finite`には、遷移表の辞書と、`initial:`（開始状態）・`final:`（受理状態）などを、`automaton(...)`の引数として書きます。

````markdown
```finite
(
  q0: (q0: "0", q1: "1"),
  q1: (q2: "0", q0: "1"),
  q2: (q1: "0", q2: "1"),
),
initial: "q0",
final: ("q0",)
```
````

- 遷移表は、`状態: (行き先: ラベル, ...)`の辞書です。自己遷移は、行き先に、自分を書きます。複数のラベルは、`"0,1"`のように、1つの文字列にします。遷移のない状態は、`none`と書きます。
- `layout: layout.circular`のように、配置を指定できます。
- 状態や遷移が増えると、遷移のラベルが重なって、読めなくなる場合があります。配置を変えて、試してください（図によって、向き不向きがあります）。開始状態の矢印の文字は、「Start」です。
- `{width=...}`・`{height=...}`は、CeTZ・Fletcherと同じく、縦横比を保って、拡大・縮小します。
- `import`・`include`・ファイルを読む関数（`read`・`json`・`csv`など）は、使えません。CeTZ・Fletcherと同じ理由です。
- PDF出力もObunzuも、同梱のTypstのパッケージ`finite`で描くため、同じ図になります。`plugins.finite: false`で、無効にできます。
- 記法は、[公式のドキュメント](https://github.com/jneug/typst-finite)を参照してください。

### WaveDromについて

`wavedrom`（[WaveDrom](https://wavedrom.com/)）は、JSONの仕様で、デジタルのタイミング図（波形図）とレジスタ図を描く記法です（[#299](https://github.com/tokudiro/text-compositor/issues/299)）。ハードウェアやプロトコルの仕様書で使います。

````markdown
```wavedrom
{ "signal": [
  { "name": "clk",  "wave": "p......." },
  { "name": "req",  "wave": "0.1..0.." },
  { "name": "data", "wave": "x.345x..", "data": ["a", "b", "c"] },
  { "name": "ack",  "wave": "1.0...10" }
]}
```

```wavedrom
{ "reg": [
  { "name": "opcode", "bits": 7 },
  { "name": "rd",     "bits": 5 },
  { "name": "imm",    "bits": 20 }
]}
```
````

- **描けるのは、`signal`（タイミング図）と`reg`（レジスタ図）です。** どちらも、WaveDrom 3.8.0に含まれます。書き方は、[WaveDromのチュートリアル](https://wavedrom.com/tutorial.html)を参照してください。
- **仕様は、厳密なJSONだけです。** WaveDrom本家が許す`{ signal: [...] }`のような、キーに引用符のない記法や、コメントは使えません（原稿の文字列を、ブラウザの中で、コードとして実行しないためです）。JSONの誤りは、エラーの行と桁で報告します。`signal`か`reg`が無い仕様、空の配列も、エラーで止めます（WaveDromは、描けない入力でも、エラーにせず、空の図を返すためです）。
- 描画には、Mermaid・Vegaと同じヘッドレスブラウザ（Chrome/Edge）を使います（Obunzuは、自身のChromiumです）。初回だけ、`wavedrom.min.js`とスキン（合わせて約98KB）を取得し、ユーザーキャッシュに保存します（SHA256を固定して検証します）。外部への通信は、この取得だけです。
- サイズは、図の大きさで決まります。フェンスの`{width=...}`でも指定できます。
- 図のスキンは、既定のものだけです。
- `plugins.wavedrom: false`で、無効にできます。
- Obunzuでも描けます（ElectronのChromiumで描画します。JSは同梱するため、追加の取得はありません。[#392](https://github.com/tokudiro/text-compositor/issues/392)）。

### Bytefieldについて

`bytefield`（[Bytefield-svg](https://github.com/Deep-Symmetry/bytefield-svg)）は、プロトコルの仕様書にあるような、ビット/バイトフィールドの図（パケットの構造など）を描く記法です（[#300](https://github.com/tokudiro/text-compositor/issues/300)）。記述は、Clojureの式です。

````markdown
```bytefield
(def boxes-per-row 32)
(def column-labels (mapv str (range 32)))
(draw-column-headers)
(draw-box "Source Port" {:span 16})
(draw-box "Destination Port" {:span 16})
(draw-box "Sequence Number" {:span 32})
(draw-gap "Data")
(draw-bottom)
```
````

- **記述は、`(draw-box "名前" {:span 幅})`などの式です。** 書き方は、[Bytefield-svgの文書](https://bytefield-svg.deepsymmetry.org/)を参照してください。1行の幅は、既定が16ビットです。32ビットにするときは、`(def boxes-per-row 32)`と、`(def column-labels (mapv str (range 32)))`（列の番号を使うとき）を、先頭に書きます。
- **構文の誤りは、行・桁つきで報告します**（例: `draw-box called with span larger than remaining columns in row [at line 1, column 1]`。行は、フェンスの中での位置です）。空のフェンスも、エラーで止めます（Bytefield-svgは、空の入力を、空の図にするためです）。
- **記述は、ブラウザの機能やネットワークに触れません。** Bytefield-svgのインタプリタは、`js/`で始まる、JavaScriptの呼び出しを許しません（`Could not resolve symbol: js/fetch`になります）。
- **WaveDromの`reg`との使い分け**: `reg`はレジスタ図向け、`bytefield`はパケットの図向けです（対応表の※13）。
- 描画には、Mermaid・Vega・WaveDromと同じヘッドレスブラウザ（Chrome/Edge）を使います（Obunzuは、自身のChromiumです）。初回だけ、`lib.js`（約1.1MB）を取得し、ユーザーキャッシュに保存します（SHA256を固定して検証します）。
- **ライセンスは、EPL-2.0です。** 改変せずに、そのまま使うため、このツールのライセンス（MIT）や、書いた文書には及びません。pipの配布物には含まれず、実行時に取得します。Obunzuの配布物には、ライセンス全文とソースの入手先を添えて、同梱します。
- サイズは、図の大きさで決まります。フェンスの`{width=...}`でも指定できます。
- `plugins.bytefield: false`で、無効にできます。

### Vega-Lite / Vegaについて

`vega-lite`と`vega`（[Vega-Lite](https://vega.github.io/vega-lite/)・[Vega](https://vega.github.io/vega/)）は、JSONの仕様でグラフを描く記法です（[#211](https://github.com/tokudiro/text-compositor/issues/211)）。Mermaidの`xychart-beta`（棒グラフと折れ線グラフのみ）では描けない、ファセット分割（同じ軸で複数のグラフを並べる）・対数軸・散布図・ヒストグラムなどが使えます。単純な円グラフや棒グラフは、Mermaidのほうが短く書けます。

````markdown
```vega-lite
{
  "data": {"values": [
    {"region": "east", "month": 1, "sales": 10},
    {"region": "east", "month": 2, "sales": 20},
    {"region": "west", "month": 1, "sales": 100},
    {"region": "west", "month": 2, "sales": 300}
  ]},
  "mark": "line",
  "encoding": {
    "x": {"field": "month", "type": "quantitative"},
    "y": {"field": "sales", "type": "quantitative", "scale": {"type": "log"}},
    "facet": {"field": "region", "type": "nominal"}
  },
  "width": 120,
  "height": 80
}
```
````

- **第一選択は`vega-lite`です。** `vega`は、Vega-Liteで表現できない図（力学レイアウト・ワードクラウドなど）を描くときの、上級者向けの記法です。記述量は、Vegaのほうが多くなります。
- **データは、`data.values`に、インラインで書くか、`data.url`で、ローカルのファイルを参照します**（[#350](https://github.com/tokudiro/text-compositor/issues/350)）。`"data": {"url": "data/sales.csv"}`のように書くと、ファイルの中身を、図に取り込みます。数百行を超えるデータは、別ファイルにすると、原稿のdiffが埋もれません。
  - **読めるのは、プロジェクトのルートの中の、`.csv`・`.tsv`・`.json`のファイルだけです。** 相対パスは、原稿のファイルの場所が基準です（画像と同じ）。ルートは、configのあるフォルダです。`text-compositor`にMarkdownを1つだけ渡す使い方や、Obunzuでは、開いた原稿のフォルダです。
  - **次のものは、エラーで止めます**: `http://`などのURL、絶対パス、ルートの外を指すパス（`../`で出るもの、外を指すシンボリックリンクを含む）、上の3つ以外の拡張子、10 MBを超えるファイル、UTF-8でないファイル、存在しないファイル。`image`マークの`url`など、データ以外の`url`も、エラーです。ネットワークには、一切出ません。
  - 形式は、拡張子から決まります。仕様の`format`（`parse`・`property`など）も、そのまま使えます。`format.type`を書けば、そちらが優先されます。CSVの数値・日付の型は、Vega自身が判定します。
  - データファイルを変えると、図は描き直されます。`--if-changed`・`--watch`・Obunzuの自動更新も、データファイルの変更を検知します。
- **diffを見やすくする書き方があります。** データは1行に1件、それ以外は1キー1行で書くと、値や設定の変更が、1行の差分になります。データの1件を5行に展開すると、差分が読みにくくなります。
- 仕様は、JSONです（YAMLやコメントは使えません）。JSONの誤りは、エラーの行と桁で報告します。
- 描画には、Mermaidと同じヘッドレスブラウザ（Chrome/Edge）を使います。初回だけ、`vega.min.js`・`vega-lite.min.js`（合わせて約779KB）を取得し、ユーザーキャッシュに保存します（SHA256を固定して検証します）。`plugins.mermaid_auto_download`は、Vega・Vega-Liteにも効きます。
- サイズは、仕様の`width`・`height`で決まります。フェンスの`{width=...}`でも指定できます。
- `plugins.vega: false`で、無効にできます。

`svg`フェンスはMermaid/PlantUML/Graphvizと異なりレンダリングを一切行いません。SVGは既にテキストで完結したベクター画像フォーマットのため、コードの内容をそのまま画像として埋め込みます。外部ツールへの依存が無いため`plugins:`の無効化対象にもなりません（常時有効）。

### 既存のSVGファイルを画像として貼る

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

コードを原稿に直接書くのではなく、すでに手元にある`.svg`ファイルを貼りたい場合は、`svg`フェンスを使わず通常のMarkdown画像記法だけで済みます。TypstがSVGをネイティブにサポートしているため、専用の対応やレンダリングを追加しなくてもそのまま埋め込まれます。

```markdown
![説明](diagram.svg)
```

PNG/JPEGと同じ画像として扱われるため、[Markdown画像の配置・サイズ指定](06_markdown_basics.md)（`alt|width=`/`align=`構文）やレイアウト記法（`layout-right`等）もそのまま使えます。`svg`フェンスとの使い分けは、「別ファイルとして管理された既存のSVGを貼るか」「原稿に直接コードを書くか」です。

## サイズ指定（width/height）

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

図は既定でページ幅・高さの上限（Mermaid/PlantUML/D2は12cm、Graphviz/Pikchr/CeTZ/Fletcher/finiteはページ幅）を超えないよう自動縮小されます。ただし、拡大はされません。timelineyは既定で行の幅いっぱいになります（上の「timelineyについて」）。明示的にサイズを指定したい場合は、言語名の後ろに`{width=...}`/`{height=...}`を書きます。

````markdown
```mermaid {width=50%}
graph TD
  A --> B
```

```dot {width=8cm height=6cm}
digraph { A -> B }
```
````

- `mermaid`/`plantuml`/`dot`/`graphviz`/`svg`/`d2`/`structurizr`/`pikchr`/`cetz`/`fletcher`/`timeliney`/`finite`のいずれのフェンスでも使えます。`width`/`height`は片方だけでも両方でも指定できます。`cetz`/`fletcher`/`finite`は、縦横比を保って拡大・縮小し、両方を指定したときは、その枠に収めます。`timeliney`は、拡大・縮小ではなく、指定した幅をそのままコンテナの幅にします（上の「timelineyについて」）。
- 値はTypstがそのまま解釈できる文字列（`50%`、`8cm`等）です。
- 明示指定すると自動縮小は働かなくなり、指定した値がそのまま使われます。**拡大も含めて指定どおりに反映される**ため、ページからはみ出さないかは自分で確認してください。
- 未指定の場合は従来どおり、はみ出さないよう自動で縮小されます（拡大はされません）。
- `layout-right`/`layout-left`/`layout-compare`内の図でも同じ記法が使えます。`layout-feature`内では、Markdown画像は写真用レイアウトの仕様上サイズ指定を無視して常に枠いっぱいに敷き詰められます。一方、Mermaid/PlantUML/Graphviz/D2/Structurizr/Pikchr/CeTZ/Fletcher/timelineyのフェンスは対象外（このレイアウトの想定用途ではない使い方）のため`{width=...}`/`{height=...}`がそのまま反映されます。

## 代替テキスト（alt）

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

図の内容を、スクリーンリーダーに伝えるために、フェンスの属性に、`alt="..."`を書けます（[#398](https://github.com/tokudiro/text-compositor/issues/398)）。

````markdown
```mermaid {alt="ログインの流れ: 画面から認証サーバへ要求し、結果が返る"}
graph LR
  A[画面] --> B[認証サーバ]
```
````

- 値は、`"…"`・`'…'`・空白なしの語のどれかです。`width=`・`height=`・`trim=`と、並べて書けます（例: `{alt="流れ図" width=50%}`）。
- `alt=""`は、飾りの図として、読み上げから外します。
- 書かなかったときは、HTML出力は、`mermaid diagram`のように、図の種類だけです（図の内容は、推測しません）。
- HTML出力（Obunzu）は、すべての図に効きます。PDF出力は、画像として入る図（Mermaid・PlantUML・D2・Structurizr・`svg`・Vega・WaveDrom・Bytefield）に効き、PDFの代替テキストになります。Graphviz・Pikchr・CeTZ・Fletcher・timeliney・finiteは、Typstが直接描くため、PDFでは、まだ使えません。
- 値に`}`は書けません。
- Markdownの画像は、これまでどおり、`![代替テキスト](パス)`です。

## 余白のトリミング（trim）

mermaid/plantuml/d2/structurizrは、それぞれのツール自身が、生成するSVGに余白（マージン）を持たせます（#315）。text-compositorは、D2の`--pad`を8pxに、mermaidのflowchart/sequenceの余白設定を8pxに、それぞれ既定より縮めていますが、それでも図によっては余白が気になる場合があります。

`plugins.diagram_trim: true`（既定`false`）にすると、生成後のSVGを実際に描かれている範囲（＋小さな安全マージン）へ、自動でトリミングします。`resvg_py`・`Pillow`という追加のpipパッケージが必要です（`pip install resvg_py Pillow`）。まだ実績の少ない機能のため、既定はopt-inです。

```yaml
plugins:
  diagram_trim: true
```

図ごとに上書きしたい場合は、`{width=...}`/`{height=...}`と同じフェンス属性として`{trim=true}`/`{trim=false}`を書きます。

````markdown
```mermaid {trim=false}
graph TD
  A --> B
```
````

- 対象はmermaid/plantuml/d2/structurizr（外部ツールが生成するSVG）です。`svg`フェンス（ユーザー自身が書いたSVG）・graphviz/pikchr/cetz/fletcher/timeliney/finite（Typst側で完結し、元から余白がほぼ無い）には効きません。
- トリミングに失敗した場合（内容の判定ができない等）は、警告を出した上で、元の（トリミングしていない）SVGのまま使います。図自体は正しく描画済みのため、ビルドは失敗しません。
- `plugins.diagram_trim: true`にしたのに`resvg_py`・`Pillow`が入っていない場合は、Fail-fastでエラー終了します。`--check-env`で事前に確認できます。

## ローカルにブラウザ／Java／D2が無い場合

Mermaid・Vega-LiteはChrome/Edge、PlantUML・StructurizrはJava（11以上）、D2はD2 CLI本体が必要です。システムに見つからない場合の挙動は`plugins.mermaid_auto_download`/`plugins.plantuml_auto_download`/`plugins.d2_auto_download`/`plugins.structurizr_auto_download`で制御します（「plugins: 図表プラグインの有効・無効」の章）。既定はMermaidがエラー終了、PlantUML・D2・Structurizrが自動取得（それぞれ約50MB・約13MB・Java約50MB+structurizr-cli約99MB）です。**Mermaid側を`true`にすると、Playwright自身のChromium（約700MB）をダウンロードする**点に注意してください。GitHub Actionsの`ubuntu-latest`にはMermaid用のブラウザ・PlantUML/Structurizr用のJavaが標準搭載されているため、CI上では追加取得は発生しません。一方、D2 CLI・structurizr-cliは標準搭載されていないため、初回ビルド時に自動取得されます（`structurizr`は既定無効のため、有効化しない限り取得自体が発生しません）。

## Mermaid固有の注意点

- 余白（`flowchart.padding`の既定15px、`sequence.diagramMarginX`の既定50px・`diagramMarginY`の既定10px）は、本文へ埋め込む小さな図には過大なため、いずれも8pxに縮めて呼び出しています（`graph TD`の2ノードだけの図で実測87×164→縮小後は概ね59×136相当、#315）。これらは内容のレイアウト後に外側へ付け足す余白のため、縮めても図の内容が見切れることはありません。
- 上記はflowchart・sequenceの2種類のみの対応です。class/state/er/gantt等、他の図の種類は、それぞれ別の設定キー・既定値を持つため未対応です（#315）。

## PlantUML固有の注意点

- `@startuml` / `@enduml` を省略せず、実際のPlantUML構文どおりに書いてください（自動補完はしません）。
- レイアウトエンジンには純Java実装の Smetana を使うため、`dot`（Graphviz）等の外部バイナリは不要です。
- `plantuml.jar`（MIT版）は初回ビルド時のみ取得し、OS標準のユーザーキャッシュ領域（Windows: `%LOCALAPPDATA%\text-compositor\Cache`、Linux: `~/.cache/text-compositor`、macOS: `~/Library/Caches/text-compositor`）にキャッシュします。Eclipse Temurin JREを自動取得した場合も同じ領域にキャッシュします。
- **`!include`の書き方と、取り込める範囲**（[#622](https://github.com/tokudiro/text-compositor/issues/622)）: `!include defs.iuml`のように、**原稿のあるフォルダ**からの相対パスで書きます（ビルドを実行した場所には、よりません）。入れ子の`!include`は、取り込んだファイルのあるフォルダを先に探し、なければ、原稿のフォルダを探します。`!include`・`!include_once`・`!include_many`・`!includesub`が対象です。`!include <C4/C4_Container>`のように、山括弧で囲む標準ライブラリ（`plantuml.jar`に同梱）と、`!theme`は、これまでどおり使えます。取り込んだファイルを直すと、図は描き直されます（Obunzuでは、保存し直すと表示も更新されます）。
- 取り込めるのは、**原稿のフォルダの中にあるファイルだけ**です。URL（`!include https://…`・`!includeurl`）・絶対パス・原稿のフォルダの外へ出るもの（`../`・シンボリックリンク）・見つからないファイルは、エラーになり、理由が表示されます。複数の書き手が、原稿の外のファイルや、公開URLを、図に取り込めないようにするためです。`plantuml.jar`は、PlantUML自身のセキュリティ設定（`ALLOWLIST`）で動かし、環境変数`PLANTUML_SECURITY_PROFILE`で、設定を緩めることはできません。共通の定義ファイルを、複数のフォルダで共有したい場合は、そのファイルを、使うフォルダに置いてください（Structurizrの`!include`は、プロジェクトのルートの中なら`../`も使えますが、PlantUMLは、より厳しく、原稿のフォルダの中だけです）。
- 以前の版では、`!include`が、ビルドを実行した場所を基準にファイルを探していました。この動きに頼っていた原稿は、原稿のフォルダ基準に、書き直してください。

## D2固有の注意点

- レイアウトエンジンは既定の`dagre`です。PlantUML/Graphvizと異なり、D2の構文自体はコード例のとおり`A -> B`のようにシンプルです（詳しい書き方は[D2公式ドキュメント](https://d2lang.com/)を参照してください）。
- D2公式CLIバイナリ（Go製の単一実行ファイル）は初回ビルド時のみ取得し、PlantUML/Mermaidと同じOS標準のユーザーキャッシュ領域にキャッシュします。システムに`d2`コマンドが既にあればそちらを再利用し、ダウンロードは発生しません。
- D2 CLI自体の余白（`--pad`）の既定値は100px（上下左右）で、小さな図には過大なため、8pxに縮めて呼び出しています（`A -> B`だけの図で実測258×434→74×250、#315）。余白はD2側でバウンディングボックス計算後に付け足す値のため、縮めても図の内容が見切れることはありません。

## SysML v2固有の注意点

`sysml`フェンスに、SysML v2のモデルと、描くビューを書くと、図になります（[#665](https://github.com/tokudiro/text-compositor/issues/665)。第1段階）。使うには、`plugins: { sysml: true }`を指定します。例は`sample/sysml-v2/`にあります。

````markdown
```sysml
package P {
    private import Views::*;
    port def Power;
    part def Battery { port outp : Power; }
    part def Motor { port inp : Power; }
    part drone {
        part battery : Battery;
        part motor : Motor;
        connect battery.outp to motor.inp;
    }
    view internal {
        expose P::drone::**;
        render asInterconnectionDiagram;
    }
}
```
````

- **モデルをフェンスに書く場合は、ビューを1つ以上書きます。** ビューが無い場合は、エラーで終了します。2つ以上あれば、宣言の順にすべてを描きます（[#717](https://github.com/tokudiro/text-compositor/issues/717)）。図の間に見出しは入れません。`width`・`height`・`trim`・`direction`は、すべての図に同じく効きます。`alt`を省いたときの代替テキストは、ビューの名前です。`::: layers`の中では、1つに決まらないので、エラーで終了します。
- **1つの文書に、モデルを書いた`sysml`フェンスが2つ以上あれば、出てくる順に、1つのモデルとして読みます**（[#718](https://github.com/tokudiro/text-compositor/issues/718)）。文章をはさみながら、モデルを分けて書けます。各フェンスは、そのフェンス自身のビューを描きます。後ろのフェンスの宣言も、前のフェンスから見えます。積み上げる単位は、1つのMarkdownファイルです（章をまたぎません。章をまたぐときは、外部の`.sysml`を使います）。`view=`を付けたフェンスと、空のフェンスは、数えません。**同じ名前の最上位パッケージを、別のフェンスに書くと、1つにまとめます**（SysMLの仕様には無い、このツールの扱いです。他のツールには、同じ文章を貼っても、通りません）。まとめるのは、波かっこが合っている、`package 名前 { … }`の形だけです。読み取れないときは、まとめず、OpenSysMLのエラーが、そのまま出ます。ビューが無いフェンスは、何も出しません（エラーにしません）。ファイル全体で、ビューが1つも無いときは、警告を出します。ビューが無いフェンスが1つだけの文書は、これまでどおり、エラーで終了します。フェンスを直すと、同じ文書の図は、すべて描き直します。
- **複数の図でモデルを共有する場合は、外部の`.sysml`ファイルに書きます**（[#670](https://github.com/tokudiro/text-compositor/issues/670)。第2段階）。設定の`inputs.sysml_model`に、ファイルかフォルダ（中の`.sysml`をすべて読みます）を、パス1つか一覧で指定します。パスは、configのあるフォルダからの相対パスで、その外は読めません。中身が空のフェンスに、属性`{view="パッケージ名::ビュー名"}`を付けます（`sysml {view="DroneViews::overview"}`）。モデルには、ビューをいくつ書いてもかまいません。例は`sample/sysml-v2-shared/`にあります。
- **図の向き:** 属性`direction`で指定できます（`TB`・`LR`・`RL`・`BT`。例: `sysml {view="DroneViews::overview" direction=LR}`）。モデルを書くフェンスでも使えます。書かなければ、`sysml`の既定の向きです。`view`と`direction`は、SysMLの構文ではなく、このツールの記法です。
- 単体のMarkdownを開く場合（Python APIやワーカー）は、同じフォルダの`text-compositor.config.yaml`（または`.json`）から、`inputs.sysml_model`だけを読みます（[#687](https://github.com/tokudiro/text-compositor/issues/687)）。
- 指定したファイルだけを読みます。モデルのファイルを直すと、図は描き直されます。`expose`の`*`は直下の要素だけで、その下のポートを結ぶ接続線は出ません。
- **動作を確認しているのは、内部接続図と状態遷移図です。** ほかの種類は、保証しません。内部接続図は、ビューに`render asInterconnectionDiagram;`を書きます。
- **状態遷移図**（[#676](https://github.com/tokudiro/text-compositor/issues/676)）は、`private import StandardViewDefinitions::*;`のうえで、`view v : StateTransitionView { expose パッケージ名::状態の定義::**; }`と書きます（`render`は書きません）。状態の定義（`state def`）を`expose`すると、状態の名前に`^`が付きません。例は`sample/arc42-pot-sysml/`の6章にあります。
- 構文エラーや解決できない名前は、エラーになります。表示される`model.sysml:行:列`は、フェンスの中の行（1行目が、フェンスのすぐ次の行）です。外部のモデルの場合は、そのファイルの行です。
- 図を本文の幅に縮めても読めるように、文字を大きくし（部品名22pt・ポート名20pt）、部品の間隔を詰めて描きます（[#674](https://github.com/tokudiro/text-compositor/issues/674)）。
- **名前の`^`の意味:** `^operate`のような`^`は、その要素を、図の上の持ち主が直接は宣言しておらず、型などから引き継いでいることを示します（SysML v2の表記。[#675](https://github.com/tokudiro/text-compositor/issues/675)）。たとえば、`part def`に書いたポートを、その型の`part`の図に出すと付きます。持ち主の中で直接宣言した要素には、付きません。このツールは、`^`を消しません。
- **接続線が部品名に重なる場合:** 部品名は、枠の上側に出ます。上下に結ぶ接続線は、名前を横切ることがあります。`direction=LR`を指定すると、線が横から入り、避けられることが多いです（[#679](https://github.com/tokudiro/text-compositor/issues/679)）。線が交差する図では、残ることがあります。
- **制限:** 多重度（`[4]`など）は、図に出ません。
- OpenSysMLの`sysml`コマンドがD2のテキストを出し、D2 CLIがSVGにします。`sysml`がPATHに無ければ、版を固定して初回に取得します。HTML出力・PDFの両方で使えます。
- OpenSysMLのライセンスは、Apache-2.0です。実行ファイルには、SysML v2の標準ライブラリ（EPL-2.0）と、libavoid（LGPL-2.1以降）が含まれます。このツールは、再配布せず、公式のReleasesから取得します。
- Windows・Linux・macOSで、図が描けることを確認しています。LinuxとmacOSは、CIで確かめています。macOSでの図の見た目は、目では確認していません。
- **Obunzuは、`sysml`を同梱しているため、常に有効です**（[#687](https://github.com/tokudiro/text-compositor/issues/687)）。追加の取得は要りません。外部のモデルは、開いたMarkdownと同じフォルダの設定ファイルで指します。

### GitHubで図を表示する

GitHubは`sysml`フェンスを図にしません。GitHubで見せるには、`mermaid`に変換した別のMarkdownを書き出します（[#704](https://github.com/tokudiro/text-compositor/issues/704)）。原稿は変わりません。

```powershell
text-compositor design.md --github
```

- `design.md`の`sysml`フェンスを`mermaid`にした`design.github.md`を、同じフォルダに書き出します。本文と、ほかの図は、そのままです。
- `.sysml`ファイルを指定すると、ビューごとの図を並べたMarkdownになります。
- Obunzuは「GitHub用に書き出す…」（文書の右クリック、または「ファイル」メニュー）、VS Codeの拡張はコマンド「Obunzu: GitHub用に書き出す」（右クリック）で、同じことができます。
- 図にできないフェンスがあると、何も書き出さず、行番号と理由を出します。
- 別のフォルダへ書き出すと、画像などの相対リンクは切れます。
- モデルを直したら、書き出し直してください。自動では更新しません。

## Structurizr固有の注意点

- **PDF出力では、既定で無効です。** 使うには`plugins: { structurizr: true }`を明示してください（内部で使う`structurizr-cli`一式が約99MBあるため）。Obunzuは、`structurizr-cli`を同梱しているため、常に有効です。
- 中身は、実際のStructurizr DSL構文どおりに書きます（[Structurizr DSL公式ドキュメント](https://docs.structurizr.com/dsl/language)を参照）。新しい描画コードは持たず、公式`structurizr-cli`でPlantUMLへ書き出し、PlantUMLと同じパイプラインで描画するだけです。
- **1つのワークスペースが定義できるビューは、1フェンスにつき1つだけです。** `structurizr-cli`は、ワークスペースが定義するビューの数だけファイルを分けて書き出す仕様で、こちらから1つだけ選ぶ方法がありません。2つ以上のビュー（`systemContext`と`container`を両方書く等）を定義すると、エラーで終了します。System ContextとContainerの両方を見せたい場合は、フェンスを2つに分け、共通のモデル定義はDSLの`!include`で別ファイルに切り出してください。

**`!include`の書き方と、取り込める範囲**（[#618](https://github.com/tokudiro/text-compositor/issues/618)）: `!include model.dsl`のように、原稿のあるフォルダからの相対パスで書きます。入れ子の`!include`は、取り込んだファイルのあるフォルダが基準です。取り込めるのは、プロジェクトの中にある`.dsl`ファイルだけです。URL・絶対パス・プロジェクトの外へ出るパス（`../`・シンボリックリンク）・`.dsl`以外・フォルダは、エラーになります。取り込んだファイルを直すと、図は描き直されます（Obunzuでは、保存し直すと表示も更新されます）。例は`sample/c4-structurizr/`にあります。
- `plugins.structurizr_auto_download`（既定`true`）で、Java・`structurizr-cli`一式の自動取得を制御します。`plugins.plantuml_auto_download`とは別の設定です（Structurizrを使うプロジェクトが、常にPlantUMLのフェンスも使うとは限らないため）。`plantuml.jar`自体は、`plugins.plantuml`の値に関わらず、内部実装として常に取得されます。

````markdown
::: layout-right
左にこのテキスト、右に図が並びます。

```mermaid
graph TD
  A --> B
```
:::
````

`::: layout-right`/`::: layout-compare`の中に置ける図は、Mermaidに限らずPlantUML・Graphviz（`dot`/`graphviz`フェンス）・D2（`d2`フェンス）・Structurizr（`structurizr`フェンス）・Pikchr・CeTZ・Fletcher・timeliney・finite・SVG（`svg`フェンス）・Markdown画像（`![alt](path)`、単独行のみ）のいずれも使えます。`::: layout-compare ... :::` は2つの図を左右に並べます（横長の図には不向き）。2つの種類を混在させる（例: 片方はMermaid図、もう片方は写真）こともできます。

図を左・テキストを右に置きたい場合は`layout-right`の左右反転版`layout-left`が使えます。中に置ける図の種類・書式は`layout-right`と同じです。

````markdown
::: layout-left
左に図、右にこのテキストが並びます。

```mermaid
graph TD
  A --> B
```
:::
````

左右の比率を変えたい場合は、ブロック名の後ろに`{left=... right=...}`を付けます（例: `layout-right {left=30 right=70}`）。省略時は`layout-right`がテキスト35:図65、`layout-left`が図65:テキスト35です。数字は比率として扱われるだけなので、合計が100である必要はありません（`{left=3 right=7}`と`{left=30 right=70}`は同じ見た目になります）。片方だけ指定した場合、もう片方は省略時の既定値のままです。

````markdown
::: layout-right {left=30 right=70}
テキストを控えめに、図を広めに配置します。

```mermaid
graph TD
  A --> B
```
:::
````

````markdown
::: layout-compare
```mermaid
graph TD
  A --> B
```

![完成イメージ](screenshot.png)
:::
````

## layout-feature: 写真メイン＋キャッチコピー

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

写真（または図）をフルブリードで敷き、下部に半透明の帯とキャッチコピーを重ねるレイアウトです。表紙・扉スライドなどで使います。

````markdown
::: layout-feature
![](photo.jpg)

かんたん、そのまま。
:::
````

中に置ける図/画像は`layout-right`/`layout-compare`と同じくMermaid・PlantUML・Graphviz・D2・Pikchr・CeTZ・Fletcher・timeliney・finite・SVG・Markdown画像のいずれも使えます。ただし、想定用途はほぼ写真です。写真はMarkdown側の`alt|width=`指定に関わらず枠いっぱいに敷き詰められ（トリミングあり）、縦長・横長どちらの写真でも枠からはみ出しません。

想定している用途はスライド自体と同じ横長〜正方形に近い写真です。縦長写真を置くと上下がトリミングされます（枠の高さに収まるよう左右基準で拡大されるため）。縦長写真の全体を見せたい場合はこのレイアウトの対象外とし、通常のMarkdown画像として配置してください。

## layout-columns: 箇条書き等をN列に分割

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

中身（任意のMarkdown）をN列に流し込みます。列数は省略時2列、`layout-columns {n=3}`のように`{n=...}`を付けるとN列にできます。

````markdown
::: layout-columns
- 項目1
- 項目2
- 項目3
- 項目4
:::

::: layout-columns {n=3}
- Alpha
- Beta
- Gamma
- Delta
- Epsilon
- Zeta
:::
````

`layout-right`/`layout-compare`と異なり中身の種類は問わず、箇条書き以外（段落など）が混在してもエラーにはなりません。

## layout-takahashi: 画面中央に大きな文字を表示する

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

高橋メソッド（1スライドに短い言葉を大きな文字だけで見せるプレゼン手法）のように、中身を画面の上下左右中央に大きな文字で表示したい場合は`::: layout-takahashi`を使います。

````markdown
::: layout-takahashi
やります。
:::
````

文字サイズは既定で96ptです。内容の長さに合わない場合は`{size=...}`で上書きできます。

````markdown
::: layout-takahashi {size=48pt}
少し長めの一言。
:::
````

`{size=...}`を省略した場合は既定の96ptのまま表示されます。値はTypstがそのまま解釈できる文字列（`48pt`等）で、他のlayout系ブロックの属性（`layout-right`の`left=`/`right=`等）と同様に妥当性チェックは行いません（不正な値はTypst側のコンパイルエラーになります）。

## align: 段落を中央寄せ・右寄せにする

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

本文（段落）を中央寄せ・右寄せにしたい場合は`::: align {align=...}`を使います。中身は複数行・複数段落でも構いません。

````markdown
::: align {align=center}
中央寄せにしたい段落。
:::

::: align {align=right}
右寄せにしたい段落。
:::
````

- `{align=center}`/`{align=right}`のいずれかを指定します。`{align=left}`も明示できます。ただし、指定しない場合と見た目は変わりません。
- `{align=...}`を省略した場合の見た目は、既定（左寄せ）から変わりません。
- Markdown画像側の`![alt|align=center](path)`のような属性（画像1枚だけの配置指定、[#75](https://github.com/tokudiro/text-compositor/issues/75)）とは別の記法です。画像1枚だけを中央寄せ・右寄せにしたい場合は画像側の`align`属性を、段落（テキスト）をまとめて寄せたい場合はこの`::: align`ブロックを使います。

## layers: 画像や図を重ねる

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

スクリーンショットに丸や矢印を重ねるように、画像や図を互いに重ねて1つの図にしたい場合は`::: layers`を使います。見出し行の文字列が、重ね全体の代替テキストです。

````markdown
::: layers 画面に注釈をつけたスクリーンショット
![](screenshot.png)

```svg {x=240 y=140}
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 60">
  <rect width="120" height="60" fill="none" stroke="red" stroke-width="4"/>
</svg>
```

![|x=40|y=20](badge.png)
:::
````

- **重なり順**: 先に書いたものが下、後に書いたものが上です。土台という区別はありません。
- **部品**: PNG・JPEG・SVGの画像（単独行の`![alt](ファイル)`）と、`svg`・Mermaidなどの図のフェンスを、同じように重ねられます。
- **位置**: すべての部品を、左上の同じ点に、原寸で置きます。ずらすときは`x=`・`y=`（ピクセル。負の値も可）を指定します。画像は`![|x=40|y=20](ファイル)`、フェンスは`{x=240 y=140}`と書きます。画像の`|`の前はaltですが、各層のaltは読み上げません。空にして構いません。
- **単位**: 部品の大きさは、それぞれの図の単位のままです。Graphvizの図はptで決まるため、注釈の`svg`にも`width="480pt"`のように書くと、座標が合います。単位なしの`svg`はpx扱いで、Graphvizの図に対して1.33倍ずれます。
- **大きさ**: 重ね全体の大きさは、全部品を包む最小の長方形です。はみ出した部分も切らずに表示します。ページの幅に収めるときは、全体を同じ比率で縮めます（部品ごとには縮めません）。PDFでは、高さも12cmまでに収めます。
- **代替テキスト**: 見出し行の文字列です。省略すると、装飾として読み上げから外れます。
- **`layout-*`の中**: `layout-right`・`layout-left`・`layout-compare`・`layout-feature`の中に置けます。重ね全体を1枚の図として扱います。`align`・`layout-columns`・`layout-takahashi`の中にも、文章と並べて置けます。
- **ダークと拡大（Obunzu）**: 重ねをクリックすると、通常の図と同じように、拡大表示が開きます。ダークのときは、通常の図と同じ規則で、部品がすべて図（`svg`・Mermaidなどのフェンス）の重ねだけを、明暗を反転して表示します。写真やスクリーンショットなどの画像が混じる重ねは、反転しません。見えにくいときは、Obunzuの設定の「配色」を「ライト」にすると、読みやすくなります。保存・コピーは、反転しない、元の見た目です。
- **保存（Obunzu）**: 重ねた図を右クリックすると、「画像（SVG）を保存…」「画像（PNG）を保存…」「画像をコピー」が出ます。保存・コピーするのは、重ねた結果の1枚です。部品の画像は、ファイルの中に埋め込まれるため、保存したファイルだけで開けます。コピーはPNG（2倍の大きさ。背景は透明）で、貼り付け先によって、透明な部分の見え方が変わります。
- **できないこと**: 外部URLの画像は読み込みません。HTML出力では、`data:`の画像も、まだ重ねられません。スライドの背景に重ねる使い方、アニメーション、ホバーで出る注釈も、対象外です。画像のファイルが見つからないとき、PDFはエラーにします。HTMLは、警告して、その部品だけ飛ばします。
