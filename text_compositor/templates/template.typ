// 補助関数（fit-image・render-graph・callout・render-header・render-footer・render-background）は
// _common.typへ切り出した（#63）。build.pyが生成するコードはこのモジュールからも
// 同じ名前でimportするため、ここで読み込むだけで（再エクスポートされて）そのまま使える。
#import "_common.typ": fit-image, render-graph, code-font, callout, render-header, render-footer, render-background, meta-date, page-margin

#let conf(
  title: none,
  subtitle: none,
  author: none,
  date: none,
  paper_size: "a4",
  landscape: false,
  cover: true,
  cover_page_number: false,
  toc: false,
  toc_depth: none, // 目次に載せる見出しの深さ（#633）。noneなら、すべての深さ
  revision_history: none,
  abstract: none, // 論文形式のテンプレート（paper.typ）用。ここでは受け取るだけで何も出さない（#64）
  graphviz: true,
  header: none,
  footer: none,
  paginate: true,
  background: none,
  logo: none,
  binding_margin: none, // 綴じ代（#321）。見開きで綴じる側の余白を広げる幅（例: 1cm）。noneなら無し
  binding_side: left,
  doc,
) = {
  // PDFのメタデータ（プロパティ）。document:のtitle・subtitle・author・dateを、Title・Subject・Author・作成日に入れる（#317）。
  // 未指定の項目は、設定しない（Typstの既定のまま）。dateは、YYYY-MM-DDのときだけ、作成日にする。
  set document(
    title: if title != none { title } else { auto },
    description: if subtitle != none { subtitle } else { none },
    author: if author != none { author } else { () },
    date: meta-date(date),
  )
  // フォント設定（CJKフォントは build.py が取得・キャッシュした Noto Sans JP を --font-path 経由で渡す。
  // OSフォントは直接指定しない。Noto Sans JP に無いグリフはTypstが自動でシステムフォントにフォールバックする）
  set text(font: "Noto Sans JP", size: 10.5pt)

  // プラグイン: Graphviz (dot) 自動レンダリングと、はみ出し防止の自動縮小
  // graphviz: false のときは既定のraw表示（素のコード表示）にフォールバックする。
  // showルール自体は常時登録する（ifブロックの中で宣言すると、ブロックを抜けた
  // doc側には効かなくなる。show/setはブロックスコープで閉じるため）。
  // render-graph()自体はモジュールのトップレベルで定義済み（#82でwidth/height対応のため移動）。
  // インラインのコードの等幅フォント（#511）。コードブロックの背景・フォントは、Python側（code_block_style.py）が付ける（`code_block: false`のとき、コードブロックは、このルールの対象にしない）。
  show raw.where(block: false): set text(font: code-font)
  show raw.where(lang: "dot"): it => if graphviz { align(center)[#render-graph(it.text)] } else { it }
  show raw.where(lang: "graphviz"): it => if graphviz { align(center)[#render-graph(it.text)] } else { it }

  // -------------------------
  // 1. 表紙 (Cover Page) : cover: false のときは省略する
  // -------------------------
  if cover {
    // 用紙と向きは、本文・改版履歴・目次と同じ（`document.paper_size`・`document.landscape`。#636）。
    // 以前は、A4縦に固定していたため、A4横の文書で、表紙だけが縦になった。
    set page(
      paper: paper_size, flipped: landscape, margin: 2.5cm, header: none,
      footer: if cover_page_number { align(center)[#text(10pt)[#context counter(page).display("1")]] } else { none }
    )

    align(center + horizon)[
      #text(24pt, weight: "bold")[#title]
      #v(3em)
      #text(14pt)[#subtitle]
      #v(4em)
      #text(12pt)[#author]
      #v(1em)
      #text(12pt)[#date]
    ]
    pagebreak()
  }

  // -------------------------
  // 1.5. 改版履歴 (Revision History) : revision_history: none のときは省略する（#56）
  //   表紙と目次の間に、独立した1ページとして挿入する。revision_historyは
  //   (version:, date:, description:, author:) の辞書の配列（値はいずれも文字列。build.pyが
  //   document.revision_historyから生成する）。担当（author）列は、1件でも値があるときだけ出す。
  //   descriptionの改行は、文字列中の\nをlinebreak()へ変換して表現する。
  //   ページ番号は目次と同じローマ数字で、目次へ続ける（下の目次側でリセットしない）。
  // -------------------------
  if revision_history != none {
    set page(
      paper: paper_size,
      flipped: landscape,
      margin: page-margin(2cm, 2.5cm, binding_margin),
      binding: binding_side,
      header: none,
      footer: align(center)[#text(10pt)[- #context counter(page).display("i") -]]
    )
    counter(page).update(1)

    align(center)[
      #text(18pt, weight: "bold")[改版履歴]
    ]
    v(1.5em)

    let has-author = revision_history.any(r => r.author != "")
    let cell(s) = s.split("\n").join(linebreak())
    let head = ([*版数*], [*日付*], [*改版内容*])
    let widths = (auto, auto, 1fr)
    if has-author {
      head.push([*担当*])
      widths.push(auto)
    }
    let rows = revision_history.map(r => {
      let cells = (cell(r.version), cell(r.date), cell(r.description))
      if has-author { cells.push(cell(r.author)) }
      cells
    }).flatten()
    table(
      columns: widths,
      align: left,
      stroke: 0.5pt + luma(150),
      fill: (_, row) => if row == 0 { luma(240) } else { none },
      table.header(..head),
      ..rows,
    )
    pagebreak()
  }

  // -------------------------
  // 2. 目次 (Table of Contents) : toc: false のときは省略する
  // -------------------------
  if toc {
    set page(
      paper: paper_size,
      flipped: landscape,
      margin: page-margin(2cm, 2.5cm, binding_margin),
      binding: binding_side,
      header: none,
      footer: align(center)[#text(10pt)[- #context counter(page).display("i") -]]
    )
    // 目次のページ番号を i から開始。ただし改版履歴ページがある場合は、その続き（ii）にする
    if revision_history == none { counter(page).update(1) }

    align(center)[
      #text(18pt, weight: "bold")[目次]
    ]
    v(1.5em)
    outline(title: none, indent: auto, depth: toc_depth)
    pagebreak()
  }

  // -------------------------
  // 3. 本文 (Body)
  // -------------------------
  set page(
    paper: paper_size,
    flipped: landscape,
    // 綴じ代があるときだけ、余白を明示する（2.5cmは、A4でのTypstの既定の余白）。ないときは従来どおりTypstの既定
    ..if binding_margin != none { (margin: page-margin(2.5cm, 2.5cm, binding_margin), binding: binding_side) },
    header: render-header(if header != none { header } else { title }, logo),
    footer: render-footer(footer, paginate),
    background: render-background(background),
  )
  counter(page).update(1) // 本文のページ番号を 1 からリセット

  set par(justify: true, leading: 0.8em)

  // 見出し1 (大見出し/章) の直前で必ず改ページする（すでにページ先頭の場合はスキップ）
  show heading.where(level: 1): it => {
    pagebreak(weak: true)
    v(1em)
    it
    v(0.5em)
  }

  doc
}
