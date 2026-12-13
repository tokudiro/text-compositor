"""SysMLの図を含む原稿を、GitHub向けのMarkdownにする（#704）。`sysml`の実行は、差し替える。"""
import pytest

from text_compositor import api, github_export, sysml_render

DIAGRAM = "---\nconfig:\n  theme: base\n---\nflowchart LR\n  a --> b\n"


@pytest.fixture
def calls(monkeypatch):
    found = []

    def render_text(binary, files, form, view=None, direction=None, entry=None):
        found.append({"files": sorted(files), "form": form, "view": view, "direction": direction, "entry": entry})
        if any("broken" in text for text in files.values()):
            raise sysml_render.SysmlError("unresolved reference", 2)
        return DIAGRAM

    monkeypatch.setattr(sysml_render, "render_text", render_text)
    monkeypatch.setattr(api, "_sysml_binary", lambda: "sysml")
    return found


def _convert(text):
    return github_export.convert_markdown(text, lambda: "sysml", lambda: {"m.sysml": ""})


def test_only_sysml_fences_are_replaced(calls):
    text = "# T\n\n```sysml {direction=LR}\npackage P {}\n```\n\n```mermaid\ngraph TD\n```\nend\n"
    converted, count = _convert(text)
    assert count == 1
    assert converted.startswith("# T\n\n```mermaid\n---\nconfig:\n  look: classic\n  theme: base\n---\nflowchart LR\n")
    assert converted.endswith("```\n\n```mermaid\ngraph TD\n```\nend\n")
    assert calls == [{"files": ["model.sysml"], "form": "mermaid", "view": None, "direction": "LR", "entry": None}]


def test_the_block_stays_inside_lists_and_quotes(calls):
    converted, _ = _convert("- ```sysml\n  package P {}\n  ```\n\n> ```sysml\n> package P {}\n> ```\n")
    lines = converted.split("\n")
    assert lines[0] == "- ```mermaid" and all(line.startswith("  ") for line in lines[1:9])
    quoted = lines[lines.index("> ```mermaid"):-1]
    assert all(line.startswith(">") for line in quoted)


def test_a_fence_inside_another_fence_is_left_alone(calls):
    text = "````markdown\n```sysml\nx\n```\n````\n"
    assert _convert(text) == (text, 0)


def test_a_view_fence_reads_the_external_model(calls):
    _convert('```sysml {view="P::v"}\n```\n')
    assert calls[0]["files"] == ["m.sysml"] and calls[0]["view"] == "P::v"


def test_errors_name_the_line_of_the_source_and_write_nothing(calls, tmp_path):
    source = tmp_path / "a.md"
    source.write_text("text\n\n```sysml\npackage P {\n  broken\n}\n```\n", encoding="utf-8")
    result = api.Session().export_github(str(source))
    assert not result.ok and result.errors[0].line == 5
    assert not (tmp_path / "a.github.md").exists()


def test_the_output_is_next_to_the_source(calls, tmp_path):
    source = tmp_path / "a.md"
    source.write_text("```sysml\npackage P {}\n```\n", encoding="utf-8")
    result = api.Session().export_github(str(source))
    assert result.ok and result.output_path == str(tmp_path / "a.github.md")
    assert "```mermaid" in (tmp_path / "a.github.md").read_text(encoding="utf-8")
    assert "```sysml" in source.read_text(encoding="utf-8")


@pytest.mark.parametrize("name, output, message", [
    ("a.md", "a.md", "overwrite"), ("a.txt", None, "cannot be exported"), ("missing.md", None, "not found")])
def test_requests_that_cannot_be_served(tmp_path, name, output, message):
    if name != "missing.md":
        (tmp_path / name).write_text("x", encoding="utf-8")
    result = api.Session().export_github(str(tmp_path / name), str(tmp_path / output) if output else None)
    assert not result.ok and message in result.errors[0].message


def test_a_model_file_lists_every_view(calls, monkeypatch, tmp_path):
    monkeypatch.setattr(sysml_render, "list_views", lambda *a: ["P::a", "P::b"])
    source = tmp_path / "car.sysml"
    source.write_text("package P {}\n", encoding="utf-8")
    result = api.Session().export_github(str(source))
    text = (tmp_path / "car.github.md").read_text(encoding="utf-8")
    assert result.ok and text.startswith("# car\n\n## P::a\n\n```mermaid\n") and "## P::b" in text
    assert [c["entry"] for c in calls] == ["car.sysml", "car.sysml"]
