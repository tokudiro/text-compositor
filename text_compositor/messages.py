"""メッセージの一覧表（#715）。{ID: {"ja": 日本語, "en": 英語}}。

コードからは、`i18n.t("ID", 引数=…)`で呼ぶ。引数は`{名前}`で埋め、日本語と英語で、同じ名前にそろえる
（`i18n.problems()`が、テストで確かめる）。語順が違っても、引数の位置は、言語ごとに決められる。

付け替えていない文は、コードの中に、今のまま書いてある（段階的に移す）。
IDは、`場所.意味`の形にする。
"""

MESSAGES = {
    # -- Obunzuで開くファイル（html_output.py） -------------------------------------------
    "html.supported_files": {
        "ja": ("Obunzuで開けるのは、Markdown（.md）・図（.mmd・.puml・.d2・.dot・.pikchr・.flow・.bizmodel・.bmv・.sysml など）・"
               "テキスト（.txt）・CSV（.csv）・コード譜（.cho・.chordpro・.pro）・画像（.svg・.png・.jpg・.gif・.webp など）・"
               "設定ファイルとソースコード（.yaml・.json・.py など）です。"),
        "en": ("Obunzu can open Markdown (.md), diagrams (.mmd, .puml, .d2, .dot, .pikchr, .flow, .bizmodel, .bmv, .sysml and more), "
               "text (.txt), CSV (.csv), chord sheets (.cho, .chordpro, .pro), images (.svg, .png, .jpg, .gif, .webp and more), "
               "and configuration files and source code (.yaml, .json, .py and more)."),
    },
    "html.binary_file": {
        "ja": "バイナリのファイル（PDFなど）は、開けません。",
        "en": "A binary file (such as a PDF) cannot be opened.",
    },
    "html.reason.bom": {
        "ja": "BOMつきのUTF-8です。",
        "en": "The file is UTF-8 with a BOM.",
    },
    "html.reason.utf16": {
        "ja": "UTF-16です。",
        "en": "The file is UTF-16.",
    },
    "html.reason.not_utf8": {
        "ja": "UTF-8として読めない文字があります（Shift_JISなどの可能性があります）。",
        "en": "The file has characters that cannot be read as UTF-8 (it may be Shift_JIS, for example).",
    },
    "html.not_utf8_detail": {
        "ja": "{reason}文字コードは、UTF-8（BOMなし）だけに対応しています。UTF-8（BOMなし）で保存し直してください。",
        "en": "{reason} Only UTF-8 (without a BOM) is supported. Save the file again as UTF-8 (without a BOM).",
    },
    "html.truncated": {
        "ja": "ファイルが大きいため、先頭の約{limit}（{what}）だけを表示しています（全体は、約{size_mb} MB）。",
        "en": "The file is large, so only the first {limit} ({what}) is shown (the whole file is about {size_mb} MB).",
    },
    "html.chars": {
        "ja": "文字数で約{count}文字",
        "en": "about {count} characters",
    },
    "html.rows": {
        "ja": "{count}行",
        "en": "{count} rows",
    },
    "html.no_highlight": {
        "ja": "ファイルが大きいため、色は付けずに表示しています（色を付けるのは、約{limit} KBまでです）。",
        "en": "The file is large, so it is shown without syntax highlighting (highlighting is applied up to about {limit} KB).",
    },
    "html.empty_csv": {
        "ja": "空のCSVファイルです。",
        "en": "The CSV file is empty.",
    },
    "html.blocked_image": {
        "ja": "外部の画像は、既定で読み込みません（設定で許可できます）",
        "en": "External images are not loaded by default (you can allow them in the settings)",
    },
}
