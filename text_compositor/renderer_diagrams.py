"""図のフェンス（Mermaid・PlantUML・D2・Graphviz・Pikchr・CeTZ・Fletcher・timeliney・finite・Structurizr・svg）の描画と、図のSVGのキャッシュ。

`TypstRenderer`（renderer.py）に、ミックスインとして取り込まれる。状態（`self`の属性）は、`TypstRenderer`と共有する（#225）。
"""
import base64
import glob
import os
import re
import sys
import subprocess
from text_compositor.layout_blocks import LayersMatch
import hashlib
import tempfile
from text_compositor import bizmodel_render, cetz_render, diagnostics, flowchart_render, graphviz_render, host_renderers, pikchr_render, plantuml_include, structurizr_include, sysml_render, svg_trim, vega_render, wavedrom_render, bytefield_render
from text_compositor.deps import D2_RELEASE, MERMAID_JS_SHA256, VEGA_JS_SHA256, VEGA_LITE_JS_SHA256, WAVEDROM_JS_SHA256, WAVEDROM_SKIN_SHA256, BYTEFIELD_JS_SHA256, PLANTUML_JAR_SHA256, STRUCTURIZR_CLI_SHA256, _system_d2_version, bundled_d2_bin, bundled_java_bin, bundled_plantuml_jar, bundled_structurizr_cli_lib, ensure_d2_binary, ensure_sysml_binary, bundled_sysml_bin, find_system_sysml, ensure_mermaid_js, ensure_vega_js, ensure_wavedrom_js, ensure_bytefield_js, ensure_plantuml_jar, ensure_structurizr_cli, ensure_temurin_jre, find_system_d2, find_system_java
from text_compositor.env_check import _check_d2, _check_isolated_env, _check_plantuml, _check_structurizr
from text_compositor.log import _error, _hint, _log_info, _log_verbose
from text_compositor.plugins import registry as plugin_registry
from text_compositor.plugins.registry import OUTPUT_SVG, BackendSelectionError
from text_compositor.typst_literal import _typst_multiline_literal, escape_string_literal

def _diagram_cache_key(kind, tool_version, code):
    """図のキャッシュキー（#26）。入力テキストだけでなく、種別とレンダラのバージョンも
    ハッシュに含める。レンダラを更新しても同じ入力の古いSVGが使い回される事故を防ぐため。
    各要素の境界に\\0を挟み、「要素の切れ目が違うだけで連結結果が同じ」衝突を避ける。"""
    h = hashlib.sha256()
    for part in (kind, tool_version, code):
        h.update(part.encode('utf-8'))
        h.update(b'\0')
    return h.hexdigest()[:16]


# java起動時に、JVM自体の文字コードをUTF-8に固定するオプション（#306）。JEP 400（JDK18）でfile.encodingの
# 既定はUTF-8になったが、stdin/stdout/stderrの既定はプラットフォームのネイティブエンコーディングに従う
# 場合があり、Windows等では日本語ラベルが文字化けし得る。3つとも明示することで、JDKバージョン・
# プラットフォーム・ロケールに依存させない。古いJDK（stdin/stdout/stderr.encodingが無い11〜17）でも、
# 未知の-Dは無害な追加システムプロパティとして無視されるだけなので、常に付けてよい。
_JAVA_UTF8_ENCODING_OPTS = [
    "-Dfile.encoding=UTF-8",
    "-Dstdin.encoding=UTF-8",
    "-Dstdout.encoding=UTF-8",
    "-Dstderr.encoding=UTF-8",
]


# plantuml.jarの、ファイルとURLへのアクセスを、PlantUML自身の設定で遮断する（#622）。
# 既定（LEGACY）のままだと、図のコードの`!include`が、プロジェクトの外のファイルや、公開URLを
# 読めてしまう（実機で確認）。ALLOWLISTは、`!include <C4/C4_Container>`のような標準ライブラリ
# （jar同梱）は使えるまま、ファイルとURLの取り込みを、許可した場所以外では拒否する。
# 許可する場所は、図が書かれた原稿のフォルダだけ。`PLANTUML_INCLUDE_PATH`として渡す（ALLOWLISTは、
# include.pathのフォルダの中のファイルを許可し、`../`で外へ出るものは拒否する。実機で確認）。
_PLANTUML_SECURITY_PROFILE = "ALLOWLIST"

# 呼び出し元の環境変数が、許可の範囲を、広げてしまわないよう、取り除く環境変数
_PLANTUML_ENV_REMOVED = ("PLANTUML_ALLOWLIST_PATH", "PLANTUML_INCLUDE_PATH")


def _plantuml_env(include_dir=None):
    """plantuml.jarを起動するときの環境変数。呼び出し元の環境を引き継ぎつつ、セキュリティの
    プロファイルを、ALLOWLISTに固定する（呼び出し元の`PLANTUML_SECURITY_PROFILE`は上書きする。
    原稿の書き手も、実行する人も、設定で緩められないようにするため）。

    include_dir: ファイルの`!include`を、許可して、探す場所（図が書かれた原稿のフォルダ）。
    Noneなら、ファイルの取り込みを、すべて拒否する（標準ライブラリだけが使える）。
    `include.path`はJVM全体の設定で、複数のフォルダを並べると、同名のファイルを取り違えるため、
    1回の起動につき、1つのフォルダだけを渡す（バッチ描画も、フォルダごとに分ける）。"""
    env = dict(os.environ)
    for name in _PLANTUML_ENV_REMOVED:
        env.pop(name, None)
    env["PLANTUML_SECURITY_PROFILE"] = _PLANTUML_SECURITY_PROFILE
    if include_dir:
        env["PLANTUML_INCLUDE_PATH"] = include_dir
    return env


class DiagramMixin:
    """図のフェンス（Mermaid・PlantUML・D2・Graphviz・Pikchr・CeTZ・Fletcher・timeliney・finite・svg）の描画と、図のSVGのキャッシュ。"""

    def _render_graphviz(self, lang, code, width=None, height=None):
        """```dot/```graphvizフェンスの内容をTypstコードへ変換する。width/height未指定時は
        raw()化するだけで、Typst側のshow raw.where(lang: "dot"/"graphviz")ショールール
        （テンプレート側のrender-graph、ページ幅超過時のみ自動縮小）に描画を委ねる。showルールは
        it.text（コード文字列）しか受け取れずwidth/heightを渡す経路が無いため、明示指定時は
        raw()経由をやめ、テンプレートが公開しているrender-graph()を直接呼び出すコードを生成する
        （#82）。"""
        if width is None and height is None:
            return self._render_raw_text(code, lang)
        escaped = (code.replace('\\', '\\\\').replace('"', '\\"')
                       .replace('\r\n', '\n').replace('\n', '\\n'))
        width_arg = f', width: {width}' if width else ''
        height_arg = f', height: {height}' if height else ''
        return f'#align(center)[#render-graph("{escaped}"{width_arg}{height_arg})]\n\n'

    # 今のフェンスの代替テキスト（#398）。_render_diagram_fenceが、描画の間だけ、入れ、`_render_sized_image`が、使う
    # （各`_render_*`の引数を、すべて増やさずに、画像として入る図に、alt を渡すため）。
    _pending_alt = None

    # フェンスの`alt="..."`（#398）。値は、"…"・'…'・空白なしの語のどれか。空白を含む値があるため、FENCE_ATTR_REとは別に取り出す。
    ALT_ATTR_RE = re.compile(r"""\balt\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s}"']+))""")

    def _parse_alt_attr(self, attrs_str):
        """フェンスのinfo string中の属性部分（例: '{alt="ログインの流れ" width=50%}'）から、図の代替テキスト`alt`を取り出す（#398）。
        スクリーンリーダー向けの説明で、HTMLでは`<img alt>`、PDFでは、Typstの`image`の`alt`に入る。
        未指定ならNone（呼び出し側は、既定の「<種類> diagram」を使う）。`alt=""`は、空文字（装飾の図として、読み上げから外す）。"""
        match = self.ALT_ATTR_RE.search(attrs_str) if attrs_str else None
        if not match:
            return None
        quoted_double, quoted_single, bare = match.groups()
        return next(v for v in (quoted_double, quoted_single, bare) if v is not None)

    def _without_alt(self, attrs_str):
        """`alt="..."`を取り除いた属性部分。altの値の中に`width=`などがあっても、別の属性と取り違えないため。"""
        return self.ALT_ATTR_RE.sub('', attrs_str) if attrs_str else attrs_str

    def _render_diagram_fence(self, lang, code, width=None, height=None, trim=None, alt=None):
        """```mermaid/```plantuml/```d2/```dot/```graphviz/```pikchr/```cetz/```fletcher/```timeliney/```finite/```svgフェンスの内容をTypstコードへ
        変換する。通常のMarkdownフロー（render_tokens）とlayout-right/layout-compareブロックの
        双方から共通で呼べるようにした処理（#77）。width/height（#82）が指定された場合、
        mermaid/plantuml/svg/d2は自動縮小（fit-image）をバイパスして直接そのサイズで埋め込み、
        dot/graphvizは_render_graphvizが同様にバイパスする。trim（#315）は、mermaid/plantuml/d2/
        structurizrにのみ効く（他は渡しても無視される）。alt（#398）は、画像として入る図（mermaid/plantuml/d2/structurizr/svg/
        vega/wavedrom/bytefield）の代替テキスト。Typstが描く図（graphviz/pikchr/cetz/fletcher/timeliney/finite）は、画像でないため、PDFでは使わない。"""
        self._pending_alt = alt
        try:
            views = self._sysml_split_views(lang, code)
            if views is not None:   # ビューを2つ以上宣言するとき（#717）は、宣言の順に、すべて描く。積み上げたモデルで、ビューが無いフェンス（#718）は、何も描かない
                parts = []
                for each in views:
                    self._pending_alt = alt if alt is not None else each.pick   # 図ごとの既定の代替テキストは、ビューの名前
                    parts.append(self._render_diagram_fence_inner(lang, each, width, height, trim))
                return "\n\n".join(parts)
            return self._render_diagram_fence_inner(lang, code, width, height, trim)
        finally:
            self._pending_alt = None

    def _sysml_set_groups(self, text):
        """この文書の`sysml`フェンスを、積み上げる単位（#718）として覚える。文書（ファイル）ごとに、先頭で呼ぶ。
        PDF（render）とHTML（render_file）の、両方の入口から呼ぶ。`sysml`が無効なら、何もしない。"""
        self._sysml_groups = sysml_render.fence_groups(text) if self.sysml_enabled else {}
        self.__dict__.pop('_sysml_split_memo', None)   # 覚えたビューの一覧は、前の文書のモデルのもの
        self._sysml_listed = None
        self._sysml_failed_owner = None
        if self._sysml_groups:   # 積み上げるときは、モデル全体のビューを、文書ごとに1回だけ調べる
            files, _, trace = next(iter(self._sysml_groups.values()))
            try:
                self._sysml_listed = sysml_render.group_views(self._ensure_sysml_bin(), files, trace)
            except sysml_render.SysmlError as e:
                # 読めないモデルは、誤りのあるフェンスのところで、本当のエラーを、原稿の行つきで出す
                self._sysml_failed_owner = sysml_render.error_owner(str(e))
            else:
                if not self._sysml_listed:
                    diagnostics.warning("The sysml fences of this file declare no view, so no diagram is drawn.", file=self.current_file or None)

    def _sysml_split_views(self, lang, code):
        """`sysml`フェンスの描く図ごとの入力（#717・#718）。ビューが2つ以上ある、または文書のフェンスを積み上げるとき。
        そうでなければ、None（今までどおり、1つの図）。
        PDF（_render_diagram_fence）とHTML（_fenced_html）の、両方の入口が使う。
        同じ中身は、`sysml`を1回しか呼ばない（ビューの一覧を覚えておく）。"""
        if lang != 'sysml' or not self.sysml_enabled or getattr(code, 'group', None):   # 積み上げ済みのコードは、もう分けない
            return None
        group = None
        if not (getattr(code, 'view', None) or getattr(code, 'entry', None) or getattr(code, 'pick', None)):
            group = self.__dict__.get('_sysml_groups', {}).get(str(code).strip())
        memo = self.__dict__.setdefault('_sysml_split_memo', {})
        key = (str(code), getattr(code, 'view', None), getattr(code, 'entry', None), getattr(code, 'pick', None),
               getattr(code, 'direction', None), group[1] if group else None)
        if key not in memo:
            target = sysml_render.grouped(code, group) if group else code
            memo[key] = sysml_render.view_codes(self._ensure_sysml_bin(), target, self.__dict__.get('_sysml_listed'),
                                                self.__dict__.get('_sysml_failed_owner'))
        return memo[key]

    def _render_diagram_fence_inner(self, lang, code, width, height, trim):
        # 登録簿（plugins/）に載せ替えた図種は、ここから先の振り分けを通さない（#474）
        plugin = plugin_registry.by_lang(lang)
        if plugin is not None:
            return self._render_registered(plugin, code, width, height)
        if lang == 'mermaid':
            return self._render_mermaid(code, width, height, trim)
        elif lang == 'plantuml':
            return self._render_plantuml(code, width, height, trim)
        elif lang == 'svg':
            return self._render_svg(code, width, height)
        elif lang == 'd2':
            return self._render_d2(code, width, height, trim)
        elif lang == 'structurizr':
            return self._render_structurizr(code, width, height, trim)
        elif lang == 'bizmodel':
            return self._render_bizmodel(code, width, height)
        elif lang in cetz_render.KINDS:
            return self._render_figure(lang, code, width, height)
        elif lang in vega_render.LANGS:
            return self._render_vega(lang, code, width, height)
        elif lang in wavedrom_render.LANGS:
            return self._render_wavedrom(code, width, height)
        elif lang in bytefield_render.LANGS:
            return self._render_bytefield(code, width, height)
        return self._render_graphviz(lang, code, width, height)

    def _render_diagram_or_image_match(self, m):
        """DIAGRAM_OR_IMAGE_REの1マッチをTypstコードへ変換する。フェンスは_render_diagram_fenceへ、
        単独行のMarkdown画像は通常の画像処理（alt|width=/height=構文込み）をそのまま再利用するため
        _render_markdown_segmentに委譲する（#77）。"""
        if isinstance(m, LayersMatch):
            return self._render_layers_block(m.header, m.body).strip()
        if m.group('lang'):
            width, height = self._parse_size_attrs(m.group('attrs'))
            trim = self._parse_trim_attr(m.group('attrs'))
            code = sysml_render.fence_code(m.group('lang'), m.group('code'), m.group('attrs'))
            return self._render_diagram_fence(m.group('lang'), code, width, height, trim,
                                              self._parse_alt_attr(m.group('attrs')))
        return self._render_markdown_segment(m.group('image'), False).strip()

    def _render_registered(self, plugin, code, width=None, height=None):
        """登録簿（plugins/）の図種のフェンスを、SVGにして、Typstのimage呼び出しに変換する（#474）。
        SVGは、PDFとHTMLで共通のキャッシュを通す。`plugins.<名前>: false`なら、素のコード表示にする。
        有効・無効は、これまでどおり、レンダラーの属性（`<名前>_enabled`。renderer_options.PLUGIN_FLAGS）から読む
        （登録簿から導く形への切り替えは、周辺の統合のステップ）。"""
        if not getattr(self, f'{plugin.name}_enabled'):
            return self._render_raw_text(code, plugin.name)
        # 図の中の行を、原稿の行にするため、いまのフェンスの行と、その次の行（コードの1行目）を渡す
        fence_line = self._block_line
        svg_path = self._plugin_svg_path(plugin, code, fence_line, fence_line + 1 if fence_line else None)
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    def _render_pikchr(self, code, width=None, height=None):
        """Pikchrの図1つ分のファイル（`.pikchr`の章）を描く。登録簿の`pikchr`へ渡すだけ。"""
        return self._render_registered(plugin_registry.get('pikchr'), code, width, height)

    def _render_flowchart(self, code, width=None, height=None):
        """フローチャートの図1つ分のファイル（`.flow`の章）を描く。登録簿の`flowchart`へ渡すだけ（#536）。"""
        return self._render_registered(plugin_registry.get('flowchart'), code, width, height)

    def _sysml_file_views(self, text, filepath):
        """`.sysml`ファイル（#700）が宣言する、ビューごとの描画の入力。ビューが無ければ、警告して空。"""
        try:
            files = sysml_render.folder_files(filepath, text)
            names = sysml_render.list_views(self._ensure_sysml_bin(), files, os.path.basename(filepath))
        except sysml_render.SysmlError as e:
            self._diagram_error("SysML", str(e), e.code_line)
            sys.exit(1)
        dependencies = getattr(self, "dependencies", None)
        if dependencies is not None:   # HTML（Obunzu）では、`import`先を保存し直しても、表示が更新される
            folder = os.path.dirname(os.path.abspath(filepath))
            dependencies.update(os.path.join(folder, name) for name in files if name != os.path.basename(filepath))
        if not names:
            self._warn_here("This SysML model declares no view, so it is shown as source. Add one, for example: "
                            "private import Views::*; view internal { expose Pkg::part::**; "
                            "render asInterconnectionDiagram; }", line=1)
        return [(name, sysml_render.file_code(filepath, text, view=name, files=files)) for name in names]

    def _render_sysml(self, text):
        """`.sysml`の章（#700）。ビューが複数なら、名前の見出しを付けて、順に並べる。"""
        if not self.sysml_enabled:
            return self._render_raw_text(text, "sysml")
        views = self._sysml_file_views(text, self.current_file)
        if not views:
            return self._render_raw_text(text, "sysml")
        parts = []
        for name, code in views:
            if len(views) > 1:
                parts.append(f'#heading(level: 2, text("{escape_string_literal(name)}"))')
            self._block_line = None
            parts.append(self._render_registered(plugin_registry.get("sysml"), code))
        return "\n\n".join(parts) + "\n"

    def _render_bizmodel(self, code, width=None, height=None):
        """```bizmodelフェンス（モノ・カネの流れの図）を、SVGにして、Typstのimage呼び出しに変換する（#447）。
        SVGは、bizmodel_render（Pythonだけ。外部ツールは要らない）で作り、キャッシュを通して、PDF・HTMLで共有する。
        plugins.bizmodel: falseなら、素のコード表示にする。"""
        svg_path = self._bizmodel_svg_path(code)
        if svg_path is None:
            return self._render_raw_text(code, 'bizmodel')
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    def _bizmodel_svg_path(self, code, line=None, code_line=None):
        """bizmodelの図のSVG（キャッシュ）のパスを返す。無効なプラグインなら、Noneを返す（呼び出し側が、素のコード表示にする）。
        line: 失敗したときの診断に付ける、原稿でのフェンスの行。code_line: コードの1行目の、原稿での行。
        構文・意味のエラーは、仕様9章のFail-fast方針で、原稿の行つきで、即エラーにする。"""
        if not self.bizmodel_enabled:
            if not getattr(self, '_bizmodel_disabled_warned', False):   # 初回だけ知らせる
                _log_info(f"plugins.bizmodel is disabled; leaving ```bizmodel fences as plain code (first seen in {self.current_file}).")
                self._bizmodel_disabled_warned = True
            return None
        svg_path, _ = self._diagram_cache_path("bizmodel", bizmodel_render.CACHE_VERSION, code)
        if not os.path.exists(svg_path):
            _log_info(f"Rendering bizmodel diagram -> {os.path.basename(svg_path)}")
            try:
                svg = bizmodel_render.render_svg(code)
            except bizmodel_render.BizModelError as e:
                # 図の中の行を、原稿の行にする
                at = code_line + e.line - 1 if (code_line and e.line) else line
                self._diagram_error("bizmodel", f"{e.code}: {e.message}" + (f" (column {e.column})" if e.column else ""), at)
                sys.exit(1)
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached bizmodel diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _render_figure(self, kind, code, width=None, height=None):
        """```cetz・```fletcher・```timeliney・```finiteフェンスの内容を、Typstのcetz・fletcher・timeliney・finiteで描くコードへ変換する（#236・#294・#292）。
        原稿のコードは、`eval`へ文字列として渡し、ファイルを読む関数と`import`・`include`を禁じる（cetz_render.pyの先頭を参照）。
        `import`・`include`は、生成の前に検出して、Fail-fastでエラーにする。
        plugins.cetz・plugins.fletcher・plugins.timeliney・plugins.finite: falseなら、素のコード表示にする。
        テンプレートの補助関数にしない（`_render_pikchr`と同じ理由: カスタムテンプレートを壊さないため）。"""
        if not self.figure_enabled[kind]:
            return self._render_raw_text(code, kind)
        try:
            cetz_render.check_code(code)
        except cetz_render.FigureCodeError as e:
            # 直近のブロック（このフェンス）の開始行に、コードの中の行を足す。layoutの中など、分からなければ、行なし
            at = self._block_line + e.code_line if (self._block_line and e.code_line) else None
            self._diagram_error(cetz_render.LABELS[kind], str(e), at)
            sys.exit(1)
        return cetz_render.pdf_source(kind, code, width, height)

    def _diagram_error(self, tool, output, line=None):
        """図の描画の失敗を、エラーとして出す（呼び出し側が、sys.exitで止める）。
        messageは短い要約にし、ツールの出力は、detailへ入れる（Viewerが、帯には要約だけを出し、詳細を別に見せる。#202）。
        CLIの表示は、従来どおり（原稿のパスと、ツールの出力を、そのまま出す）。"""
        output = (output or "").strip()
        if tool in ("PlantUML", "Structurizr") and ("cannot include" in output or "Cannot open URL" in output):
            # ALLOWLIST（#622）で拒否された取り込みは、PlantUMLの出力だけでは、理由が分かりにくい
            output += ("\n\nHint: PlantUML runs with PLANTUML_SECURITY_PROFILE=ALLOWLIST (#622), so "
                       "!include can read only files inside the manuscript folder and the bundled standard "
                       "library (for example `!include <C4/C4_Container>`). URLs and files outside the "
                       "manuscript folder are blocked.")
        self._error_here(f"{tool} diagram failed to render", line=line, detail=output or None,
                         cli_text=f"{tool} rendering failed for {self.current_file}:\n{output}")

    def _ensure_mermaid_page(self):
        """Mermaid描画用のブラウザ・ページを返す（初回のみ起動。詳細はMermaidBrowser.ensure_page）。"""
        return self._mermaid.ensure_page(self.mermaid_enabled, self.mermaid_auto_download)

    def close(self):
        """ビルド終了時に呼び出す。Mermaid用のブラウザは、このレンダラーが持つ場合だけ片付ける。
        外から渡された（api.Sessionが使い回す）ものは、渡した側が片付ける。"""
        if self._owns_mermaid:
            self._mermaid.close()

    def _render_sized_image(self, root_rel_path, width, height):
        """事前レンダリング済み画像（mermaid/plantumlのSVG）をTypstコードへ変換する。
        width/height未指定ならfit-image()（はみ出し防止の自動縮小のみ、拡大はしない）、
        明示指定時は自動縮小をバイパスして#image()へそのままwidth/heightを渡す
        （通常のMarkdown画像のalt|width=構文と同じ挙動。拡大も含めて指定値どおりになる、#82）。"""
        if width or height:
            width_arg = f', width: {width}' if width else ''
            height_arg = f', height: {height}' if height else ''
            image = f'image("{root_rel_path}"{width_arg}{height_arg})'
        else:
            image = f'fit-image("{root_rel_path}")'
        if self._pending_alt is not None:
            # 代替テキスト（#398）。`set image(alt: ...)`は、fit-image（layoutの中で`image`を作る）にも効く（実測）。
            # fit-imageの引数を増やさないため、独自のテンプレートが、壊れない。
            return f'#align(center)[#{{ set image(alt: "{escape_string_literal(self._pending_alt)}"); {image} }}]\n\n'
        return f'#align(center)[#{image}]\n\n'

    def _svg_fence_path(self, code):
        """```svgフェンスの内容を、キャッシュ用の.svgファイルへ書き出し、そのパスを返す。mermaid/plantumlと
        異なりSVGは既にテキストで完結したベクター画像フォーマットのため、外部レンダリングエンジンは
        呼ばず、コードをそのまま書き出すだけでよい（#91）。"""
        cache_dir = self._diagram_cache_dir()
        digest = hashlib.sha256(code.encode('utf-8')).hexdigest()[:16]
        svg_path = os.path.join(cache_dir, f"svg_{digest}.svg")

        if not os.path.exists(svg_path):
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(code)
        return svg_path

    def _render_svg(self, code, width=None, height=None):
        """```svgフェンスの内容をTypstのimage呼び出しに変換する（#91）。"""
        svg_path = self._svg_fence_path(code)
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    # `data:`のURIから、画像の種類（MIME）→ 書き出す拡張子。Typstのimage()が扱える形式に限る。
    _DATA_URI_EXTS = {
        'image/png': 'png', 'image/jpeg': 'jpg', 'image/jpg': 'jpg', 'image/gif': 'gif',
        'image/svg+xml': 'svg', 'image/webp': 'webp',
    }
    _DATA_URI_RE = re.compile(
        r'^data:(?P<mime>[\w.+-]+/[\w.+-]+)?(?:;charset=[^;,]+)?(?:;(?P<enc>base64))?,(?P<data>.*)$', re.DOTALL)

    def _resolve_data_uri_asset(self, src):
        """`data:`のURIの画像を、図のSVGと同じキャッシュフォルダへ書き出し、絶対パスを返す。
        Typstの`#image()`は、ファイルパスしか受け取らず、`data:`のURIをそのまま渡せないため
        （HTMLはブラウザが`data:`を直接解釈できるが、PDFは、一度ファイルに書き出す必要がある。#238）。"""
        m = self._DATA_URI_RE.match(src)
        mime = (m.group('mime') or '').lower() if m else ''
        ext = self._DATA_URI_EXTS.get(mime)
        if not m or m.group('enc') != 'base64' or not ext:
            self._error_here(f"Unsupported data: URI image (referenced from {self.current_file}): "
                             f"only base64-encoded {', '.join(sorted(self._DATA_URI_EXTS))} are supported.")
            sys.exit(1)
        try:
            raw = base64.b64decode(m.group('data'), validate=True)
        except Exception:
            self._error_here(f"Invalid base64 in data: URI image (referenced from {self.current_file}).")
            sys.exit(1)
        digest = hashlib.sha256(raw).hexdigest()[:16]
        path = os.path.join(self._diagram_cache_dir(), f"datauri_{digest}.{ext}")
        if not os.path.exists(path):
            with open(path, "wb") as f:
                f.write(raw)
        return path

    def _diagram_cache_path(self, kind, tool_version, code):
        """図のSVGキャッシュのパスとキー（ハッシュ）を返す。キーの設計は_diagram_cache_key()参照（#26）。"""
        digest = _diagram_cache_key(kind, tool_version, code)
        return os.path.join(self._diagram_cache_dir(), f"{kind}_{digest}.svg"), digest

    def _diagram_cache_dir(self):
        """図のSVGのキャッシュのフォルダ（作って返す）。cache_dirの指定がなければ、原稿の隣の.text-compositor/cache/。"""
        cache_dir = self.cache_dir or os.path.join(self.base_dir, ".text-compositor", "cache")
        os.makedirs(cache_dir, exist_ok=True)
        return cache_dir

    def _d2_version(self):
        """キャッシュキーに使うd2のバージョン。同梱・システムのd2があればその実バージョン、無ければ
        自動取得の対象（D2_RELEASE）。どちらの場合も、ここではバイナリの取得は行わない。"""
        if self._d2_version_cache is None:
            existing_d2 = bundled_d2_bin() or find_system_d2()
            version = _system_d2_version(existing_d2) if existing_d2 else None
            self._d2_version_cache = version or D2_RELEASE
        return self._d2_version_cache

    def _resolve_trim(self, trim):
        """トリミング（#315）を、この図に適用するか。フェンス属性`{trim=...}`（trim引数）が
        あればそれを優先し、無ければplugins.diagram_trimの既定値を使う。"""
        return self.diagram_trim_enabled if trim is None else trim

    def _maybe_trim_svg(self, svg, effective_trim, label):
        """effective_trimがtrueなら、svg_trim.trim_svg()でSVGの余白を縮める（#315）。
        失敗しても、元の図自体は正しく描画済みのため、ビルドは失敗させず、元のSVGのまま使う
        （svg_trim.TrimErrorのdocstring参照）。resvg_py・Pillow未導入時は、Fail-fastする
        （利用者が明示的にtrimを有効にしたのに、静かに無効化されたと気づかないままにしないため）。"""
        if not effective_trim:
            return svg
        try:
            return svg_trim.trim_svg(svg)
        except svg_trim.TrimError as e:
            _log_info(f"{label}: could not trim the diagram's margin; keeping it as-is ({e}).")
            return svg
        except ImportError:
            _error("plugins.diagram_trim: true requires the 'resvg_py' and 'Pillow' packages. "
                  "Install them with: pip install resvg_py Pillow")
            sys.exit(1)

    def _render_mermaid(self, code, width=None, height=None, trim=None):
        """mermaidブロックをヘッドレスブラウザ上のmermaid.render()でSVG化し、Typstのimage呼び出しに
        変換する。外部APIへの通信は行わず、ローカルのブラウザで完結させる（仕様書10章・11章、#35）。"""
        svg_path = self._mermaid_svg_path(code, trim=trim)
        if svg_path is None:
            return f"```mermaid\n{code}```\n\n"
        # fit-image() は templates/slide.typ 側で定義されているため、image() の相対パス解決基準は
        # base_dir ではなく templates/ になってしまう。ファイルの置き場所に依存しない
        # ルート絶対パス（--root 起点の "/..." 形式）にして、どこから呼んでも解決できるようにする。
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    def _render_vega(self, lang, code, width=None, height=None):
        """```vega-lite・```vegaフェンス（JSONの仕様）を、ヘッドレスブラウザ上のVega・Vega-LiteでSVG化し、Typstのimage呼び出しに
        変換する（#211）。外部APIへの通信は行わず、ローカルのブラウザで完結させる。plugins.vega: falseなら、素のコード表示にする。"""
        svg_path = self._vega_svg_path(lang, code)
        if svg_path is None:
            return f"```{lang}\n{code}```\n\n"
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    def _vega_svg_path(self, lang, code, line=None):
        """```vega-lite・```vegaの図のSVG（キャッシュ）のパスを返す。無ければ、ヘッドレスブラウザで描画して作る。
        plugins.vega: falseなら、何も作らずNoneを返す（呼び出し側が、素のコード表示にフォールバックする）。
        仕様は、描画の前に検査する（vega_render.parse_spec）。JSONの誤りと、外部リソースの参照（`url`）は、Fail-fastでエラーにする。
        line: 失敗したときの診断に付ける、原稿でのフェンスの行（分かる場合）。"""
        label = vega_render.LABELS[lang]
        if not self.vega_enabled:
            if not self._vega_disabled_warned:
                _log_info(f"plugins.vega is disabled; leaving ```vega-lite / ```vega fences as plain code (first seen in {self.current_file}).")
                self._vega_disabled_warned = True
            return None

        used_files = []
        try:
            spec = vega_render.parse_spec(code, load=self._vega_data_loader(used_files))
        except vega_render.SpecError as e:
            self._diagram_error(label, str(e), line)
            sys.exit(1)

        # 固定済みJS（vega・vega-lite）のSHA256を、バージョンとして使う（どちらかが変われば、別キーになる）。
        version = f"{VEGA_JS_SHA256}:{VEGA_LITE_JS_SHA256}:v2"   # v2: 乱数を固定（#522）。v1の、乱数任せのキャッシュは使わない
        # データファイルを読んだときは、その内容のハッシュも、キーに含める（データを変えたら、描き直す。#350）。
        # 読まなかったときは、キーを変えない（`url`を使わない図の、既存のキャッシュを、無効にしない）。
        key_code = code + "".join(f"\0{digest}" for _, digest in used_files)
        svg_path, digest = self._diagram_cache_path(lang, version, key_code)

        if not os.path.exists(svg_path):
            host = host_renderers._vega_host_renderer
            _log_info(f"Rendering {label} diagram via {'the host application' if host else 'headless browser'} -> {os.path.basename(svg_path)}")
            try:
                if host:
                    # 描画は、呼び出し元（ViewerのElectron）が行う。JSの取得・検証は、こちらで行い、パスを渡す。
                    # 描画スクリプトも、こちらから渡す（ブラウザ版と、同じ処理を使うため）
                    vega_js, vega_lite_js = ensure_vega_js()
                    svg = host(f"{lang}-{digest}", lang, spec, vega_render.RENDER_SCRIPT,
                               {"vega": vega_js, "vega_lite": vega_lite_js})
                else:
                    page = self._mermaid.ensure_vega_page(self.mermaid_enabled, self.mermaid_auto_download)
                    svg = page.evaluate(vega_render.RENDER_SCRIPT, [lang, spec])
            except Exception as e:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー
                message = "\n".join(l for l in str(e).splitlines() if not re.match(r"\s+at ", l))
                message = re.sub(r"^Page\.evaluate: (Error: )?", "", message)
                self._diagram_error(label, message, line)
                sys.exit(1)
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached {label} diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _render_wavedrom(self, code, width=None, height=None):
        """```wavedromフェンス（JSONの仕様）を、ヘッドレスブラウザ上のWaveDromでSVG化し、Typstのimage呼び出しに変換する（#299）。
        外部APIへの通信は行わず、ローカルのブラウザで完結させる。plugins.wavedrom: falseなら、素のコード表示にする。"""
        svg_path = self._wavedrom_svg_path(code)
        if svg_path is None:
            return f"```wavedrom\n{code}```\n\n"
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    def _wavedrom_svg_path(self, code, line=None):
        """```wavedromの図のSVG（キャッシュ）のパスを返す。無ければ、ヘッドレスブラウザで描画して作る。
        plugins.wavedrom: falseなら、何も作らずNoneを返す（呼び出し側が、素のコード表示にフォールバックする）。
        仕様は、描画の前に検査する（wavedrom_render.parse_spec）。JSONの誤りと、描けない形は、Fail-fastでエラーにする。
        line: 失敗したときの診断に付ける、原稿でのフェンスの行（分かる場合）。"""
        label = wavedrom_render.LABEL
        if not self.wavedrom_enabled:
            if not self._wavedrom_disabled_warned:
                _log_info(f"plugins.wavedrom is disabled; leaving ```wavedrom fences as plain code (first seen in {self.current_file}).")
                self._wavedrom_disabled_warned = True
            return None

        try:
            spec = wavedrom_render.parse_spec(code)
        except wavedrom_render.SpecError as e:
            self._diagram_error(label, str(e), line)
            sys.exit(1)

        # 固定済みJS（本体・スキン）のSHA256を、バージョンとして使う（どちらかが変われば、別キーになる）。
        version = f"{WAVEDROM_JS_SHA256}:{WAVEDROM_SKIN_SHA256}:v1"
        svg_path, digest = self._diagram_cache_path('wavedrom', version, code)

        if not os.path.exists(svg_path):
            host = host_renderers._wavedrom_host_renderer
            _log_info(f"Rendering {label} diagram via {'the host application' if host else 'headless browser'} -> {os.path.basename(svg_path)}")
            try:
                if host:
                    # 描画は、呼び出し元（ViewerのElectron）が行う。JSの取得・検証と、描画スクリプトは、こちらから渡す（#392）
                    skin_js, wavedrom_js = ensure_wavedrom_js()
                    svg = host(f"wavedrom-{digest}", spec, wavedrom_render.RENDER_SCRIPT,
                               {"skin": skin_js, "wavedrom": wavedrom_js})
                else:
                    page = self._mermaid.ensure_wavedrom_page(self.mermaid_enabled, self.mermaid_auto_download)
                    svg = page.evaluate(wavedrom_render.RENDER_SCRIPT, [spec])
            except Exception as e:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー
                message = "\n".join(l for l in str(e).splitlines() if not re.match(r"\s+at ", l))
                message = re.sub(r"^Page\.evaluate: (Error: )?", "", message)
                self._diagram_error(label, message, line)
                sys.exit(1)
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached {label} diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _render_bytefield(self, code, width=None, height=None):
        """```bytefieldフェンス（Bytefield-svgの記述）を、ヘッドレスブラウザ上のBytefield-svgでSVG化し、Typstのimage呼び出しに変換する（#300）。
        外部APIへの通信は行わず、ローカルのブラウザで完結させる。plugins.bytefield: falseなら、素のコード表示にする。"""
        svg_path = self._bytefield_svg_path(code)
        if svg_path is None:
            return f"```bytefield\n{code}```\n\n"
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    def _bytefield_svg_path(self, code, line=None):
        """```bytefieldの図のSVG（キャッシュ）のパスを返す。無ければ、ヘッドレスブラウザで描画して作る。
        plugins.bytefield: falseなら、何も作らずNoneを返す（呼び出し側が、素のコード表示にフォールバックする）。
        空の入力は、描画の前に止める（bytefield_render.parse_spec）。構文・仕様の誤りは、Bytefield-svgが、行・桁つきで報告する。
        line: 失敗したときの診断に付ける、原稿でのフェンスの行（分かる場合）。"""
        label = bytefield_render.LABEL
        if not self.bytefield_enabled:
            if not self._bytefield_disabled_warned:
                _log_info(f"plugins.bytefield is disabled; leaving ```bytefield fences as plain code (first seen in {self.current_file}).")
                self._bytefield_disabled_warned = True
            return None

        try:
            source = bytefield_render.parse_spec(code)
        except bytefield_render.SpecError as e:
            self._diagram_error(label, str(e), line)
            sys.exit(1)

        # 固定済みJS（lib.js）のSHA256を、バージョンとして使う
        version = f"{BYTEFIELD_JS_SHA256}:v1"
        svg_path, digest = self._diagram_cache_path('bytefield', version, code)

        if not os.path.exists(svg_path):
            host = host_renderers._bytefield_host_renderer
            _log_info(f"Rendering {label} diagram via {'the host application' if host else 'headless browser'} -> {os.path.basename(svg_path)}")
            try:
                if host:
                    # 描画は、呼び出し元（ViewerのElectron）が行う。JSの取得・検証と、描画スクリプトは、こちらから渡す（#300）
                    svg = host(f"bytefield-{digest}", source, bytefield_render.RENDER_SCRIPT,
                               {"bytefield": ensure_bytefield_js()})
                else:
                    page = self._mermaid.ensure_bytefield_page(self.mermaid_enabled, self.mermaid_auto_download)
                    svg = page.evaluate(bytefield_render.RENDER_SCRIPT, [source])
            except Exception as e:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー
                message = "\n".join(l for l in str(e).splitlines() if not re.match(r"\s+at ", l))
                message = re.sub(r"^Page\.evaluate: (Error: )?", "", message)
                self._diagram_error(label, message, line)
                sys.exit(1)
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached {label} diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _vega_data_loader(self, used_files):
        """Vega・Vega-Liteのデータ定義の`url`を、ファイルの中身にするための関数を返す（#350）。
        読めるのは、プロジェクトのルート（base_dir）の中にある、`.csv`・`.tsv`・`.json`だけ。相対パスは、原稿の場所が基準
        （画像と同じ）。外へ出るもの（`../`・絶対パス・シンボリックリンク）と、URLは、失敗クローズにする。
        画像の参照には、この制限がない。データは、複数の書き手が、原稿の外のファイルを、図へ取り込めないように、より厳しくする。
        読んだファイルは、used_filesへ`(絶対パス, 内容のSHA256)`で足し、HTMLでは、変更の検知（dependencies）にも加える。"""
        root = os.path.realpath(self.base_dir)
        origin = self.current_dir or self.base_dir

        def within_root(path):
            try:
                return os.path.commonpath([os.path.normcase(root), os.path.normcase(path)]) == os.path.normcase(root)
            except ValueError:   # 別のドライブ
                return False

        def load(url):
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]+:', url) or url.startswith('//'):
                raise vega_render.SpecError(f"External URLs are not supported: '{url}'. Use a data file inside the project.")
            if os.path.isabs(url) or url.startswith(('/', '\\')) or re.match(r'^[a-zA-Z]:', url):
                raise vega_render.SpecError(f"Absolute paths are not allowed: '{url}'. Use a path relative to the manuscript.")
            ext = os.path.splitext(url)[1].lower()
            if ext not in vega_render.DATA_EXTENSIONS:
                raise vega_render.SpecError(
                    f"Unsupported data file type: '{url}'. Supported: {', '.join(sorted(vega_render.DATA_EXTENSIONS))}.")
            path = os.path.realpath(os.path.join(origin, url))
            if not within_root(path):
                raise vega_render.SpecError(f"The data file is outside the project: '{url}'. Only files inside {root} can be used.")
            dependencies = getattr(self, 'dependencies', None)
            if dependencies is not None:
                dependencies.add(path)   # 無いファイルも入れる（あとから作られたときに、更新できるように。画像と同じ）
            if not os.path.isfile(path):
                raise vega_render.SpecError(f"Data file not found: {path}")
            size = os.path.getsize(path)
            if size > vega_render.MAX_DATA_BYTES:
                raise vega_render.SpecError(
                    f"The data file is too large: '{url}' ({size / 1048576:.1f} MB; the limit is {vega_render.MAX_DATA_BYTES // 1048576} MB).")
            with open(path, 'rb') as f:
                raw = f.read()
            try:
                text = raw.decode('utf-8-sig')
            except UnicodeDecodeError:
                raise vega_render.SpecError(f"The data file is not UTF-8: '{url}'.") from None
            used_files.append((path, hashlib.sha256(raw).hexdigest()))
            return text, vega_render.DATA_EXTENSIONS[ext]

        return load

    def _mermaid_svg_path(self, code, line=None, trim=None):
        """mermaidの図のSVG（キャッシュ）のパスを返す。無ければ、ヘッドレスブラウザで描画して作る。
        plugins.mermaid: falseなら、何も作らずNoneを返す（呼び出し側が、素のコード表示にフォールバックする）。
        line: 失敗したときの診断に付ける、原稿でのフェンスの行（分かる場合）。"""
        if not self.mermaid_enabled:
            if not self._mermaid_disabled_warned:
                _log_info(f"plugins.mermaid is disabled; leaving ```mermaid fences as plain code (first seen in {self.current_file}).")
                self._mermaid_disabled_warned = True
            return None

        effective_trim = self._resolve_trim(trim)
        # 固定済みmermaid.min.jsのSHA256をバージョンとして使う（バンドルが変われば別キーになる）。
        # ":margin1"は、mermaid.initialize()の余白設定（flowchart.padding等、#315）のバージョン。
        # トリミング（#315）が有効なときだけ":trim1"を足す。既定（無効）のキーは変えないことで、
        # plugins.diagram_trimを使わない大多数のプロジェクトの既存キャッシュを、無駄に無効化しない。
        version = f"{MERMAID_JS_SHA256}:margin1" + (":trim1" if effective_trim else "")
        svg_path, digest = self._diagram_cache_path("mermaid", version, code)

        if not os.path.exists(svg_path):
            host = host_renderers._mermaid_host_renderer
            _log_info(f"Rendering mermaid diagram via {'the host application' if host else 'headless browser'} -> {os.path.basename(svg_path)}")
            try:
                if host:
                    # 描画は、呼び出し元（ViewerのElectron）が行う。mermaid.min.jsの取得・検証は、こちらで行い、パスを渡す
                    svg = host(f"mermaid-{digest}", code, ensure_mermaid_js())
                else:
                    page = self._ensure_mermaid_page()
                    svg = page.evaluate(
                        """async ([id, code]) => {
                            const { svg } = await mermaid.render(id, code);
                            return svg;
                        }""",
                        [f"mermaid-{digest}", code],
                    )
            except Exception as e:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー
                # ブラウザの例外に付く、mermaid.jsの内部のスタック（"    at ..."の行）は、原因の理解に役立たないため省く
                message = "\n".join(l for l in str(e).splitlines() if not re.match(r"\s+at ", l))
                self._diagram_error("mermaid", message, line)
                sys.exit(1)
            svg = self._maybe_trim_svg(svg, effective_trim, "mermaid")
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached mermaid diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _graphviz_svg_path(self, code, line=None, code_line=None):
        """Graphvizの図のSVG（キャッシュ）のパスを返す。無ければ、Typstのパッケージ`diagraph`で作る（#264）。PDFと同じ経路。
        line: 失敗したときの診断に付ける、原稿でのフェンスの行（分かる場合）。
        code_line: DOTの1行目の、原稿での行（フェンスの次の行。図の単体ファイルなら1）。構文エラーの行を、原稿の行に直すために使う。"""
        try:
            version = graphviz_render.cache_version()
        except ImportError as e:   # typstが入っていない（HTML出力のGraphvizは、Typstを通す）
            self._diagram_error("Graphviz", str(e), line)
            sys.exit(1)
        svg_path, _ = self._diagram_cache_path("graphviz", version, code)

        if not os.path.exists(svg_path):
            _log_info(f"Rendering Graphviz diagram via diagraph (Typst) -> {os.path.basename(svg_path)}")
            try:
                svg = graphviz_render.render_svg(code)
            except graphviz_render.GraphvizRenderError as e:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー。diagraphが返すDOTの行を、原稿の行にする
                at = code_line + e.dot_line - 1 if (code_line and e.dot_line) else line
                self._diagram_error("Graphviz", str(e), at)
                sys.exit(1)
            except Exception as e:   # typstの読み込みの失敗など
                self._diagram_error("Graphviz", f"{type(e).__name__}: {e}", line)
                sys.exit(1)
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached Graphviz diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _pikchr_svg_path(self, code, line=None, code_line=None):
        """Pikchrの図のSVG（キャッシュ）のパスを返す（HTML出力が使う）。登録簿の`pikchr`の、`_plugin_svg_path`。"""
        return self._plugin_svg_path(plugin_registry.get('pikchr'), code, line, code_line)

    def _plugin_svg_path(self, plugin, code, line=None, code_line=None):
        """登録簿の図種の、図のSVG（キャッシュ）のパスを返す。無ければ、選んだバックエンドで作る（#474）。PDFとHTMLで共通。
        line: 失敗したときの診断に付ける、原稿でのフェンスの行。code_line: コードの1行目の、原稿での行。"""
        try:
            backend = plugin_registry.resolve_backend(plugin, code, OUTPUT_SVG, {})
            version = backend.version()
            context_version = getattr(backend, 'context_version', None)   # 実行ファイルの版など、レンダラーが要るもの
            if context_version:
                version += ':' + context_version(self, code)
        except BackendSelectionError as e:
            self._diagram_error(plugin.label, str(e), line)
            sys.exit(1)
        except sysml_render.SysmlError as e:
            self._diagram_error(plugin.label, str(e), line)
            sys.exit(1)
        except ImportError as e:   # typstが入っていない（Pikchrは、Typstを通す）
            self._diagram_error(plugin.label, str(e), line)
            sys.exit(1)
        svg_path, _ = self._diagram_cache_path(plugin.name, version, code)

        if not os.path.exists(svg_path):
            _log_info(f"Rendering {plugin.label} diagram via {backend.name} -> {os.path.basename(svg_path)}")
            try:
                svg = backend.render(code, self, OUTPUT_SVG).svg
            except Exception as e:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー。バックエンドが返す行を、原稿の行にする
                if isinstance(e, (pikchr_render.PikchrRenderError, flowchart_render.FlowchartError, sysml_render.SysmlError)):
                    inner_line = e.code_line if isinstance(e, (pikchr_render.PikchrRenderError, sysml_render.SysmlError)) else e.line
                    at = code_line + inner_line - 1 if (code_line and inner_line) else line
                    self._diagram_error(plugin.label, str(e), at)
                else:   # typstの読み込みの失敗など
                    self._diagram_error(plugin.label, f"{type(e).__name__}: {e}", line)
                sys.exit(1)
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached {plugin.label} diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _figure_svg_path(self, kind, code, line=None, code_line=None):
        """CeTZ・Fletcher・timeliney・finiteの図のSVG（キャッシュ）のパスを返す。無ければ、Typstのパッケージで作る（#236・#294・#292）。PDFと同じ経路。
        line: 失敗したときの診断に付ける、原稿でのフェンスの行。code_line: コードの1行目の、原稿での行。
        Typstのエラーは、`eval`の中の位置を含まないため、行は、`import`・`include`の検出（コードの中の行が分かる）を除き、フェンスの行にする。"""
        label = cetz_render.LABELS[kind]
        try:
            version = cetz_render.cache_version(kind)
        except ImportError as e:   # typstが入っていない（HTML出力のCeTZ・Fletcher・timeliney・finiteは、Typstを通す）
            self._diagram_error(label, str(e), line)
            sys.exit(1)
        svg_path, _ = self._diagram_cache_path(kind, version, code)

        if not os.path.exists(svg_path):
            _log_info(f"Rendering {label} diagram via Typst -> {os.path.basename(svg_path)}")
            try:
                svg = cetz_render.render_svg(kind, code)
            except cetz_render.FigureCodeError as e:
                at = code_line + e.code_line - 1 if (code_line and e.code_line) else line
                self._diagram_error(label, str(e), at)
                sys.exit(1)
            except cetz_render.FigureRenderError as e:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー
                self._diagram_error(label, str(e), line)
                sys.exit(1)
            except Exception as e:   # typstの読み込みの失敗など
                self._diagram_error(label, f"{type(e).__name__}: {e}", line)
                sys.exit(1)
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached {label} diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _math_svg_path(self, code, display_mode=False, line=None, code_line=None):
        """数式のSVG（キャッシュ）のパスを返す。無ければ、Typstのパッケージ`mitex`で作る（#183）。
        line: 失敗したときの診断に付ける、原稿での行。"""
        from text_compositor import math_render
        kind = math_render.kind_for(display_mode)
        try:
            version = math_render.cache_version(kind)
        except ImportError as e:
            self._diagram_error("Math", str(e), line)
            sys.exit(1)
        svg_path, _ = self._diagram_cache_path(kind, version, code)

        if not os.path.exists(svg_path):
            _log_info(f"Rendering math via Typst (mitex) -> {os.path.basename(svg_path)}")
            try:
                svg = math_render.render_svg(code, kind)
            except math_render.MathRenderError as e:
                at = code_line if code_line else line
                self._diagram_error("Math", str(e), at)
                sys.exit(1)
            except Exception as e:
                at = code_line if code_line else line
                self._diagram_error("Math", f"{type(e).__name__}: {e}", at)
                sys.exit(1)
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached math: {os.path.basename(svg_path)}")
        return svg_path


    def _ensure_plantuml_tools(self):
        """PlantUML実行に必要なjava実行ファイルとplantuml.jarを遅延解決する（初回のみ）。
        Obunzuが配布物に同梱したもの（`TEXT_COMPOSITOR_JAVA_BIN`・`TEXT_COMPOSITOR_PLANTUML_JAR`。
        #290）があれば最優先で使う。無ければシステムJava（11+）をそのまま再利用する（2章の最小限の
        ダウンロード）。それも無い場合、plugins.plantuml_auto_download（既定true）ならEclipse
        Temurin JREを自動取得し、falseならFail-fastでエラー終了する。mermaidのブラウザ自動取得
        （既定false）と非対称な既定値なのは、ダウンロードされる実体のサイズが一桁違うため
        （JRE約49.7MB対Chromium約700MB。#22の設計議論）。"""
        if self._plantuml_java_bin is None:
            java_bin = bundled_java_bin()
            if java_bin:
                _log_info(f"Using bundled Java for PlantUML rendering: {java_bin}")
            else:
                java_bin = find_system_java()
                if java_bin:
                    _log_info(f"Reusing system Java for PlantUML rendering: {java_bin}")
                elif self.plantuml_auto_download:
                    java_bin = ensure_temurin_jre()
                else:
                    _error("No local Java 11+ found; required to render PlantUML diagrams. "
                          "Install Java 11+, or set plugins.plantuml_auto_download: true "
                          "(downloads Eclipse Temurin JRE, approx. 50MB), or set plugins.plantuml: false.")
                    sys.exit(1)
            self._plantuml_java_bin = java_bin
        if self._plantuml_jar_path is None:
            self._plantuml_jar_path = bundled_plantuml_jar() or ensure_plantuml_jar()
        return self._plantuml_java_bin, self._plantuml_jar_path

    def _render_plantuml(self, code, width=None, height=None, trim=None):
        """```plantumlブロックをローカルのjava+plantuml.jar（Smetanaレイアウトエンジン。dot等の
        外部バイナリに依存しない）でSVG化し、Typstのimage呼び出しに変換する。外部APIへの通信は
        行わない（仕様書10章・11章、#22）。コードは実際のPlantUML構文どおり@startuml/@enduml
        込みで書く必要がある（暗黙の補完はしない。9章の決定論的出力・明示性の方針に沿う）。"""
        svg_path = self._plantuml_svg_path(code, trim=trim)
        if svg_path is None:
            return f"```plantuml\n{code}```\n\n"
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    def _run_plantuml_jar(self, java_bin, jar_path, code, timeout=60, include_dir=None):
        """plantuml.jarへcodeを標準入力で渡し、SVGを標準出力から受け取る（PlantUML本体・
        Structurizr共通、#212）。OSError・終了コードのハンドリングは呼び出し側が行う。
        include_dir: `!include`で、ファイルを取り込める、原稿のフォルダ（#622）。"""
        return subprocess.run(
            [java_bin, *_JAVA_UTF8_ENCODING_OPTS, "-jar", jar_path, "-tsvg", "-pipe", "-Playout=smetana"],
            input=code, capture_output=True, text=True, encoding="utf-8", timeout=timeout,
            env=_plantuml_env(include_dir))

    # 複数の図をまとめて1回のJVM起動で処理するときの区切り文字列（#307）。plantuml.jarの
    # `-pipedelimitor`が標準出力にこの行をそのまま挟んで返す仕様を使う（実機確認）。図のコード
    # 自身にこの文字列が現れる可能性は無視できるほど低いため、固定値のままにする。
    _PLANTUML_BATCH_DELIMITER = "===text-compositor-plantuml-batch-delimiter==="

    def _run_plantuml_batch(self, java_bin, jar_path, codes, timeout=120, include_dir=None):
        """複数のPlantUMLソース（codes）を、1回のJVM起動でまとめて処理する（#307）。
        `-pipe`は標準入力に連結した複数の@startuml/@endumlブロックを読み、`-pipedelimitor`で
        指定した区切り文字列を挟んで図の数だけSVG（または失敗時はエラー画像のSVG）を順に返す
        仕様がある（実機確認、ヘルプ上の記載はない）。1件でも構文エラーがあると、プロセス全体の
        終了コードが非0になり、標準エラーには最初のエラーだけしか出ない（どの図かは特定できない）ため、
        呼び出し側はreturncode!=0の場合、1件ずつ_run_plantuml_jar()で再実行してどれが失敗かを
        特定すること（安全側に倒す設計、#307のissueコメント参照）。
        戻り値は(returncode, パース済みのSVG文字列のリスト, stderr)。JVM自体の異常終了等で
        図の数とパースできた要素数が一致しない場合もあるため、呼び出し側は必ず数を確認すること。"""
        combined = "".join(codes)
        result = subprocess.run(
            [java_bin, *_JAVA_UTF8_ENCODING_OPTS, "-jar", jar_path, "-tsvg", "-pipe",
             "-pipedelimitor", self._PLANTUML_BATCH_DELIMITER, "-Playout=smetana"],
            input=combined, capture_output=True, text=True, encoding="utf-8", timeout=timeout,
            env=_plantuml_env(include_dir))
        delim_line = self._PLANTUML_BATCH_DELIMITER + "\n"
        parts = result.stdout.split(delim_line)
        if parts and parts[-1] == "":
            parts = parts[:-1]
        return result.returncode, parts, result.stderr

    def _plantuml_svg_path(self, code, line=None, trim=None):
        """plantumlの図のSVG（キャッシュ）のパスを返す。無ければ、ローカルのjava+plantuml.jarで作る。
        plugins.plantuml: falseなら、何も作らずNoneを返す。line: 失敗時の診断に付ける行。"""
        if not self.plantuml_enabled:
            if not self._plantuml_disabled_warned:
                _log_info(f"plugins.plantuml is disabled; leaving ```plantuml fences as plain code (first seen in {self.current_file}).")
                self._plantuml_disabled_warned = True
            return None

        effective_trim = self._resolve_trim(trim)
        # トリミング（#315）が有効なときだけ":trim1"を足す（既定のキャッシュキーは変えない。
        # prefetch_plantuml_diagrams()の事前描画フェーズは、常にtrim無しのキーで書くため、
        # trim有効時はここで作り直す。バッチ起動の高速化（#307）が効かなくなるだけで、
        # 正しさには影響しない）。
        # `!include`したファイルの中身も、キーに含める（#622）。そのファイルを直すと、図を描き直す。
        origin_dir = self.current_dir or self.base_dir
        includes = self._plantuml_includes(code, origin_dir, line)
        version = PLANTUML_JAR_SHA256 + (":trim1" if effective_trim else "") + plantuml_include.cache_suffix(includes, origin_dir)
        svg_path, _ = self._diagram_cache_path("plantuml", version, code)

        if not os.path.exists(svg_path):
            _log_info(f"Rendering PlantUML diagram via local Java -> {os.path.basename(svg_path)}")
            java_bin, jar_path = self._ensure_plantuml_tools()
            try:
                result = self._run_plantuml_jar(java_bin, jar_path, code, include_dir=self._plantuml_include_dir(includes, origin_dir))
            except OSError as e:
                self._error_here(f"Failed to run PlantUML for {self.current_file}:\n{e}")
                # 隔離環境（venv/pipx）外での実行が原因の可能性が高い（#113、ファイルが
                # 存在するように見えてもサブプロセスから見えない既知の問題）ため優先して案内する。
                for diag in (_check_isolated_env(), _check_plantuml(self.plantuml_enabled, self.plantuml_auto_download)):
                    if diag.status != "OK":
                        _hint(f"[{diag.status}] {diag.name}: {diag.message}")
                sys.exit(1)
            if result.returncode != 0:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー
                self._diagram_error("PlantUML", result.stderr, line)
                sys.exit(1)
            svg = self._maybe_trim_svg(result.stdout, effective_trim, "PlantUML")
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached PlantUML diagram: {os.path.basename(svg_path)}")
        return svg_path

    def _plantuml_includes(self, code, origin_dir, line=None):
        """図のコードが`!include`で取り込む、ファイルの実パスを返す（#622）。取り込めないものがあれば
        （URL・絶対パス・原稿のフォルダの外・見つからない）、診断を出して終了する。
        HTML（Obunzu）では、取り込んだファイルも、変更の検知（dependencies）に加える。"""
        try:
            files = plantuml_include.collect_includes(code, origin_dir)
        except plantuml_include.IncludeError as e:
            self._diagram_error("PlantUML", str(e), line)
            sys.exit(1)
        dependencies = getattr(self, 'dependencies', None)
        if dependencies is not None:
            dependencies.update(files)
        return files

    @staticmethod
    def _plantuml_include_dir(includes, origin_dir):
        """plantuml.jarに渡す、ファイルの取り込みを許す場所。ファイルを取り込む図のときだけ、原稿のフォルダ。
        取り込まない図は、None（すべて拒否）にして、バッチ描画を、フォルダに分けずに済ませる。"""
        return os.path.realpath(origin_dir) if includes else None

    def _ensure_structurizr_tools(self):
        """Structurizr実行に必要なjava実行ファイル・structurizr-cli一式・plantuml.jarを遅延解決する
        （初回のみ）。Obunzuが配布物に同梱したもの（`TEXT_COMPOSITOR_JAVA_BIN`・
        `TEXT_COMPOSITOR_STRUCTURIZR_CLI_LIB`・`TEXT_COMPOSITOR_PLANTUML_JAR`。#290）があれば
        最優先で使う。Javaの自動取得はplugins.structurizr_auto_downloadで制御し、
        plugins.plantuml_auto_downloadとは独立させる（structurizrを使うプロジェクトが常にPlantUMLも
        有効とは限らないため）。plantuml.jar自体は、内部実装として常に要る（plugins.plantumlの値には
        左右されない、#212）。"""
        if self._structurizr_java_bin is None:
            java_bin = bundled_java_bin()
            if java_bin:
                _log_info(f"Using bundled Java for Structurizr rendering: {java_bin}")
            else:
                java_bin = find_system_java()
                if java_bin:
                    _log_info(f"Reusing system Java for Structurizr rendering: {java_bin}")
                elif self.structurizr_auto_download:
                    java_bin = ensure_temurin_jre()
                else:
                    _error("No local Java 11+ found; required to render Structurizr diagrams. "
                          "Install Java 11+, or set plugins.structurizr_auto_download: true "
                          "(downloads Eclipse Temurin JRE, approx. 50MB), or set plugins.structurizr: false.")
                    sys.exit(1)
            self._structurizr_java_bin = java_bin
        if self._structurizr_lib_dir is None:
            self._structurizr_lib_dir = bundled_structurizr_cli_lib() or ensure_structurizr_cli()
        if self._structurizr_plantuml_jar_path is None:
            self._structurizr_plantuml_jar_path = bundled_plantuml_jar() or ensure_plantuml_jar()
        return self._structurizr_java_bin, self._structurizr_lib_dir, self._structurizr_plantuml_jar_path

    def _render_structurizr(self, code, width=None, height=None, trim=None):
        """```structurizrブロック（C4モデルのDSL）を、ローカルのjava+structurizr-cli（公式、
        Apache-2.0）でPlantUMLへ書き出し、それを既存のPlantUML+Smetanaパイプラインでそのまま
        描画する（#212）。外部APIへの通信は行わない。新しい描画コードは持たず、DSL→PlantUML
        という変換だけを挟む。"""
        svg_path = self._structurizr_svg_path(code, trim=trim)
        if svg_path is None:
            return f"```structurizr\n{code}```\n\n"
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    def _structurizr_includes(self, code, origin_dir, line=None):
        """`!include`で取り込まれる`.dsl`ファイルの実パスを返す。取り込めなければ、診断を出して終了する。"""
        try:
            files = structurizr_include.collect_includes(code, origin_dir, structurizr_include.include_root(origin_dir, self.base_dir))
        except structurizr_include.IncludeError as e:
            self._diagram_error("Structurizr", str(e), line)
            sys.exit(1)
        dependencies = getattr(self, 'dependencies', None)
        if dependencies is not None:
            dependencies.update(files)   # HTML（Obunzu）では、取り込んだファイルを保存し直すと、自動で更新される
        return files

    def _structurizr_cache_code(self, code, origin_dir, line=None):
        """キャッシュのキーに使う文字列。`!include`したファイルの中身を含めるため、そのファイルを直すと、図を描き直す。"""
        files = self._structurizr_includes(code, origin_dir, line)
        return code + structurizr_include.cache_suffix(files, structurizr_include.include_root(origin_dir, self.base_dir))

    def _structurizr_dsl_to_plantuml(self, code, line=None, origin_dir=None):
        """Structurizrのワークスペース（DSL）を、structurizr-cliでPlantUMLソースへ書き出す
        （#212、#307で事前収集フェーズからも呼べるよう`_structurizr_svg_path`から切り出した）。

        structurizr-cliは、ワークスペースが定義するビューの数だけファイルを分けて書き出す仕様で、
        CLI引数で1つだけ選ぶ方法は無い（実機確認）。このツールは「1フェンス=1図」という他の図表と
        同じ原則を保つため、ビューは1つに限定し、0または2つ以上ならFail-fastでエラーにする
        （複数ビューを1つのモデルから使い回したい場合は、DSLの`!include`で共通モデルを別ファイルへ
        切り出し、フェンスごとに`views`ブロックだけ変えるよう案内する）。"""
        java_bin, lib_dir, _ = self._ensure_structurizr_tools()
        origin_dir = origin_dir or self.current_dir or self.base_dir
        includes = self._structurizr_includes(code, origin_dir, line)
        with tempfile.TemporaryDirectory(prefix="structurizr-") as tmp_dir:
            # `!include`は、原稿のフォルダ基準で探される。取り込むファイルを、プロジェクトと同じ構造でコピーする
            ws_dir = structurizr_include.stage(includes, origin_dir, structurizr_include.include_root(origin_dir, self.base_dir), tmp_dir)
            dsl_path = os.path.join(ws_dir, "workspace.dsl")
            with open(dsl_path, "w", encoding="utf-8") as f:
                f.write(code)
            out_dir = os.path.join(tmp_dir, "out")
            try:
                result = subprocess.run(
                    [java_bin, *_JAVA_UTF8_ENCODING_OPTS, "-cp", os.path.join(lib_dir, "*"),
                     "com.structurizr.cli.StructurizrCliApplication",
                     "export", "-workspace", dsl_path, "-format", "plantuml", "-output", out_dir],
                    capture_output=True, text=True, encoding="utf-8", timeout=60)
            except OSError as e:
                self._error_here(f"Failed to run structurizr-cli for {self.current_file}:\n{e}")
                for diag in (_check_isolated_env(), _check_structurizr(self.structurizr_enabled, self.structurizr_auto_download)):
                    if diag.status != "OK":
                        _hint(f"[{diag.status}] {diag.name}: {diag.message}")
                sys.exit(1)
            if result.returncode != 0:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー
                self._diagram_error("Structurizr", result.stderr or result.stdout, line)
                sys.exit(1)
            views = sorted(p for p in glob.glob(os.path.join(out_dir, "*.puml")) if not p.endswith("-key.puml"))
            if len(views) != 1:
                detail = (f"the workspace defines {len(views)} views, but exactly 1 is required per "
                          "```structurizr fence (one output image per fence). Split into separate "
                          "fences, one per view; share the model between them with the DSL's own "
                          "`!include` if needed.")
                self._diagram_error("Structurizr", detail, line)
                sys.exit(1)
            with open(views[0], "r", encoding="utf-8") as f:
                return f.read()

    def _structurizr_svg_path(self, code, line=None, trim=None):
        """Structurizrの図のSVG（キャッシュ）のパスを返す。無ければ、structurizr-cliでPlantUMLへ
        書き出し、それをローカルのjava+plantuml.jarで描画して作る。plugins.structurizr: falseなら、
        何も作らずNoneを返す。line: 失敗時の診断に付ける行。"""
        if not self.structurizr_enabled:
            if not self._structurizr_disabled_warned:
                _log_info(f"plugins.structurizr is disabled; leaving ```structurizr fences as plain code (first seen in {self.current_file}).")
                self._structurizr_disabled_warned = True
            return None

        effective_trim = self._resolve_trim(trim)
        # トリミング（#315）が有効なときだけ":trim1"を足す（既定のキャッシュキーは変えない。
        # prefetch_plantuml_diagrams()の事前描画フェーズは、常にtrim無しのキーで書くため、
        # trim有効時はここで作り直す。バッチ起動の高速化（#307）が効かなくなるだけで、
        # 正しさには影響しない）。
        version = f"{STRUCTURIZR_CLI_SHA256}:{PLANTUML_JAR_SHA256}" + (":trim1" if effective_trim else "")
        svg_path, _ = self._diagram_cache_path("structurizr", version, self._structurizr_cache_code(code, self.current_dir or self.base_dir, line))

        if not os.path.exists(svg_path):
            _log_info(f"Rendering Structurizr diagram via local Java -> {os.path.basename(svg_path)}")
            puml_code = self._structurizr_dsl_to_plantuml(code, line)
            java_bin, _, jar_path = self._ensure_structurizr_tools()
            try:
                result = self._run_plantuml_jar(java_bin, jar_path, puml_code)
            except OSError as e:
                self._error_here(f"Failed to run PlantUML for {self.current_file}:\n{e}")
                sys.exit(1)
            if result.returncode != 0:
                self._diagram_error("Structurizr", result.stderr, line)
                sys.exit(1)
            svg = self._maybe_trim_svg(result.stdout, effective_trim, "Structurizr")
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(svg)
        else:
            _log_verbose(f"Reusing cached Structurizr diagram: {os.path.basename(svg_path)}")
        return svg_path

    def prefetch_plantuml_diagrams(self, file_texts):
        """ビルド対象のMarkdown原稿（複数ファイル分）から```plantuml/```structurizrフェンスを
        事前に集め、未キャッシュの図をまとめて1回のJVM起動で描画する（#307）。図ごとに毎回
        JVMを起動する現状（1個あたり実測1.5〜1.8秒、Structurizrは2回起動で2.4〜3.1秒）に対し、
        1回のビルドに複数の図があっても、通常は起動を1回に減らせる。呼ばなくても、通常の描画経路
        （_plantuml_svg_path/_structurizr_svg_path）が個別に描画するため、この事前フェーズは
        「呼べれば速くなる最適化」であり省いても正しさは変わらない。

        file_texts: [(filepath, text), ...]。textはfront-matter除去・{{KEY}}置換より前の生原稿でよい
        （フェンスの中身自体はどちらの影響も受けないため。variablesがコード中に使われる稀なケースは、
        キャッシュキーが一致せずこの事前フェーズの効果が及ばないだけで、後続の通常描画経路が
        従来どおり個別に描画するので正しさは保たれる）。

        plugins.plantuml・plugins.structurizrの両方がfalseなら何もしない。1件でも構文エラーが
        あった場合、バッチ全体を捨てて1件ずつ個別に再実行し、既存の診断（ファイル・行・エラー内容）
        でFail-fastする（_run_plantuml_batchのdocstring参照。バッチの標準エラーだけでは
        どの図が失敗したか特定できないため）。"""
        if not self.plantuml_enabled and not self.structurizr_enabled:
            return

        # cache_path -> (plantumlソース, 診断用のファイル・行, ラベル)
        targets = {}
        for filepath, text in file_texts:
            for m in self._finditer_outside_fences(self.DIAGRAM_OR_IMAGE_RE, text):
                lang = m.group('lang')
                if lang not in ('plantuml', 'structurizr'):
                    continue
                # markdown-itのfenceトークンのcontentは末尾に改行を1つ持つが、この正規表現の
                # codeグループは直後の`\r?\n```にマッチが取られるため改行を含まない。通常の
                # 描画経路（renderer_tokens.py、t.content）と同じキャッシュキーになるよう補う
                # （補わないと、同じ図が事前スキャン用とレンダリング用で別キーになり二重に描画される）。
                code = m.group('code') + '\n'
                line = text.count('\n', 0, m.start()) + 1
                if lang == 'plantuml':
                    if not self.plantuml_enabled:
                        continue
                    # `!include`するファイルの中身も、キャッシュのキーに含める（通常の描画経路と同じキーにする）
                    self.current_file = filepath
                    origin_dir = os.path.dirname(os.path.abspath(filepath))
                    includes = self._plantuml_includes(code, origin_dir, line)
                    version = PLANTUML_JAR_SHA256 + plantuml_include.cache_suffix(includes, origin_dir)
                    cache_path, _ = self._diagram_cache_path("plantuml", version, code)
                    if os.path.exists(cache_path) or cache_path in targets:
                        continue
                    targets[cache_path] = (code, filepath, line, "PlantUML", self._plantuml_include_dir(includes, origin_dir))
                else:
                    if not self.structurizr_enabled:
                        continue
                    version = f"{STRUCTURIZR_CLI_SHA256}:{PLANTUML_JAR_SHA256}"
                    self.current_file = filepath
                    origin_dir = os.path.dirname(os.path.abspath(filepath))
                    cache_path, _ = self._diagram_cache_path("structurizr", version, self._structurizr_cache_code(code, origin_dir, line))
                    if os.path.exists(cache_path) or cache_path in targets:
                        continue
                    # DSL->PlantUML変換自体はバッチ化できない（structurizr-cliに常駐/バッチモードは無い、
                    # #307のissueコメント参照）。1図ごとに1回起動する点は変わらない。
                    self.current_file = filepath
                    puml_code = self._structurizr_dsl_to_plantuml(code, line, origin_dir)
                    targets[cache_path] = (puml_code, filepath, line, "Structurizr", None)

        if not targets:
            return

        if self.plantuml_enabled:
            java_bin, jar_path = self._ensure_plantuml_tools()
        else:
            java_bin, _, jar_path = self._ensure_structurizr_tools()

        # `include.path`は、JVM全体の設定で、複数のフォルダを並べると、同名のファイルを取り違える（#622）。
        # ファイルを取り込む図は、その原稿のフォルダごとに、バッチを分ける。取り込まない図（大半）は、
        # include_dirがNoneのまとまりに入り、これまでどおり、1回の起動で描く。
        groups = {}
        for cache_path, target in targets.items():
            groups.setdefault(target[4], []).append(cache_path)
        if len(groups) == 1:
            _log_info(f"Pre-rendering {len(targets)} PlantUML/Structurizr diagram(s) via a single Java process...")
        else:
            _log_info(f"Pre-rendering {len(targets)} PlantUML/Structurizr diagram(s) via {len(groups)} Java processes "
                      "(one per manuscript folder that includes files)...")
        for include_dir, cache_paths in groups.items():
            self._render_plantuml_group(java_bin, jar_path, include_dir, cache_paths, targets)

    def _render_plantuml_group(self, java_bin, jar_path, include_dir, cache_paths, targets):
        """include_dirが同じ図を、1回のJVM起動でまとめて描き、キャッシュへ書く（prefetch_plantuml_diagramsの一部）。"""
        codes = [targets[p][0] for p in cache_paths]
        try:
            returncode, parts, _stderr = self._run_plantuml_batch(java_bin, jar_path, codes, include_dir=include_dir)
        except OSError as e:
            self._error_here(f"Failed to run PlantUML for {self.current_file}:\n{e}")
            sys.exit(1)

        if returncode == 0 and len(parts) == len(cache_paths):
            for cache_path, svg in zip(cache_paths, parts):
                with open(cache_path, "w", encoding="utf-8") as f:
                    f.write(svg)
            return

        # バッチの一部（または全部）が失敗、あるいは出力の対応が取れなかった。安全側に倒し、
        # 1件ずつ個別に再実行して、失敗した図だけをFail-fastで報告する（成功分はキャッシュに書く）。
        for cache_path in cache_paths:
            code, filepath, line, label, _include_dir = targets[cache_path]
            self.current_file = filepath
            try:
                result = self._run_plantuml_jar(java_bin, jar_path, code, include_dir=include_dir)
            except OSError as e:
                self._error_here(f"Failed to run PlantUML for {self.current_file}:\n{e}")
                sys.exit(1)
            if result.returncode != 0:
                self._diagram_error(label, result.stderr, line)
                sys.exit(1)
            with open(cache_path, "w", encoding="utf-8") as f:
                f.write(result.stdout)

    def _ensure_d2_bin(self):
        """d2実行ファイルを遅延解決する（初回のみ）。Obunzuが配布物に同梱したもの
        （`TEXT_COMPOSITOR_D2_BIN`。#290）があれば最優先で使う。無ければシステムのdコマンドが
        あればそのまま再利用する（2章の最小限のダウンロード）。無い場合、plugins.d2_auto_download
        （既定true）ならD2公式CLIバイナリを自動取得し、falseならFail-fastでエラー終了する（#90）。"""
        if self._d2_bin is None:
            d2_bin = bundled_d2_bin()
            if d2_bin:
                _log_info(f"Using bundled D2 for d2 rendering: {d2_bin}")
            else:
                d2_bin = find_system_d2()
                if d2_bin:
                    _log_info(f"Reusing system D2 for d2 rendering: {d2_bin}")
                elif self.d2_auto_download:
                    d2_bin = ensure_d2_binary()
                else:
                    _error("No local D2 found; required to render d2 diagrams. "
                          "Install D2 (https://d2lang.com), or set plugins.d2_auto_download: true "
                          "(downloads the D2 CLI binary, approx. 13MB), or set plugins.d2: false.")
                    sys.exit(1)
            self._d2_bin = d2_bin
        return self._d2_bin

    def _sysml_model_files(self):
        """`inputs.sysml_model`のファイル群を、初回だけ読む（#670）。"""
        if self._sysml_model is None:
            if self.sysml_model is None:
                raise sysml_render.SysmlError('view="..." needs an external model: set inputs.sysml_model in the config.')
            self._sysml_model = sysml_render.model_files(self.sysml_model, self.base_dir)
            dependencies = getattr(self, "dependencies", None)
            if dependencies is not None:   # HTML（Obunzu）では、モデルを保存し直すと、表示が更新される
                dependencies.update(os.path.join(os.path.realpath(self.base_dir), name) for name in self._sysml_model)
        return self._sysml_model

    def _ensure_sysml_bin(self):
        """`sysml`の実行ファイルを、初回だけ解決する（#665）。PATHのものを使い、無ければ取得する。"""
        if self._sysml_bin is None:
            bundled = bundled_sysml_bin()
            sysml_bin = bundled or find_system_sysml()
            if sysml_bin:
                _log_info(f"{'Using bundled' if bundled else 'Reusing system'} sysml for SysML rendering: {sysml_bin}")
            elif self.sysml_auto_download:
                sysml_bin = ensure_sysml_binary()
            else:
                _error("No local sysml found; required to render SysML diagrams. Install OpenSysML "
                       "(https://github.com/Open-MBEE/OpenSysML), or set plugins.sysml_auto_download: true, "
                       "or set plugins.sysml: false.")
                sys.exit(1)
            self._sysml_bin = sysml_bin
        return self._sysml_bin

    def _render_d2(self, code, width=None, height=None, trim=None):
        """```d2```ブロックをローカルのD2公式CLIバイナリでSVG化し、Typstのimage呼び出しに変換する。
        外部APIへの通信は行わない（仕様書10章・11章、#90）。`d2 - -`で標準入力から読み、標準出力へ
        SVGを書く（D2公式のstdin/stdout規約。ステータスメッセージは標準エラーへ出るため混ざらない）。"""
        svg_path = self._d2_svg_path(code, trim=trim)
        if svg_path is None:
            return f"```d2\n{code}```\n\n"
        root_rel_path = escape_string_literal("/" + os.path.relpath(svg_path, self.typst_root).replace(os.sep, '/'))
        return self._render_sized_image(root_rel_path, width, height)

    # D2 CLIの`--pad`既定値（100px、上下左右）は、本文へ埋め込む小さな図には過大なため、
    # 小さな固定値へ縮める（#315）。実測: `A -> B`だけの図で258x434（既定）->74x250（pad8）。
    # D2自身が内容のバウンディングボックスを計算した上で外側に付け足す値のため、値を縮めても
    # 中身が見切れる心配はない（実機確認）。
    _D2_PAD = "8"

    def _d2_svg_path(self, code, line=None, trim=None):
        """d2の図のSVG（キャッシュ）のパスを返す。無ければ、ローカルのD2で作る。
        plugins.d2: falseなら、何も作らずNoneを返す。line: 失敗時の診断に付ける行。"""
        if not self.d2_enabled:
            if not self._d2_disabled_warned:
                _log_info(f"plugins.d2 is disabled; leaving ```d2 fences as plain code (first seen in {self.current_file}).")
                self._d2_disabled_warned = True
            return None

        effective_trim = self._resolve_trim(trim)
        # _D2_PADをキャッシュキーに含める。将来この値を変えたときに、古い（余白が違う）
        # キャッシュ済みSVGを再利用してしまわないようにするため。トリミング（#315）が有効な
        # ときだけ":trim1"を足す（既定のキャッシュキーは変えない）。
        version = f"{self._d2_version()}:pad{self._D2_PAD}" + (":trim1" if effective_trim else "")
        svg_path, _ = self._diagram_cache_path("d2", version, code)

        if not os.path.exists(svg_path):
            _log_info(f"Rendering d2 diagram via local D2 -> {os.path.basename(svg_path)}")
            d2_bin = self._ensure_d2_bin()
            try:
                result = subprocess.run(
                    [d2_bin, "--pad", self._D2_PAD, "-", "-"],
                    input=code, capture_output=True, text=True, encoding="utf-8", timeout=60)
            except OSError as e:
                self._error_here(f"Failed to run D2 for {self.current_file}:\n{e}")
                # 隔離環境（venv/pipx）外での実行が原因の可能性が高い（#113、ファイルが
                # 存在するように見えてもサブプロセスから見えない既知の問題）ため優先して案内する。
                for diag in (_check_isolated_env(), _check_d2(self.d2_enabled, self.d2_auto_download)):
                    if diag.status != "OK":
                        _hint(f"[{diag.status}] {diag.name}: {diag.message}")
                sys.exit(1)
            if result.returncode != 0:
                # 仕様9章のFail-fast方針: 描画失敗時はテキストへフォールバックせず即エラー
                self._diagram_error("d2", result.stderr, line)
                sys.exit(1)
            result_stdout = self._maybe_trim_svg(result.stdout, effective_trim, "d2")
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(result_stdout)
        else:
            _log_verbose(f"Reusing cached d2 diagram: {os.path.basename(svg_path)}")
        return svg_path
