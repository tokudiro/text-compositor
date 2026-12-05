"""SysML v2のモデルのビューを、OpenSysMLの`sysml`コマンドで、図のテキストにする（#665。構想は#656）。

ここでは、`sysml`の呼び出しだけを持つ。図のテキスト（今はD2）をSVGにするのは、呼び出し側（plugins/sysml.py）。
別の実装に差し替えられるように、呼び出しを薄くしてある。
"""
import json
import os
import re
import subprocess
import tempfile

# 出力形式。今はD2だけ。設定で切り替える段階で、増やす
FORM_D2 = "d2"

_TIMEOUT = 60
# 構文・意味の診断。`sysml`は、`error[...]`を出しても、終了コード0で続けることがある（#657）
_ERROR_RE = re.compile(r"\berror(\[[^\]]*\])?:|\berror\[")
_LINE_RE = re.compile(r"model\.sysml:(\d+):\d+")


class SysmlError(Exception):
    """図にできない。code_line: フェンスの中の行（分かる場合）。"""

    def __init__(self, message, code_line=None):
        super().__init__(message)
        self.code_line = code_line


def _run(sysml_bin, args, cwd):
    try:
        result = subprocess.run([sysml_bin, *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise SysmlError(f"Failed to run sysml: {e}") from e
    if result.returncode != 0 or _ERROR_RE.search(result.stderr):
        output = (result.stderr.strip() or result.stdout.strip() or f"sysml exited with {result.returncode}")
        found = _LINE_RE.search(output)
        raise SysmlError(output, int(found.group(1)) if found else None)
    return result.stdout


def binary_version(sysml_bin):
    """キャッシュのキーに入れる、`sysml -version`の出力。"""
    return _run(sysml_bin, ["-version"], None).strip()


def _single_view(listing):
    """`-list views -list-form json`の出力から、ただ1つのビューの名前を返す。"""
    try:
        items = json.loads(listing) if listing.strip() else []
        views = [item["name"] for item in items or [] if item.get("category", "view") == "view"]
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        raise SysmlError(f"Could not read the view list from sysml: {e}") from e
    if not views:
        raise SysmlError("The model declares no view. Add one, for example: "
                         "view internal { expose Pkg::part::**; render asInterconnectionDiagram; }")
    if len(views) > 1:
        raise SysmlError(f"A sysml fence draws exactly one view, but this model declares {len(views)}: {', '.join(views)}")
    return views[0]


def render_text(sysml_bin, files, form=FORM_D2):
    """モデル（{ファイル名: 中身}）の、ただ1つのビューを、`form`の図のテキストにする。

    モデルは「ファイルの集まり」として受け取る（外部ファイルを読む段階への備え）。一時フォルダへ書いて読ませる。
    `sysml`は、同じフォルダの別のモデルを、自動で読み込むことがあるため（#658）、原稿のフォルダは使わない。
    """
    with tempfile.TemporaryDirectory(prefix="tc-sysml-") as folder:
        for name, text in files.items():
            with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        names = sorted(files)
        view = _single_view(_run(sysml_bin, [*names, "-list", "views", "-list-form", "json"], folder))
        return _run(sysml_bin, [*names, "-render", view, "-render-form", form], folder)
