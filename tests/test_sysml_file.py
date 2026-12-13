"""`.sysml`ファイルを直接開く（#700）。`sysml`・`d2`の実行は、差し替える。"""
import os

import pytest

from text_compositor import sysml_render
from text_compositor.html_output import HtmlRenderer


def test_folder_files_reads_only_sysml_files_next_to_the_model(tmp_path):
    (tmp_path / "car.sysml").write_text("on disk", encoding="utf-8")
    (tmp_path / "lib.sysml").write_text("package Lib {}", encoding="utf-8")
    (tmp_path / "note.md").write_text("x", encoding="utf-8")
    (tmp_path / "binary.sysml").write_bytes(b"\xff\xfe\x00")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.sysml").write_text("y", encoding="utf-8")
    files = sysml_render.folder_files(str(tmp_path / "car.sysml"), "opened")
    assert files == {"car.sysml": "opened", "lib.sysml": "package Lib {}"}


def test_list_views_returns_views_in_the_written_order(monkeypatch):
    listing = '[{"category":"view","name":"P::b","line":9},{"category":"view","name":"P::a","line":3}]'
    calls = []

    def run(binary, args, cwd, source="model.sysml"):
        calls.append((args, source, sorted(os.listdir(cwd))))
        return listing

    monkeypatch.setattr(sysml_render, "_run", run)
    assert sysml_render.list_views("sysml", {"car.sysml": "", "lib.sysml": ""}, "car.sysml") == ["P::a", "P::b"]
    # 渡すのは開いたファイルだけ。`import`先は、`sysml`が同じフォルダから読む
    assert calls == [(["car.sysml", "-list", "views", "-list-form", "json"], "car.sysml", ["car.sysml", "lib.sysml"])]


def test_a_model_without_views_lists_nothing(monkeypatch):
    monkeypatch.setattr(sysml_render, "_run", lambda *a, **k: "")
    assert sysml_render.list_views("sysml", {"a.sysml": ""}, "a.sysml") == []


def test_error_lines_are_taken_from_the_opened_file(monkeypatch):
    class Result:
        returncode = 2
        stdout = ""
        stderr = "lib.sysml:9:1: note\ncar.sysml:7:53: error[unresolved]: unresolved reference: X\n"

    monkeypatch.setattr(sysml_render.subprocess, "run", lambda *a, **k: Result())
    with pytest.raises(sysml_render.SysmlError) as e:
        sysml_render._run("sysml", [], None, source="car.sysml")
    assert e.value.code_line == 7


def _render(tmp_path, monkeypatch, views, enabled=True):
    path = tmp_path / "car.sysml"
    path.write_text("package P {}\n", encoding="utf-8")
    renderer = HtmlRenderer(base_dir=str(tmp_path), sysml_enabled=enabled)
    monkeypatch.setattr(renderer, "_ensure_sysml_bin", lambda: "sysml")
    monkeypatch.setattr(sysml_render, "list_views", lambda *a: views)
    svg = tmp_path / "v.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>', encoding="utf-8")
    drawn = []

    def draw(lang, code, *args, **kwargs):
        drawn.append((lang, code.view, code.entry))
        return str(svg)

    monkeypatch.setattr(renderer, "_diagram_svg_path", draw)
    return renderer.render_file(str(path), str(tmp_path / "out.html")), drawn


def test_every_view_is_drawn_with_a_heading(tmp_path, monkeypatch):
    html, drawn = _render(tmp_path, monkeypatch, ["P::a", "P::b"])
    assert drawn == [("sysml", "P::a", "car.sysml"), ("sysml", "P::b", "car.sysml")]
    assert html.index(">P::a</h2>") < html.index(">P::b</h2>")
    assert html.count("<img") == 2


def test_a_single_view_has_no_heading(tmp_path, monkeypatch):
    html, _ = _render(tmp_path, monkeypatch, ["P::a"])
    assert "<h2" not in html and html.count("<img") == 1


@pytest.mark.parametrize("views, enabled", [([], True), (["P::a"], False)])
def test_without_a_view_or_the_plugin_the_source_is_shown(tmp_path, monkeypatch, views, enabled):
    html, drawn = _render(tmp_path, monkeypatch, views, enabled)
    assert drawn == [] and "package P" in html and "<img" not in html
