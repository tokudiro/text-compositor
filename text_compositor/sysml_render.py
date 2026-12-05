"""SysML v2のモデルのビューを、OpenSysMLの`sysml`コマンドで、図のテキストにする（#665。構想は#656）。

ここでは、`sysml`の呼び出しだけを持つ。図のテキスト（今はD2）をSVGにするのは、呼び出し側（plugins/sysml.py）。
別の実装に差し替えられるように、呼び出しを薄くしてある。
"""
import hashlib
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
# フェンスの属性（text-compositorの記法。SysMLの文には、足さない）: `{view="Pkg::name" direction=LR}`
_ATTR_RE = re.compile(r"""(?<![\w-])(view|direction|alt)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s{}"']+))""")
DIRECTIONS = ("TB", "LR", "RL", "BT")

# 図を本文の幅に縮めても読めるように、`sysml`の出すD2（部品名14pt・ポート名10pt）を整える（#674）。
# 文字を大きくし、部品の間隔を詰める。配置エンジンは既定（dagre）のまま（ELKは、状態遷移図の順が崩れた）。
D2_LAYOUT_ARGS = ("--dagre-nodesep", "20", "--dagre-edgesep", "10")
D2_FONT_SIZES = {"usage": 22, "definition": 22, "pin": 20, "connection": 18, "edge": 18}
_CLASS_FONT_RE = re.compile(r"^(  (\w+): \{.*?font-size: )\d+", re.MULTILINE)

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


def enlarge_fonts(diagram):
    """D2の`classes`の文字の大きさを、読める大きさにする。知らないクラスは、そのままにする。"""
    return _CLASS_FONT_RE.sub(
        lambda m: m.group(1) + str(D2_FONT_SIZES[m.group(2)]) if m.group(2) in D2_FONT_SIZES else m.group(0), diagram)


def binary_version(sysml_bin):
    """キャッシュのキーに入れる、`sysml -version`の出力。"""
    return _run(sysml_bin, ["-version"], None).strip()


class FenceCode(str):
    """フェンスの中身に、属性の`view`・`direction`を持たせたもの。

    図のコードは、PDF・HTML・layersの各経路を、文字列として渡る。経路ごとに引数を足さないための型。
    """
    view = None
    direction = None


def fence_code(lang, code, attrs):
    """`sysml`フェンスなら、属性を持たせた中身を返す。ほかの言語は、そのまま。"""
    if lang != "sysml" or not attrs:
        return code
    found = {}
    for name, double, single, bare in _ATTR_RE.findall(attrs):
        found.setdefault(name, double or single or bare)   # altの値の中は、先にaltが取るので、拾わない
    result = FenceCode(code)
    result.view = found.get("view")
    result.direction = found.get("direction")
    return result


def fence_options(code):
    """フェンスの(ビュー名, 向き)。viewがあれば外部のモデルを描くので、中身は空でなければならない。"""
    view = getattr(code, "view", None)
    direction = getattr(code, "direction", None)
    if direction is not None:
        if direction.upper() not in DIRECTIONS:
            raise SysmlError(f"Unknown direction={direction}; use one of {', '.join(DIRECTIONS)}.")
        direction = direction.upper()
    if view is not None and code.strip():
        raise SysmlError("A sysml fence with view= draws the external model, so it must be empty.")
    if view is None and not code.strip():
        raise SysmlError('Empty sysml fence: write a model, or select a view with {view="Package::view"}.')
    return view, direction


def model_files(setting, project_dir):
    """`inputs.sysml_model`（パス、またはパスの一覧。ファイルかフォルダ）を、{プロジェクトからの相対パス: 中身}にする。

    プロジェクトの外は読まない（リンクをたどった先で判定する）。順は、相対パスの順に固定する。
    """
    entries = [setting] if isinstance(setting, str) else setting
    if not entries or not isinstance(entries, list) or not all(isinstance(e, str) and e for e in entries):
        raise SysmlError("inputs.sysml_model must be a path or a list of paths (.sysml files or folders).")
    root = os.path.realpath(project_dir)

    def inside(path, shown):
        real = os.path.realpath(path)
        try:
            contained = os.path.commonpath([root, real]) == root
        except ValueError:   # Windowsの別のドライブ
            contained = False
        if not contained:
            raise SysmlError(f"inputs.sysml_model: {shown} is outside the project folder.")
        return real

    found = {}
    for entry in entries:
        path = inside(os.path.join(root, entry), entry)
        if os.path.isdir(path):
            paths = [os.path.join(folder, name) for folder, _dirs, names in os.walk(path)
                     for name in names if name.endswith(".sysml")]
            if not paths:
                raise SysmlError(f"inputs.sysml_model: no .sysml file in {entry}.")
        elif os.path.isfile(path) and path.endswith(".sysml"):
            paths = [path]
        else:
            raise SysmlError(f"inputs.sysml_model: {entry} is not a .sysml file or a folder.")
        for each in paths:
            real = inside(each, os.path.relpath(each, root))
            try:
                with open(real, encoding="utf-8-sig") as f:
                    found[os.path.relpath(real, root).replace(os.sep, "/")] = f.read()
            except (OSError, UnicodeDecodeError) as e:
                raise SysmlError(f"inputs.sysml_model: could not read {entry}: {e}") from e
    return dict(sorted(found.items()))


def files_digest(files):
    """キャッシュのキーに入れる、モデルのファイル群のハッシュ。"""
    h = hashlib.sha256()
    for name, text in sorted(files.items()):
        h.update(f"{name}\0{text}\0".encode("utf-8"))
    return h.hexdigest()[:16]


def _choose_view(listing, wanted=None):
    """`-list views -list-form json`の出力から、描くビューの名前を返す。指定がなければ、ただ1つのビュー。"""
    try:
        items = json.loads(listing) if listing.strip() else []
        views = [item["name"] for item in items or [] if item.get("category", "view") == "view"]
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        raise SysmlError(f"Could not read the view list from sysml: {e}") from e
    if wanted is not None:
        if wanted not in views:
            raise SysmlError(f"The model has no view named {wanted}. Views: {', '.join(views) or '(none)'}")
        return wanted
    if not views:
        raise SysmlError("The model declares no view. Add one, for example: "
                         "view internal { expose Pkg::part::**; render asInterconnectionDiagram; }")
    if len(views) > 1:
        raise SysmlError(f"A sysml fence draws exactly one view, but this model declares {len(views)}: {', '.join(views)}")
    return views[0]


def render_text(sysml_bin, files, form=FORM_D2, view=None, direction=None):
    """モデル（{相対パス: 中身}）の、1つのビューを、`form`の図のテキストにする。viewがNoneなら、ただ1つのビュー。

    モデルは「ファイルの集まり」として受け取る（外部ファイルを読む段階への備え）。一時フォルダへ書いて読ませる。
    `sysml`は、同じフォルダの別のモデルを、自動で読み込むことがあるため（#658）、原稿のフォルダは使わない。
    """
    with tempfile.TemporaryDirectory(prefix="tc-sysml-") as folder:
        for name, text in files.items():
            path = os.path.join(folder, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        names = [f"./{name}" if name.startswith("-") else name for name in sorted(files)]
        chosen = _choose_view(_run(sysml_bin, [*names, "-list", "views", "-list-form", "json"], folder), view)
        options = ["-render-direction", direction] if direction else []
        return _run(sysml_bin, [*names, "-render", chosen, "-render-form", form, *options], folder)
