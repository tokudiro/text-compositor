# document: 文書全体の設定

| キー | 説明 | 既定値 |
| --- | --- | --- |
| `title` | 文書タイトル。表紙と本文ページのヘッダーに使われる。PDFのタイトル（プロパティ）にも入る | `"System_Specification"` |
| `subtitle` | サブタイトル。表紙に出る。PDFのサブジェクト（プロパティ）にも入る | `"自動生成ドキュメント"` |
| `author` | 著者名。表紙に出る。PDFの作成者（プロパティ）にも入る | `"開発チーム"` |
| `date` | 日付。`"auto"`（既定）だと、ビルドした日（`YYYY-MM-DD`）が入る。`YYYY-MM-DD`の形なら、PDFの作成日（プロパティ）にもなる | `"auto"` |
| `paper_size` | 用紙サイズ（`a4`, `a3`, `presentation-16-9` 等、Typstが認識する値） | `"a4"` |
| `landscape` | 横向きにするか。表紙・改版履歴・目次・本文のすべてに効く（章ごとの上書きは、本文だけ） | `false` |
| `binding_margin` | 綴じ代の幅（`"1cm"`・`"8mm"`など、単位つき。下記） | なし（左右とも同じ余白） |
| `binding_side` | 綴じる側（`left`・`right`）。`binding_margin`と一緒に使う | `left` |
| `cover` | 表紙の扱い（下記）。既定の`none`では、先頭の章の最初の見出しが、本文から外れる | `"none"` |
| `cover_page_number` | 表紙にページ番号を出すか | `false` |
| `toc` | 目次を出すか | `false` |
| `toc_depth` | 目次に載せる見出しの深さ（下記） | なし（すべての深さ） |
| `pagebreak_before` | その前で改ページする見出しのレベル（`[2]`など。下記） | なし（改ページしない） |
| `revision_history` | 改版履歴のページ（表紙と目次の間）に載せる一覧（下記） | なし（ページを出さない） |
| `abstract` | 概要（`paper`テンプレートのタイトルブロックに出す。下記） | なし |
| `header` | 本文ページのヘッダーに表示する文字列（下記） | `title`と同じ |
| `logo` | 本文ページのヘッダー左に表示するロゴ画像（下記） | なし |
| `footer` | 本文ページのフッターに表示する文字列（下記） | なし（ページ番号のみ） |
| `paginate` | 本文ページにページ番号を表示するか（下記） | `true` |
| `background` | 本文ページの背景画像（下記） | なし |
| `table_header` | 通常のMarkdownテーブルのヘッダ行スタイル（下記） | 無装飾 |
| `table_font_size` | 表の中の文字の大きさ（下記） | 本文と同じ |
| `code_block` | PDFのコードブロックの見た目（背景・枠線・大きさ。下記） | 薄いグレーの背景・等幅フォント・枠線なし |
| `glossary` | `[[用語]]`による巻末用語索引を生成するか（「Markdownファイルの書き方」の章を参照） | `false` |
| `marp_compat` | `---`/`***`/`___`をMarp互換で改ページとして扱うか（「Markdownファイルの書き方」の章を参照） | `false` |
| `csv_header` | `.csv`の章の1行目を、ヘッダー行にするか。`false`なら、すべての行がデータ行（「Markdownファイルの書き方」の章の「CSVファイル」を参照）。`chapters[]`ごとに上書きできます | `true` |
| `diagnostics.line_mapping` | Typstコンパイルエラーの行番号をMarkdownの行番号へ対応付ける精度（下記） | `"block"` |

## 綴じ代（`binding_margin`・`binding_side`）

見開きで綴じる印刷（製本・パンチ穴あけ）向けに、綴じる側（内側）の余白だけを広げます（[#321](https://github.com/tokudiro/text-compositor/issues/321)）。

```yaml
document:
  binding_margin: "1cm"   # 内側の余白を、1cm広げる
  binding_side: left      # 左綴じ（既定）。右綴じは right
```

- 左綴じでは、奇数ページ（右ページ）は左側、偶数ページ（左ページ）は右側の余白が広がります。右綴じは、その逆です。
- 本文・目次・改版履歴のページに効きます。表紙は1枚ものなので、変わりません。章ごとの向きや用紙の上書き（`landscape`・`paper_size`）をしても、綴じ代は続きます。
- 指定したときの本文の余白は、`template`で左右 2.5cm、`paper`で 1.8cm です（`template`の指定なしの余白は、用紙サイズに比例するTypstの既定値で、A4では 2.5cm です）。`slide`は綴じないため、指定しても何も起きません。
- 裁ち落とし（塗り足し）とトンボは、対応しません（理由は、仕様書の「綴じ代」の項を参照）。

## PDFのプロパティ

`title`・`subtitle`・`author`・`date`は、本文（表紙・ヘッダー）だけでなく、PDFのプロパティ（PDFビューアの「文書のプロパティ」・OSのファイルの詳細に出る情報）にも入ります（`template`・`paper`・`slide`の3つのテンプレート）。

| `document:`のキー | PDFのプロパティ |
| --- | --- |
| `title` | タイトル |
| `subtitle` | サブジェクト |
| `author` | 作成者 |
| `date` | 作成日（`YYYY-MM-DD`の形のときだけ。`2026年8月版`のような自由な文字列は、表紙にだけ出て、作成日は、ビルドした日時のままです） |

`date`が`"auto"`（既定）のときは、ビルドした日が、作成日になります（時刻は、`00:00`）。

`title`・`subtitle`・`author`を書かないと、上の表の既定値（`System_Specification`・`自動生成ドキュメント`・`開発チーム`）が、表紙にも、PDFのプロパティにも入ります。消したいときは、`""`（空文字）を書きます。

独自のテンプレート（`template.path`）は、`conf()`の中で`set document(...)`を書かないと、プロパティには入りません（「独自テンプレート」の章を参照）。

## 用途別の設定早見表

`templates/template.typ`は、ほぼ万能テンプレートです（[独自テンプレートを使う](10_custom_template.md)「いつ新しいテンプレートが要るか」を参照）。文書の種類ごとに、`document:`側の設定だけで大抵まかなえます。

| 用途 | 設定 |
| --- | --- |
| 仕様書（表紙・目次あり） | `cover: template` / `toc: true` |
| 軽量メモ（表紙・目次なし、要点だけ） | 何も指定しない（既定のまま） |
| テストケースの集約表 | `chapters`に`aggregate:`を指定（「chapters: 章の並び」の章を参照） |
| 論文・査読レポート（2段組み） | `template.path: paper` / `cover: template` / `abstract`（下記「paper: 2段組みの論文形式」） |
| マニュアル（注意書きを目立たせたい） | 本文中で`> [!NOTE]`等のalert記法を使う（「Markdownファイルの書き方」の章を参照）。`document:`側の追加設定は不要 |

### 軽量メモの例

`cover`/`toc`とも既定が「出さない」なので、何も指定しなければ表紙・目次なしの軽量メモになります。

```yaml
document:
  title: "週次ミーティングメモ"
  date: "auto"
```

```yaml
chapters:
  - "memo.md"
```

これだけで、1ページ目から本文がそのまま始まる短い文書が生成されます。表紙・目次が要らない用途（メモ・議事録・簡単な報告書等）に向いています。

ただし、既定の`cover: none`では、`memo.md`が`#`見出しで始まるとき、その見出しが、本文から外れます（下記「cover の4つのモード」）。見出しも本文に残したいときは、`cover: markdown`を足します。

## header / footer / paginate: 本文ページのヘッダー・フッター

```yaml
document:
  header: "システム仕様書"   # 省略時はdocument.titleが使われる
  footer: "社外秘"           # 省略時はページ番号のみ
  paginate: true             # falseにするとページ番号を出さない
```

`chapters`側で章ごとに上書きできます（`landscape`/`paper_size`と同じ優先順位パターン。「chapters: 章の並び」の章を参照）。フッターにカスタム文字列とページ番号を両方指定した場合は、左にフッター文字列・右にページ番号が並びます。この設定はMarpの`header`/`footer`/`paginate`ディレクティブとは無関係です（[#42](https://github.com/tokudiro/text-compositor/issues/42)。ディレクティブは「Markdownの書き方」の章を参照）。

## logo: ヘッダーのロゴ画像

本文ページのヘッダー左側にロゴ画像を出せます（右側の`header`文字列と併記されます）。

```yaml
document:
  logo: "logo.png"   # config.yamlからの相対パス
```

`chapters`側で章ごとに上書き・解除（`logo: null`）できます（`header`/`footer`/`background`と同じ優先順位パターン）。表紙・目次には出ません（本文ページのみ）。

コピーライト表記（`© 2026 Your Company`のような文言）に画像は不要です。既存の`footer`にそのまま書けます。

**推奨サイズ**: 表示高さは約1.2em（本文10.5ptに対して約12〜13pt相当）に固定され、元画像の解像度は表示サイズに影響しません（2000px四方の画像でも同じ高さに縮小されます）。ただし**縦横比**はそのまま反映されるため、正方形に近いアイコン風のロゴを推奨します。横長のワードマーク（会社名だけの横長画像等）は、ヘッダー幅を大きく占有する帯状の表示になるため避けてください。

```yaml
document:
  footer: "© 2026 Your Company"
```

## background: 背景画像

本文ページ全体に、透かしや地紋のような背景画像を敷けます。

```yaml
document:
  background: "watermark.png"   # config.yamlからの相対パス
```

`chapters`側で章ごとに上書きできます（`header`/`footer`/`paginate`と同じ優先順位パターン。`background: null`を指定すると、その章だけ背景を外せます）。front-matter経由での上書きは非対応です（パス値のため、`table_header`と同じ理由）。

画像はページ全面に敷かれ、本文はその上に通常どおりレイアウトされます。透明度の自動調整は行わないため、本文が読みにくくならないよう、あらかじめ薄い・低コントラストな画像を用意してください。ファイルサイズが大きいとPDFの出力サイズにも影響します。

## table_header: テーブルヘッダのスタイル

通常のMarkdownテーブル（` | a | b | `構文）のヘッダ行に、太字・背景色・文字色を指定できます（`chapters`側で章ごとに上書きも可能。「chapters: 章の並び」の章を参照）。未指定のキーは装飾なし（従来どおり）です。

```yaml
document:
  table_header:
    bold: true            # 既定 false
    background: "#eeeeee" # 既定 none（Typstのrgb()に渡せる形式。#rrggbb等）
    color: "#333333"      # 既定 none
```

なお、aggregate（YAML/JSONテストケース集約）テーブルのヘッダは対象外です（別途固定スタイルが適用されます）。

## table_font_size: 表の中の文字の大きさ

表（Markdownの表、`table`フェンス、CSVの章、aggregate）の中の文字だけを、本文より小さくできます。列の数が多い表や、縦置きの用紙で、セルの折り返しが減り、読みやすくなります。

```yaml
document:
  table_font_size: 9pt   # 本文が10.5ptのとき。数値＋ptの形（8.5ptなど）。省略すると、本文と同じ大きさ
```

- 書式が誤っているときは（`9`・`9px`など）、エラーにして止めます。
- aggregateの章の`font_size`は、この設定より優先されます。
- 表の中のインラインコードは、この大きさを基準に、さらに小さくなります。
- 目安: A4縦の設計書（表が多い）で、本文10.5ptに対して9ptにすると、全体のページ数が約15%減りました（53→45ページ。arc42のサンプル）。
- 現状は`document:`だけに書けます（章・sectionごとの上書きは、非対応）。HTML出力には、反映されません。

## code_block: コードブロックの見た目

![text-compositor](badges/text-compositor.svg) ![Obunzu](badges/obunzu.svg)

PDFのコードブロック（` ``` `で囲んだコード、`.yaml`・`.txt`などの章）には、既定で、薄いグレーの背景（`#f6f8fa`。Obunzuと同じ色）が付き、等幅フォント（Noto Sans Mono CJK JP）で出ます。枠線は、既定では付きません。`code_block`で、枠線と大きさを足したり、装飾をやめたりできます（[#511](https://github.com/tokudiro/text-compositor/issues/511)）。

```yaml
document:
  code_block:
    font_size: 8pt          # コードの大きさ。省略時は、Typstの既定（本文の0.8倍）
    border: true            # 枠線を付ける（色・太さは、既定値）
    # または、色・太さを指定する
    border:
      color: "#d1d9e0"      # 既定。`#rrggbb`などと、Typstの色の名前（`red`・`gray`など）
      width: 0.75pt         # 既定。数値＋pt
```

- `border`は、`true`（既定の色と太さ）、`false`（枠線なし。既定）、または、`color`・`width`のマッピングです。片方だけを書くと、もう片方は既定値（`#d1d9e0`・`0.75pt`）になります。
- `font_size`・`width`は、`8pt`・`0.75pt`のように、数値の後ろに`pt`を付けます。
- `code_block: false`を書くと、その範囲では、背景も等幅フォントも付きません（コードは、使うテンプレートの見た目のままです）。
- **章ごと・sectionごとに上書きできます。** `chapters[]`の章（`file:`）にも、`section:`にも書け、優先順位は「章 ＞ section ＞ `document:`」です（`table_header`と同じ。キー単位で重ねます。「chapters: 章の並び」の章を参照）。front-matterでの上書きは、できません。
- `code_block`を書いた章・sectionは、上の階層が`false`でも、装飾が戻ります。`border: true`は、上の階層の色・太さを、そのまま残します。
- 誤り（型・知らないキー・色・単位）は、ビルドの最初に、エラーで止まります。

```yaml
document:
  code_block: {font_size: 8pt}          # 全体は、8pt
chapters:
  - "overview.md"
  - file: "api.md"
    code_block: {border: true}          # この章だけ、枠線を付ける
  - file: "appendix.md"
    code_block: false                   # この章は、装飾しない
```

**対象と、対象外**

- 独自テンプレート（`template.path`の`.typ`）でも、同じに効きます。独自テンプレートが、コードブロックを自分で装飾している場合は、二重になることがあります。その場合は、`code_block: false`で、ツールの装飾をやめてください。
- Graphviz（`dot`・`graphviz`。プラグインが有効なとき）は、図になるため、枠に包みません。ChordProの譜面と、`typst-exec`の生のTypstも、対象外です。
- インラインのコード（`` `code` ``）の等幅フォントは、同梱のテンプレート（`template`・`slide`・`paper`）の設定です。背景・枠線・大きさは、付きません。
- Noto Sans Mono CJK JPは、日本語だけでなく、ハングルや簡体字も持ちます。そのため、本文中のそれらの字も、等幅の字形で表示されます（今までは、空の四角でした）。

**Obunzuでの枠線**

`config.yaml`の`code_block`は、PDFだけに効きます。Obunzuのコードブロックには、いつも背景が付きます。枠線は、読む人の表示設定です。設定画面の「コードブロックの枠線」で、「付ける」「付けない」を選べます（既定は「付けない」。選んだ状態は、覚えます）。

## toc: 目次の表示/非表示

既定では目次を出しません。出したい場合は明示的に指定します。

```yaml
document:
  toc: true   # 目次を出す
```

指定すると目次のページ（見出し・ローマ数字のページ番号）が追加されます。本文のページ番号は目次の有無に関わらず1から始まります。

**toc_depth: 目次に載せる見出しの深さ**

見出しが多く、目次が長くなるときは、`toc_depth`で、目次に載せる見出しの深さを決められます（[#633](https://github.com/tokudiro/text-compositor/issues/633)）。

```yaml
document:
  toc: true
  toc_depth: 2   # 「#」と「##」の見出しだけを、目次に載せる
```

- 値は、1以上の整数です。`1`なら`#`だけ、`2`なら`##`まで、`3`なら`###`までを載せます。それより深い見出しは、本文には出ますが、目次には載りません。
- 書かなければ、これまでどおり、すべての深さの見出しを載せます。
- 深さは、PDFでの見出しの深さで数えます。`chapters:`の`section`（または`heading_offset`）で見出しを下げた章では、`#`が2段目になります。その場合は、1つ大きい値にしてください（「chapters: 章の並び」の章を参照）。
- `toc: true`のときだけ効きます。`paper`・`slide`テンプレートには目次が無いため、受け取って何もしません。

## pagebreak_before: 節ごとに改ページする

節ごとに1ページへ収めたい設計書などでは、`pagebreak_before`で、指定した見出しレベルの前で改ページできます（[#629](https://github.com/tokudiro/text-compositor/issues/629)）。`<!-- pagebreak -->`を、節ごとに手で書く必要はありません。

```yaml
document:
  pagebreak_before: [2]   # 「##」の前で、改ページする（[2, 3]なら「###」の前でも）
```

- 値は、見出しレベルの整数、またはそのリストです（`2`と`[2]`は同じ）。`#`（レベル1）は、同梱の`template`テンプレートが、もともと、章ごとに改ページします。
- レベルは、PDFでの見出しの深さで数えます。`section`や`heading_offset`で見出しを下げた章では、`#`が2段目になります（`toc_depth`と同じ数え方です）。
- 改ページは「弱い改ページ」です。すでにページの先頭にある見出しの前では、空のページを作りません。
- 章ごとに上書きできます。優先順位は、章の指定、`section`の指定、`document:`の順です。空のリスト（`pagebreak_before: []`）は、その章だけ、改ページを打ち消します。

```yaml
document:
  pagebreak_before: [2]
chapters:
  - 01_intro.md
  - file: 02_notes.md
    pagebreak_before: []   # この章は、節の前で、改ページしない
```

- 値が整数でない・0以下・真偽値のときは、ビルドをエラーで止めます。
- `paper`テンプレートは、章ごとの改ページと同じく、`pagebreak_before`も効きません（下記「paper: 2段組みの論文形式」の章）。ObunzuのHTML出力でも、改ページは無視されます。

**見出しと図が、別のページに分かれないようにする**

見出しは、直後の内容と同じページに載ります。次の並びでも、見出しと導入の段落は、図と同じページへ送られます。

```markdown
## 8.5 データ構造

主なデータと、その関係を示す。

(ここに図（```plantuml など）)
```

- 対象は、「見出し → 1つの段落 → 図（Mermaid・PlantUML・Graphviz・SVGなどのフェンス）」の並びだけです。図が入りきらないときは、見出しと段落ごと、次のページへ送ります。
- 段落が2つ以上あるとき、図の前に別の内容があるときは、これまでどおりです。
- 表は、この対象に入りません。表の最後の1行だけが次のページにはみ出す問題は、このバージョンでは扱いません。表の見出し行は、ページをまたぐと、次のページにも繰り返されます。

## revision_history: 改版履歴のページ

版数・日付・改版内容の一覧を、表紙と目次の間に独立した1ページとして挿入します。

```yaml
document:
  cover: template
  toc: true
  revision_history:
    - version: "1.0"
      date: "2026-08-01"
      description: "初版"
      author: "田中"          # 担当。どの行にも書かなければ、担当の列は出ません
    - version: "1.1"
      date: "2026-09-10"
      description: |          # 複数行も書けます
        第3章を追加
        誤記の修正
```

- `revision_history` を書いたときだけ、ページが挿入されます。書かない（または空のリスト）場合は、従来どおり何も出ません。
- 各行に書けるキーは `version`/`date`/`description`/`author` です。すべて省略可能で、その列は空欄になります。1行に少なくとも1つは値が必要です。綴りミスなど、これ以外のキーはエラーになります。
- 値は文字列として表示され、`#` や `*` などのMarkdown・Typstの記法として解釈されません。`1.10` のような版数は、YAMLで数値 `1.1` として読まれるため、引用符で囲んでください。`date: 2026-08-01` のようにYAMLの日付として書いても、そのまま表示されます。
- 行は書いた順に並びます。新しい版を先頭に置くか末尾に置くかは、運用に合わせて決めてください。
- ページ番号は目次と同じローマ数字（i, ii, …）で、目次へ続きます（改版履歴が i、目次が ii）。本文は、これまでどおり1から始まります。
- 同梱の `slide.typ`（スライド用テンプレート）では、この設定は何も出力しません（エラーにもなりません）。独自テンプレートで使う場合は、「独自テンプレートを使う」の章を参照してください。
- 版数の値を本文の `{{VERSION}}` と揃えたい場合は、現状は両方に同じ値を書いてください（`variables:` は `document:` の値には適用されません）。

## paper: 2段組みの論文形式

`template.path: paper` を指定すると、論文・査読レポート向けの2段組みで出力します（[#64](https://github.com/tokudiro/text-compositor/issues/64)）。完全な例は、リポジトリの `sample/paper/` です。

```yaml
document:
  title: "Markdownから2段組みPDFを作る"
  subtitle: ""       # 未指定だと、既定値の「自動生成ドキュメント」が出る。空文字で消す
  author: "text-compositor"
  date: "2026-09-19"
  cover: template    # paperでは、1ページ目上部のタイトルブロックを出す（下記）
  abstract: |
    Markdownの原稿を、2段組みのPDFへ変換するテンプレートを示す。
template:
  path: "paper"
```

- **タイトルブロック**: `cover` は、表紙ページではなく、1ページ目の上部にある全幅のブロック（タイトル・副題・著者・日付・概要）の有無を指します。論文には独立した表紙ページを設けません。`cover` の既定は `none` で、このときはタイトルブロックが出ず、先頭章のH1も落ちます。`cover: template` を指定してください。
- **`abstract`**: タイトルブロックの下に「概要」として出す文字列です。複数行も書けます。値は文字列として表示され、`#` や `*` などのMarkdown・Typstの記法として解釈されません。文字列以外を書くとエラーになります。`paper` 以外の同梱テンプレートは、この設定を何も出力しません（エラーにもなりません）。
- **見出し**: `1`、`1.1` の形式で自動的に番号が付きます。
- **章ごとの改ページはしません**: 本文は、章をまたいで段を続けて流れます。ただし、`<!-- pagebreak -->` による明示の改ページも効きません。
- **`pagebreak_before`**: 章ごとの改ページと同じく、効きません。
- **`toc`・`toc_depth`・`cover_page_number`・`revision_history`**: 論文には目次・表紙ページ・改版履歴がないため、受け取って何も出力しません。
- **段幅の制約**: 段幅より広い表やコードは、折り返されるか、はみ出します。画像と図（Graphviz・Mermaid等）は、段幅に収まるよう自動的に縮小されます。
- **範囲外**: 参考文献・引用（Typstの `bibliography()` との連携）は、現状は対応していません。

## diagnostics.line_mapping: エラー行のMarkdownへの対応付け

Typstのコンパイルに失敗すると、既定では`temp_build.typ:42:3`のようにビルド用の中間ファイル（生成されたTypstコード）の行番号でエラーが表示され、元のMarkdownの何行目が原因か分かりにくい問題があります。この設定で、失敗時のメッセージに元のMarkdownファイル・行番号のヒントを追加できます（[#27](https://github.com/tokudiro/text-compositor/issues/27)）。

```yaml
document:
  diagnostics:
    line_mapping: "block"   # 既定
```

- `"block"`（既定）: 見出し・段落・リスト全体・テーブル全体・区切り線・コードフェンス単位で対応付けます。リスト項目やテーブルのセル単位までは特定できません。
- `"off"`: 対応付けを行わず、従来どおりTypst側の生の行番号のみを表示します。

`"block"`は生成コードに目印となる行コメントを挿し込むため、コンパイル失敗時に温存される中間ファイル（`temp_build.typ`）を直接デバッグする際にも、どのコメント行がどのMarkdown行に対応するか目視で追えます。

## cover の4つのモード

Marp形式（先頭に `# タイトル` `## サブタイトル` のスライド）で書かれた原稿と共用する場合に関係します。既定では表紙を出しません。

- `template`: テンプレートの表紙だけを出す。Markdown側はそのまま。
- `replace`: テンプレートの表紙を出し、Markdown先頭のタイトルスライド（H1+H2）を取り除く。Marpと共用の原稿で二重表紙を避けたいときに推奨。
- `markdown`: テンプレートの表紙を出さず、Markdown先頭のスライドをそのまま表紙にする。
- `none`（既定）: どちらの表紙も出さない。Markdown先頭のタイトル（H1。タイトルスライドの形なら、続くH2も）は、`replace`と同じく、本文から取り除く。

> [!IMPORTANT]
> 既定の`none`では、表紙が出ないうえに、**先頭の章の最初の`#`見出しが、どこにも出ません**。Marpの原稿ではない、設計書のような原稿（`# 1 はじめに と 目標`で始まる章など）でも、外れます。見出しを残すには、表紙なしなら`cover: markdown`、表紙ありなら`cover: template`を指定します。先頭の要素が`section`の見出しのときや、2章め以降の見出しは、外しません。

外したときは、ビルドの出力に、次のように出ます（[#631](https://github.com/tokudiro/text-compositor/issues/631)）。

```text
[Info] Cover: document.cover is 'none' (the default), so the leading heading of …/01_intro.md was removed from the body (1 はじめに と 目標). To keep it, set document.cover to 'markdown' (no cover page) or 'template' (with a cover page).
```
