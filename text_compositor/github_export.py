"""SysMLの図を含む原稿を、GitHubで図が表示されるMarkdownに変換する（#704）。

GitHubは`mermaid`のフェンスは図にするが、`sysml`のフェンスは図にしない。そのため、原稿は変えずに、
`sysml`のフェンスだけを`mermaid`に置き換えた別のMarkdownを作る。本文と、ほかの図は、1文字も変えない。
"""
import os
import re

from markdown_it import MarkdownIt

from text_compositor import sysml_render
from text_compositor import i18n

FORM_MERMAID = "mermaid"
OUTPUT_SUFFIX = ".github.md"
MARKDOWN_EXTS = (".md", ".markdown")
SOURCE_EXTS = (*MARKDOWN_EXTS, ".sysml")

_LIST_MARKER_RE = re.compile(r"[^>\s]")


class ExportError(Exception):
    """変換できないフェンスがある。`problems`は、[(原稿の行, 理由)]。"""

    def __init__(self, problems):
        super().__init__("\n".join(message for _, message in problems))
        self.problems = problems


def default_output(path):
    return os.path.splitext(os.path.abspath(path))[0] + OUTPUT_SUFFIX


def _classic(mermaid):
    """Mermaidの既定の見た目は、枠に影が付き、版によっては枠の線が欠けて見える（#656）。`look: classic`にする。"""
    head = "---\nconfig:\n"
    if mermaid.startswith(head):
        return head + "  look: classic\n" + mermaid[len(head):]
    return "---\nconfig:\n  look: classic\n---\n" + mermaid


def _mermaid_block(mermaid):
    """`mermaid`のフェンスの行のリスト。中身にバッククォート3つがあれば、外側を長くする。"""
    body = _classic(mermaid.strip("\n")).split("\n")
    longest = max((len(run) for line in body for run in re.findall(r"`{3,}", line)), default=2)
    marker = "`" * (longest + 1)
    return [f"{marker}mermaid", *body, marker]


def _indented(block, opening_line, markup):
    """元のフェンスの字下げ・引用（`>`）・箇条書きの中に、そのまま収まるようにする。"""
    first = opening_line[:opening_line.index(markup)]
    rest = _LIST_MARKER_RE.sub(" ", first)   # 2行目以降は、箇条書きの記号を、空白にする
    lines = [first + block[0]]
    lines += [(rest + line).rstrip() for line in block[1:]]
    return lines


def convert_markdown(text, sysml_bin, model_files):
    """`sysml`のフェンスを`mermaid`に置き換える。(変換後の文字列, 置き換えた数)。

    model_files: `view="..."`のフェンスが使う、外部のモデルを返す関数（必要になったときだけ呼ぶ）。
    1つでも図にできなければ、`ExportError`（中途半端な出力を作らない）。
    """
    lines = text.split("\n")
    fences = [t for t in MarkdownIt("commonmark").parse(text)
              if t.type == "fence" and t.info.split()[:1] == ["sysml"]]
    problems = []
    replacements = []
    for token in fences:
        start, end = token.map
        attrs = token.info.strip()[len("sysml"):].strip()
        try:
            code = sysml_render.fence_code("sysml", token.content, attrs)
            view, direction = sysml_render.fence_options(code)
            if view is None:
                diagram = sysml_render.render_text(sysml_bin(), {"model.sysml": str(code)},
                                                   form=FORM_MERMAID, direction=direction)
            else:
                diagram = sysml_render.render_text(sysml_bin(), model_files(), form=FORM_MERMAID,
                                                   view=view, direction=direction)
        except sysml_render.SysmlError as e:
            # 外部のモデルの行は、原稿の行ではない
            inner = e.code_line if not attrs or "view" not in attrs else None
            problems.append((start + 1 + (inner or 0), str(e)))
            continue
        replacements.append((start, end, _indented(_mermaid_block(diagram), lines[start], token.markup)))
    if problems:
        raise ExportError(problems)
    for start, end, block in reversed(replacements):   # 後ろから置き換えると、前の行番号がずれない
        lines[start:end] = block
    return "\n".join(lines), len(replacements)


def convert_model(path, text, sysml_bin):
    """`.sysml`ファイルを、ビューごとの`mermaid`を並べたMarkdownにする。(文字列, 図の数)。"""
    name = os.path.basename(path)
    try:
        files = sysml_render.folder_files(path, text)
        views = sysml_render.list_views(sysml_bin(), files, name)
        if not views:
            raise ExportError([(1, i18n.t("export.no_view", name=name))])
        parts = [f"# {os.path.splitext(name)[0]}", ""]
        for view in views:
            diagram = sysml_render.render_text(sysml_bin(), files, form=FORM_MERMAID, view=view, entry=name)
            parts += [f"## {view}", "", *_mermaid_block(diagram), ""]
    except sysml_render.SysmlError as e:
        raise ExportError([(e.code_line or 1, str(e))]) from e
    return "\n".join(parts), len(views)
