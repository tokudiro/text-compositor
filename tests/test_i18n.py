"""メッセージの言語（#715）。指定の優先順位、OSの言語、文の一覧表、ワーカーとAPIへの受け渡し。"""
import pytest

from text_compositor import i18n, worker
from text_compositor.api import render_html
from text_compositor.messages import MESSAGES

from tests.test_worker import FakeSession

PLAIN = {"mermaid": False, "plantuml": False, "d2": False}


@pytest.fixture
def os_language(monkeypatch):
    """OSの言語を、環境変数で決めて、`os_language()`を呼ぶ。conftestが決めた既定の言語は、外す。"""
    i18n.set_default(None)

    def pick(**env):
        for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
            monkeypatch.delenv(name, raising=False)
        for name, value in env.items():
            monkeypatch.setenv(name, value)
        return i18n.os_language()
    return pick


@pytest.mark.parametrize("value, expected", [
    ("ja", "ja"), ("ja-JP", "ja"), ("ja_JP.UTF-8", "ja"), ("JA", "ja"), ("en", "en"), ("en-US", "en"),
    ("fr", "en"), ("de_DE.UTF-8", "en"), ("", None), ("  ", None), (None, None),
])
def test_normalize(value, expected):
    assert i18n.normalize(value) == expected


@pytest.mark.parametrize("env, expected", [
    ({"LANG": "ja_JP.UTF-8"}, "ja"),
    ({"LANG": "en_US.UTF-8"}, "en"),
    ({"LANG": "fr_FR.UTF-8"}, "en"),      # 日本語以外を明示したら、英語
    ({"LANG": "C"}, "ja"),                # 分からないときは、日本語
    ({"LANG": "C.UTF-8"}, "ja"),
    ({"LANG": "POSIX"}, "ja"),
    ({}, "ja"),                           # 未設定
    ({"LC_ALL": "en_US.UTF-8", "LANG": "ja_JP.UTF-8"}, "en"),   # LC_ALLが先
    ({"LC_MESSAGES": "ja_JP.UTF-8", "LANG": "en_US.UTF-8"}, "ja"),
    ({"LC_ALL": "C", "LANG": "en_US.UTF-8"}, "ja"),             # LC_ALLがCなら、LANGは見ない
])
def test_os_language(os_language, monkeypatch, env, expected):
    monkeypatch.setattr(i18n.sys, "platform", "linux")
    assert os_language(**env) == expected


def test_the_order_is_use_then_default_then_os(os_language):
    assert os_language(LANG="en_US.UTF-8") == "en" and i18n.language() == "en"   # 指定が無ければ、OSの言語
    i18n.set_default("ja")
    assert i18n.language() == "ja"                                                # 既定（--lang）が、OSより先
    with i18n.use("en"):
        assert i18n.language() == "en"                                            # 処理ごとの指定が、さらに先
        with i18n.use(None):
            assert i18n.language() == "en"                                        # 指定なしは、何も変えない
    assert i18n.language() == "ja"


def test_the_language_does_not_leak_between_threads():
    import threading
    seen = []
    with i18n.use("en"):
        thread = threading.Thread(target=lambda: seen.append(i18n.language()))
        thread.start()
        thread.join()
    assert seen == ["ja"]   # `use()`は、そのスレッドの中だけ（conftestの既定の日本語）


def test_t_fills_the_arguments_in_the_current_language():
    assert i18n.t("html.rows", count="12") == "12行"
    with i18n.use("en"):
        assert i18n.t("html.rows", count="12") == "12 rows"


def test_t_falls_back_to_japanese_when_a_language_has_no_text(monkeypatch):
    monkeypatch.setitem(MESSAGES, "test.only_ja", {"ja": "日本語のみ"})
    with i18n.use("en"):
        assert i18n.t("test.only_ja") == "日本語のみ"


def test_an_unknown_id_is_an_error():
    with pytest.raises(KeyError):
        i18n.t("no.such.message")


def test_the_catalog_has_both_languages_and_the_same_arguments():
    assert i18n.problems() == []
    assert MESSAGES   # 空でない


def test_problems_finds_a_missing_language_and_different_arguments(monkeypatch):
    monkeypatch.setitem(MESSAGES, "test.missing", {"ja": "あ"})
    monkeypatch.setitem(MESSAGES, "test.args", {"ja": "{a}と{b}", "en": "{a} and {c}"})
    found = i18n.problems()
    assert any("test.missing" in p and "en" in p for p in found)
    assert any("test.args" in p and "placeholders" in p for p in found)


# --- ワーカーとAPI ---------------------------------------------------------------

@pytest.mark.parametrize("method", ["build", "render_html"])
def test_the_worker_passes_lang_to_the_session(method):
    session = FakeSession()
    worker.handle_request(session, {"id": 1, "method": method, "params": {"path": "a.md", "lang": "en"}})
    calls = session.calls if method == "build" else session.html_calls
    assert calls[0][2]["lang"] == "en"


def test_the_worker_rejects_a_lang_that_is_not_a_string():
    for method in ("build", "render_html", "export_github"):
        response = worker.handle_request(FakeSession(), {"id": 1, "method": method, "params": {"path": "a.md", "lang": 3}})
        assert response["error"]["code"] == "bad_request" and "lang" in response["error"]["message"]


def test_the_api_writes_the_page_notes_in_the_requested_language(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    for lang, text in (("ja", "空のCSVファイルです"), ("en", "The CSV file is empty"), (None, "空のCSVファイルです")):
        result = render_html(str(empty), plugins=PLAIN, lang=lang, cache_dir=str(tmp_path / "cache"))
        assert result.ok
        with open(result.html_path, encoding="utf-8") as f:
            assert text in f.read(), lang


def test_the_api_writes_errors_in_the_requested_language(tmp_path):
    path = tmp_path / "bom.txt"
    path.write_bytes(b"\xef\xbb\xbfabc")
    ja = render_html(str(path), plugins=PLAIN).errors[0]
    en = render_html(str(path), plugins=PLAIN, lang="en").errors[0]
    assert "BOMつきのUTF-8" in ja.detail and "文字コードは" in ja.detail
    assert "UTF-8 with a BOM" in en.detail and "Save the file again" in en.detail
    assert ja.message == "'bom.txt'は、UTF-8（BOMなし）ではないため、表示できません。"   # 要約も、言語に合わせる（#722）
    assert en.message == "'bom.txt' is not UTF-8 (without BOM), so it cannot be shown."


def _html(path, tmp_path, **options):
    result = render_html(str(path), plugins=PLAIN, cache_dir=str(tmp_path / "cache"), **options)
    assert result.ok, [d.message for d in result.diagnostics]
    with open(result.html_path, encoding="utf-8") as f:
        return f.read()


def test_a_blocked_image_and_a_long_file_are_noted_in_english(tmp_path, monkeypatch):
    import text_compositor.html_output as html_output
    image = tmp_path / "doc.md"
    image.write_text("![alt](https://example.com/a.png)\n", encoding="utf-8")
    assert "外部の画像は、既定で読み込みません" in _html(image, tmp_path)
    assert "External images are not loaded by default" in _html(image, tmp_path, lang="en")

    monkeypatch.setattr(html_output, "TEXT_MAX_BYTES", 2048)
    big = tmp_path / "big.txt"
    big.write_text("abc\n" * 2000, encoding="utf-8")
    assert "ファイルが大きいため、先頭の約2 KB" in _html(big, tmp_path)
    english = _html(big, tmp_path, lang="en")
    assert "The file is large, so only the first 2 KB" in english and "about 2,0" in english   # 約2,0xx文字

    rows = tmp_path / "rows.csv"
    rows.write_text("a,b\n" * 1000, encoding="utf-8")
    assert "The file is large" in _html(rows, tmp_path, lang="en") and " rows)" in _html(rows, tmp_path, lang="en")


# -- コマンドライン（#715） -------------------------------------------------------------

def _cli_error(argv, capsys):
    from text_compositor import build
    with pytest.raises(SystemExit) as exc:
        build.parse_args(argv)
    assert exc.value.code == 2
    return capsys.readouterr().err


def test_cli_lang_option_switches_error_language(capsys):
    assert "同時に指定できません" in _cli_error(["-q", "-v"], capsys)
    err = _cli_error(["--lang", "en", "-q", "-v"], capsys)
    assert "cannot be given together" in err
    assert "同時" not in err
    assert "cannot be given together" in _cli_error(["--lang=en", "-q", "-v"], capsys)


def test_cli_lang_option_switches_help_language(capsys):
    from text_compositor import build
    for lang, word in (("ja", "メッセージの言語"), ("en", "Language of messages")):
        with pytest.raises(SystemExit) as exc:
            build.parse_args(["--lang", lang, "--help"])
        assert exc.value.code == 0
        assert word in capsys.readouterr().out


def test_cli_lang_option_formats_arguments(capsys):
    err = _cli_error(["--lang", "en", "a.txt"], capsys)
    assert "must be a .md or .markdown file: a.txt" in err
    assert "a.txt" in _cli_error(["a.txt"], capsys)


def test_cli_lang_option_rejects_unknown_language(capsys):
    assert "invalid choice" in _cli_error(["--lang", "fr"], capsys)


def test_cli_without_lang_keeps_the_default(capsys):
    i18n.set_default("en")
    assert "cannot be given together" in _cli_error(["-q", "-v"], capsys)


# -- 英語だけだった文を、日本語でも出す（#722） --------------------------------------------

# 文を、すべて`i18n.t`で出すようにしたモジュール。段階的に増やす（#722）
TRANSLATED_MODULES = ("api.py", "build.py", "compiler.py", "renderer_diagrams.py", "deps.py", "aggregate_join.py",
                      "chapter_list.py", "chapters.py", "config.py", "document.py", "table_fence.py", "fonts.py", "project.py",
                      "html_output.py", "mermaid.py", "renderer.py", "renderer_inline.py", "renderer_tokens.py",
                      "renderer_layout.py", "renderer_tables.py", "diagram_svg.py", "layers_html.py", "layers_pdf.py",
                      "layers_stack.py", "env_check.py")
_DIAGNOSTIC_CALLS = {"_error", "_warn", "_hint", "_log_info", "_log_verbose", "_log_success", "_error_here", "_warn_here",
                     "error", "warning", "hint", "info", "emit",
                     "ChapterListError", "TableFenceError"}


def _literal_text(node):
    """文字列リテラル（f文字列は、埋め込み以外の部分）。リテラルでなければ、None。"""
    import ast
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value for v in node.values if isinstance(v, ast.Constant))
    return None


@pytest.mark.parametrize("name", TRANSLATED_MODULES)
def test_translated_modules_write_no_message_outside_the_catalog(name):
    """付け替えたモジュールで、エラー・警告・進捗の文を、コードに直接書いていない（文の一覧表を通す）。
    `[{status}] {name}: {message}`のような、記号と引数だけの文は、言語に関わらないため、許す。"""
    import ast
    import pathlib
    import re
    import text_compositor
    path = pathlib.Path(text_compositor.__file__).parent / name
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        func = node.func
        called = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
        if called not in _DIAGNOSTIC_CALLS:
            continue
        if isinstance(func, ast.Attribute) and not (isinstance(func.value, ast.Name) and func.value.id in ("diagnostics", "self")):
            continue
        text = _literal_text(node.args[0])
        if text is not None and re.search(r"[A-Za-z぀-ヿ一-鿿]", text):
            found.append(f"{name}:{node.lineno}: {text!r}")
    assert found == []


# 例外の文も、すべて`i18n.t`で作るようにした、図のツールのモジュール（例外の文が、そのまま利用者に見える）（#722）
RAISE_TRANSLATED_MODULES = ("flowchart_notation.py", "flowchart_render.py", "sysml_render.py", "vega_render.py",
                            "wavedrom_render.py", "bytefield_render.py", "renderer_diagrams.py", "cetz_render.py",
                            "pikchr_render.py", "svg_trim.py", "plantuml_include.py", "structurizr_include.py",
                            "typst_runtime.py", "worker.py")


@pytest.mark.parametrize("name", RAISE_TRANSLATED_MODULES)
def test_diagram_tools_raise_no_message_outside_the_catalog(name):
    """図のツールの例外の文を、コードに直接書いていない（文の一覧表を通す）。"""
    import ast
    import pathlib
    import re
    import text_compositor
    path = pathlib.Path(text_compositor.__file__).parent / name
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and node.exc.args:
            text = _literal_text(node.exc.args[0])
            if text is not None and re.search(r"[A-Za-z぀-ヿ一-鿿]", text):
                found.append(f"{name}:{node.lineno}: {text!r}")
    assert found == []


def test_a_flowchart_error_follows_the_language():
    from text_compositor import flowchart_notation
    with pytest.raises(flowchart_notation.FlowchartError, match="字下げに、タブは使えません"):
        flowchart_notation.parse("start\n\tend\n")
    with i18n.use("en"), pytest.raises(flowchart_notation.FlowchartError, match="Tabs are not allowed in indentation"):
        flowchart_notation.parse("start\n\tend\n")


def test_a_vega_external_resource_hint_follows_the_language():
    from text_compositor import vega_render
    spec = '{"data": {"url": "https://example.com/a.csv"}, "mark": "bar"}'
    with pytest.raises(vega_render.SpecError) as ja:
        vega_render.parse_spec(spec)
    with i18n.use("en"), pytest.raises(vega_render.SpecError) as en:
        vega_render.parse_spec(spec)
    assert "外部のリソースには、対応していません" in str(ja.value) and "中に書いてください" in str(ja.value)
    assert str(en.value).startswith("External resources are not supported ('url' at ")
    assert str(en.value).endswith('Write the data inline with "data": {"values": [...]}.')


@pytest.mark.parametrize("name", ("bizmodel_render.py", "bizmodel_canvas.py"))
def test_bizmodel_errors_have_no_message_outside_the_catalog(name):
    """ビジネスモデル図のエラー（BizModelError(番号, 文, ...)）の文を、コードに直接書いていない。"""
    import ast
    import pathlib
    import re
    import text_compositor
    path = pathlib.Path(text_compositor.__file__).parent / name
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "BizModelError" and len(node.args) > 1:
            text = _literal_text(node.args[1])
            if text is not None and re.search(r"[A-Za-z぀-ヿ一-鿿]", text):
                found.append(f"{name}:{node.lineno}: {text!r}")
    assert found == []


def test_a_bizmodel_error_follows_the_language():
    from text_compositor import bizmodel_render
    text = 'company A "A"\nA -> Nobody : goods "x" / money "1円"\n'
    with pytest.raises(bizmodel_render.BizModelError) as ja:
        bizmodel_render.parse(text)
    with i18n.use("en"), pytest.raises(bizmodel_render.BizModelError) as en:
        bizmodel_render.parse(text)
    assert ja.value.code == en.value.code
    assert "宣言されていません" in ja.value.message and "2行目" in str(ja.value)
    assert en.value.message == "'Nobody' is not declared (use company/person)" and "(line 2" in str(en.value)


def test_env_check_results_have_no_message_outside_the_catalog():
    """`--check-env`の結果（CheckResult(名前, 状態, 文)）の文を、コードに直接書いていない。名前と状態は、そのまま。"""
    import ast
    import pathlib
    import re
    import text_compositor
    path = pathlib.Path(text_compositor.__file__).parent / "env_check.py"
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "CheckResult" and len(node.args) > 2:
            text = _literal_text(node.args[2])
            if text is not None and re.search(r"[A-Za-z぀-ヿ一-鿿]", text):
                found.append(f"env_check.py:{node.lineno}: {text!r}")
    assert found == []


def test_env_check_output_follows_the_language(capsys):
    from text_compositor import env_check
    env_check._print_check_results([env_check.CheckResult("d2", "WARN", i18n.t("env.disabled", setting="plugins.d2"))])
    with i18n.use("en"):
        env_check._print_check_results([env_check.CheckResult("d2", "WARN", i18n.t("env.disabled", setting="plugins.d2"))])
    out = capsys.readouterr().out
    assert "[WARN] d2: 使いません（plugins.d2: false）" in out and "まとめ: OK 0件、WARN 1件、NG 0件" in out
    assert "[WARN] d2: disabled (plugins.d2: false)" in out and "Summary: 0 OK, 1 WARN, 0 NG" in out


def test_a_chordpro_warning_follows_the_language():
    from text_compositor import chordpro_render
    with i18n.use("en"):
        song = chordpro_render.parse("{define: G}\n")
    assert song.warnings == [(1, "Unsupported directive 'define'; ignored.")]
    assert chordpro_render.parse("{define: G}\n").warnings == [(1, "ディレクティブ'define'には対応していないため、無視します。")]


def test_an_unknown_config_key_suggests_the_nearest_key_in_both_languages():
    from text_compositor import config
    errors = []
    config._collect_unknown_keys({"titel": 1}, {"title", "author"}, "document", errors)
    with i18n.use("en"):
        config._collect_unknown_keys({"titel": 1}, {"title", "author"}, "document", errors)
        config._collect_unknown_keys({"zzz": 1}, {"title", "author"}, "document", errors)
    assert errors == ["document.titel: 知らないキーです。'title'のことですか？ 使えるキー: author, title。",
                      "document.titel: unknown key. Did you mean 'title'? Allowed keys: author, title.",
                      "document.zzz: unknown key. Allowed keys: author, title."]


def test_the_api_reports_a_missing_file_in_the_requested_language(tmp_path):
    missing = str(tmp_path / "nope.md")
    ja = render_html(missing, plugins=PLAIN).errors[0]
    en = render_html(missing, plugins=PLAIN, lang="en").errors[0]
    assert ja.message.startswith("ファイルが見つかりません: ") and en.message.startswith("File not found: ")


def test_the_cli_progress_follows_the_language(tmp_path, capsys, monkeypatch):
    from text_compositor import build
    monkeypatch.setattr(build, "_load_project_config", lambda path: (str(tmp_path), {}, None))
    monkeypatch.setattr(build, "_output_pdf_path", lambda project_dir, config: str(tmp_path / "none.pdf"))
    build._clean_one("text-compositor.config.yaml", include_cache=False)
    assert "0件を削除しました" in capsys.readouterr().out
    with i18n.use("en"):
        build._clean_one("text-compositor.config.yaml", include_cache=False)
    assert "Cleaned 0 item(s)" in capsys.readouterr().out


def test_a_math_failure_is_not_called_a_diagram(capsys):
    from text_compositor.renderer import TypstRenderer
    from text_compositor import diagnostics
    renderer = TypstRenderer.__new__(TypstRenderer)
    renderer.current_file = "doc.md"
    with diagnostics.collect() as sink:
        renderer._diagram_error("Math", "boom", 3)
        renderer._diagram_error("Graphviz", "boom", 4)
        with i18n.use("en"):
            renderer._diagram_error("Math", "boom", 5)
    assert [d.message for d in sink.errors] == [
        "数式を描画できませんでした", "Graphvizの図を描画できませんでした", "Math diagram failed to render"]
    renderer._diagram_error("Math", "boom", 3)
    assert "[Error] 数式の描画に失敗しました（doc.md）:\nboom" in capsys.readouterr().out


def test_no_message_takes_an_argument_named_key():
    """`i18n.t(key, **params)`の`key`とぶつかるため、文の引数に`key`という名前は使わない（使うと、呼んだ時に例外になる）。"""
    import string
    names = {name for entry in MESSAGES.values() for text in entry.values()
             for _, name, _, _ in string.Formatter().parse(text) if name}
    assert "key" not in names


def test_no_message_name_is_written_twice():
    """辞書に同じ名前を2回書くと、後の文が前の文を黙って上書きする。`problems()`では見つからないため、ソースを読んで調べる。"""
    import ast
    import collections
    import inspect
    from text_compositor import messages
    tree = ast.parse(inspect.getsource(messages))
    catalog = next(node.value for node in tree.body
                   if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                   and any(getattr(target, "id", None) == "MESSAGES" for target in node.targets))
    counts = collections.Counter(key.value for key in catalog.keys)
    assert [name for name, count in counts.items() if count > 1] == []


def test_a_download_retry_follows_the_language(tmp_path, capsys, monkeypatch):
    import urllib.request
    from text_compositor import deps
    failed = set()

    def fetch(url, filename):
        if filename not in failed:   # 1回目は一時的な失敗、2回目は成功
            failed.add(filename)
            raise ConnectionError("boom")
        with open(filename, "wb") as f:
            f.write(b"x")
    monkeypatch.setattr(urllib.request, "urlretrieve", fetch)
    deps._download("https://example.com/x", str(tmp_path / "ja"), delays=(1,), sleep=lambda s: None)
    with i18n.use("en"):
        deps._download("https://example.com/x", str(tmp_path / "en"), delays=(1,), sleep=lambda s: None)
    out = capsys.readouterr().out
    assert "ダウンロードに失敗しました（boom）。1秒後にやり直します（1/3）..." in out
    assert "Download failed (boom); retrying in 1s (1/3)..." in out


def test_an_aggregate_setting_error_follows_the_language(capsys):
    from text_compositor.aggregate_join import _parse_aggregate_columns
    for lang in ("ja", "en"):
        with i18n.use(lang), pytest.raises(SystemExit):
            _parse_aggregate_columns([{"key": "id", "width": "wide"}], "chapter 'tc'")
    out = capsys.readouterr().out
    assert "chapter 'tc': columns[1]: widthは、'auto'か、'1fr'・'2fr'のような比率にしてください（'wide'になっています）。" in out
    assert "chapter 'tc': columns[1]: width must be 'auto' or a fraction such as '1fr' or '2fr' (got 'wide')." in out


def test_a_config_error_follows_the_language(tmp_path, capsys):
    from text_compositor.config import load_config_file
    for lang in ("ja", "en"):
        with i18n.use(lang), pytest.raises(SystemExit):
            load_config_file(str(tmp_path / "none.yaml"))
    out = capsys.readouterr().out
    assert "設定ファイルが見つかりません: " in out and "Config file not found: " in out


def test_the_worker_lists_chapters_in_the_requested_language(tmp_path):
    from text_compositor import worker
    config = tmp_path / "c.yaml"
    config.write_text("chapters:\n  - 5\n", encoding="utf-8")
    for lang, expected in (("ja", "章の指定が正しくありません: 5"), ("en", "Invalid chapter entry: 5")):
        response = worker.handle_request(None, {"id": 1, "method": "list_chapters",
                                                "params": {"path": str(config), "lang": lang}})
        assert response["result"]["warnings"] == [expected]


def test_a_missing_glyph_warning_follows_the_language(monkeypatch):
    from text_compositor import diagnostics, fonts
    monkeypatch.setattr(fonts, "covered_codepoints", lambda font_dir: frozenset())
    with diagnostics.collect() as sink:
        fonts.warn_missing_glyphs("한" * 1, "a.md", font_dir="unused")
        with i18n.use("en"):
            fonts.warn_missing_glyphs("한", "a.md", font_dir="unused")
    ja, en = [d.message for d in sink.of("warning")]
    assert ja.startswith("ハングルの1文字が") and en.startswith("1 Hangul character(s)")


def test_an_unsupported_file_names_a_missing_extension_in_the_language(tmp_path):
    path = tmp_path / "noext"
    path.write_text("x", encoding="utf-8")
    ja = render_html(str(path), plugins=PLAIN).errors[0]
    en = render_html(str(path), plugins=PLAIN, lang="en").errors[0]
    assert ja.message == "'noext'は開けません: ファイルの種類'（拡張子なし）'には、対応していません。"
    assert en.message == "'noext' cannot be opened: the file type '(no extension)' is not supported."


def test_a_csv_row_with_the_wrong_number_of_columns_follows_the_language(capsys):
    from text_compositor.renderer import TypstRenderer
    renderer = TypstRenderer.__new__(TypstRenderer)
    renderer.current_file = "data.csv"
    for lang, header in (("ja", True), ("en", True), ("ja", False), ("en", False)):
        renderer.csv_header = header
        with i18n.use(lang), pytest.raises(SystemExit):
            renderer._render_csv_table("a,b\n1\n")
    out = capsys.readouterr().out
    assert "data.csv:2: 列は2個のはずですが（見出しの行から）、1個あります。" in out
    assert "data.csv:2: expected 2 columns (from the header row), got 1." in out
    assert "data.csv:2: 列は2個のはずですが（1行目から）、1個あります。" in out
    assert "data.csv:2: expected 2 columns (from the first row), got 1." in out
