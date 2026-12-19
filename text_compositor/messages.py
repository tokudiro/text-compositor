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

    # -- コマンドライン（build.py）：--helpの説明と、引数の誤り ------------------------------
    "cli.description": {
        "ja": "Markdown -> Typst -> PDF ドキュメントビルダー",
        "en": "Markdown -> Typst -> PDF document builder",
    },
    "cli.help.markdown": {
        "ja": ("単一のMarkdownファイルを、設定ファイルなしでPDFにする（#179）。出力先の既定は、原稿と同じフォルダの"
               "<ファイル名>.pdf。表紙は出さず（先頭の見出しを落とさない）、タイトルはファイル名。"
               "--config・--config-list・--check-env・--watch・--if-changed・--cleanとは同時指定できない。"),
        "en": ("Turn a single Markdown file into a PDF without a configuration file (#179). The output defaults to "
               "<file name>.pdf in the same folder as the source. No cover page is made (the first heading is kept), "
               "and the title is the file name. Cannot be combined with --config, --config-list, --check-env, "
               "--watch, --if-changed or --clean."),
    },
    "cli.help.output": {
        "ja": ("FILE.mdを指定したときの、出力PDFのパス（相対パスはカレントディレクトリ基準）。"
               "既存のフォルダ、または区切り文字で終わる値なら、その中に<ファイル名>.pdfを作る。"),
        "en": ("Output PDF path when FILE.md is given (a relative path is based on the current directory). "
               "If the value is an existing folder or ends with a path separator, <file name>.pdf is made inside it."),
    },
    "cli.help.template": {
        "ja": ("FILE.mdを指定したときのテンプレート。同梱テンプレートの名前（template・slide・paper）、"
               ".typファイルのパス（相対パスはカレントディレクトリ基準）。既定はtemplate。"),
        "en": ("Template when FILE.md is given: the name of a bundled template (template, slide, paper) or the path "
               "of a .typ file (a relative path is based on the current directory). The default is template."),
    },
    "cli.help.config": {
        "ja": "設定ファイル(yaml/json)へのパス。省略時はカレントディレクトリの text-compositor.config.yaml/.json を探す。",
        "en": "Path to the configuration file (yaml/json). If omitted, text-compositor.config.yaml/.json in the current directory is used.",
    },
    "cli.help.config_list": {
        "ja": ("ビルド対象のconfigファイルパスを1行1件で列挙したテキストファイル。空行と'#'で始まる行は無視される。"
               "--configとは同時指定できない。相対パスはこのファイル自身の置き場所が基準。"),
        "en": ("A text file listing the config file paths to build, one per line. Blank lines and lines starting with '#' "
               "are ignored. Cannot be combined with --config. A relative path is based on the location of this file."),
    },
    "cli.help.check_env": {
        "ja": ("ビルドを実行せず、実行環境の前提（依存パッケージ・Typstバージョン・"
               "フォントキャッシュ・mermaid/plantumlに必要なツール）を確認して終了する（#37）。"
               "--configと併用するとそのplugins設定を反映する。NGが1件でもあればexit code 1。"),
        "en": ("Do not build; check the prerequisites (dependency packages, Typst version, font cache, and the tools "
               "mermaid/plantuml need) and exit (#37). With --config, its plugins setting is taken into account. "
               "Exits with code 1 if any check fails."),
    },
    "cli.help.quiet": {
        "ja": "[Info]レベルのログを抑制する（[Warning]/[Error]/[Success]は常に表示）。-vとは同時指定できない。",
        "en": "Suppress [Info] logs ([Warning]/[Error]/[Success] are always shown). Cannot be combined with -v.",
    },
    "cli.help.verbose": {
        "ja": "[Info]に加え、処理中の章やキャッシュ再利用状況など[Verbose]レベルの詳細なログも表示する。-qとは同時指定できない。",
        "en": "In addition to [Info], show [Verbose] details such as the chapter being processed and cache reuse. Cannot be combined with -q.",
    },
    "cli.help.keep_temp": {
        "ja": ("ビルド成功時も中間ファイル（temp_build.typ等、.text-compositor/配下）を削除せずに残す。"
               "既定ではビルド失敗時のみ残る（デバッグ用）。"),
        "en": ("Keep the intermediate files (such as temp_build.typ, under .text-compositor/) even when the build succeeds. "
               "By default they are kept only when the build fails (for debugging)."),
    },
    "cli.help.watch": {
        "ja": ("初回ビルド後も終了せず、config・入力ファイル・テンプレートの保存を検知して自動で再ビルドする（#30）。"
               "ビルドが失敗しても終了せず、次の保存を待つ。Ctrl+Cで終了する。--check-envとは同時指定できない。"),
        "en": ("Do not exit after the first build; rebuild automatically when the config, input files or template are saved (#30). "
               "A failed build does not end it; it waits for the next save. Press Ctrl+C to exit. Cannot be combined with --check-env."),
    },
    "cli.help.if_changed": {
        "ja": ("出力PDFが、config・入力ファイル・テンプレート・ツール自身のいずれよりも新しい場合はビルドをスキップする"
               "（makeと同様の更新日時による判定、#151）。既定は従来どおり常に再生成する。"
               "--clean/--watchとは同時指定できない。"),
        "en": ("Skip the build if the output PDF is newer than the config, input files, template and the tool itself "
               "(judged by modification time, like make; #151). By default it is always regenerated. "
               "Cannot be combined with --clean or --watch."),
    },
    "cli.help.clean": {
        "ja": ("ビルドせず、生成物を削除して終了する（#151）。削除対象は出力PDFと、"
               ".text-compositor/配下の中間ファイル（temp_build.typ・_template.typ・_common.typ）。"
               "図表キャッシュ（.text-compositor/cache/）は残す（--clean-cacheで削除）。"),
        "en": ("Do not build; delete the generated files and exit (#151). The output PDF and the intermediate files under "
               ".text-compositor/ (temp_build.typ, _template.typ, _common.typ) are deleted. "
               "The diagram cache (.text-compositor/cache/) is kept (use --clean-cache to delete it)."),
    },
    "cli.help.clean_cache": {
        "ja": ("--cleanの削除対象に、図表キャッシュ（.text-compositor/cache/）も加える。"
               "単独で指定しても--cleanを含む。再生成コストが高いため別オプションにしている。"),
        "en": ("Also delete the diagram cache (.text-compositor/cache/) with --clean. It implies --clean. "
               "It is a separate option because regenerating the cache is costly."),
    },
    "cli.help.github": {
        "ja": ("PDFを作らず、SysMLの図をMermaidにした、GitHub向けのMarkdownを書き出す（#704）。FILE.mdには"
               ".sysmlも指定できる。出力先の既定は<ファイル名>.github.md（-oで変更できる）。原稿は変えない。"),
        "en": ("Do not make a PDF; write Markdown for GitHub in which SysML diagrams are turned into Mermaid (#704). "
               "FILE.md may also be a .sysml file. The output defaults to <file name>.github.md (change it with -o). "
               "The source is not modified."),
    },
    "cli.help.lang": {
        "ja": "メッセージの言語（ja・en）。省略すると、OSの言語に合わせる（判定できなければja）。",
        "en": "Language of messages (ja, en). If omitted, the OS language is used (ja if it cannot be determined).",
    },
    "cli.error.github_needs_file": {
        "ja": "--github は FILE と一緒に指定します（-t・--keep-temp とは同時に指定できません）。",
        "en": "--github must be given with FILE (it cannot be combined with -t or --keep-temp).",
    },
    "cli.error.file_with_flag": {
        "ja": "FILE.md と {flag} は同時に指定できません（単一ファイルの直接指定は、configを使う機能とは併用できません）。",
        "en": "FILE.md and {flag} cannot be given together (giving a single file directly cannot be combined with features that use a config).",
    },
    "cli.error.file_extension": {
        "ja": "FILE.md には、.md または .markdown のファイルを指定してください: {path}",
        "en": "FILE.md must be a .md or .markdown file: {path}",
    },
    "cli.error.output_template_need_file": {
        "ja": "-o/--output と -t/--template は、FILE.md を指定したときだけ使えます。",
        "en": "-o/--output and -t/--template can be used only when FILE.md is given.",
    },
    "cli.error.quiet_verbose": {
        "ja": "-q/--quiet と -v/--verbose は同時に指定できません。",
        "en": "-q/--quiet and -v/--verbose cannot be given together.",
    },
    "cli.error.config_config_list": {
        "ja": "--config と --config-list は同時に指定できません。",
        "en": "--config and --config-list cannot be given together.",
    },
    "cli.error.check_env_config_list": {
        "ja": "--check-env と --config-list は同時に指定できません。",
        "en": "--check-env and --config-list cannot be given together.",
    },
    "cli.error.check_env_watch": {
        "ja": "--check-env と --watch は同時に指定できません。",
        "en": "--check-env and --watch cannot be given together.",
    },
    "cli.error.clean_conflict": {
        "ja": "--clean/--clean-cache は --check-env・--watch・--if-changed と同時に指定できません。",
        "en": "--clean/--clean-cache cannot be given together with --check-env, --watch or --if-changed.",
    },
    "cli.error.if_changed_watch": {
        "ja": "--if-changed と --watch は同時に指定できません。",
        "en": "--if-changed and --watch cannot be given together.",
    },
    "cli.error.config_list_empty": {
        "ja": "--config-list {path} に有効なconfigパスがありません。",
        "en": "--config-list {path} has no valid config path.",
    },

    # -- 変換の入口（api.py。Python API・ワーカー・コマンドラインで共通）（#722） --------------------
    "file.markdown_not_found": {
        "ja": "Markdownファイルが見つかりません: {path}",
        "en": "Markdown file not found: {path}",
    },
    "file.not_found": {
        "ja": "ファイルが見つかりません: {path}",
        "en": "File not found: {path}",
    },
    "api.session_closed": {
        "ja": "セッションは閉じています。",
        "en": "The session is closed.",
    },
    "api.build_aborted": {
        "ja": "ビルドを中断しました（終了コード {code}）。",
        "en": "The build was aborted (exit code {code}).",
    },
    "api.conversion_aborted": {
        "ja": "変換を中断しました（終了コード {code}）。",
        "en": "The conversion was aborted (exit code {code}).",
    },
    "api.unexpected_error": {
        "ja": "想定外のエラーです: {error}",
        "en": "Unexpected error: {error}",
    },
    "api.sysml_model_unreadable": {
        "ja": "{path} の inputs.sysml_model を読めません: {error}",
        "en": "Could not read inputs.sysml_model from {path}: {error}",
    },
    "sysml.needs_model": {
        "ja": 'view="..." には、外部のモデルが要ります。configに inputs.sysml_model を書いてください。',
        "en": 'view="..." needs an external model: set inputs.sysml_model in the config.',
    },
    "github.not_exportable": {
        "ja": "「{name}」は書き出せません。書き出せるのは、Markdown（.md）と .sysml のファイルだけです。",
        "en": "'{name}' cannot be exported: only Markdown (.md) and .sysml files can.",
    },
    "github.overwrite_source": {
        "ja": "書き出し先が、元のファイルと同じです。別の名前にしてください。",
        "en": "The output would overwrite the source file. Choose another name.",
    },
    "github.diagram_failed": {
        "ja": "SysMLの図を変換できませんでした",
        "en": "SysML diagram failed to convert",
    },
    "github.no_sysml_fence": {
        "ja": "このファイルには sysml のフェンスが無いため、出力は元のファイルと同じです。",
        "en": "There is no sysml fence in this file, so the output is the same as the source.",
    },

    # -- コマンドライン（build.py）：進捗とエラー（#722） ---------------------------------------
    "cli.removed": {
        "ja": "削除しました: {path}",
        "en": "Removed: {path}",
    },
    "cli.cleaned": {
        "ja": "{count}件を削除しました: {path}",
        "en": "Cleaned {count} item(s): {path}",
    },
    "cli.wrote": {
        "ja": "書き出しました: {path}",
        "en": "Wrote {path}",
    },
    "cli.error.unknown_template": {
        "ja": "テンプレートが不明です: {template}（{expected}、または .typ ファイルのパスを指定してください）",
        "en": "Unknown template: {template} (expected {expected}, or the path of a .typ file)",
    },
    "cli.error.permission_denied": {
        "ja": ("書き込めません: {path}。作業用のフォルダ（.text-compositor/）は原稿の隣に作り、PDFは出力先に書き出します。"
               "どちらも、書き込める場所である必要があります。"),
        "en": ("Permission denied: {path}. The work folder (.text-compositor/) is created next to the "
               "manuscript, and the PDF is written to the output path; both must be writable."),
    },
    "cli.error.no_config": {
        "ja": "--config の指定が無く、カレントディレクトリに text-compositor.config.yaml/.json もありません。",
        "en": "--config not specified, and no text-compositor.config.yaml/.json found in the current directory.",
    },
    "cli.error.build_crashed": {
        "ja": "ビルドが異常終了しました: {error}",
        "en": "Build crashed: {error}",
    },
    "cli.watching": {
        "ja": "変更を監視しています...（Ctrl+Cで終了）",
        "en": "Watching for changes... (Ctrl+C to stop)",
    },
    "cli.change_detected": {
        "ja": "変更を検知しました（{files}）。再ビルドします...",
        "en": "Change detected ({files}); rebuilding...",
    },
    "cli.watch_stopped": {
        "ja": "監視を終了しました。",
        "en": "Watch stopped.",
    },

    # -- Typstのコンパイル（compiler.py）（#722）。Typstの文そのものは、原文のまま ---------------
    "compile.generated": {
        "ja": "PDFを生成しました: {path}",
        "en": "Generated PDF: {path}",
    },
    "compile.failed": {
        "ja": "コンパイルに失敗しました: {error}",
        "en": "Compile failed: {error}",
    },
    "compile.failed_detail": {
        "ja": "コンパイルに失敗しました:\n{detail}",
        "en": "Compile failed:\n{detail}",
    },
    "compile.typst_warning": {
        "ja": "Typstの警告: {message}",
        "en": "Typst: {message}",
    },
    "compile.cannot_write_pdf": {
        "ja": "PDFを書き出せません（ほかのプログラムで開いていませんか）: {path}（{error}）",
        "en": "Cannot write the PDF (is it open in another program?): {path} ({error})",
    },
    "compile.execution_failed": {
        "ja": "実行に失敗しました: {error}",
        "en": "Execution failed: {error}",
    },
    "compile.keep_temp": {
        "ja": "--keep-temp: 中間ファイルを残します（{typ}、{template}）",
        "en": "--keep-temp: keeping intermediate files ({typ}, {template})",
    },

    # -- 図の描画（renderer_diagrams.py）（#722）。ツールの出力そのものは、原文のまま --------------
    "diagram.failed": {
        "ja": "{tool}の図を描画できませんでした",
        "en": "{tool} diagram failed to render",
    },
    "diagram.failed_cli": {
        "ja": "{tool}の描画に失敗しました（{file}）:\n{output}",
        "en": "{tool} rendering failed for {file}:\n{output}",
    },
    "diagram.failed_math": {
        "ja": "数式を描画できませんでした",
        "en": "Math diagram failed to render",
    },
    "diagram.failed_math_cli": {
        "ja": "数式の描画に失敗しました（{file}）:\n{output}",
        "en": "Math rendering failed for {file}:\n{output}",
    },
    "diagram.run_failed": {
        "ja": "{program}を実行できませんでした（{file}）:\n{error}",
        "en": "Failed to run {program} for {file}:\n{error}",
    },
    "diagram.plantuml_allowlist_hint": {
        "ja": ("ヒント: PlantUMLは、PLANTUML_SECURITY_PROFILE=ALLOWLIST で動かしています（#622）。!include で読めるのは、"
               "原稿のフォルダの中のファイルと、同梱の標準ライブラリ（例: `!include <C4/C4_Container>`）だけです。"
               "URLと、原稿のフォルダの外のファイルは、読めません。"),
        "en": ("Hint: PlantUML runs with PLANTUML_SECURITY_PROFILE=ALLOWLIST (#622), so "
               "!include can read only files inside the manuscript folder and the bundled standard "
               "library (for example `!include <C4/C4_Container>`). URLs and files outside the "
               "manuscript folder are blocked."),
    },
    "diagram.column": {
        "ja": "（{column}桁目）",
        "en": " (column {column})",
    },
    "diagram.plugin_disabled": {
        "ja": "plugins.{plugin} が無効のため、```{fence} のフェンスは、素のコードのまま出します（最初は {file}）。",
        "en": "plugins.{plugin} is disabled; leaving ```{fence} fences as plain code (first seen in {file}).",
    },
    "diagram.rendering": {
        "ja": "{label}の図を描画します（{via}） -> {file}",
        "en": "Rendering {label} diagram via {via} -> {file}",
    },
    "diagram.rendering_plain": {
        "ja": "{label}の図を描画します -> {file}",
        "en": "Rendering {label} diagram -> {file}",
    },
    "diagram.rendering_math": {
        "ja": "数式を描画します（Typst（mitex）） -> {file}",
        "en": "Rendering math via Typst (mitex) -> {file}",
    },
    "diagram.via.host": {
        "ja": "呼び出し元のアプリ",
        "en": "the host application",
    },
    "diagram.via.browser": {
        "ja": "ヘッドレスブラウザ",
        "en": "headless browser",
    },
    "diagram.via.local_java": {
        "ja": "ローカルのJava",
        "en": "local Java",
    },
    "diagram.via.local_d2": {
        "ja": "ローカルのD2",
        "en": "local D2",
    },
    "diagram.reusing": {
        "ja": "キャッシュした{label}の図を使います: {file}",
        "en": "Reusing cached {label} diagram: {file}",
    },
    "diagram.reusing_math": {
        "ja": "キャッシュした数式を使います: {file}",
        "en": "Reusing cached math: {file}",
    },
    "diagram.tool_bundled": {
        "ja": "{tool}の描画に、同梱の{program}を使います: {path}",
        "en": "Using bundled {program} for {tool} rendering: {path}",
    },
    "diagram.tool_system": {
        "ja": "{tool}の描画に、システムの{program}を使います: {path}",
        "en": "Reusing system {program} for {tool} rendering: {path}",
    },
    "diagram.no_java": {
        "ja": ("Java 11以上が見つからないため、{tool}の図を描画できません。Java 11以上を入れるか、"
               "plugins.{plugin}_auto_download: true（Eclipse Temurin JREを取得します。約50MB）か、"
               "plugins.{plugin}: false にしてください。"),
        "en": ("No local Java 11+ found; required to render {tool} diagrams. "
               "Install Java 11+, or set plugins.{plugin}_auto_download: true "
               "(downloads Eclipse Temurin JRE, approx. 50MB), or set plugins.{plugin}: false."),
    },
    "diagram.no_d2": {
        "ja": ("D2が見つからないため、d2の図を描画できません。D2（https://d2lang.com）を入れるか、"
               "plugins.d2_auto_download: true（D2のCLIを取得します。約13MB）か、plugins.d2: false にしてください。"),
        "en": ("No local D2 found; required to render d2 diagrams. "
               "Install D2 (https://d2lang.com), or set plugins.d2_auto_download: true "
               "(downloads the D2 CLI binary, approx. 13MB), or set plugins.d2: false."),
    },
    "diagram.no_sysml": {
        "ja": ("sysmlが見つからないため、SysMLの図を描画できません。OpenSysML（https://github.com/Open-MBEE/OpenSysML）を"
               "入れるか、plugins.sysml_auto_download: true か、plugins.sysml: false にしてください。"),
        "en": ("No local sysml found; required to render SysML diagrams. Install OpenSysML "
               "(https://github.com/Open-MBEE/OpenSysML), or set plugins.sysml_auto_download: true, "
               "or set plugins.sysml: false."),
    },
    "diagram.prerender_one": {
        "ja": "PlantUML/Structurizrの図{count}個を、1つのJavaのプロセスで、先に描画します...",
        "en": "Pre-rendering {count} PlantUML/Structurizr diagram(s) via a single Java process...",
    },
    "diagram.prerender_many": {
        "ja": "PlantUML/Structurizrの図{count}個を、{processes}個のJavaのプロセスで、先に描画します（ファイルを取り込む原稿のフォルダごとに1つ）...",
        "en": ("Pre-rendering {count} PlantUML/Structurizr diagram(s) via {processes} Java processes "
               "(one per manuscript folder that includes files)..."),
    },
    "diagram.trim_failed": {
        "ja": "{label}: 図の余白を切り詰められないため、そのまま使います（{error}）。",
        "en": "{label}: could not trim the diagram's margin; keeping it as-is ({error}).",
    },
    "diagram.trim_needs_packages": {
        "ja": "plugins.diagram_trim: true には、'resvg_py' と 'Pillow' のパッケージが要ります。pip install resvg_py Pillow で入れてください。",
        "en": "plugins.diagram_trim: true requires the 'resvg_py' and 'Pillow' packages. Install them with: pip install resvg_py Pillow",
    },
    "diagram.sysml_fences_no_view": {
        "ja": "このファイルの sysml のフェンスは、ビューを宣言していないため、図を描きません。",
        "en": "The sysml fences of this file declare no view, so no diagram is drawn.",
    },
    "diagram.sysml_model_no_view": {
        "ja": ("このSysMLのモデルは、ビューを宣言していないため、ソースのまま表示します。たとえば、次のように足してください: "
               "private import Views::*; view internal {{ expose Pkg::part::**; render asInterconnectionDiagram; }}"),
        "en": ("This SysML model declares no view, so it is shown as source. Add one, for example: "
               "private import Views::*; view internal {{ expose Pkg::part::**; render asInterconnectionDiagram; }}"),
    },
    "diagram.data_uri_unsupported": {
        "ja": "data: URIの画像に対応していません（{file} から参照）。対応するのは、base64で符号化した {types} だけです。",
        "en": "Unsupported data: URI image (referenced from {file}): only base64-encoded {types} are supported.",
    },
    "diagram.data_uri_bad_base64": {
        "ja": "data: URIの画像のbase64が正しくありません（{file} から参照）。",
        "en": "Invalid base64 in data: URI image (referenced from {file}).",
    },

    # -- 依存のダウンロード（deps.py）（#722） ----------
    "deps.retrying": {
        "ja": "ダウンロードに失敗しました（{error}）。{delay:g}秒後にやり直します（{attempt}/{attempts}）...",
        "en": "Download failed ({error}); retrying in {delay:g}s ({attempt}/{attempts})...",
    },
    "deps.downloading_font": {
        "ja": "{label}のフォントをダウンロードしています（初回だけ。{dir} に保存します）...",
        "en": "Downloading {label} font (one-time; cached under {dir})...",
    },
    "deps.downloading": {
        "ja": "{what}をダウンロードしています（初回だけ。{dir} に保存します）...",
        "en": "Downloading {what} (one-time; cached under {dir})...",
    },
    "deps.downloading_structurizr": {
        "ja": "structurizr-cli {release}をダウンロードしています（初回だけ。約99MB。{dir} に保存します）...",
        "en": "Downloading structurizr-cli {release} (one-time, approx. 99MB; cached under {dir})...",
    },
    "deps.not_found_downloading": {
        "ja": "{tool}がこのPCに見つからないため、{package} {release}をダウンロードしています（初回だけ。{dir} に保存します）...",
        "en": "No local {tool} found; downloading {package} {release} (one-time; cached under {dir})...",
    },
    "deps.font_dir_incomplete": {
        "ja": "{env}が設定されていますが、{bundled} に{names}がありません。ダウンロードに切り替えます。",
        "en": "{env} is set but {bundled} does not contain {names}; falling back to the download.",
    },
    "deps.cache_stale": {
        "ja": "キャッシュにある{filename}が、指定の版と合いません。ダウンロードし直しています...",
        "en": "{filename} in the cache does not match the pinned version; downloading it again...",
    },
    "deps.checksum_mismatch": {
        "ja": "{name}のチェックサムが合いません（期待値: {expected}、実際: {actual}）",
        "en": "Checksum mismatch for {name}: expected {expected}, got {actual}",
    },
    "deps.download_failed": {
        "ja": "{what}をダウンロードできませんでした: {error}",
        "en": "Failed to download {what}: {error}",
    },
    "deps.font_download_failed": {
        "ja": "フォントをダウンロードできませんでした: {error}",
        "en": "Failed to download fonts: {error}",
    },
    "deps.font_download_bad_zip": {
        "ja": "フォントをダウンロードできませんでした（zipが壊れています）: {error}",
        "en": "Failed to download fonts (bad zip): {error}",
    },
    "deps.extract_bad_zip": {
        "ja": "{what}を展開できませんでした（zipが壊れています）: {error}",
        "en": "Failed to extract {what} (bad zip): {error}",
    },
    "deps.extract_no_binary": {
        "ja": "{what}を展開しましたが、あるはずの実行ファイルがありません: {path}",
        "en": "{what} extraction did not produce the expected binary: {path}",
    },
    "deps.extract_no_dir": {
        "ja": "{what}を展開しましたが、あるはずのフォルダがありません: {path}",
        "en": "{what} extraction did not produce the expected directory: {path}",
    },
    "deps.sysml_archive_bad": {
        "ja": "sysmlのアーカイブに、sysmlの実行ファイルが1つだけ入っている、という形になっていません: {path}",
        "en": "The sysml archive does not contain exactly one sysml executable: {path}",
    },
    "deps.no_build_java": {
        "ja": "この環境（{os}/{arch}）向けのEclipse Temurin JREはありません。Java 11以上を自分で入れてPATHを通すか、plugins.plantuml: false にしてください。",
        "en": "No Eclipse Temurin JRE build available for this platform ({os}/{arch}). Install Java 11+ manually and ensure it is on PATH, or set plugins.plantuml: false.",
    },
    "deps.no_build_d2": {
        "ja": "この環境（{os}/{arch}）向けのD2 CLIはありません。D2（https://d2lang.com）を自分で入れてPATHを通すか、plugins.d2: false にしてください。",
        "en": "No D2 CLI build available for this platform ({os}/{arch}). Install D2 manually (https://d2lang.com) and ensure it is on PATH, or set plugins.d2: false.",
    },
    "deps.no_build_sysml": {
        "ja": "この環境（{os}/{arch}）向けのsysmlはありません。OpenSysMLを自分で入れてsysmlにPATHを通すか、plugins.sysml: false にしてください。",
        "en": "No sysml build available for this platform ({os}/{arch}). Install OpenSysML manually and ensure sysml is on PATH, or set plugins.sysml: false.",
    },

    # -- aggregateの表（aggregate_join.py）（#722）。設定のキーの名前は、原文のまま ----------
    "aggregate.columns_empty": {
        "ja": "{where}: columnsは、空でないリストにしてください。",
        "en": "{where}: columns must be a non-empty list.",
    },
    "aggregate.column_not_mapping": {
        "ja": "{where}は、'key'を持つマッピングにしてください。",
        "en": "{where} must be a mapping with a 'key'.",
    },
    "aggregate.unknown_keys": {
        "ja": "{where}: 使えないキーがあります: {unknown}。使えるキーは、{allowed}です。",
        "en": "{where}: unknown key(s): {unknown}. Allowed: {allowed}.",
    },
    "aggregate.column_key_required": {
        "ja": "{where}: 'key'が必要です（空でない文字列）。",
        "en": "{where}: 'key' is required (a non-empty string).",
    },
    "aggregate.duplicate_key": {
        "ja": "{where}: キー{id_key!r}が重複しています。",
        "en": "{where}: duplicate key {id_key!r}.",
    },
    "aggregate.bad_width": {
        "ja": "{where}: widthは、'auto'か、'1fr'・'2fr'のような比率にしてください（{value!r}になっています）。",
        "en": "{where}: width must be 'auto' or a fraction such as '1fr' or '2fr' (got {value!r}).",
    },
    "aggregate.must_be_one_of": {
        "ja": "{where}: {name}は、{choices}のどれかにしてください（{value!r}になっています）。",
        "en": "{where}: {name} must be one of {choices} (got {value!r}).",
    },
    "aggregate.must_be_bool": {
        "ja": "{where}: {name}は、trueかfalseにしてください（{value!r}になっています）。",
        "en": "{where}: {name} must be true or false (got {value!r}).",
    },
    "aggregate.bad_font_size": {
        "ja": "{where}: font_sizeは、'8pt'や'7.5pt'のように書いてください（{value!r}になっています）。",
        "en": "{where}: font_size must look like '8pt' or '7.5pt' (got {value!r}).",
    },
    "aggregate.must_be_mapping": {
        "ja": "{where}は、マッピングにしてください。",
        "en": "{where} must be a mapping.",
    },
    "aggregate.join_needs_aggregate": {
        "ja": "{where}: 'aggregate'（結果のフォルダ）が必要です。",
        "en": "{where}: 'aggregate' is required (the results directory).",
    },
    "aggregate.must_be_nonempty_string": {
        "ja": "{where}: {name}は、空でない文字列にしてください（{value!r}になっています）。",
        "en": "{where}: {name} must be a non-empty string (got {value!r}).",
    },
    "aggregate.must_be_string": {
        "ja": "{where}: {name}は、文字列にしてください（{value!r}になっています）。",
        "en": "{where}: {name} must be a string (got {value!r}).",
    },
    "aggregate.join_needs_columns": {
        "ja": "{where}: 'columns'（結果から取る列）が必要です。",
        "en": "{where}: 'columns' is required (the columns taken from the results).",
    },
    "aggregate.retired_not_mapping": {
        "ja": "{where}は、'key'と'values'を持つマッピングにしてください。",
        "en": "{where} must be a mapping with 'key' and 'values'.",
    },
    "aggregate.retired_needs_key": {
        "ja": "{where}: 'key'（廃止したテストを示す、仕様のキー）が必要です。",
        "en": "{where}: 'key' is required (the key of the spec that marks a retired test).",
    },
    "aggregate.retired_values_empty": {
        "ja": "{where}: 'values'を空にしないでください。",
        "en": "{where}: 'values' must not be empty.",
    },
    "aggregate.rev_bad_type": {
        "ja": "{where}は、trueか、'spec'・'result'・'label'を持つマッピングにしてください。",
        "en": "{where} must be true or a mapping with 'spec', 'result' and 'label'.",
    },
    "aggregate.summary_bad_type": {
        "ja": "{where}は、true・false・マッピングのどれかにしてください。",
        "en": "{where} must be true, false or a mapping.",
    },
    "aggregate.bad_position": {
        "ja": "{where}: positionは、topかbottomにしてください（{value!r}になっています）。",
        "en": "{where}: position must be top or bottom (got {value!r}).",
    },
    "aggregate.summary_empty_labels": {
        "ja": "{where}: byとmissing_labelを空にしないでください。",
        "en": "{where}: by and missing_label must not be empty.",
    },
    "aggregate.classes_not_mapping": {
        "ja": "{where}: classesは、マッピングにしてください。",
        "en": "{where}: classes must be a mapping.",
    },
    "aggregate.unknown_classes": {
        "ja": "{where}: 使えない区分があります: {unknown}。使える区分は、{allowed}です。",
        "en": "{where}: unknown class(es): {unknown}. Allowed: {allowed}.",
    },
    "aggregate.class_overlap": {
        "ja": "{where}: 値{value!r}が、classes.{first}とclasses.{second}の両方にあります。",
        "en": "{where}: the value {value!r} is in both classes.{first} and classes.{second}.",
    },
    "aggregate.rate_needs_pass": {
        "ja": "{where}: rate: true には、classes.pass（合格に数える値）が必要です。",
        "en": "{where}: rate: true needs classes.pass (which values count as passed).",
    },
    "aggregate.not_a_list": {
        "ja": "{where}は、値のリストにしてください。",
        "en": "{where} must be a list of values.",
    },
    "aggregate.parse_failed": {
        "ja": "{name}を読み取れませんでした: {error}",
        "en": "Failed to parse {name}: {error}",
    },
    "aggregate.skipped_not_mapping": {
        "ja": "{name}を飛ばしました: いちばん外側を、マッピングにしてください。",
        "en": "Skipped {name}: the top level must be a mapping.",
    },
    "aggregate.skipped_no_key": {
        "ja": "結果の{name}を飛ばしました: テストと照らし合わせる'{id_key}'がありません。",
        "en": "Skipped result {name}: no '{id_key}' to match against the tests.",
    },
    "aggregate.skipped_bad_runs": {
        "ja": "結果の{name}を飛ばしました: 'runs'は、マッピングのリストにしてください。",
        "en": "Skipped result {name}: 'runs' must be a list of mappings.",
    },
    "aggregate.duplicate_runs": {
        "ja": "結果の記録{count}件が、同じid {rid!r}と、同じtested_at {tested_at}を持っています。同じ実施を重ねて書いたのかもしれません。",
        "en": "{count} result records have the same id {rid!r} and tested_at {tested_at}; they may be duplicates of one run.",
    },
    "aggregate.result_without_rev": {
        "ja": "最新の結果に'{field}'が無いため、{label!r}として表示します: {names}。",
        "en": "The latest result has no '{field}', so it is shown as {label!r}: {names}.",
    },
    "aggregate.spec_without_key": {
        "ja": "{file}に'{id_key}'が無いため、結果と照らし合わせられません。",
        "en": "{file} has no '{id_key}', so it cannot be matched with results.",
    },
    "aggregate.duplicate_test": {
        "ja": "仕様に、{id_key}が{sid!r}のテストが重複しています（{file}）。",
        "en": "Duplicate test {id_key} {sid!r} in the spec ({file}).",
    },
    "aggregate.result_without_test": {
        "ja": "{id_key}が{rid!r}の結果に、合うテストが仕様にありません。表の最後に足しました。",
        "en": "Result for {id_key} {rid!r} has no matching test in the spec; added at the end of the table.",
    },
    "aggregate.dir_not_found": {
        "ja": "aggregateのフォルダが見つかりません: {path}",
        "en": "Aggregate directory not found: {path}",
    },
    # -- 設定と原稿の読み込み（#722） ----------------------------------------------------
    "chapter_list.inputs_dir": {
        "ja": "'inputs.dir'は、文字列にしてください。",
        "en": "'inputs.dir' must be a string.",
    },
    "chapter_list.no_chapters": {
        "ja": "設定ファイルに、章がありません。",
        "en": "No chapters are configured in the config file.",
    },
    "chapter_list.invalid_entry": {
        "ja": "章の指定が正しくありません: {entry!r}",
        "en": "Invalid chapter entry: {entry!r}",
    },
    "chapter_list.invalid_section": {
        "ja": "sectionの指定が正しくありません: {entry!r}",
        "en": "Invalid section: {entry!r}",
    },
    "chapter_list.nested_section": {
        "ja": "sectionの入れ子には、対応していません: {title!r}。",
        "en": "Nested sections are not supported: {title!r}.",
    },
    "chapter_list.not_mapping": {
        "ja": "設定ファイルは、マッピング（キー: 値）にしてください。",
        "en": "The config file must be a mapping (key: value).",
    },
    "chapter_list.cannot_read": {
        "ja": "設定ファイルを読み込めません: {error}",
        "en": "Cannot read the config file: {error}",
    },
    "config.no_yaml": {
        "ja": "PyYAMLが入っていないため、.yamlの設定ファイルを読めません。",
        "en": "PyYAML is not installed; cannot read a .yaml config file.",
    },
    "config.not_found": {
        "ja": "設定ファイルが見つかりません: {path}",
        "en": "Config file not found: {path}",
    },
    "chapters.file_not_found": {
        "ja": "章のファイルが見つかりません: {path}",
        "en": "Chapter file not found: {path}",
    },
    "chapters.aggregate_only": {
        "ja": "{where}: '{option}'は、'aggregate'の章だけで使えます。",
        "en": "{where}: '{option}' can only be used with 'aggregate'.",
    },
    "chapters.nested_section": {
        "ja": "section {title!r}: sectionの入れ子には、対応していません（中にsection {child!r}があります）。",
        "en": "section {title!r}: nested sections are not supported (found section {child!r} inside it).",
    },
    "chapters.section_chapters": {
        "ja": "section {title!r}: 'chapters'は、空でないリストにしてください。",
        "en": "section {title!r}: 'chapters' must be a non-empty list.",
    },
    "chapters.section_with_file": {
        "ja": "section {title!r}: 'section'は、'file'・'aggregate'と一緒に書けません。ファイルは、'chapters:'の下に並べてください。",
        "en": "section {title!r}: 'section' cannot be combined with 'file'/'aggregate'; list the files under 'chapters:'.",
    },
    "chapters.section_heading": {
        "ja": "sectionの指定が正しくありません（見出しは、空でない文字列にしてください）: {entry!r}",
        "en": "Invalid section (the heading must be a non-empty string): {entry!r}",
    },
    "chapters.heading_offset": {
        "ja": "{where}: heading_offsetは、0から5の整数にしてください（{value!r}になっています）。",
        "en": "{where}: heading_offset must be an integer from 0 to 5 (got {value!r}).",
    },
    "chapters.csv_header": {
        "ja": "{where}: csv_headerは、trueかfalseにしてください（{value!r}になっています）。",
        "en": "{where}: csv_header must be true or false (got {value!r}).",
    },
    "chapters.pagebreak_before": {
        "ja": "{where}: pagebreak_beforeは、見出しレベルか、見出しレベルのリスト（[2]のような正の整数）にしてください（{value!r}になっています）。",
        "en": "{where}: pagebreak_before must be a heading level or a list of heading levels (positive integers, such as [2]) (got {value!r}).",
    },
    "chapters.entry_no_file": {
        "ja": "章の指定が正しくありません（'file'か'aggregate'のキーがありません）: {entry!r}",
        "en": "Invalid chapter entry (no 'file' or 'aggregate' key): {entry!r}",
    },
    "chapters.entry_type": {
        "ja": "章の指定が正しくありません（文字列かマッピングにしてください）: {entry!r}",
        "en": "Invalid chapter entry (must be a string or a mapping): {entry!r}",
    },
    "config.line_mapping": {
        "ja": "document.diagnostics.line_mapping: {value!r}には、まだ対応していません。'block'を使います。",
        "en": "document.diagnostics.line_mapping: {value!r} is not supported yet; falling back to 'block'.",
    },
    "config.no_chapters": {
        "ja": "config.yamlに章がないため、中止します。",
        "en": "No chapters configured in config.yaml. Aborting.",
    },
    "config.no_config": {
        "ja": "--configの指定が無く、現在のフォルダにtext-compositor.config.yaml/.jsonもありません。",
        "en": "--config not specified, and no text-compositor.config.yaml/.json found in the current directory.",
    },
    "config.image_not_found": {
        "ja": "{label}の画像が見つかりません: {path}",
        "en": "{label} image not found: {path}",
    },
    "config.variable_multiline": {
        "ja": "variables.{name}: 値は、1行にしてください。",
        "en": "variables.{name}: the value must be a single line.",
    },
    "config.variable_list": {
        "ja": "variables.{name}: リストは使えません。値を1つ書くか、{{env: NAME}}を使ってください。",
        "en": "variables.{name}: a list is not supported; use a scalar or {{env: NAME}}.",
    },
    "config.variable_env_unset": {
        "ja": "variables.{name}: 環境変数{env}が設定されておらず、'default'もありません。",
        "en": "variables.{name}: environment variable {env} is not set and no 'default' is given.",
    },
    "config.variable_keys": {
        "ja": "variables.{name}: マッピングの値には、'env'が必要です（ほかに使えるのは'default'だけです）。書かれているキーは{keys}です。",
        "en": "variables.{name}: a mapping value must have 'env' (and optionally 'default'); got keys {keys}.",
    },
    "config.variable_name": {
        "ja": "variables.{name}: キーは、英字・数字・'_'で書いてください（先頭に数字は使えません）。",
        "en": "variables.{name}: the key must consist of letters, digits and '_' (and not start with a digit).",
    },
    "config.variables_mapping": {
        "ja": "'variables'は、KEY: 値 のマッピングにしてください。",
        "en": "'variables' must be a mapping of KEY: value.",
    },
    "document.cover": {
        "ja": "document.coverが正しくありません: {value!r}（template / replace / markdown / none）。",
        "en": "Invalid document.cover: {value!r} (expected template / replace / markdown / none)",
    },
    "document.table_font_size": {
        "ja": "document.table_font_sizeは、'9pt'や'8.5pt'の形にしてください（{value!r}になっています）。",
        "en": "document.table_font_size must look like '9pt' or '8.5pt' (got {value!r}).",
    },
    "document.binding_side": {
        "ja": "document.binding_sideが正しくありません: {value!r}（left / right）。",
        "en": "Invalid document.binding_side: {value!r} (expected left / right).",
    },
    "document.binding_margin": {
        "ja": "document.binding_marginが正しくありません: {value!r}（\"1cm\"や\"8mm\"のように、単位を付けた長さにしてください）。",
        "en": "Invalid document.binding_margin: {value!r} (expected a length with a unit, such as \"1cm\" or \"8mm\").",
    },
    "document.binding_side_alone": {
        "ja": "document.binding_sideを使うには、document.binding_marginが必要です（例: \"1cm\"）。",
        "en": "document.binding_side needs document.binding_margin (for example \"1cm\").",
    },
    "document.toc_depth": {
        "ja": "document.toc_depthは、2のような正の整数にしてください（{value!r}になっています）。",
        "en": "document.toc_depth must be a positive integer, such as 2 (got {value!r}).",
    },
    "document.abstract": {
        "ja": "document.abstractは、文字列にしてください（{type}になっています）。",
        "en": "document.abstract must be a string (got {type}).",
    },
    "document.revision_empty": {
        "ja": "document.revision_history[{index}]が空です。",
        "en": "document.revision_history[{index}] is empty.",
    },
    "document.revision_unknown": {
        "ja": "document.revision_history[{index}]: 使えないキーがあります: {unknown}（使えるキー: {allowed}）。",
        "en": "document.revision_history[{index}]: unknown key(s) {unknown} (allowed: {allowed}).",
    },
    "document.revision_item": {
        "ja": "document.revision_history[{index}]は、マッピング（version / date / description / author）にしてください（{item!r}になっています）。",
        "en": "document.revision_history[{index}] must be a mapping (version / date / description / author), got {item!r}.",
    },
    "document.revision_list": {
        "ja": "document.revision_historyは、マッピング（version / date / description / author）のリストにしてください。",
        "en": "document.revision_history must be a list of mappings (version / date / description / author).",
    },
    "document.template_not_found": {
        "ja": "テンプレートが見つかりません: {path}",
        "en": "Template not found: {path}",
    },
    "table.header_cols": {
        "ja": "tableフェンス: header_cols={value}が、列の数（{cols}）を超えています。",
        "en": "table fence: header_cols={value} exceeds the number of columns ({cols}).",
    },
    "table.header_rows": {
        "ja": "tableフェンス: header_rows={value}が、行の数（{rows}）を超えています。",
        "en": "table fence: header_rows={value} exceeds the number of rows ({rows}).",
    },
    "table.column_count": {
        "ja": "tableフェンス: 列の数は、{expected}にしてください（1行目と同じ数。{actual}になっています）。",
        "en": "table fence: expected {expected} columns (from the first row), got {actual}.",
    },
    "table.empty": {
        "ja": "tableフェンス: 表が空です。",
        "en": "table fence: the table is empty.",
    },
    "table.delimiter": {
        "ja": "tableフェンス: delimiter={value}は使えません。commaかtabにしてください。",
        "en": "table fence: delimiter={value} is invalid; expected comma or tab.",
    },
    "table.unknown_option": {
        "ja": "tableフェンス: 使えない指定です: {name!r}（使える指定: {allowed}）。",
        "en": "table fence: unknown option {name!r}; expected one of {allowed}.",
    },
    "table.bad_quote": {
        "ja": "tableフェンス: 値の引用符が閉じていないか、引用符の中に引用符・'{{'・'}}'があります。",
        "en": "table fence: an option value has an unclosed quote, or contains a quote, '{{' or '}}' inside quotes.",
    },
    "table.too_small": {
        "ja": "tableフェンス: {name}は、{minimum}以上にしてください（{value}になっています）。",
        "en": "table fence: {name} must be {minimum} or greater, got {value}.",
    },
    "table.not_integer": {
        "ja": "tableフェンス: {name}={value}は、整数ではありません。",
        "en": "table fence: {name}={value} is not an integer.",
    },
    "fonts.category.hangul": {
        "ja": "ハングル",
        "en": "Hangul",
    },
    "fonts.category.cjk": {
        "ja": "漢字",
        "en": "CJK ideograph",
    },
    "fonts.category.emoji": {
        "ja": "絵文字",
        "en": "emoji",
    },
    "fonts.more": {
        "ja": " ほか{count}文字",
        "en": " and {count} more",
    },
    "fonts.missing_glyphs": {
        "ja": "{category}の{count}文字が、どのフォントにもないため、PDFでは□になります: {examples}{more}。これらの文字を持つフォントを、config.yamlのfonts.dirで指定したフォルダに置いてください。",
        "en": "{count} {category} character(s) are not in any font, so the PDF shows an empty box: {examples}{more}. Put a font that has them in the folder set by fonts.dir in config.yaml.",
    },
    "fonts.no_font_file": {
        "ja": "fonts.dir: フォントのファイル（{extensions}）がありません: {path}",
        "en": "fonts.dir: no font file ({extensions}) in {path}",
    },
    "fonts.dir_not_found": {
        "ja": "fonts.dir: フォルダが見つかりません: {path}",
        "en": "fonts.dir: the folder is not found: {path}",
    },
    "build.processing_chapter": {
        "ja": "章を処理しています（{type}）: {name}",
        "en": "Processing chapter ({type}): {name}",
    },
    "build.processing_section": {
        "ja": "sectionを処理しています: {entry}",
        "en": "Processing section: {entry}",
    },
    "build.skipped_up_to_date": {
        "ja": "変更がないため、飛ばしました: {path}",
        "en": "Skipped (up to date): {path}",
    },

    # -- 本文の変換と出力（html_output.py・renderer*.py・mermaid.py・layers*.pyなど）（#722）。設定のキーとフェンスの名前は、原文のまま ------
    "html.pagebreaks_ignored": {
        "ja": "HTMLの出力では、'<!-- pagebreak -->'（{count}個）を無視しました。",
        "en": "Ignored {count} '<!-- pagebreak -->' in HTML output.",
    },
    "html.unsupported_type": {
        "ja": "'{name}'は開けません: ファイルの種類'{ext}'には、対応していません。",
        "en": "'{name}' cannot be opened: the file type '{ext}' is not supported.",
    },
    "html.no_extension": {
        "ja": "（拡張子なし）",
        "en": "(no extension)",
    },
    "html.binary_not_shown": {
        "ja": "'{name}'は、テキストではなくバイナリのファイルのため、表示できません。",
        "en": "'{name}' is a binary file, not text, so it cannot be shown.",
    },
    "html.not_utf8": {
        "ja": "'{name}'は、UTF-8（BOMなし）ではないため、表示できません。",
        "en": "'{name}' is not UTF-8 (without BOM), so it cannot be shown.",
    },
    "html.large_file": {
        "ja": "'{name}'は大きいため（{size}バイト）、先頭の{limit}だけを表示しています。",
        "en": "'{name}' is large ({size} bytes); only the first {limit} is shown.",
    },
    "html.large_no_highlight": {
        "ja": "'{name}'は大きいため、色を付けずに表示しています。",
        "en": "'{name}' is large; it is shown without syntax highlighting.",
    },
    "html.no_pygments": {
        "ja": "Pygmentsが入っていないため、色を付けずに表示しています（pip install text-compositor[highlight]）。",
        "en": "Pygments is not installed, so the file is shown without syntax highlighting (pip install text-compositor[highlight]).",
    },
    "html.page_settings_ignored": {
        "ja": "HTMLの出力では、ページの設定を無視しました: {settings}。",
        "en": "Ignored page settings in HTML output: {settings}.",
    },
    "render.html_tag_in_html": {
        "ja": "{file}:{line} に、HTMLのタグがあります: {tag}。HTMLには対応していないため、HTMLの出力では無視します。",
        "en": "HTML tag detected at {file}:{line} : {tag}. HTML is not supported and will be ignored in HTML output.",
    },
    "render.html_tag_in_typst": {
        "ja": "{file}:{line} に、HTMLのタグがあります: {tag}。HTMLには対応していないため、Typstの出力では無視します。",
        "en": "HTML tag detected at {file}:{line} : {tag}. HTML is not supported and will be ignored in Typst output.",
    },
    "layout.bad_columns": {
        "ja": "{file}のlayout-columnsのn {count!r}は正しくないため、無視します。",
        "en": "Ignoring invalid n {count!r} of layout-columns in {file}.",
    },
    "layout.bad_takahashi_size": {
        "ja": "{file}のlayout-takahashiのsize {size!r}は正しくないため、無視します。",
        "en": "Ignoring invalid size {size!r} of layout-takahashi in {file}.",
    },
    "layout.bad_align": {
        "ja": "{file}のalign {align!r}は正しくないため、無視します（left・center・rightのどれかにします）。",
        "en": "Ignoring invalid align {align!r} in {file}; expected left, center or right.",
    },
    "layout.needs_one": {
        "ja": "{file}の'{name}'ブロックには、```mermaid/```plantuml/```d2/```structurizr/```dot/```graphviz/```pikchr/```cetz/```fletcher/```timeliney/```finite/```vega-lite/```vega/```wavedrom/```bytefield/```bizmodel/```sysml/```svg のフェンスか、単独の画像を、ちょうど1つ入れてください。",
        "en": "'{name}' block in {file} must contain exactly one ```mermaid/```plantuml/```d2/```structurizr/```dot/```graphviz/```pikchr/```cetz/```fletcher/```timeliney/```finite/```vega-lite/```vega/```wavedrom/```bytefield/```bizmodel/```sysml/```svg fence or a standalone image.",
    },
    "layout.compare_needs_two": {
        "ja": "{file}の'layout-compare'ブロックには、```mermaid/```plantuml/```d2/```structurizr/```dot/```graphviz/```pikchr/```cetz/```fletcher/```timeliney/```finite/```vega-lite/```vega/```wavedrom/```bytefield/```bizmodel/```sysml/```svg のフェンスか画像を、ちょうど2つ入れてください（{count}個あります）。",
        "en": "'layout-compare' block in {file} must contain exactly two ```mermaid/```plantuml/```d2/```structurizr/```dot/```graphviz/```pikchr/```cetz/```fletcher/```timeliney/```finite/```vega-lite/```vega/```wavedrom/```bytefield/```bizmodel/```sysml/```svg fences or images (found {count}).",
    },
    "browser.restarting": {
        "ja": "{tool}のブラウザが使えなくなったため、起動し直します。",
        "en": "{tool} browser is no longer available; restarting it.",
    },
    "mermaid.needs_playwright": {
        "ja": "mermaidの描画（plugins.mermaid: true）には、'playwright'のパッケージが必要です。pip install \"text-compositor[mermaid]\" で入れてください（クローンからは pip install -e \".[mermaid]\"）",
        "en": "The 'playwright' package is required for mermaid rendering (plugins.mermaid: true). Install it with: pip install \"text-compositor[mermaid]\" (from a clone: pip install -e \".[mermaid]\")",
    },
    "mermaid.reusing_browser": {
        "ja": "mermaidの描画に、このPCのブラウザを使います: {path}",
        "en": "Reusing system browser for mermaid rendering: {path}",
    },
    "mermaid.connect_failed": {
        "ja": "mermaidの描画に使うヘッドレスブラウザに、接続できませんでした: {error}",
        "en": "Failed to connect to headless browser for mermaid rendering: {error}",
    },
    "mermaid.downloading_chromium": {
        "ja": "このPCにChrome・Edgeが見つかりません。plugins.mermaid_auto_download が true のため、PlaywrightのChromiumをダウンロードします（初回だけ。約700MB。Playwrightのブラウザのキャッシュ、ふつうは ~/.cache/ms-playwright に保存します）...",
        "en": "No system Chrome/Edge found; plugins.mermaid_auto_download is true, so Playwright will download its own Chromium (one-time; approx. 700MB; cached under Playwright's browser cache, typically ~/.cache/ms-playwright)...",
    },
    "mermaid.chromium_download_failed": {
        "ja": "PlaywrightのChromiumを、ダウンロードできませんでした: {error}",
        "en": "Failed to download Playwright's Chromium: {error}",
    },
    "mermaid.chromium_launch_failed": {
        "ja": "ダウンロードしたChromiumを、mermaidの描画のために起動できませんでした: {error}",
        "en": "Failed to launch the downloaded Chromium for mermaid rendering: {error}",
    },
    "mermaid.no_browser": {
        "ja": "このPCにChrome・Edgeが見つかりません。mermaidの図をこのPCで描画するのに必要です。Google ChromeかMicrosoft Edgeを入れるか、plugins.mermaid_auto_download: true（PlaywrightのChromium、約700MBをダウンロードします）か、plugins.mermaid: false にしてください。",
        "en": "No system Chrome/Edge found; required to render mermaid diagrams locally. Install Google Chrome or Microsoft Edge, or set plugins.mermaid_auto_download: true (downloads Playwright's own Chromium, approx. 700MB), or set plugins.mermaid: false.",
    },
    "mermaid.browser_not_ready": {
        "ja": "mermaidの描画に使うヘッドレスブラウザが、時間内に準備できませんでした（{waited:.0f}秒待って、{state}）。",
        "en": "Headless browser did not become ready in time (needed for mermaid rendering): {state} after {waited:.0f} seconds.",
    },
    "mermaid.browser_exited": {
        "ja": "ブラウザは、終了コード{code}で終わっていました",
        "en": "the browser exited with code {code}",
    },
    "mermaid.browser_still_starting": {
        "ja": "ブラウザは、まだ起動の途中でした",
        "en": "the browser was still starting",
    },
    "render.undefined_placeholders": {
        "ja": "定義されていないプレースホルダーがあります。configの'variables:'で定義するか、文字のまま出すなら \\{{{{KEY}}}} と書いてください:",
        "en": "Undefined placeholder(s); define them under 'variables:' in the config, or write \\{{{{KEY}}}} to output the text literally:",
    },
    "render.no_pyyaml_front_matter": {
        "ja": "PyYAMLが入っていないため、{file}のfront-matterを無視します。",
        "en": "PyYAML is not installed; front-matter in {file} is ignored.",
    },
    "render.front_matter_not_mapping": {
        "ja": "{file}のfront-matterは、マッピングではないため、無視します。",
        "en": "Front-matter in {file} is not a mapping; ignored.",
    },
    "render.front_matter_parse_failed": {
        "ja": "{file}のfront-matterを、読み取れませんでした: {error}",
        "en": "Failed to parse front-matter in {file}: {error}",
    },
    "render.front_matter_unknown_key": {
        "ja": "{file}のfront-matterに、使えないキー'{name}'があります",
        "en": "Unknown front-matter key '{name}' in {file}",
    },
    "render.front_matter_bad_font_size": {
        "ja": "{file}のfront-matterの'font_size'は、'16pt'のように書いてください（{value!r}になっています）。無視します。",
        "en": "front-matter 'font_size' in {file} should look like '16pt'; got {value!r}. Ignoring.",
    },
    "render.image_not_found": {
        "ja": "画像が見つかりません: {path}（{file} から参照）",
        "en": "Image not found: {path} (referenced from {file})",
    },
    "render.bg_border_ignored": {
        "ja": "{file}のbg・borderを無視します: 表のセル全体を囲むspanにだけ使えます（例: | [text]{{bg=\"#eeeeee\"}} |）。",
        "en": "Ignoring bg/border in {file}: they apply only to a span that wraps the entire table cell, e.g. | [text]{{bg=\"#eeeeee\"}} |.",
    },
    "render.bad_size": {
        "ja": "{file}:{line} のsize {size!r}は正しくないため、無視します（'10pt'のように書きます）。",
        "en": "Ignoring invalid size {size!r} in {file}:{line}; expected e.g. '10pt'.",
    },
    "render.unhandled_inline": {
        "ja": "{file}:{line} に、扱えないインラインの要素'{token}'があります",
        "en": "Unhandled inline token '{token}' at {file}:{line}",
    },
    "render.unclosed_span": {
        "ja": "{file}で、<span style=\"color:...\">が閉じていないため、自動で閉じます。",
        "en": "Unclosed <span style=\"color:...\"> in {file}; closing it automatically.",
    },
    "render.cover_heading_removed": {
        "ja": "表紙: document.cover が'none'（既定）のため、{file}の先頭の見出しを、本文から外しました（{titles}）。残すには、document.cover を'markdown'（表紙なし）か'template'（表紙あり）にしてください。",
        "en": "Cover: document.cover is 'none' (the default), so the leading heading of {file} was removed from the body ({titles}). To keep it, set document.cover to 'markdown' (no cover page) or 'template' (with a cover page).",
    },
    "render.cover_slide_replaced": {
        "ja": "表紙: {file}の先頭のタイトルのスライドを、置き換えました（{titles}）",
        "en": "Cover: replaced the leading title slide of {file} ({titles})",
    },
    "render.typst_exec_forbidden": {
        "ja": "セキュリティ: 'typst-exec'は、'reviewed/'のフォルダの中でだけ使えます（{file}）。",
        "en": "Security: 'typst-exec' is allowed only under a 'reviewed/' directory ({file}).",
    },
    "csv.empty": {
        "ja": "{file}は、空のCSVファイルです。",
        "en": "{file} is an empty CSV file.",
    },
    "csv.column_count": {
        "ja": "{file}:{row}: 列は{cols}個のはずですが（{which}から）、{count}個あります。",
        "en": "{file}:{row}: expected {cols} columns (from the {which} row), got {count}.",
    },
    "csv.header_row": {
        "ja": "見出しの行",
        "en": "header",
    },
    "csv.first_row": {
        "ja": "1行目",
        "en": "first",
    },
    "render.bad_border": {
        "ja": "{file}のborder {border!r}は正しくないため、無視します（{choices}のどれかにします）。",
        "en": "Ignoring invalid border {border!r} in {file}; expected one of {choices}.",
    },
    "graphviz.record_unsupported": {
        "ja": "Graphviz: shape=record/Mrecord には、diagraphが対応していません。recordの書き方は、1つの箱の中の文字として描きます。HTMLのようなラベルか、別々のノードを使ってください。",
        "en": "Graphviz: shape=record/Mrecord is not supported by diagraph; the record syntax is drawn as plain text in a single box. Use an HTML-like label or separate nodes instead.",
    },
    "graphviz.graph_label_unsupported": {
        "ja": "Graphviz: グラフ全体のlabel（とlabelloc）は、diagraphでは描かれません。題名はMarkdownの本文に書くか、clusterのラベルを使ってください。",
        "en": "Graphviz: the graph-level label (and labelloc) is not drawn by diagraph. Put the title in the Markdown text, or use a cluster label.",
    },
    "layers.data_image_in_html": {
        "ja": "HTMLの出力では、layersブロックのdata:の画像に対応していないため、飛ばしました。",
        "en": "A data: image in a layers block is not supported in HTML output; skipped.",
    },
    "layers.external_image": {
        "ja": "layersブロックの外部の画像は、読み込みません: {src}。飛ばしました。",
        "en": "External image in a layers block is not loaded: {src}; skipped.",
    },
    "layers.nothing_to_draw": {
        "ja": "{file}のlayersブロックには、描ける部分がないため、何も表示しません。",
        "en": "The layers block in {file} has no part that can be drawn; nothing is shown.",
    },
    "layers.fence_unavailable": {
        "ja": "layersブロックの{lang}のフェンスは、使えません（プラグインが無効）。飛ばしました。",
        "en": "A {lang} fence in a layers block is not available (plugin disabled); skipped.",
    },
    "layers.image_size_unknown": {
        "ja": "layersブロックの{name}の大きさを、読み取れません（PNG・JPEG・GIF・SVGに対応しています）。飛ばしました。",
        "en": "Cannot read the size of {name} in a layers block (PNG, JPEG, GIF and SVG are supported); skipped.",
    },
    "env.typst_version_mismatch": {
        "ja": "入っているtypstの版（{installed}）が、requirements.txtで指定した版（{pinned}）と違います。出力が想定と変わることがあります（仕様の9章、出力の決定性）。pip install typst=={pinned} を実行してください。",
        "en": "Installed typst version ({installed}) does not match the version pinned in requirements.txt ({pinned}). Output may differ from what's expected (see spec ch.9, deterministic output). Run: pip install typst=={pinned}",
    },

    # -- 図のツールの中のエラー（flowchart・sysml・vega・wavedrom・!include・SVGの切り取りなど）（#722）。設定のキーとコードは、原文のまま ------
    "flowchart.unclosed_quote": {
        "ja": "引用符が閉じていません。",
        "en": "Unclosed quote.",
    },
    "flowchart.empty": {
        "ja": "図が空です。",
        "en": "The diagram is empty.",
    },
    "flowchart.first_line_indented": {
        "ja": "最初の行は、字下げできません。",
        "en": "The first line must not be indented.",
    },
    "flowchart.tab_indent": {
        "ja": "字下げに、タブは使えません。空白を使ってください。",
        "en": "Tabs are not allowed in indentation; use spaces.",
    },
    "flowchart.indent_unit": {
        "ja": "字下げは、空白{unit}個の倍数にしてください。",
        "en": "Indentation must be a multiple of {unit} spaces.",
    },
    "flowchart.text_after_quote": {
        "ja": "閉じる引用符の後に、余分な文字があります。",
        "en": "Unexpected text after the closing quote.",
    },
    "flowchart.needs_text": {
        "ja": "'{keyword}'には、文字が必要です。",
        "en": "'{keyword}' needs text.",
    },
    "flowchart.judge_needs_text": {
        "ja": "'judge'には、文字が必要です。",
        "en": "'judge' needs text.",
    },
    "flowchart.judge_needs_label_branches": {
        "ja": "judgeには、分かれ道（'label:'の行）が、2つ以上必要です。",
        "en": "A judge needs at least two branches ('label:' lines).",
    },
    "flowchart.judge_needs_branches": {
        "ja": "judgeには、分かれ道が、2つ以上必要です。",
        "en": "A judge needs at least two branches.",
    },
    "flowchart.loop_needs_name": {
        "ja": "'loop'には、名前が必要です。",
        "en": "'loop' needs a name.",
    },
    "flowchart.loop_name_used": {
        "ja": "ループの名前'{name}'は、外側のループで、もう使っています。",
        "en": "The loop name '{name}' is already used by an enclosing loop.",
    },
    "flowchart.loop_no_endloop": {
        "ja": "ループ'{name}'に、対応するendloopがありません。",
        "en": "The loop '{name}' has no matching endloop.",
    },
    "flowchart.loop_condition_twice": {
        "ja": "ループの条件は、始めか終わりの、どちらか一方に書いてください。",
        "en": "A loop condition goes at either the start or the end, not both.",
    },
    "flowchart.unexpected_indent": {
        "ja": "ここで、字下げはできません。",
        "en": "Unexpected indentation.",
    },
    "flowchart.branch_needs_label": {
        "ja": "分かれ道は、'label:'で始めてください。",
        "en": "A branch must start with 'label:'.",
    },
    "flowchart.endloop_no_name": {
        "ja": "'endloop'には、名前を付けません。終わりで条件を調べるときは、'endloop: 条件'と書きます。",
        "en": "'endloop' takes no name; write 'endloop: condition' for a test at the end.",
    },
    "flowchart.loop_own_line": {
        "ja": "'loop'と'endloop'は、それだけで1行に書いてください。",
        "en": "'loop' and 'endloop' must be on their own lines.",
    },
    "flowchart.html_label": {
        "ja": "ラベルの中のHTMLには、対応していません。",
        "en": "HTML in a label is not supported.",
    },
    "flowchart.closer_missing": {
        "ja": "閉じる'{closers}'がありません。",
        "en": "The closing '{closers}' is missing.",
    },
    "flowchart.or": {
        "ja": "'か'",
        "en": "' or '",
    },
    "flowchart.no_nodes": {
        "ja": "図に、ノードがありません。",
        "en": "The diagram has no nodes.",
    },
    "flowchart.layout_failed": {
        "ja": "配置に失敗しました。",
        "en": "Layout failed.",
    },
    "flowchart.unexpected_text": {
        "ja": "読めない文字があります: {text!r}",
        "en": "Unexpected text: {text!r}",
    },
    "flowchart.unsupported_word": {
        "ja": "'{word}'には、対応していません。",
        "en": "'{word}' is not supported.",
    },
    "flowchart.class_shorthand": {
        "ja": "クラスの省略形（:::）には、対応していません。",
        "en": "Class shorthand (:::) is not supported.",
    },
    "flowchart.node_attributes": {
        "ja": "ノードの属性（@{{...}}）には、対応していません。",
        "en": "Node attributes (@{{...}}) are not supported.",
    },
    "flowchart.arrow_form": {
        "ja": "この形の矢印には、対応していません。",
        "en": "This arrow form is not supported.",
    },
    "flowchart.arrow_no_target": {
        "ja": "矢印の先のノードがありません。",
        "en": "The arrow has no target node.",
    },
    "flowchart.layout_failed_with": {
        "ja": "配置に失敗しました: {error}",
        "en": "Layout failed: {error}",
    },
    "flowchart.edge_lost": {
        "ja": "配置の途中で、辺 {source} -> {target} が失われました。",
        "en": "Layout lost the edge {source} -> {target}.",
    },
    "flowchart.shape_unsupported": {
        "ja": "'{opener}'で始まるノードの形には、対応していません。",
        "en": "The node shape starting with '{opener}' is not supported.",
    },
    "flowchart.not_flowchart": {
        "ja": "flowchartやgraphの図ではありません。",
        "en": "Not a flowchart or graph diagram.",
    },
    "flowchart.edge_label_unclosed": {
        "ja": "辺のラベルを閉じる'|'がありません。",
        "en": "The closing '|' of the edge label is missing.",
    },
    "sysml.view_fence_not_empty": {
        "ja": "view=を付けたsysmlのフェンスは、外部のモデルを描くため、中を空にしてください。",
        "en": "A sysml fence with view= draws the external model, so it must be empty.",
    },
    "sysml.empty_fence": {
        "ja": "sysmlのフェンスが空です。モデルを書くか、{{view=\"Package::view\"}}でビューを選んでください。",
        "en": "Empty sysml fence: write a model, or select a view with {{view=\"Package::view\"}}.",
    },
    "sysml.model_setting_type": {
        "ja": "inputs.sysml_model は、パスか、パスのリスト（.sysmlのファイルかフォルダ）にしてください。",
        "en": "inputs.sysml_model must be a path or a list of paths (.sysml files or folders).",
    },
    "sysml.no_view_declared": {
        "ja": "モデルに、ビューがありません。たとえば、次のように足してください: view internal {{ expose Pkg::part::**; render asInterconnectionDiagram; }}",
        "en": "The model declares no view. Add one, for example: view internal {{ expose Pkg::part::**; render asInterconnectionDiagram; }}",
    },
    "sysml.one_view_only": {
        "ja": "sysmlのフェンスは、ビューを1つだけ描きますが、このモデルには{count}個あります: {views}",
        "en": "A sysml fence draws exactly one view, but this model declares {count}: {views}",
    },
    "sysml.run_failed": {
        "ja": "sysmlを実行できませんでした: {error}",
        "en": "Failed to run sysml: {error}",
    },
    "sysml.bad_direction": {
        "ja": "direction={direction}は使えません。{choices}のどれかにしてください。",
        "en": "Unknown direction={direction}; use one of {choices}.",
    },
    "sysml.model_outside": {
        "ja": "inputs.sysml_model: {path}は、プロジェクトのフォルダの外にあります。",
        "en": "inputs.sysml_model: {path} is outside the project folder.",
    },
    "sysml.view_list_failed": {
        "ja": "sysmlから、ビューの一覧を読み取れませんでした: {error}",
        "en": "Could not read the view list from sysml: {error}",
    },
    "sysml.no_such_view": {
        "ja": "モデルに、{wanted}という名前のビューはありません。ビュー: {views}",
        "en": "The model has no view named {wanted}. Views: {views}",
    },
    "sysml.no_views": {
        "ja": "（なし）",
        "en": "(none)",
    },
    "sysml.model_folder_empty": {
        "ja": "inputs.sysml_model: {path}に、.sysmlのファイルがありません。",
        "en": "inputs.sysml_model: no .sysml file in {path}.",
    },
    "sysml.model_not_sysml": {
        "ja": "inputs.sysml_model: {path}は、.sysmlのファイルでもフォルダでもありません。",
        "en": "inputs.sysml_model: {path} is not a .sysml file or a folder.",
    },
    "sysml.model_unreadable": {
        "ja": "inputs.sysml_model: {path}を、読めませんでした: {error}",
        "en": "inputs.sysml_model: could not read {path}: {error}",
    },
    "vega.url_not_string": {
        "ja": "{where}の'url'は、ファイルのパス（文字列）にしてください。",
        "en": "'url' at {where} must be a file path (a string).",
    },
    "vega.url_and_values": {
        "ja": "{where}に、'url'と'values'の両方があります。どちらか一方だけにしてください。",
        "en": "{where} has both 'url' and 'values'. Use only one of them.",
    },
    "vega.format_not_object": {
        "ja": "{where}の'format'は、オブジェクトにしてください。",
        "en": "'format' at {where} must be an object.",
    },
    "spec.not_object": {
        "ja": "仕様は、JSONのオブジェクトにしてください。",
        "en": "The spec must be a JSON object.",
    },
    "vega.external_resource": {
        "ja": "外部のリソースには、対応していません（{where}の'url'）。{hint}",
        "en": "External resources are not supported ('url' at {where}). {hint}",
    },
    "vega.hint_project_data": {
        "ja": "参照できるのは、プロジェクトの中のデータのファイルだけで、'data.url'に相対パスで書きます。画像のURLなど、外部のリソースは使えません。",
        "en": "Only data files inside the project can be referenced, by 'data.url' with a relative path. Image URLs and other external resources are not allowed.",
    },
    "vega.hint_inline": {
        "ja": "データは、\"data\": {{\"values\": [...]}} のように、中に書いてください。",
        "en": "Write the data inline with \"data\": {{\"values\": [...]}}.",
    },
    "vega.cannot_read": {
        "ja": "'{url}'（{where}）を、読めません: {error}",
        "en": "Cannot read '{url}' (at {where}): {error}",
    },
    "spec.invalid_json": {
        "ja": "JSONが正しくありません: {error}（{line}行目、{column}文字目）",
        "en": "Invalid JSON: {error} (line {line}, column {column})",
    },
    "vega.data_url_external": {
        "ja": "外部のURLには、対応していません: '{url}'。プロジェクトの中のデータのファイルを使ってください。",
        "en": "External URLs are not supported: '{url}'. Use a data file inside the project.",
    },
    "vega.data_absolute": {
        "ja": "絶対パスは使えません: '{url}'。原稿からの相対パスにしてください。",
        "en": "Absolute paths are not allowed: '{url}'. Use a path relative to the manuscript.",
    },
    "vega.data_type": {
        "ja": "このデータのファイルの種類には、対応していません: '{url}'。対応しているのは、{types}です。",
        "en": "Unsupported data file type: '{url}'. Supported: {types}.",
    },
    "vega.data_outside": {
        "ja": "データのファイルが、プロジェクトの外にあります: '{url}'。使えるのは、{root}の中のファイルだけです。",
        "en": "The data file is outside the project: '{url}'. Only files inside {root} can be used.",
    },
    "vega.data_not_found": {
        "ja": "データのファイルが、見つかりません: {path}",
        "en": "Data file not found: {path}",
    },
    "vega.data_too_large": {
        "ja": "データのファイルが大きすぎます: '{url}'（{size:.1f} MB。上限は{limit} MB）。",
        "en": "The data file is too large: '{url}' ({size:.1f} MB; the limit is {limit} MB).",
    },
    "vega.data_not_utf8": {
        "ja": "データのファイルが、UTF-8ではありません: '{url}'。",
        "en": "The data file is not UTF-8: '{url}'.",
    },
    "wavedrom.needs_signal_or_reg": {
        "ja": "仕様には、'signal'の配列（タイミング図）か、'reg'の配列（レジスタの図）が必要です。",
        "en": "The spec must have a 'signal' array (timing diagram) or a 'reg' array (register diagram).",
    },
    "wavedrom.invalid_json": {
        "ja": "JSONが正しくありません: {error}（{line}行目、{column}文字目）。受け付けるのは、厳密なJSONだけです。キーと文字列を引用符で囲み、最後のコンマを取ってください。",
        "en": "Invalid JSON: {error} (line {line}, column {column}). Only strict JSON is accepted: quote the keys and strings, and remove trailing commas.",
    },
    "wavedrom.needs_array": {
        "ja": "'{name}'は、空でない配列にしてください。",
        "en": "'{name}' must be a non-empty array.",
    },
    "bytefield.empty": {
        "ja": "図のソースが空です。(draw-box \"Field\" {{:span 8}}) のような、描く命令を書いてください。",
        "en": "The diagram source is empty. Write drawing commands such as (draw-box \"Field\" {{:span 8}}).",
    },
    "cetz.word_forbidden": {
        "ja": "cetz・fletcher・timeliney・finiteの図では、'{word}'は使えません: 描く関数は、もう使えるようになっていて、ファイルとパッケージは読み込めません。",
        "en": "'{word}' cannot be used in a cetz/fletcher/timeliney/finite figure: the drawing functions are already available, and files and packages cannot be loaded.",
    },
    "pikchr.svg_no_drawing": {
        "ja": "kipの出力したSVGが、想定と違います: Pikchrの図が見つかりません。",
        "en": "Unexpected SVG from kip: the Pikchr drawing could not be found in it.",
    },
    "pikchr.svg_not_svg": {
        "ja": "kipの出力したSVGが、想定と違います: 中の図がSVGではありません。",
        "en": "Unexpected SVG from kip: the embedded drawing is not an SVG.",
    },
    "trim.no_svg_tag": {
        "ja": "いちばん外側の<svg>のタグがありません",
        "en": "no root <svg> tag found",
    },
    "trim.no_viewbox": {
        "ja": "いちばん外側の<svg>のタグに、viewBoxがありません",
        "en": "no viewBox on the root <svg> tag",
    },
    "trim.empty_viewbox": {
        "ja": "viewBoxが空です: {viewbox!r}",
        "en": "empty viewBox: {viewbox!r}",
    },
    "trim.unparsable_viewbox": {
        "ja": "viewBoxを読み取れません: {viewbox!r}",
        "en": "unparsable viewBox: {viewbox!r}",
    },
    "trim.no_content": {
        "ja": "中身が見つかりません（描いた画像が、1色だけです）",
        "en": "no content found (the rendered image is a solid color)",
    },
    "trim.empty_crop": {
        "ja": "切り取る範囲が、空になりました",
        "en": "computed an empty crop box",
    },
    "trim.rasterize_failed": {
        "ja": "resvgで、画像にできませんでした: {error}",
        "en": "resvg failed to rasterize: {error}",
    },
    "include.plantuml_url": {
        "ja": "!includeでは、外部のURLに対応していません: '{raw}'。原稿のフォルダの中のファイルを使ってください。",
        "en": "External URLs are not supported in !include: '{raw}'. Use a file inside the manuscript folder.",
    },
    "include.structurizr_url": {
        "ja": "!includeでは、外部のURLに対応していません: '{raw}'。プロジェクトの中の.dslのファイルを使ってください。",
        "en": "External URLs are not supported in !include: '{raw}'. Use a .dsl file inside the project.",
    },
    "include.absolute": {
        "ja": "!includeでは、絶対パスは使えません: '{raw}'。原稿からの相対パスにしてください。",
        "en": "Absolute paths are not allowed in !include: '{raw}'. Use a path relative to the manuscript.",
    },
    "include.outside_manuscript": {
        "ja": "!include '{raw}'は、原稿のフォルダの外を指しています。取り込めるのは、原稿のフォルダの中のファイルだけです。",
        "en": "!include '{raw}' points outside the manuscript folder. Only files inside the manuscript folder can be included.",
    },
    "include.outside_project": {
        "ja": "!include '{raw}'は、プロジェクトの外を指しています。取り込めるのは、プロジェクトの中のファイルだけです。",
        "en": "!include '{raw}' points outside the project. Only files inside the project can be included.",
    },
    "include.not_found": {
        "ja": "!include '{raw}'が、見つかりません（{path}を探しました）。",
        "en": "!include '{raw}' was not found (looked for {path}).",
    },
    "include.too_deep": {
        "ja": "!includeが、{depth}段より深く入れ子になっています（'{raw}'）。",
        "en": "!include is nested more than {depth} levels deep at '{raw}'.",
    },
    "include.dsl_only": {
        "ja": "取り込めるのは、.dslのファイルだけです: '{raw}'。フォルダや、ほかの種類のファイルには、対応していません。",
        "en": "Only .dsl files can be included: '{raw}'. Directories and other file types are not supported.",
    },
    "include.manuscript_outside_root": {
        "ja": "原稿のフォルダが、取り込みの基準のフォルダの外にあります。",
        "en": "The manuscript folder is outside the include root.",
    },
    "typst.package_needed": {
        "ja": "PDFを作るのと、Graphvizの図を描くのには、'typst'のパッケージが必要です（pip install typst==0.15.0）。",
        "en": "The 'typst' package is required to build PDFs and to draw Graphviz diagrams (pip install typst==0.15.0).",
    },

    # -- 残りの文（ビジネスモデル図・ChordPro・layers・code_block・lint・HTMLの出力など）（#722）。設定のキーは、原文のまま ------
    "bizmodel.unterminated_string": {
        "ja": "引用符が閉じていません",
        "en": "unterminated string",
    },
    "bizmodel.unexpected_char": {
        "ja": "使えない文字 {ch!r} があります（識別子には、A-Z・a-z・0-9・_を使います。日本語は、引用符で囲んだラベルに書いてください）",
        "en": "unexpected character {ch!r} (identifiers use A-Z, a-z, 0-9 and _; put Japanese text in a quoted label)",
    },
    "bizmodel.unexpected_rbrace": {
        "ja": "'}}'がありますが、開いているbundle・timelineのブロックがありません",
        "en": "unexpected '}}' (no open bundle/timeline block)",
    },
    "bizmodel.unexpected_at_start": {
        "ja": "文の始めに、{token!r}は書けません",
        "en": "unexpected {token!r} at the start of a statement",
    },
    "bizmodel.type_first": {
        "ja": "'type'は、ほかのどの文よりも前に書いてください",
        "en": "'type' must come before any other statement",
    },
    "bizmodel.type_needs_name": {
        "ja": "'type'には、名前が必要です（type flow）",
        "en": "'type' needs a name (type flow)",
    },
    "bizmodel.unsupported_type": {
        "ja": "type {name!r}には、対応していません（対応しているのは: {supported}）",
        "en": "unsupported type {name!r} (supported: {supported})",
    },
    "bizmodel.title_once": {
        "ja": "'title'は、1回だけ書けます",
        "en": "'title' can be written only once",
    },
    "bizmodel.title_needs_text": {
        "ja": "'title'には、引用符で囲んだ文字が必要です（title \"...\"）",
        "en": "'title' needs a quoted text (title \"...\")",
    },
    "bizmodel.currency_in_block": {
        "ja": "'currency'は、ブロックの中には書けません",
        "en": "'currency' cannot be declared inside a block",
    },
    "bizmodel.currency_once": {
        "ja": "'currency'は、1回だけ書けます",
        "en": "'currency' can be written only once",
    },
    "bizmodel.currency_needs_symbol": {
        "ja": "'currency'には、引用符で囲んだ、空でない記号が必要です（currency \"$\"）",
        "en": "'currency' needs a non-empty quoted symbol (currency \"$\")",
    },
    "bizmodel.highlight_in_block": {
        "ja": "'highlight'は、ブロックの中には書けません",
        "en": "'highlight' cannot be declared inside a block",
    },
    "bizmodel.highlight_needs_id": {
        "ja": "'highlight'には、IDが必要です（highlight ID）",
        "en": "'highlight' needs an id (highlight ID)",
    },
    "bizmodel.highlighted_twice": {
        "ja": "{id!r}を、2回強調しています",
        "en": "{id!r} is highlighted twice",
    },
    "bizmodel.declare_in_block": {
        "ja": "'{word}'は、ブロックの中には書けません",
        "en": "'{word}' cannot be declared inside a block",
    },
    "bizmodel.needs_id_and_label": {
        "ja": "'{word}'には、IDと、引用符で囲んだラベルが必要です（{word} ID \"label\"）",
        "en": "'{word}' needs an id and a quoted label ({word} ID \"label\")",
    },
    "bizmodel.reserved_word": {
        "ja": "{id!r}は予約語のため、IDには使えません",
        "en": "{id!r} is a reserved word and cannot be used as an id",
    },
    "bizmodel.declared_twice": {
        "ja": "ID {id!r}を、2回宣言しています",
        "en": "id {id!r} is declared twice",
    },
    "bizmodel.nested_blocks": {
        "ja": "ブロックは、入れ子にできません",
        "en": "blocks cannot be nested",
    },
    "bizmodel.needs_brace": {
        "ja": "'{word}'の後には、'{{'が必要です（{word} {{ ... }}）",
        "en": "'{word}' must be followed by '{{' ({word} {{ ... }})",
    },
    "bizmodel.unknown_statement": {
        "ja": "{word!r}という文はありません",
        "en": "unknown statement {word!r}",
    },
    "bizmodel.block_not_closed": {
        "ja": "'{kind} {{'が閉じていません",
        "en": "'{kind} {{' is not closed",
    },
    "bizmodel.not_declared": {
        "ja": "{id!r}は、宣言されていません（companyかpersonで宣言してください）",
        "en": "{id!r} is not declared (use company/person)",
    },
    "bizmodel.same_party": {
        "ja": "売り手と買い手が同じです",
        "en": "the seller and the buyer are the same",
    },
    "bizmodel.no_trade": {
        "ja": "図に、取引がありません",
        "en": "the diagram has no trade",
    },
    "bizmodel.unexpected_token": {
        "ja": "{token!r}は、ここには書けません",
        "en": "unexpected {token!r}",
    },
    "bizmodel.trade_form": {
        "ja": "取引は、次のように書きます: SELLER -> BUYER : goods \"...\" / money \"...\"",
        "en": "a trade is written as: SELLER -> BUYER : goods \"...\" / money \"...\"",
    },
    "bizmodel.trade_needs_both": {
        "ja": "取引には、goodsとmoneyの両方が必要です（SELLER -> BUYER : goods \"...\" / money \"...\"）",
        "en": "a trade needs both goods and money (SELLER -> BUYER : goods \"...\" / money \"...\")",
    },
    "bizmodel.expected_goods_money": {
        "ja": "'goods'か'money'のはずですが、{found!r}があります",
        "en": "expected 'goods' or 'money', found {found!r}",
    },
    "bizmodel.written_twice": {
        "ja": "'{word}'を、2回書いています",
        "en": "'{word}' is written twice",
    },
    "bizmodel.needs_quoted_text": {
        "ja": "'{word}'には、引用符で囲んだ文字が必要です（{word} \"...\"）",
        "en": "'{word}' needs a quoted text ({word} \"...\")",
    },
    "bizmodel.empty_value": {
        "ja": "'{word}'が空です（分からないときは\"？\"、無料のときは\"0円\"と書いてください）",
        "en": "'{word}' is empty (write \"？\" if it is unknown, \"0円\" if it is free)",
    },
    "bizmodel.highlight_after_money": {
        "ja": "'highlight'は、moneyの後にだけ書けます（money \"...\" highlight）",
        "en": "'highlight' can follow only money (money \"...\" highlight)",
    },
    "bizmodel.expected_slash": {
        "ja": "'/'のはずですが、{found!r}があります",
        "en": "expected '/', found {found!r}",
    },
    "bizmodel.slash_needs": {
        "ja": "'/'の後には、goodsかmoneyが必要です",
        "en": "'/' must be followed by goods or money",
    },
    "bizmodel.trade_missing": {
        "ja": "取引には、goodsとmoneyの両方が必要です（'{word}'がありません）",
        "en": "a trade needs both goods and money ('{word}' is missing)",
    },
    "bizmodel.block_needs_two": {
        "ja": "{kind}のブロックには、取引が2つ以上必要です",
        "en": "a {kind} block needs two or more trades",
    },
    "bizmodel.block_same_parties": {
        "ja": "{kind}のブロックの取引は、売り手と買い手を、すべて同じにしてください",
        "en": "all trades in a {kind} block must have the same seller and buyer",
    },
    "bizmodel.several_groups": {
        "ja": "{seller!r}から{buyer!r}への取引が、bundle・timelineの、いくつものグループに出てきます（まだ対応していません）",
        "en": "the trades from {seller!r} to {buyer!r} appear in several groups with bundle/timeline (not supported yet)",
    },
    "bizmodel.circle": {
        "ja": "取引が、{id!r}を通って、ひと回りしています（まだ対応していません）",
        "en": "the trades go around in a circle through {id!r} (not supported yet)",
    },
    "bizmodel.arrows_cross": {
        "ja": "{buyer!r}への矢印が、交差してしまいます（まだ対応していません）",
        "en": "the arrows to {buyer!r} would cross (not supported yet)",
    },
    "bizmodel.both_ways": {
        "ja": "{seller!r}と{buyer!r}の間の取引が、両方向にあります。両方向にできるのは、1つずつの取引だけです（bundle・timelineではできません）",
        "en": "the trades between {seller!r} and {buyer!r} go both ways, which is supported only for single trades (not bundle/timeline)",
    },
    "bizmodel.timeline_elsewhere": {
        "ja": "{buyer!r}は、timelineを受け取りますが、ほかでも売り買いしています（まだ対応していません）",
        "en": "{buyer!r} receives a timeline but also sells or buys elsewhere (not supported yet)",
    },
    "bizmodel.skips_column": {
        "ja": "{seller!r}から{buyer!r}への{kind}が、列を飛ばしています（列を飛ばせるのは、1つずつの取引だけです）",
        "en": "the {kind} from {seller!r} to {buyer!r} skips a column (only single trades can skip a column)",
    },
    "bizmodel.passes_through": {
        "ja": "{seller!r}から{buyer!r}への取引が、{id!r}を通ってしまいます（通せる、空いた行がありません）",
        "en": "the trade from {seller!r} to {buyer!r} would pass through {id!r} (no free row for it)",
    },
    "bizmodel.expected_type_canvas": {
        "ja": "'type canvas'のはずです",
        "en": "expected 'type canvas'",
    },
    "bizmodel.one_item_per_line": {
        "ja": "{token!r}は書けません（1行に1項目です）",
        "en": "unexpected {token!r} (one item per line)",
    },
    "bizmodel.empty": {
        "ja": "'{word}'が空です",
        "en": "'{word}' is empty",
    },
    "bizmodel.flow_word_in_canvas": {
        "ja": "{word!r}は、flowの記法の語で、'type canvas'には書けません",
        "en": "{word!r} belongs to the flow notation, not to 'type canvas'",
    },
    "bizmodel.unknown_key": {
        "ja": "{word!r}というキーはありません（キー: {keys}）",
        "en": "unknown key {word!r} (keys: {keys})",
    },
    "bizmodel.canvas_no_item": {
        "ja": "キャンバスに、項目がありません",
        "en": "the canvas has no item",
    },
    "chordpro.bad_key": {
        "ja": "キー'{value}'を読めないため、書いたとおりに表示します。",
        "en": "Unreadable key '{value}'; shown as written.",
    },
    "chordpro.bad_capo": {
        "ja": "capo '{value}'は正しくないため、無視します（{{capo: 2}}のように、フレットの番号を書きます）。",
        "en": "Invalid capo '{value}'; ignored (write a fret number such as {{capo: 2}}).",
    },
    "chordpro.bad_transpose": {
        "ja": "transpose '{value}'は正しくないため、無視します（{{transpose: 2}}のように、半音の数を書きます）。",
        "en": "Invalid transpose '{value}'; ignored (write a number of semitones such as {{transpose: 2}}).",
    },
    "chordpro.section_inside": {
        "ja": "'{name}'が、閉じていない{kind}のセクションの中にあるため、前のセクションを閉じました。",
        "en": "'{name}' inside an open {kind} section; the previous section was closed.",
    },
    "chordpro.end_without_start": {
        "ja": "'{name}'に、対応する始まりがないため、無視します。",
        "en": "'{name}' without a matching start; ignored.",
    },
    "chordpro.unsupported_directive": {
        "ja": "ディレクティブ'{name}'には対応していないため、無視します。",
        "en": "Unsupported directive '{name}'; ignored.",
    },
    "chordpro.section_not_closed": {
        "ja": "{kind}のセクションが閉じていないため、入力の終わりで閉じました。",
        "en": "The {kind} section is not closed; closed at the end of the input.",
    },
    "chordpro.cannot_transpose": {
        "ja": "コード'{chord}'を移調できないため、書いたとおりに表示します。",
        "en": "Cannot transpose the chord '{chord}'; shown as written.",
    },
    "layers.bad_offset": {
        "ja": "layersの{name} {value!r}は正しくないため、無視します（ピクセルの整数にします）。",
        "en": "Ignoring invalid {name} {value!r} in layers; expected an integer number of pixels.",
    },
    "layers.image_key_ignored": {
        "ja": "layersの画像の{name}を無視します。部品は、元の大きさで置きます。",
        "en": "Ignoring {name} of an image in layers; parts are placed at their natural size.",
    },
    "layers.fence_key_ignored": {
        "ja": "layersの{lang}のフェンスの{name}を無視します。部品は、元の大きさで置きます。",
        "en": "Ignoring {name} of a {lang} fence in layers; parts are placed at their natural size.",
    },
    "layers.stray_text": {
        "ja": "layersの中の、画像と図のフェンスの外にある文字を無視します。",
        "en": "Ignoring text in layers outside images and diagram fences.",
    },
    "codeblock.bad_length": {
        "ja": "{where}: {name}は、'8pt'や'0.75pt'のように書いてください（{value!r}になっています）。",
        "en": "{where}: {name} must look like '8pt' or '0.75pt' (got {value!r}).",
    },
    "codeblock.bad_border": {
        "ja": "{where}: borderは、true・false、または'color'と'width'のマッピングにしてください（{value!r}になっています）。",
        "en": "{where}: border must be true, false or a mapping with 'color' and 'width' (got {value!r}).",
    },
    "codeblock.border_unknown_keys": {
        "ja": "{where}: borderに、知らないキーがあります: {keys}。使えるキー: {allowed}。",
        "en": "{where}: border has unknown key(s) {keys}. Allowed keys: {allowed}.",
    },
    "codeblock.bad_border_color": {
        "ja": "{where}: borderのcolorは、'#d1d9e0'のような色か、'gray'のようなTypstの色の名前にしてください（{value!r}になっています）。",
        "en": "{where}: border color must be a color like '#d1d9e0' or a Typst color name such as 'gray' (got {value!r}).",
    },
    "codeblock.bad_type": {
        "ja": "{where}: code_blockは、true・false、またはマッピングにしてください（{value!r}になっています）。",
        "en": "{where}: code_block must be true, false or a mapping (got {value!r}).",
    },
    "codeblock.unknown_keys": {
        "ja": "{where}: code_blockに、知らないキーがあります: {keys}。使えるキー: {allowed}。",
        "en": "{where}: code_block has unknown key(s) {keys}. Allowed keys: {allowed}.",
    },
    "lint.not_mapping": {
        "ja": "lintの名前と、true・falseのマッピングにしてください。",
        "en": "must be a mapping of lint names to true/false.",
    },
    "lint.unknown": {
        "ja": "{name!r}というlintはありません。使えるlint: {names}。",
        "en": "unknown lint {name!r}. Available: {names}.",
    },
    "lint.not_bool": {
        "ja": "{name}: trueかfalseにしてください（{value!r}になっています）。",
        "en": "{name}: must be true or false (got {value!r}).",
    },
    "config.fonts_dir_type": {
        "ja": "fonts.dir: フォルダの名前か、フォルダの名前のリストにしてください。",
        "en": "fonts.dir: must be a folder name, or a list of folder names.",
    },
    "structurizr.one_view_per_fence": {
        "ja": "ワークスペースに、ビューが{count}個あります。```structurizrのフェンス1つにつき、ビューは、ちょうど1つにしてください（フェンス1つで、画像を1つ出します）。ビューごとに、フェンスを分けてください。モデルを共有するには、必要なら、DSLの`!include`を使ってください。",
        "en": "the workspace defines {count} views, but exactly 1 is required per ```structurizr fence (one output image per fence). Split into separate fences, one per view; share the model between them with the DSL's own `!include` if needed.",
    },
    "sysml.exited": {
        "ja": "sysmlが、終了コード{code}で終わりました",
        "en": "sysml exited with {code}",
    },
    "compiler.hint_location": {
        "ja": "[Hint] temp_build.typ:{typst_line}は、{md_file}:{md_line}のあたりです",
        "en": "[Hint] temp_build.typ:{typst_line} corresponds to around {md_file}:{md_line}",
    },
    "lint.unapplied_bold": {
        "ja": "太字の{snippet!r}が効かず、そのままの文字で表示されます: CommonMarkでは、かっこなどの記号の隣で、記号の外側に空白がないと、太字を始めたり終えたりできません。最初の**の前と、最後の**の後に、空白を入れてください。",
        "en": "Bold markup {snippet!r} was not applied and is shown as plain text: CommonMark cannot start or end bold next to punctuation (e.g. a bracket) without a space outside the markers. Put a space before the opening ** and after the closing **.",
    },
    "export.no_view": {
        "ja": "{name}にはビューがないため、書き出す図がありません。",
        "en": "{name} declares no view, so there is no diagram to export.",
    },
    "html.source_as_code_block": {
        "ja": "{reason}。ソースを、コードブロックで表示します。",
        "en": "{reason}; showing the source as a code block.",
    },
    "html.external_image_blocked": {
        "ja": "外部の画像は、既定では読み込みません（{file}から参照）: {src}。読み込むには、allow_external_imagesを設定してください（doc/spec.md、#238を参照）。",
        "en": "External image blocked by default (referenced from {file}): {src}. Set allow_external_images to load it (see doc/spec.md, #238).",
    },
    "html.bad_color": {
        "ja": "{file}のcolor {color!r}は正しくないため、無視します。",
        "en": "Ignoring invalid color {color!r} in {file}.",
    },
    "html.bad_size": {
        "ja": "{file}のsize {size!r}は正しくないため、無視します（'10pt'のように書きます）。",
        "en": "Ignoring invalid size {size!r} in {file}; expected e.g. '10pt'.",
    },
    "html.bad_bg": {
        "ja": "{file}のbg {bg!r}は正しくないため、無視します。",
        "en": "Ignoring invalid bg {bg!r} in {file}.",
    },
    "bizmodel.flow_statement_in_canvas": {
        "ja": "（flowの記法の文は、'type canvas'には書けません）",
        "en": " (flow notation statements do not belong to 'type canvas')",
    },
    "bizmodel.at_line": {
        "ja": "（{line}行目）",
        "en": " (line {line})",
    },
    "bizmodel.at_line_column": {
        "ja": "（{line}行目、{column}文字目）",
        "en": " (line {line}, column {column})",
    },
    "flowchart.endloop_no_loop": {
        "ja": "'endloop'に、対応するloopがありません。",
        "en": "'endloop' has no matching loop.",
    },
    "config.unknown_key": {
        "ja": "{label}: 知らないキーです。使えるキー: {allowed}。",
        "en": "{label}: unknown key. Allowed keys: {allowed}.",
    },
    "config.unknown_key_hint": {
        "ja": "{label}: 知らないキーです。{suggestion!r}のことですか？ 使えるキー: {allowed}。",
        "en": "{label}: unknown key. Did you mean {suggestion!r}? Allowed keys: {allowed}.",
    },
    "html.typst_exec_unsupported": {
        "ja": "HTMLの出力では、'typst-exec'には、まだ対応していません（#182）",
        "en": "'typst-exec' is not supported in HTML output yet (#182)",
    },

    # -- 環境の確認（--check-env）と、ワーカーが頼んだ図の描画の失敗（#722）。設定のキー・コマンド・パスは、原文のまま ------
    "env.store_python": {
        "ja": "元のPython（{base_prefix}）は、Microsoft Store版です。このツールは、Store版では使えません。Store版から作ったvenv・pipxの環境でも、問題は避けられません。その`python.exe`は、実行時に、同じStore版のインストール先を参照するためです（確認済み。issue #138を参照）。https://www.python.org/downloads/ から（または、`winget install Python.Python.3.12`などで）Pythonを入れ、そのPythonで、venv・pipxの環境を作り直してください。",
        "en": "the underlying Python ({base_prefix}) is the Microsoft Store distribution. This tool cannot be used with it -- a venv/pipx environment created from it does NOT avoid the problem, since its `python.exe` still refers back to this same Store installation at runtime (verified; see issue #138). Install Python from https://www.python.org/downloads/ (or e.g. `winget install Python.Python.3.12`), then recreate your venv/pipx environment using that Python instead.",
    },
    "env.isolated": {
        "ja": "venv・pipxで管理された環境の中で動いています",
        "en": "running inside a venv/pipx-managed environment",
    },
    "env.not_isolated": {
        "ja": "隔離された環境（venv・pipx）の中で動いていません。おすすめは、`pipx install text-compositor`（利用者）か、venvと`pip install -e .`（開発者）です",
        "en": "not running inside an isolated environment (venv/pipx). Recommended: `pipx install text-compositor` (end users) or a venv + `pip install -e .` (developers)",
    },
    "env.pyyaml_needed": {
        "ja": "入っていませんが、YAMLの設定ファイルを使っています。次を実行してください: pip install PyYAML==6.0.2",
        "en": "not installed but a YAML config is used. Run: pip install PyYAML==6.0.2",
    },
    "env.pyyaml_not_needed": {
        "ja": "入っていませんが、JSONの設定ファイルには不要です",
        "en": "not installed, but not needed for a JSON config",
    },
    "env.typst_no_pin": {
        "ja": "{version}が入っています（requirements.txtに、比べる版の指定がありません）",
        "en": "{version} installed (no pinned version in requirements.txt to compare)",
    },
    "env.typst_matches": {
        "ja": "{version}（requirements.txtと同じ）",
        "en": "{version} (matches requirements.txt)",
    },
    "env.typst_mismatch": {
        "ja": "{version}が入っていますが、requirements.txtの指定は{pinned}です",
        "en": "{version} installed but requirements.txt pins {pinned}",
    },
    "env.cached_under": {
        "ja": "{path}に、保存してあります",
        "en": "cached under {path}",
    },
    "env.font_not_cached": {
        "ja": "まだ保存していません。最初のビルドで、ダウンロードします（1回だけ）",
        "en": "not cached yet; will be downloaded (one-time) on first build",
    },
    "env.disabled": {
        "ja": "使いません（{setting}: false）",
        "en": "disabled ({setting}: false)",
    },
    "env.playwright_missing": {
        "ja": "'playwright'のパッケージが入っていません。次を実行してください: pip install \"text-compositor[mermaid]\"（クローンして使う場合: pip install -e \".[mermaid]\"）",
        "en": "the 'playwright' package is not installed. Run: pip install \"text-compositor[mermaid]\" (from a clone: pip install -e \".[mermaid]\")",
    },
    "env.browser_found": {
        "ja": "システムのブラウザがあります: {path}",
        "en": "system browser found: {path}",
    },
    "env.chromium_download": {
        "ja": "システムのChrome・Edgeがありません。最初のmermaidの描画で、Playwrightが、自分のChromiumをダウンロードします（1回だけ。約700MB）",
        "en": "no system Chrome/Edge found; Playwright will download its own Chromium (one-time; approx. 700MB) on first mermaid render",
    },
    "env.browser_missing": {
        "ja": "システムのChrome・Edgeがなく、plugins.mermaid_auto_downloadがfalseです。Google ChromeかMicrosoft Edgeを入れるか、plugins.mermaid_auto_download: trueにしてください",
        "en": "no system Chrome/Edge found and plugins.mermaid_auto_download is false. Install Google Chrome or Microsoft Edge, or set plugins.mermaid_auto_download: true",
    },
    "env.java_found": {
        "ja": "システムのJava 11以上があります: {path}",
        "en": "system Java 11+ found: {path}",
    },
    "env.jre_cached": {
        "ja": "この環境にJava 11以上はありませんが、Eclipse Temurin JREを、{path}に保存してあります",
        "en": "no local Java 11+, but Eclipse Temurin JRE already cached under {path}",
    },
    "env.jre_download": {
        "ja": "この環境にJava 11以上がありません。最初の{label}の描画で、Eclipse Temurin JREをダウンロードします（1回だけ。約50MB）",
        "en": "no local Java 11+ found; Eclipse Temurin JRE will be downloaded (one-time; approx. 50MB) on first {label} render",
    },
    "env.java_missing": {
        "ja": "この環境にJava 11以上がなく、{setting}がfalseです。Java 11以上を入れるか、{setting}: trueにしてください",
        "en": "no local Java 11+ found and {setting} is false. Install Java 11+, or set {setting}: true",
    },
    "env.structurizr_cached": {
        "ja": "structurizr-cliを、{path}に保存してあります",
        "en": "structurizr-cli already cached under {path}",
    },
    "env.structurizr_download": {
        "ja": "最初のstructurizrの描画で、structurizr-cliをダウンロードします（1回だけ。約99MB）",
        "en": "structurizr-cli will be downloaded (one-time; approx. 99MB) on first structurizr render",
    },
    "env.structurizr_missing": {
        "ja": "structurizr-cliを保存しておらず、plugins.structurizr_auto_downloadがfalseです。plugins.structurizr_auto_download: trueか、plugins.structurizr: falseにしてください",
        "en": "structurizr-cli is not cached and plugins.structurizr_auto_download is false. Set plugins.structurizr_auto_download: true, or plugins.structurizr: false",
    },
    "env.d2_found": {
        "ja": "システムのD2があります: {path}",
        "en": "system D2 found: {path}",
    },
    "env.d2_cached": {
        "ja": "この環境にD2はありませんが、D2のCLIを、{path}に保存してあります",
        "en": "no local D2, but the D2 CLI is already cached under {path}",
    },
    "env.d2_download": {
        "ja": "この環境にD2がありません。最初のd2の描画で、D2のCLIをダウンロードします（1回だけ。約13MB）",
        "en": "no local D2 found; the D2 CLI binary will be downloaded (one-time; approx. 13MB) on first d2 render",
    },
    "env.d2_missing": {
        "ja": "この環境にD2がなく、plugins.d2_auto_downloadがfalseです。D2（https://d2lang.com）を入れるか、plugins.d2_auto_download: trueにしてください",
        "en": "no local D2 found and plugins.d2_auto_download is false. Install D2 (https://d2lang.com), or set plugins.d2_auto_download: true",
    },
    "env.sysml_bundled": {
        "ja": "同梱のsysml: {path}",
        "en": "bundled sysml: {path}",
    },
    "env.sysml_found": {
        "ja": "システムのsysmlがあります: {path}",
        "en": "system sysml found: {path}",
    },
    "env.sysml_no_build": {
        "ja": "この環境にsysmlがなく、このプラットフォーム向けの、ダウンロードできるビルドもありません",
        "en": "no local sysml found, and there is no build to download for this platform",
    },
    "env.sysml_cached": {
        "ja": "sysmlを保存してあります: {path}",
        "en": "sysml already cached: {path}",
    },
    "env.sysml_download": {
        "ja": "この環境にsysmlがありません。最初のSysMLの描画で、OpenSysMLをダウンロードします（1回だけ。約24MB）",
        "en": "no local sysml found; OpenSysML will be downloaded (one-time; approx. 24MB) on first SysML render",
    },
    "env.sysml_missing": {
        "ja": "この環境にsysmlがなく、plugins.sysml_auto_downloadがfalseです。OpenSysMLを入れるか、plugins.sysml_auto_download: trueにしてください",
        "en": "no local sysml found and plugins.sysml_auto_download is false. Install OpenSysML, or set plugins.sysml_auto_download: true",
    },
    "env.trim_missing": {
        "ja": "plugins.diagram_trim: trueには、'resvg_py'と'Pillow'が必要です（{error}）。次で入れてください: pip install resvg_py Pillow",
        "en": "plugins.diagram_trim: true requires 'resvg_py' and 'Pillow' ({error}). Install them with: pip install resvg_py Pillow",
    },
    "env.trim_ok": {
        "ja": "resvg_pyとPillowが入っています",
        "en": "resvg_py and Pillow are installed",
    },
    "worker.host_closed": {
        "ja": "{label}の図を描いている途中で、ホストのアプリが、接続を閉じました。",
        "en": "The host application closed the connection while rendering a {label} diagram.",
    },
    "worker.host_failed": {
        "ja": "ホストのアプリが、{label}の図を描けませんでした。",
        "en": "The host application could not render the {label} diagram.",
    },
    "env.installed": {
        "ja": "入っています",
        "en": "installed",
    },
    "env.summary": {
        "ja": "まとめ: OK {ok}件、WARN {warn}件、NG {ng}件",
        "en": "Summary: {ok} OK, {warn} WARN, {ng} NG",
    },
}
