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
