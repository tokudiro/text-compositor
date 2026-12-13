"""実物の`sysml`とD2で、サンプルの図が描けることを確かめる。

`test_sysml_render.py`は、`sysml`を偽物に差し替えているため、OpenSysMLのバージョンを上げて、出力の形や
コマンドの指定が変わっても気づけない。ここでは、固定したバージョンの実物を動かす。

テストの中では取得しない。取得済みでなければスキップする。CIは、先に取得したうえで、
`TEXT_COMPOSITOR_REQUIRE_SYSML=1`を指定して、スキップではなく失敗にする。
"""
import glob
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from text_compositor import api, deps, sysml_render

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = os.environ.get("TEXT_COMPOSITOR_REQUIRE_SYSML") == "1"


def _cached(root, *parts):
    path = os.path.join(root, *parts)
    return path if os.path.exists(path) else None


@pytest.fixture(scope="module")
def tools():
    key = deps._temurin_platform_key()
    exe = ".exe" if key[0] == "win32" else ""
    sysml = _cached(deps._user_cache_dir(), "sysml", deps.SYSML_RELEASE, "sysml" + exe)
    d2 = deps.find_system_d2() or _cached(deps._d2_bin_path(deps._d2_cache_root(), key[0]))
    if not sysml or not d2:
        if REQUIRED:
            pytest.fail(f"sysml and D2 are required but not cached (sysml={sysml}, d2={d2})")
        pytest.skip("sysml and D2 are not cached (no download in tests)")
    return sysml, d2


def _build(sample, tmp_path):
    """サンプルを写して、コマンドと同じ経路でPDFにし、図のSVGの中身を返す。"""
    work = tmp_path / sample
    shutil.copytree(ROOT / "sample" / sample, work, ignore=shutil.ignore_patterns(".text-compositor", "*.pdf"))
    result = subprocess.run([sys.executable, str(ROOT / "build.py"), "--config", str(work / "text-compositor.config.yaml")],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr
    assert glob.glob(str(work / "*.pdf"))
    return [Path(p).read_text(encoding="utf-8") for p in glob.glob(str(work / ".text-compositor" / "cache" / "sysml_*.svg"))]


# サンプル名 -> (図の数, どれかの図に出ているはずの名前)。名前が出ないのは、図が空になったとき
SAMPLES = {
    "sysml-v2": (1, ["drone", "battery", "controller", "motors"]),
    "sysml-v2-shared": (2, ["battery", "controller", "motor", "^outp"]),
    "arc42-pot-sysml": (6, ["context", "outlet", "controller", "thermistor", "heaterSupply", "levelMeter",
                            "boiling", "keeping", "accept BoilCompleted"]),
}


@pytest.mark.parametrize("sample", SAMPLES)
def test_sample_diagrams_are_drawn(tools, tmp_path, sample):
    count, names = SAMPLES[sample]
    svgs = _build(sample, tmp_path)
    assert len(svgs) == count
    text = "\n".join(svgs)
    missing = [name for name in names if not re.search(">" + re.escape(name) + "<", text)]
    assert not missing, missing


def test_the_fonts_in_the_d2_from_sysml_are_enlarged(tools):
    """`sysml`の出すD2のクラス名が変わると、文字を大きくする処理（#674）が、静かに効かなくなる。"""
    files = sysml_render.model_files("model", str(ROOT / "sample" / "arc42-pot-sysml"))
    diagram = sysml_render.render_text(tools[0], files, view="PotViews::context")
    assert sysml_render.enlarge_fonts(diagram) != diagram
    for name in ("usage", "pin", "connection"):
        assert re.search(rf"^  {name}: .*font-size: {sysml_render.D2_FONT_SIZES[name]}\b",
                         sysml_render.enlarge_fonts(diagram), re.MULTILINE), name


def test_errors_stop_with_the_line(tools):
    with pytest.raises(sysml_render.SysmlError) as caught:
        sysml_render.render_text(tools[0], {"model.sysml": "package P {\n    part x : Nothing;\n}\n"})
    assert caught.value.code_line == 2


def test_a_single_markdown_uses_the_model_of_the_neighbor_config(tools, tmp_path, monkeypatch):
    work = tmp_path / "shared"
    shutil.copytree(ROOT / "sample" / "sysml-v2-shared", work, ignore=shutil.ignore_patterns(".text-compositor", "*.pdf"))
    monkeypatch.setenv(deps.BUNDLED_SYSML_BIN_ENV, tools[0])
    result = api.render_html(str(work / "02_internal.md"), str(tmp_path / "out.html"), plugins={"sysml": True},
                             cache_dir=str(tmp_path / "cache"))
    assert result.ok, [d.message for d in result.diagnostics]
    assert "diagram-sysml" in (tmp_path / "out.html").read_text(encoding="utf-8")
    names = {Path(p).name for p in result.dependencies}
    assert {"drone.sysml", "views.sysml", "text-compositor.config.yaml"} <= names, names


# --- 複数のビュー（#717）と、フェンスの積み上げ（#718）。実物で、図の数・名前・診断の行を確かめる ---

_STATES = """package Blinky {
    private import StandardViewDefinitions::*;
    state def Cycle {
        entry; then off;
        state off;
        state on;
        transition first off then on;
        transition first on then off;
    }
    view cycle : StateTransitionView { expose Blinky::Cycle::**; }
}"""


def _html(tmp_path, monkeypatch, tools, markdown):
    """原稿をHTMLにして、(結果, 図のaltの一覧)を返す。"""
    monkeypatch.setenv(deps.BUNDLED_SYSML_BIN_ENV, tools[0])
    source = tmp_path / "doc.md"
    source.write_text(markdown, encoding="utf-8")
    result = api.render_html(str(source), str(tmp_path / "out.html"), plugins={"sysml": True}, cache_dir=str(tmp_path / "cache"))
    html = (tmp_path / "out.html").read_text(encoding="utf-8") if result.ok else ""
    return result, re.findall(r'<img[^>]*alt="([^"]*)"', html)


def test_several_views_of_one_fence_are_drawn_in_declaration_order(tools, tmp_path, monkeypatch):
    model = _STATES.replace("view cycle", "view second : StateTransitionView { expose Blinky::Cycle::**; }\n    view cycle")
    result, alts = _html(tmp_path, monkeypatch, tools, f"```sysml\n{model}\n```\n")
    assert result.ok, [d.message for d in result.diagnostics]
    assert alts == ["Blinky::second", "Blinky::cycle"]


def test_fences_with_different_packages_are_stacked(tools, tmp_path, monkeypatch):
    definitions = _STATES.split("    view cycle")[0] + "}"
    views = "package Views {\n    private import StandardViewDefinitions::*;\n    view modes : StateTransitionView { expose Blinky::Cycle::**; }\n}"
    result, alts = _html(tmp_path, monkeypatch, tools, f"```sysml\n{definitions}\n```\n\n文章\n\n```sysml\n{views}\n```\n")
    assert result.ok, [d.message for d in result.diagnostics]
    assert alts == ["Views::modes"]   # 定義だけの1つ目は、何も出さない


def test_a_package_declared_in_two_fences_is_merged(tools, tmp_path, monkeypatch):
    definitions = _STATES.split("    view cycle")[0] + "}"
    views = "package Blinky {\n    private import StandardViewDefinitions::*;\n    view modes : StateTransitionView { expose Blinky::Cycle::**; }\n}"
    result, alts = _html(tmp_path, monkeypatch, tools, f"```sysml\n{definitions}\n```\n\n```sysml\n{views}\n```\n")
    assert result.ok, [d.message for d in result.diagnostics]
    assert alts == ["Blinky::modes"]


def test_an_error_in_a_merged_fence_is_reported_at_its_own_line(tools, tmp_path, monkeypatch):
    definitions = _STATES.split("    view cycle")[0] + "}"
    views = "package Blinky {\n    private import StandardViewDefinitions::*;\n    view modes : StateTransitionView { expose Blinky::Nothing::**; }\n}"
    markdown = f"```sysml\n{definitions}\n```\n\n```sysml\n{views}\n```\n"
    result, _ = _html(tmp_path, monkeypatch, tools, markdown)
    assert not result.ok
    line = markdown.split("\n").index("    view modes : StateTransitionView { expose Blinky::Nothing::**; }") + 1
    assert any(d.line == line for d in result.diagnostics), [(d.line, d.message) for d in result.diagnostics]


def test_fences_without_any_view_give_a_warning_and_no_figure(tools, tmp_path, monkeypatch):
    result, alts = _html(tmp_path, monkeypatch, tools, "```sysml\npackage A { part def X; }\n```\n\n```sysml\npackage B { part def Y; }\n```\n")
    assert result.ok and alts == []
    assert any("declare no view" in d.message for d in result.diagnostics if d.severity == "warning")
