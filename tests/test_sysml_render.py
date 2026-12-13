"""SysML v2の図（#665）。`sysml`の呼び出しは偽物に差し替え、引数と診断の扱いを確かめる。"""
import re
import subprocess
from pathlib import Path

import pytest

from text_compositor import sysml_render
from text_compositor.plugins import registry

ONE_VIEW = '[{"category": "view", "name": "P::internal", "kind": "interconnection"}]'


def _fake(monkeypatch, listing=ONE_VIEW, render_code=0, render_err=""):
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        if "-list" in cmd:
            return subprocess.CompletedProcess(cmd, 0, listing, "")
        return subprocess.CompletedProcess(cmd, render_code, "a -> b\n", render_err)

    monkeypatch.setattr(sysml_render.subprocess, "run", run)
    return calls


def test_renders_the_only_view_as_d2(monkeypatch):
    calls = _fake(monkeypatch)
    assert sysml_render.render_text("sysml", {"model.sysml": "package P {}"}) == "a -> b\n"
    assert calls[1][-4:] == ["-render", "P::internal", "-render-form", "d2"]


@pytest.mark.parametrize("listing, message", [
    ("", "no view"),
    ("[]", "no view"),
    ('[{"category":"view","name":"a"},{"category":"view","name":"b"}]', "exactly one view"),
    ("not json", "view list"),
])
def test_needs_exactly_one_view(monkeypatch, listing, message):
    _fake(monkeypatch, listing=listing)
    with pytest.raises(sysml_render.SysmlError, match=message):
        sysml_render.render_text("sysml", {"model.sysml": ""})


@pytest.mark.parametrize("code", [0, 2])
def test_error_diagnostic_stops_even_with_exit_code_zero(monkeypatch, code):
    _fake(monkeypatch, render_code=code, render_err="model.sysml:3:14: error[syntax]: bad\n")
    with pytest.raises(sysml_render.SysmlError) as caught:
        sysml_render.render_text("sysml", {"model.sysml": ""})
    assert caught.value.code_line == 3


def test_notes_do_not_stop(monkeypatch):
    _fake(monkeypatch, render_err="note: not represented\n")
    assert sysml_render.render_text("sysml", {"model.sysml": ""})


def test_registered_and_disabled_by_default():
    plugin = registry.by_lang("sysml")
    assert plugin is not None and plugin.default_enabled is False


def test_fence_attributes():
    def options(code, attrs):
        return sysml_render.fence_options(sysml_render.fence_code("sysml", code, attrs))

    assert options("", '{view="Views::overview"}') == ("Views::overview", None)
    assert options("", "{view=\"P::'my view'\" direction=lr width=50%}") == ("P::'my view'", "LR")
    assert options("package P {}", '{direction=TB alt="view=x"}') == (None, "TB")
    assert options("package P {}", "") == (None, None)
    assert type(sysml_render.fence_code("d2", "a", "{view=x}")) is str
    for code, attrs, message in (("package P {}", "{view=a}", "must be empty"), ("p", "{direction=UP}", "Unknown"),
                                 ("", "", "Empty sysml fence")):
        with pytest.raises(sysml_render.SysmlError, match=message):
            options(code, attrs)


def test_empty_fence_is_found_in_layout_blocks():
    from text_compositor.renderer_layout import LayoutMixin
    text = '```sysml {view="a"}\n```\n\ntext\n\n```d2\nx -> y\n```\n'
    found = [(m.group("lang"), m.group("code")) for m in LayoutMixin.DIAGRAM_OR_IMAGE_RE.finditer(text)]
    assert found == [("sysml", ""), ("d2", "x -> y")]


def test_direction_is_passed_to_sysml(monkeypatch):
    calls = _fake(monkeypatch)
    sysml_render.render_text("sysml", {"model.sysml": ""}, direction="LR")
    assert calls[1][-2:] == ["-render-direction", "LR"]


def test_selects_a_view_by_name(monkeypatch):
    listing = '[{"category":"view","name":"a"},{"category":"view","name":"b"}]'
    calls = _fake(monkeypatch, listing=listing)
    sysml_render.render_text("sysml", {"core.sysml": "", "sub/v.sysml": ""}, view="b")
    assert calls[1][1:] == ["core.sysml", "sub/v.sysml", "-render", "b", "-render-form", "d2"]
    with pytest.raises(sysml_render.SysmlError, match="no view named c"):
        sysml_render.render_text("sysml", {"core.sysml": ""}, view="c")


def test_model_files_are_sorted_and_confined_to_the_project(tmp_path):
    project = tmp_path / "project"
    (project / "model" / "sub").mkdir(parents=True)
    (project / "model" / "b.sysml").write_text("b", encoding="utf-8")
    (project / "model" / "sub" / "a.sysml").write_text("a", encoding="utf-8")
    (project / "model" / "note.txt").write_text("x", encoding="utf-8")
    (tmp_path / "out.sysml").write_text("secret", encoding="utf-8")
    files = sysml_render.model_files("model", str(project))
    assert list(files) == ["model/b.sysml", "model/sub/a.sysml"]
    for bad in ("../out.sysml", str(tmp_path / "out.sysml")):
        with pytest.raises(sysml_render.SysmlError, match="outside"):
            sysml_render.model_files([bad], str(project))
    with pytest.raises(sysml_render.SysmlError, match="not a .sysml"):
        sysml_render.model_files("missing.sysml", str(project))
    assert sysml_render.files_digest(files) != sysml_render.files_digest({**files, "model/b.sysml": "c"})


def test_sample_fences_name_views_that_the_sample_models_declare():
    """CIは実物の`sysml`を動かさないため、サンプルのフェンスとモデルの、ビュー名の食い違いだけでも調べる。"""
    root = Path(__file__).resolve().parents[1] / "sample"
    for sample in ("sysml-v2-shared", "arc42-pot-sysml"):
        text = "".join(p.read_text(encoding="utf-8") for p in sorted((root / sample / "model").glob("*.sysml")))
        names = re.findall(r"\bview (\w+)", text)
        used = [v for md in (root / sample).glob("*.md") for v in re.findall(r'view="\w+::(\w+)"', md.read_text(encoding="utf-8"))]
        assert used and set(used) <= set(names), (sample, used, names)


def test_fonts_are_enlarged_only_in_known_classes():
    diagram = ('classes: {\n  usage: { style: { fill: white; font-size: 14; border-radius: 8 } }\n'
               '  pin: { style: { font-size: 10 } }\n  other: { style: { font-size: 9 } }\n}\n'
               'n0: "font-size: 14" { class: usage }\n')
    result = sysml_render.enlarge_fonts(diagram)
    assert "font-size: 22; border-radius" in result and "pin: { style: { font-size: 20 }" in result
    assert "other: { style: { font-size: 9 }" in result and 'n0: "font-size: 14"' in result


# --- フェンスのモデルが、ビューを2つ以上宣言するとき（#717） ---

# `line`の順が、宣言の順。一覧の並びが違っても、この順で描く
TWO_VIEWS = ('[{"category": "view", "name": "P::second", "line": 9}, '
             '{"category": "view", "name": "P::first", "line": 3}]')
TWO_VIEWS_MODEL = "package P { view first {} view second {} }"


def test_several_views_in_a_fence_are_split_in_declaration_order(monkeypatch):
    _fake(monkeypatch, listing=TWO_VIEWS)
    code = sysml_render.fence_code("sysml", TWO_VIEWS_MODEL, "{direction=lr}")
    each = sysml_render.view_codes("sysml", code)
    assert [c.pick for c in each] == ["P::first", "P::second"]
    assert all(str(c) == TWO_VIEWS_MODEL and c.direction == code.direction and c.view is None for c in each)


def test_a_fence_without_attributes_is_a_plain_string(monkeypatch):
    # 属性の無いフェンスは、FenceCodeでなく、素の文字列で渡る
    _fake(monkeypatch, listing=TWO_VIEWS)
    assert [c.pick for c in sysml_render.view_codes("sysml", TWO_VIEWS_MODEL)] == ["P::first", "P::second"]


@pytest.mark.parametrize("listing", [
    '[{"category": "view", "name": "P::only", "line": 1}]',   # 1つなら、今までどおり
    "[]",                                                      # 0個は、描画の側が「ビューが無い」と報告する
    "not json",                                                # 読めないモデルは、描画の側が、原稿の行つきで報告する
])
def test_one_view_none_or_unreadable_model_is_not_split(monkeypatch, listing):
    _fake(monkeypatch, listing=listing)
    assert sysml_render.view_codes("sysml", TWO_VIEWS_MODEL) is None


def test_other_codes_are_not_split(monkeypatch):
    calls = _fake(monkeypatch, listing=TWO_VIEWS)
    external = sysml_render.fence_code("sysml", "", '{view="P::first"}')
    picked = sysml_render.view_codes("sysml", TWO_VIEWS_MODEL)[0]
    on_file = sysml_render.file_code("/tmp/m.sysml", TWO_VIEWS_MODEL, files={"m.sysml": TWO_VIEWS_MODEL})
    calls.clear()   # `picked`を作るために、1回呼んでいる
    for code in (external, picked, on_file, "", "  \n"):
        assert sysml_render.view_codes("sysml", code) is None
    assert calls == []   # どれも、`sysml`を呼ばずに決まる


def test_the_sysml_call_is_skipped_unless_the_word_view_appears_twice(monkeypatch):
    calls = _fake(monkeypatch, listing=TWO_VIEWS)
    assert sysml_render.view_codes("sysml", "package P { view only {} }") is None
    assert sysml_render.view_codes("sysml", "package P { private import Views::*; }") is None
    assert calls == []


def test_one_view_of_several_is_rendered_by_name(monkeypatch):
    calls = _fake(monkeypatch, listing=TWO_VIEWS)
    sysml_render.render_text("sysml", {"model.sysml": TWO_VIEWS_MODEL}, view="P::second", direction="LR")
    assert calls[-1][-6:] == ["-render", "P::second", "-render-form", "d2", "-render-direction", "LR"]
    with pytest.raises(sysml_render.SysmlError, match="no view named"):
        sysml_render.render_text("sysml", {"model.sysml": TWO_VIEWS_MODEL}, view="P::missing")


class _Ctx:
    _D2_PAD = "8"

    def _ensure_sysml_bin(self):
        return "sysml"

    def _d2_version(self):
        return "d2"


def test_the_picked_view_is_part_of_the_cache_key(monkeypatch):
    from text_compositor.plugins.sysml import OpenSysmlBackend
    monkeypatch.setattr(sysml_render, "binary_version", lambda _: "v")
    key = lambda code: OpenSysmlBackend().context_version(_Ctx(), code)   # noqa: E731
    first, second = _fake_views(monkeypatch)
    assert key(first) != key(second)
    assert key(TWO_VIEWS_MODEL) == key(sysml_render.FenceCode(TWO_VIEWS_MODEL))   # 選ばないときは、これまでの鍵のまま
    assert ":pick=" not in key(TWO_VIEWS_MODEL)


def _fake_views(monkeypatch):
    _fake(monkeypatch, listing=TWO_VIEWS)
    return sysml_render.view_codes("sysml", TWO_VIEWS_MODEL)


class _Renderer:
    """`_sysml_split_views`だけを確かめるための、最小のレンダラー。"""
    from text_compositor.renderer_diagrams import DiagramMixin as _Mixin
    sysml_enabled = True
    _sysml_split_views = _Mixin._sysml_split_views

    def _ensure_sysml_bin(self):
        return "sysml"


def test_the_renderer_asks_sysml_once_per_model(monkeypatch):
    calls = _fake(monkeypatch, listing=TWO_VIEWS)
    renderer = _Renderer()
    assert len(renderer._sysml_split_views("sysml", TWO_VIEWS_MODEL)) == 2
    assert len(renderer._sysml_split_views("sysml", TWO_VIEWS_MODEL)) == 2
    assert len(calls) == 1


def test_the_renderer_leaves_other_languages_and_disabled_plugins_alone(monkeypatch):
    calls = _fake(monkeypatch, listing=TWO_VIEWS)
    renderer = _Renderer()
    assert renderer._sysml_split_views("d2", TWO_VIEWS_MODEL) is None
    renderer.sysml_enabled = False
    assert renderer._sysml_split_views("sysml", TWO_VIEWS_MODEL) is None
    assert calls == []


# --- 同じ文書の`sysml`フェンスを積み上げる（#718） ---

DOC_TWO_FENCES = """# 題

```sysml
package A { view one {} }
```

文章。

```sysml {direction=LR}
package B { view two {} }
```
"""


def test_fences_of_a_document_are_stacked_in_order():
    groups = sysml_render.fence_groups(DOC_TWO_FENCES)
    files, own = groups["package A { view one {} }"]
    assert list(files) == ["fence-001.sysml", "fence-002.sysml"]
    assert own == "fence-001.sysml"
    assert groups["package B { view two {} }"][1] == "fence-002.sysml"


@pytest.mark.parametrize("text", [
    "```sysml\npackage A {}\n```\n",                                   # 1つだけ: 今までどおり
    "```sysml\npackage A {}\n```\n```sysml {view=\"X::y\"}\n```\n",    # 外部モデルのフェンスは、数えない
    "```sysml\npackage A {}\n```\n```sysml\n\n```\n",                  # 空のフェンスは、数えない
    "```d2\na -> b\n```\n```mermaid\nflowchart LR\n```\n",             # 別の言語
])
def test_a_single_model_fence_is_not_stacked(text):
    assert sysml_render.fence_groups(text) == {}


def test_a_stacked_fence_returns_its_own_views_even_if_there_is_one(monkeypatch):
    listing = ('[{"category": "view", "name": "A::one", "file": "fence-001.sysml", "line": 1}, '
               '{"category": "view", "name": "B::two", "file": "./fence-002.sysml", "line": 1}]')
    calls = _fake(monkeypatch, listing=listing)
    groups = sysml_render.fence_groups(DOC_TWO_FENCES)
    second = sysml_render.grouped("package B { view two {} }", groups["package B { view two {} }"])
    codes = sysml_render.view_codes("sysml", second)
    assert [c.pick for c in codes] == ["B::two"]
    assert codes[0].own == "fence-002.sysml" and list(codes[0].group) == ["fence-001.sysml", "fence-002.sysml"]
    assert "fence-001.sysml" in calls[-1] and "fence-002.sysml" in calls[-1]   # 全フェンスを一緒に読む


def test_a_stacked_fence_without_a_view_is_not_split(monkeypatch):
    calls = _fake(monkeypatch)
    code = sysml_render.grouped("package A { part def X; }", ({"fence-001.sysml": "x", "fence-002.sysml": "y"}, "fence-001.sysml"))
    assert sysml_render.view_codes("sysml", code) is None
    assert calls == []   # `view`の語が無ければ、`sysml`を呼ばない


def test_a_stacked_view_is_rendered_from_all_fences_with_its_own_file_for_diagnostics(monkeypatch):
    calls = _fake(monkeypatch, listing='[{"category": "view", "name": "B::two"}]')
    files = {"fence-001.sysml": "x", "fence-002.sysml": "y"}
    sysml_render.render_text("sysml", files, view="B::two", source="fence-002.sysml")
    assert "fence-001.sysml" in calls[-1] and "fence-002.sysml" in calls[-1]
    _fake(monkeypatch, listing='[{"category": "view", "name": "B::two"}]', render_code=1,
          render_err="fence-002.sysml:3:5: error[unresolved]: x")
    with pytest.raises(sysml_render.SysmlError) as e:
        sysml_render.render_text("sysml", files, view="B::two", source="fence-002.sysml")
    assert e.value.code_line == 3   # 他のフェンスの行は、このフェンスの行にしない


def test_a_stacked_fence_changes_the_cache_key_when_another_fence_changes(monkeypatch):
    from text_compositor.plugins.sysml import OpenSysmlBackend
    monkeypatch.setattr(sysml_render, "binary_version", lambda _: "v")
    key = lambda files: OpenSysmlBackend().context_version(   # noqa: E731
        _Ctx(), sysml_render.grouped("package B {}", (files, "fence-002.sysml")))
    assert key({"fence-001.sysml": "a", "fence-002.sysml": "b"}) != key({"fence-001.sysml": "A", "fence-002.sysml": "b"})
    assert ":group=" not in OpenSysmlBackend().context_version(_Ctx(), "package B {}")   # 積み上げないときは、鍵を変えない


def test_the_renderer_stacks_the_fences_of_the_current_document(monkeypatch):
    listing = '[{"category": "view", "name": "B::two", "file": "fence-002.sysml", "line": 1}]'
    _fake(monkeypatch, listing=listing)
    renderer = _Renderer()
    renderer._sysml_set_groups = _Renderer._Mixin._sysml_set_groups.__get__(renderer)
    renderer._sysml_set_groups(DOC_TWO_FENCES)
    codes = renderer._sysml_split_views("sysml", "package B { view two {} }\n")   # トークンの中身は、末尾に改行がある
    assert [c.pick for c in codes] == ["B::two"]
    renderer._sysml_set_groups("```sysml\npackage B { view two {} }\n```\n")   # 次の文書は、1つだけ
    assert renderer._sysml_split_views("sysml", "package B { view two {} }") is None
