"""SysML v2のプラグイン（#665）。`sysml`でD2にして、D2でSVGにする。

ほかの登録簿の図種と違い、外部の実行ファイルを2つ使う。有効・無効や自動ダウンロードの設定、D2の解決は、
レンダラー（ctx）が持つものを使う。
"""
import subprocess

from text_compositor import sysml_render
from text_compositor.plugins.registry import OUTPUT_SVG, Backend, DiagramPlugin, RenderResult


class OpenSysmlBackend(Backend):
    name = "opensysml"
    outputs = (OUTPUT_SVG,)

    def version(self):
        # 実行ファイルの版は、ctxが要るため、context_versionで足す
        return f"{self.name}:{sysml_render.FORM_D2}"

    def context_version(self, ctx, code):
        version = f"{sysml_render.binary_version(ctx._ensure_sysml_bin())}:{ctx._d2_version()}:pad{ctx._D2_PAD}:{sysml_render.D2_FONT_SIZES}:{sysml_render.D2_LAYOUT_ARGS}"
        if getattr(code, "entry", None):   # `.sysml`ファイル（#700）。同じフォルダのモデルを直したら、描き直す
            return version + f":file={code.entry}:view={code.view}:{sysml_render.files_digest(code.files)}"
        view, direction = sysml_render.fence_options(code)
        version += f":view={view}:direction={direction}"   # 属性は、コードの文字列に含まれないため、ここで足す
        pick = getattr(code, "pick", None)   # 属性の無いフェンスは、FenceCodeでなく、素の文字列
        if pick:   # 複数のビューのうち、どれを描くか（#717）。同じモデルでも、ビューごとに別の図にする。無いときは、鍵を変えない
            version += f":pick={pick}"
        group = getattr(code, "group", None)
        if group:   # 積み上げたモデル（#718）。前後のフェンスを直したら、描き直す。1つのフェンスのときは、鍵を変えない
            version += f":group={sysml_render.files_digest(group)}:own={code.own}"
        if view is not None:   # 外部のモデルを直したら、描き直す
            version += ":" + sysml_render.files_digest(ctx._sysml_model_files())
        return version

    def render(self, code, ctx, output):
        entry = getattr(code, "entry", None)
        view, direction = (code.view, None) if entry else sysml_render.fence_options(code)
        if entry:
            diagram = sysml_render.render_text(ctx._ensure_sysml_bin(), code.files, view=view, entry=entry)
        elif view is None:
            group = getattr(code, "group", None)   # 積み上げたモデル（#718）は、全フェンスを渡し、診断の行は、このフェンスのファイルで拾う
            diagram = sysml_render.render_text(ctx._ensure_sysml_bin(), group or {"model.sysml": str(code)},
                                               view=getattr(code, "pick", None), direction=direction,
                                               source=getattr(code, "own", None), trace=getattr(code, "trace", None))
        else:
            try:
                diagram = sysml_render.render_text(ctx._ensure_sysml_bin(), ctx._sysml_model_files(),
                                                   view=view, direction=direction)
            except sysml_render.SysmlError as e:
                raise sysml_render.SysmlError(str(e)) from e   # 行は、外部ファイルの行のため、原稿の行にしない
        try:
            result = subprocess.run([ctx._ensure_d2_bin(), "--pad", ctx._D2_PAD, *sysml_render.D2_LAYOUT_ARGS, "-", "-"],
                                    input=sysml_render.enlarge_fonts(diagram),
                                    capture_output=True, text=True, encoding="utf-8", timeout=60)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise sysml_render.SysmlError(f"Failed to run D2: {e}") from e
        if result.returncode != 0:
            raise sysml_render.SysmlError(f"D2 failed to render the diagram from sysml:\n{result.stderr.strip()}")
        return RenderResult(output, svg=result.stdout)


PLUGIN = DiagramPlugin(
    name="sysml",
    langs=("sysml",),
    file_exts=(".sysml",),
    label="SysML",
    backends={OpenSysmlBackend.name: OpenSysmlBackend()},
    default_enabled=False,      # これまで、`sysml`フェンスをコードとして載せていた原稿の、見た目を変えない
)
