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
