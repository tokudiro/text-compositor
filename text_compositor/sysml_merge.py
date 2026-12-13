"""複数のフェンスで宣言した、同じ名前の最上位パッケージを、1つにまとめる（#718）。

SysMLには、パッケージを分けて再宣言する仕組みが無い。OpenSysMLは、同じ名前を別々の宣言として扱い、
後の宣言から、前の宣言のメンバーを参照できない。文書の中で、文章をはさみながら、同じパッケージに書き足せるように、
`sysml`へ渡す前に、後のフェンスの本体を、最初のフェンスのパッケージの末尾に移す。

書き換えるのは、「同じ名前の最上位パッケージを、1つにまとめる」ことだけ。それ以外は、触らない。
読み取れない書き方（波かっこが合わないなど）のときは、何もしない。OpenSysMLのエラーが、そのまま出る。

まとめると、行が動く。診断とビューの持ち主を、元のフェンスの行に戻せるように、対応表（trace）も返す。
"""
import bisect
import re

_NAME = r"(?:[A-Za-z_]\w*|'(?:[^'\\]|\\.)*')"
# 最上位の`package 名前 {`。`package 名前;`（本体の無い形）は、まとめる対象にしない
_PACKAGE_RE = re.compile(rf"(?:standard\s+)?(?:library\s+)?package\s+({_NAME})\s*\{{")
_WORD_BEFORE_RE = re.compile(r"[\w']")


def top_packages(text):
    """最上位の`package 名前 { ... }`を、出てくる順に返す。[{"name", "start", "open", "close"}]（位置は、文字の番号）。

    コメント（`//`・`/* */`）と、文字列（`"…"`）・引用符つきの名前（`'…'`）の中の波かっこは、数えない。
    波かっこが合わないときは、None（読み取れない）。
    """
    found = []
    depth = 0
    i, n = 0, len(text)
    current = None
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            end = text.find("\n", i)
            i = n if end < 0 else end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                return None
            i = end + 2
        elif c in "\"'":
            j = i + 1
            while j < n and text[j] != c:
                j += 2 if text[j] == "\\" else 1
            if j >= n:
                return None
            i = j + 1
        elif c == "{":
            depth += 1
            i += 1
        elif c == "}":
            depth -= 1
            if depth < 0:
                return None
            if depth == 0 and current is not None:
                current["close"] = i
                found.append(current)
                current = None
            i += 1
        else:
            if depth == 0 and current is None and c in "pls" and not (i and _WORD_BEFORE_RE.match(text[i - 1])):
                m = _PACKAGE_RE.match(text, i)
                if m:
                    current = {"name": m.group(1), "start": i, "open": m.end() - 1}
                    depth = 1
                    i = m.end()
                    continue
            i += 1
    return None if depth != 0 else found


def _line_starts(text):
    return [0] + [m.end() for m in re.finditer("\n", text)]


def _line_of(starts, pos):
    return bisect.bisect_right(starts, pos)   # 1始まり


def merge_packages(files):
    """{ファイル名: 中身}（文書の順）の、同じ名前の最上位パッケージを、最初のファイルのものに、まとめる。

    返すもの: (まとめた後のファイル群, 対応表)。対応表は、{ファイル名: [(まとめた後の開始行, 終了行, 元のファイル名, 元の開始行)]}で、
    中身を足したファイルだけを持つ。ほかのファイルは、行が動かない（取り除いた本体は、同じ数の空行にする）。
    まとめるものが無い、または、読み取れないときは、(そのまま, None)。
    """
    parsed = {name: top_packages(text) for name, text in files.items()}
    if any(p is None for p in parsed.values()):
        return files, None
    # 名前ごとに、それを宣言するファイルと、そのファイルの最初のパッケージ
    owners = {}
    for name, packages in parsed.items():
        seen = set()
        for package in packages:
            if package["name"] not in seen:
                seen.add(package["name"])
                owners.setdefault(package["name"], []).append((name, package))
    merged = {package: places for package, places in owners.items() if len(places) > 1}
    if not merged:
        return files, None

    starts = {name: _line_starts(text) for name, text in files.items()}
    inserts = {}   # ファイル名 -> [(位置, [(本体, 元のファイル名, 元の行)])]
    removals = {}  # ファイル名 -> [(開始, 終了の次)]
    for package, places in merged.items():
        first_file, first = places[0]
        bodies = []
        for name, other in places[1:]:
            text = files[name]
            body_start = other["open"] + 1
            bodies.append((text[body_start:other["close"]], name, _line_of(starts[name], body_start)))
            removals.setdefault(name, []).append((other["start"], other["close"] + 1))
        inserts.setdefault(first_file, []).append((first["close"], bodies))

    result, trace = {}, {}
    for name, text in files.items():
        ops = [(pos, "insert", bodies) for pos, bodies in inserts.get(name, [])]
        ops += [(start, "remove", end) for start, end in removals.get(name, [])]
        if not ops:
            result[name] = text
            continue
        pieces = []   # (中身, 元のファイル名, 元の開始行)
        cursor = 0
        for pos, kind, arg in sorted(ops, key=lambda op: op[0]):
            if kind == "insert":
                pieces.append((text[cursor:pos] + "\n", name, _line_of(starts[name], cursor)))
                for body, source, line in arg:
                    pieces.append((body + "\n", source, line))
                cursor = pos   # 閉じる波かっこは、次の行の頭から
            else:
                pieces.append((text[cursor:pos], name, _line_of(starts[name], cursor)))
                pieces.append(("\n" * text.count("\n", pos, arg), name, _line_of(starts[name], pos)))   # 行数を保つ
                cursor = arg
        pieces.append((text[cursor:], name, _line_of(starts[name], cursor)))
        merged_text = "".join(piece[0] for piece in pieces)
        if not merged_text.strip():
            continue   # 本体を全部取り除いて、空になったファイルは、渡さない
        result[name] = merged_text
        if name in inserts:
            segments, line = [], 1
            for chunk, source, source_line in pieces:
                count = chunk.count("\n")
                segments.append((line, line + count, source, source_line))
                line += count
            trace[name] = segments
    return result, trace


def locate(trace, name, line):
    """まとめた後の、ファイル名と行を、元のフェンスのファイル名と行に戻す。対応表が無いファイルは、そのまま。"""
    segments = (trace or {}).get(name)
    if not segments:
        return name, line
    index = bisect.bisect_right([segment[0] for segment in segments], line) - 1
    start, _, source, source_line = segments[max(index, 0)]
    return source, source_line + (line - start)
