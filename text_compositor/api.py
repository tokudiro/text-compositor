"""Python API（#167）: 単一のMarkdownファイルを、config.yamlなしでPDFにする。

GUI版Viewer（常駐サブプロセス、`worker.py`）から、繰り返し呼ばれる使い方を主に想定している。

    from text_compositor import Session

    with Session() as session:            # 常駐する間、使い回す（Mermaidのブラウザ・Typstコンパイラ）
        result = session.build("doc.md", "out/doc.pdf")
        if result.ok:
            print(result.pdf_path)
        for d in result.diagnostics:      # 警告・エラー・ヒント（file/lineは、分かる場合だけ）
            print(d.severity, d.message, d.file, d.line)

1回だけなら、`build_markdown("doc.md", "out/doc.pdf")`。

- 標準出力へは何も出さない（診断は`BuildResult.diagnostics`で返す）。失敗しても例外を出さず、`ok=False`で返す。
- 設定は既定値で動き、`template`・`plugins`・`document`・`variables`・`config`で上書きできる。
- 原稿の隣に、作業用の`.text-compositor/`（図表のキャッシュ・中間ファイル）を作る。`outputs/`は作らない。
- PDFは、一時ファイルへ書いてから置き換える（読む側が、書きかけのPDFを見ない）。Windowsでは、開いたままの
  PDFへは置き換えられない。読む側は、全体を読んで閉じるか、ビルドごとに別の出力先を指定する。
"""
from __future__ import annotations

import contextlib
import copy
import os
import sys
import threading
import time
import traceback
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional

from text_compositor import diagnostics, i18n
from text_compositor.diagnostics import Diagnostic


@dataclass
class BuildResult:
    """1回のビルドの結果。

    ok: PDFを生成できたか。
    pdf_path: 生成したPDFの絶対パス（失敗時はNone）。
    diagnostics: 出た順の診断（エラー・警告・ヒント・情報）。
    timings_ms: 所要時間（ミリ秒）。total（全体）・render（Markdown→Typstコード。図表の描画を含む）・
        compile（Typstコンパイル、PDFの書き出し、中間ファイルの削除）。失敗した段階以降は入らない。
    """
    ok: bool
    pdf_path: Optional[str] = None
    diagnostics: List[Diagnostic] = field(default_factory=list)
    timings_ms: Dict[str, float] = field(default_factory=dict)

    @property
    def errors(self) -> List[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    @property
    def warnings(self) -> List[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "warning"]

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "pdf": self.pdf_path,
            "diagnostics": [d.to_dict() for d in self.diagnostics],
            "timings_ms": {k: round(v, 1) for k, v in self.timings_ms.items()},
        }


@dataclass
class HtmlResult:
    """1回のHTML出力の結果（#161、実験的）。

    ok: HTMLを生成できたか。
    html_path: 生成したHTMLの絶対パス（失敗時はNone）。図・画像は、このファイルからの相対パスで参照される。
    diagnostics: 出た順の診断。PDFにだけ意味を持つ指定（用紙サイズ・改ページ等）は、`info`になる。
    timings_ms: 所要時間（ミリ秒）。total（全体）・render（変換。図の描画を含む）。
    dependencies: 原稿が参照している、ローカルのファイル（画像など）の絶対パス（昇順。成功時のみ）。存在しない
        ファイルも含む。原稿自体は、含まない。変更を検知して、自動で更新する側（Viewer、#170）が使う。
    """
    ok: bool
    html_path: Optional[str] = None
    diagnostics: List[Diagnostic] = field(default_factory=list)
    timings_ms: Dict[str, float] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)

    @property
    def errors(self) -> List[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    @property
    def warnings(self) -> List[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "warning"]

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "html": self.html_path,
            "diagnostics": [d.to_dict() for d in self.diagnostics],
            "timings_ms": {k: round(v, 1) for k, v in self.timings_ms.items()},
            "dependencies": self.dependencies,
        }


@dataclass
class ExportResult:
    """GitHub向けのMarkdownへの変換の結果（#704）。`output_path`は、成功時だけ入る。"""
    ok: bool
    output_path: Optional[str] = None
    diagnostics: List[Diagnostic] = field(default_factory=list)

    @property
    def errors(self) -> List[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    def to_dict(self) -> dict:
        return {"ok": self.ok, "output": self.output_path,
                "diagnostics": [d.to_dict() for d in self.diagnostics]}


def _neighbor_config_path(markdown_path: str) -> Optional[str]:
    folder = os.path.dirname(os.path.abspath(markdown_path))
    for name in ("text-compositor.config.yaml", "text-compositor.config.json"):
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            return path
    return None


def _neighbor_sysml_model(markdown_path: str):
    """隣の設定ファイルの`inputs.sysml_model`（#687）。ほかの設定は、読まない。

    単体のMarkdownを開くときも、`sysml {view="…"}`が、プロジェクトと同じモデルを指せるようにする。
    読めない設定ファイルは、警告にして、無いものとして扱う（図を使わない原稿の表示を、止めないため）。
    """
    path = _neighbor_config_path(markdown_path)
    if path is None:
        return None
    try:
        import yaml
        with open(path, encoding="utf-8-sig") as f:
            loaded = yaml.safe_load(f)   # JSONも、YAMLとして読める
        inputs = loaded.get("inputs") if isinstance(loaded, dict) else None
        return inputs.get("sysml_model") if isinstance(inputs, dict) else None
    except Exception as e:
        diagnostics.warning(f"Could not read inputs.sysml_model from {path}: {e}", file=path)
        return None


# Sessionのbuild()が受け取れる、文書の設定の上書き。config全体（deep_updateで重ねる）も渡せる。
def _single_markdown_config(markdown_path: str, template: str, plugins: Optional[Mapping[str, Any]],
                            document: Optional[Mapping[str, Any]], variables: Optional[Mapping[str, Any]],
                            overrides: Optional[Mapping[str, Any]], lint: Optional[Mapping[str, Any]] = None) -> dict:
    """単一のMarkdownを1章とする、configを組み立てる。

    既定の`document.cover`は`markdown`（テンプレートの表紙を出さず、Markdownの先頭をそのまま出す）。
    CLIの既定（`none`）は、先頭のタイトルを落とすため、プレビューには向かない。タイトルは、ファイル名。
    """
    from text_compositor.config import default_config, deep_update

    stem = os.path.splitext(os.path.basename(markdown_path))[0]
    config = default_config()
    config["document"].update({
        "title": stem, "subtitle": "", "author": "", "date": "", "cover": "markdown", "toc": False,
    })
    config["output"] = {"filename": "preview.pdf", "dir": "."}
    config["inputs"] = {"dir": ".", "files": None}
    sysml_model = _neighbor_sysml_model(markdown_path)
    if sysml_model is not None:
        config["inputs"]["sysml_model"] = sysml_model
    config["template"] = {"path": template}
    config["chapters"] = [os.path.basename(markdown_path)]
    if plugins:
        config["plugins"] = dict(plugins)
    if variables:
        config["variables"] = dict(variables)
    if lint is not None:
        config["lint"] = dict(lint)
    if document:
        deep_update(config["document"], copy.deepcopy(dict(document)))
    if overrides:
        deep_update(config, copy.deepcopy(dict(overrides)))
    return config


class Session:
    """常駐して、繰り返しビルドするためのもの。呼び出しをまたいで、次を使い回す。

    - Mermaid用のヘッドレスブラウザ（図1つあたり、約1.3秒 → 約18 ms）
    - typst.Compiler（コンパイルが、約23 ms → 約7 ms）

    スレッドセーフだが、ビルドは1つずつ直列に実行する。使い終わったら、`close()`する（`with`も可）。
    """

    def __init__(self, *, font_dir: Optional[str] = None) -> None:
        self._font_dir = font_dir
        self._mermaid = None
        self._compilers: dict = {}
        self._lock = threading.Lock()
        self._closed = False

    # -- 公開 ------------------------------------------------------------

    def export_github(self, path: str, output: Optional[str] = None, *, lang: Optional[str] = None) -> ExportResult:
        """`sysml`のフェンス（または`.sysml`ファイル）を`mermaid`にした、GitHub向けのMarkdownを書き出す（#704）。

        原稿は変えない。出力先の既定は、原稿と同じフォルダの`名前.github.md`。図にできないものが1つでもあれば、
        何も書き出さず、`ok=False`で返す。例外は出さず、標準出力へは何も書かない。
        """
        with self._lock, diagnostics.collect() as collected, i18n.use(lang):
            written = _export_github(path, output)
        return ExportResult(ok=written is not None, output_path=written, diagnostics=list(collected.items))

    def build(self, markdown_path: str, output_pdf: Optional[str] = None, *,
              template: str = "template",
              plugins: Optional[Mapping[str, Any]] = None,
              document: Optional[Mapping[str, Any]] = None,
              variables: Optional[Mapping[str, Any]] = None,
              config: Optional[Mapping[str, Any]] = None,
              lint: Optional[Mapping[str, Any]] = None,
              keep_temp: bool = False,
              lang: Optional[str] = None) -> BuildResult:
        """Markdownファイルを、PDFにする。失敗しても例外は出さず、`ok=False`の結果を返す。

        markdown_path: 対象のMarkdownファイル。画像等の相対パスは、このファイルの場所が基準。
        output_pdf: 出力先。省略時は、原稿の隣の`.text-compositor/preview.pdf`。
        template: 同梱テンプレートの名前（`template`・`slide`・`paper`）、または`.typ`ファイルのパス。
        plugins: 図表プラグインの上書き。例: `{"mermaid": False, "plantuml": False}`。
        document: `document:`の上書き。例: `{"toc": True, "title": "仕様書"}`。
        variables: `{{KEY}}`の置換表（config.yamlの`variables:`と同じ形式）。
        config: config全体への上書き（上の引数より後に重ねる）。上級者向け。
        lint: 原稿の警告（lint）のON/OFF。例: `{"bold": False}`。書かなかったlintは、既定（ON）。名前は、
            `text_compositor.lints.LINTS`（#271）。未知の名前・真偽値でない値は、エラーの診断になる。
        keep_temp: 成功時も、中間ファイル（`temp_build.typ`等）を残す（デバッグ用）。
        lang: メッセージの言語（`ja`か`en`。#715）。省略時は、OSの言語（日本語以外を明示していれば英語。分からなければ日本語）。
        """
        started = time.perf_counter()
        timings: Dict[str, float] = {}
        with self._lock, diagnostics.collect() as collected, i18n.use(lang):
            ok, pdf_path = self._build_locked(
                markdown_path, output_pdf, template, plugins, document, variables, config, keep_temp, timings,
                lint=lint)
        timings["total"] = (time.perf_counter() - started) * 1000.0
        return BuildResult(ok=ok, pdf_path=pdf_path if ok else None, diagnostics=list(collected.items),
                           timings_ms=timings)

    def render_html(self, markdown_path: str, output_html: Optional[str] = None, *,
                    plugins: Optional[Mapping[str, Any]] = None,
                    variables: Optional[Mapping[str, Any]] = None,
                    config: Optional[Mapping[str, Any]] = None,
                    csv_header: bool = True,
                    allow_external_images: bool = False,
                    cache_dir: Optional[str] = None,
                    lint: Optional[Mapping[str, Any]] = None,
                    lang: Optional[str] = None) -> HtmlResult:
        """Markdownファイル（または、図の単体ファイル`.mmd`・`.puml`・`.d2`）を、HTMLにする（#161、実験的）。
        失敗しても例外は出さず、`ok=False`の結果を返す。

        図（Mermaid・PlantUML・D2・Graphviz・Pikchr・CeTZ・Fletcher・svg）は、PDFと同じ仕組みでSVGにし（キャッシュも共通）、HTMLから`<img>`で
        参照する。Graphviz（`dot`・`graphviz`）は、PDFと同じく、Typstのパッケージ`diagraph`でSVGにする（#264）。
        `shape=record`・図全体の`label`は、描かれないため、警告を出す。`typst-exec`・生のHTMLは、内容を消さずに
        コードブロックで表示し、警告を出す。
        PDFにだけ意味を持つ指定（用紙サイズ・改ページ・ヘッダ等）は、無視して、`info`の診断にする。

        markdown_path: 対象のファイル。画像等の相対パスは、このファイルの場所が基準。
        output_html: 出力先。省略時は、原稿の隣の`.text-compositor/preview.html`。
        plugins・variables・config: `build`と同じ（`config`は、config全体への上書き。上級者向け）。
        csv_header: `.csv`の1行目を、見出し行にするか（既定`True`。`False`なら、すべての行がデータ行。#220）。
        allow_external_images: Markdownの外部の画像（`![](https://...)`・`file:`の絶対パス）を、読み込むか
            （既定`False`）。方針（2章）は「ローカルに閉じる」であり、既定では読み込まず、altテキストとURLを
            プレースホルダとして示す。`data:`のURIは、ローカルで完結するため、この設定によらず常に読み込む（#238）。
        cache_dir: 図のSVGのキャッシュのフォルダ。省略時は、原稿の隣の`.text-compositor/cache/`。`output_html`と
            ともに指定すると、原稿のフォルダには、何も書かない（Viewerが使う。#258）。
        lint: 原稿の警告（lint）のON/OFF。`build`と同じ（例: `{"bold": False}`。#271）。
        lang: メッセージの言語。`build`と同じ（#715）。
        """
        started = time.perf_counter()
        timings: Dict[str, float] = {}
        with self._lock, diagnostics.collect() as collected, i18n.use(lang):
            ok, html_path, dependencies = self._render_html_locked(
                markdown_path, output_html, plugins, variables, config, timings, csv_header=bool(csv_header),
                allow_external_images=bool(allow_external_images), cache_dir=cache_dir, lint=lint)
        timings["total"] = (time.perf_counter() - started) * 1000.0
        return HtmlResult(ok=ok, html_path=html_path if ok else None, diagnostics=list(collected.items),
                          timings_ms=timings, dependencies=dependencies if ok else [])

    def close(self) -> None:
        """使い回している資源（Mermaidのブラウザ）を片付ける。何度呼んでもよい。"""
        with self._lock:
            if self._mermaid is not None:
                self._mermaid.close()
            self._compilers.clear()
            self._closed = True

    def __enter__(self) -> "Session":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- 内部 ------------------------------------------------------------

    def _build_locked(self, markdown_path, output_pdf, template, plugins, document, variables, overrides,
                      keep_temp, timings, lint=None):
        from text_compositor.deps import ensure_fonts
        from text_compositor.mermaid import MermaidBrowser
        from text_compositor.project import _build_project

        if self._closed:
            diagnostics.error("The session is closed.")
            return False, None
        md_path = os.path.abspath(markdown_path)
        if not os.path.isfile(md_path):
            diagnostics.error(f"Markdown file not found: {md_path}", file=md_path)
            return False, None

        project_dir = os.path.dirname(md_path)
        out_pdf = os.path.abspath(output_pdf) if output_pdf else os.path.join(
            project_dir, ".text-compositor", "preview.pdf")
        tool_dir = os.path.dirname(os.path.abspath(__file__))
        repo_root = os.path.dirname(tool_dir)

        try:
            # ビルド中の標準出力への書き込み（ライブラリや外部プロセスの出力）は、標準エラーへ回す。
            # 標準入出力で通信する常駐ワーカーの、通信路を壊さないため。
            with contextlib.redirect_stdout(sys.stderr):
                config = _single_markdown_config(md_path, template, plugins, document, variables, overrides, lint)
                if self._font_dir is None:
                    self._font_dir = ensure_fonts()
                if self._mermaid is None:
                    self._mermaid = MermaidBrowser()
                _build_project(
                    tool_dir, repo_root, self._font_dir, project_dir, config, config["chapters"],
                    keep_temp=keep_temp, mermaid_browser=self._mermaid, compiler_cache=self._compilers,
                    out_pdf=out_pdf, timings=timings)
            return True, out_pdf
        except SystemExit as e:
            # 既存のビルド処理は、エラーを出した後に、sys.exit(1)で止まる。エラーは、診断に入っている。
            if not diagnostics_has_error():
                diagnostics.error(f"The build was aborted (exit code {e.code}).")
            return False, None
        except Exception as e:  # 想定外の例外でも、常駐プロセスを落とさない
            diagnostics.error(f"Unexpected error: {type(e).__name__}: {e}", detail=traceback.format_exc())
            return False, None
        finally:
            # ブラウザの起動に失敗した等で、途中の状態が残っていれば、片付けて次回に備える
            if self._mermaid is not None and self._mermaid.page is None:
                self._mermaid.close()


    def _render_html_locked(self, markdown_path, output_html, plugins, variables, overrides, timings, csv_header=True,
                            allow_external_images=False, cache_dir=None, lint=None):
        from text_compositor.config import _resolve_variables
        from text_compositor.html_output import HtmlRenderer
        from text_compositor.lints import resolve_lints
        from text_compositor.mermaid import MermaidBrowser
        from text_compositor.renderer_options import plugin_flags_from_config

        if self._closed:
            diagnostics.error("The session is closed.")
            return False, None, []
        md_path = os.path.abspath(markdown_path)
        if not os.path.isfile(md_path):
            diagnostics.error(f"File not found: {md_path}", file=md_path)
            return False, None, []

        project_dir = os.path.dirname(md_path)
        out_html = os.path.abspath(output_html) if output_html else os.path.join(
            project_dir, ".text-compositor", "preview.html")
        started = time.perf_counter()
        renderer = None
        try:
            with contextlib.redirect_stdout(sys.stderr):
                config = _single_markdown_config(md_path, "template", plugins, None, variables, overrides, lint)
                if self._mermaid is None:
                    self._mermaid = MermaidBrowser()
                renderer = HtmlRenderer(
                    project_dir,
                    **plugin_flags_from_config(config),
                    variables=_resolve_variables(config),
                    mermaid_browser=self._mermaid, csv_header=csv_header,
                    allow_external_images=allow_external_images, cache_dir=cache_dir,
                    lint=resolve_lints(config.get("lint")),
                    sysml_model=(config.get("inputs") or {}).get("sysml_model"))
                document = renderer.render_file(md_path, out_html)
            _write_text_atomically(out_html, document)
            timings["render"] = (time.perf_counter() - started) * 1000.0
            neighbor = _neighbor_config_path(md_path)
            if neighbor and renderer.sysml_model is not None:
                renderer.dependencies.add(neighbor)
            return True, out_html, sorted(renderer.dependencies)
        except SystemExit as e:
            if not diagnostics_has_error():
                diagnostics.error(f"The conversion was aborted (exit code {e.code}).")
            return False, None, []
        except Exception as e:  # 想定外の例外でも、常駐プロセスを落とさない
            diagnostics.error(f"Unexpected error: {type(e).__name__}: {e}", detail=traceback.format_exc())
            return False, None, []
        finally:
            if renderer is not None:
                renderer.close()  # ブラウザは、Sessionが持つため、ここでは片付かない
            if self._mermaid is not None and self._mermaid.page is None:
                self._mermaid.close()


def _sysml_binary() -> str:
    """`sysml`の実行ファイル。同梱（Obunzu）、PATH、版を固定した取得の順（レンダラーと同じ）。"""
    from text_compositor.deps import bundled_sysml_bin, ensure_sysml_binary, find_system_sysml
    return bundled_sysml_bin() or find_system_sysml() or ensure_sysml_binary()


def _export_github(path: str, output: Optional[str]) -> Optional[str]:
    """書き出した先のパス。失敗したら、診断を出して、None。"""
    from text_compositor import github_export, sysml_render

    source = os.path.abspath(path)
    name = os.path.basename(source)
    ext = os.path.splitext(source)[1].lower()
    if not os.path.isfile(source):
        diagnostics.error(f"File not found: {source}", file=source)
        return None
    if ext not in github_export.SOURCE_EXTS:
        diagnostics.error(f"'{name}' cannot be exported: only Markdown (.md) and .sysml files can.", file=source)
        return None
    target = os.path.abspath(output) if output else github_export.default_output(source)
    if os.path.normcase(target) == os.path.normcase(source):
        diagnostics.error("The output would overwrite the source file. Choose another name.", file=source)
        return None

    def model_files():
        model = _neighbor_sysml_model(source)
        if model is None:
            raise sysml_render.SysmlError('view="..." needs an external model: set inputs.sysml_model in the config.')
        return sysml_render.model_files(model, os.path.dirname(source))

    try:
        with contextlib.redirect_stdout(sys.stderr):
            with open(source, encoding="utf-8-sig") as f:
                text = f.read()
            if ext == ".sysml":
                converted, count = github_export.convert_model(source, text, _sysml_binary)
            else:
                converted, count = github_export.convert_markdown(text, _sysml_binary, model_files)
        _write_text_atomically(target, converted)
    except github_export.ExportError as e:
        for line, message in e.problems:
            diagnostics.error("SysML diagram failed to convert", file=source, line=line, detail=message)
        return None
    except SystemExit as e:
        if not diagnostics_has_error():
            diagnostics.error(f"The conversion was aborted (exit code {e.code}).")
        return None
    except Exception as e:  # 想定外の例外でも、常駐プロセスを落とさない
        diagnostics.error(f"Unexpected error: {type(e).__name__}: {e}", file=source, detail=traceback.format_exc())
        return None
    if count == 0:
        diagnostics.warning("There is no sysml fence in this file, so the output is the same as the source.", file=source)
    return target


def _write_text_atomically(path: str, text: str) -> None:
    """一時ファイルへ書いてから置き換える（読む側が、書きかけのHTMLを見ない）。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def diagnostics_has_error() -> bool:
    """現在の`collect()`に、エラーが入っているか。"""
    collector = diagnostics._collector.get()
    return bool(collector and collector.errors)


def build_markdown(markdown_path: str, output_pdf: Optional[str] = None, **options: Any) -> BuildResult:
    """Markdownファイルを1回だけPDFにする（内部で、使い捨てのSessionを作る）。引数は、`Session.build`と同じ。"""
    with Session() as session:
        return session.build(markdown_path, output_pdf, **options)


def render_html(markdown_path: str, output_html: Optional[str] = None, **options: Any) -> HtmlResult:
    """Markdownファイルを1回だけHTMLにする（実験的、#161）。引数は、`Session.render_html`と同じ。"""
    with Session() as session:
        return session.render_html(markdown_path, output_html, **options)
