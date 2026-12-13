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
# フェンスの属性（text-compositorの記法。SysMLの文には、足さない）: `{view="Pkg::name" direction=LR}`
_ATTR_RE = re.compile(r"""(?<![\w-])(view|direction|alt)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s{}"']+))""")
DIRECTIONS = ("TB", "LR", "RL", "BT")
_VIEW_WORD_RE = re.compile(r"\bview\b")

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


def _run(sysml_bin, args, cwd, source="model.sysml"):
    """source: 診断の行番号を拾うファイル名（フェンスは`model.sysml`、ファイルを直接描くときは、そのファイル名）。"""
    try:
        result = subprocess.run([sysml_bin, *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise SysmlError(f"Failed to run sysml: {e}") from e
    if result.returncode != 0 or _ERROR_RE.search(result.stderr):
        output = (result.stderr.strip() or result.stdout.strip() or f"sysml exited with {result.returncode}")
        found = re.search(rf"(?<![^\s/\\]){re.escape(source)}:(\d+):\d+", output)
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
    entry = None   # `.sysml`ファイルを直接描くとき（#700）の、そのファイル名。このとき、filesも持つ
    files = None
    pick = None    # フェンスのモデルが複数のビューを宣言するとき（#717）、このコードが描く1つのビューの名前
    group = None   # 同じ文書の`sysml`フェンスを積み上げた、1つのモデル（#718）。{ファイル名: 中身}。2つ以上あるときだけ持つ
    own = None     # groupの中の、このフェンス自身のファイル名。診断の行を、このフェンスの行にするために使う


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


# 文書の中の`sysml`フェンス。Markdownのパーサーを通す前の文字列から拾うため、字下げした（箇条書きの中の）フェンスは、
# 中身が一致せず拾えない。そのフェンスは、積み上げず、単独のモデルとして描く
_FENCE_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})[ \t]*sysml\b([^\n]*)\n(.*?)^[ \t]*\1[ \t]*$", re.MULTILINE | re.DOTALL)


def fence_groups(text):
    """文書の`sysml`フェンス（モデルを書いたもの）を、出てくる順に1つのモデルにまとめる（#718）。

    返すもの: {フェンスの中身（前後の空白なし）: ({ファイル名: 中身}, このフェンスのファイル名)}。
    積み上げるのは、`view=`の無い（外部のモデルを使わない）、空でないフェンスが2つ以上あるときだけ。
    1つなら空の辞書を返し、今までの動き（`model.sysml`1つ）のままにする。
    後ろのフェンスの宣言も、前のフェンスから見える。SysMLは、宣言の順に依存しないため。
    """
    fences = []
    for m in _FENCE_RE.finditer(text):
        code = m.group(3)
        if code.strip() and not getattr(fence_code("sysml", code, m.group(2)), "view", None):
            fences.append(code)
    if len(fences) < 2:
        return {}
    files = {f"fence-{i:03d}.sysml": code for i, code in enumerate(fences, 1)}   # 0埋めは、並べたとき順序が崩れないため
    result = {}
    for name, code in files.items():
        result.setdefault(code.strip(), (files, name))   # 同じ中身が2つあれば、先のものに寄せる
    return result


def grouped(code, group):
    """`group`（fence_groupsの1件）に属するフェンスとして、`code`に積み上げたモデルを持たせる。"""
    files, own = group
    result = FenceCode(code)
    result.direction = getattr(code, "direction", None)
    result.group = files
    result.own = own
    return result


def file_code(path, text, view=None, files=None):
    """`.sysml`ファイルの1つのビュー（#700）。`import`先は、同じフォルダの`.sysml`から`sysml`が読み込む。"""
    result = FenceCode(text)
    result.entry = os.path.basename(path)
    result.files = files if files is not None else folder_files(path, text)
    result.view = view
    return result


def view_codes(sysml_bin, code):
    """モデルをフェンスに書き、描くビューが複数あるとき、ビューごとの描画の入力を、宣言の順に返す（#717）。

    積み上げたモデルのフェンス（`code.group`。#718）は、そのフェンス自身のビューだけを返す。1つでも返す
    （ビューが1つでも、積み上げたモデル全体で描かせるため）。

    次の場合は、None（今までどおり、1つの図として描く）。
    - 外部のモデル（`view=`）、`.sysml`ファイル、すでに1つに決めたコード、中身が空
    - ビューが0個（積み上げていないときは、1個も）
    - モデルが読めない。ここでは報告しない。描画の側が、原稿の行つきの診断にするため、報告が1か所で済む
    """
    if getattr(code, "view", None) or getattr(code, "entry", None) or getattr(code, "pick", None) or not str(code).strip():
        return None
    group = getattr(code, "group", None)
    # `view`という語が2回出なければ、2つのビューは宣言できない。`sysml`を呼ぶ手間（約0.07秒）を、大半のフェンスで省く
    # 積み上げたフェンスは、1回でも出れば、呼ぶ
    if len(_VIEW_WORD_RE.findall(str(code))) < (1 if group else 2):
        return None
    try:
        if group:
            names = list_views(sysml_bin, group, code.own, together=True)
        else:
            names = list_views(sysml_bin, {"model.sysml": str(code)}, "model.sysml")
    except SysmlError:
        return None
    if len(names) < (1 if group else 2):
        return None
    result = []
    for name in names:
        each = FenceCode(code)
        each.direction = getattr(code, "direction", None)
        each.group = group
        each.own = getattr(code, "own", None)
        each.pick = name
        result.append(each)
    return result


def folder_files(path, text):
    """開いたファイルと、同じフォルダ（直下だけ）の`.sysml`を、{名前: 中身}にする。読めないファイルは、飛ばす
    （`import`していなければ関係がなく、していれば`sysml`が未解決として報告する）。"""
    folder = os.path.dirname(os.path.abspath(path))
    found = {os.path.basename(path): text}
    for name in sorted(os.listdir(folder)):
        other = os.path.join(folder, name)
        if name in found or not name.lower().endswith(".sysml") or not os.path.isfile(other):
            continue
        try:
            with open(other, encoding="utf-8-sig") as f:
                found[name] = f.read()
        except (OSError, UnicodeDecodeError):
            continue
    return found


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


def _write_model(folder, files):
    for name, text in files.items():
        path = os.path.join(folder, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)


def _argument(name):
    return f"./{name}" if name.startswith("-") else name


def list_views(sysml_bin, files, entry, together=False):
    """`entry`のファイルが宣言するビューの名前（書かれた順）。無ければ空。

    together: 積み上げたモデル（#718）。`files`のすべてを一緒に読み、`entry`のファイルのビューだけを返す。
    """
    with tempfile.TemporaryDirectory(prefix="tc-sysml-") as folder:
        _write_model(folder, files)
        names = [_argument(name) for name in sorted(files)] if together else [_argument(entry)]
        listing = _run(sysml_bin, [*names, "-list", "views", "-list-form", "json"], folder, source=entry)
    try:
        items = json.loads(listing) if listing.lstrip().startswith("[") else []
        views = [item for item in items if item.get("category", "view") == "view"]
        if together:
            views = [item for item in views if os.path.basename(item.get("file", "")) == entry]
        return [item["name"] for item in sorted(views, key=lambda item: item.get("line", 0))]
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        raise SysmlError(f"Could not read the view list from sysml: {e}") from e


def render_text(sysml_bin, files, form=FORM_D2, view=None, direction=None, entry=None, source=None):
    """モデル（{相対パス: 中身}）の、1つのビューを、`form`の図のテキストにする。viewがNoneなら、ただ1つのビュー。

    モデルは「ファイルの集まり」として受け取る（外部ファイルを読む段階への備え）。一時フォルダへ書いて読ませる。
    `sysml`は、同じフォルダの別のモデルを、自動で読み込むことがあるため（#658）、原稿のフォルダは使わない。
    """
    with tempfile.TemporaryDirectory(prefix="tc-sysml-") as folder:
        _write_model(folder, files)
        # entryがあれば、それだけを渡す。`import`先は、`sysml`が同じフォルダから読み込む
        names = [_argument(entry)] if entry else [_argument(name) for name in sorted(files)]
        source = entry or source or "model.sysml"   # sourceは、積み上げたモデル（#718）の、このフェンスのファイル名
        chosen = view if entry else _choose_view(
            _run(sysml_bin, [*names, "-list", "views", "-list-form", "json"], folder, source=source), view)
        options = ["-render-direction", direction] if direction else []
        return _run(sysml_bin, [*names, "-render", chosen, "-render-form", form, *options], folder, source=source)
