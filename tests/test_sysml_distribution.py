"""Obunzuの配布物が同梱する`sysml`は、本体が取得するものと同じにする（#687）。"""
import re
from pathlib import Path

from text_compositor import deps

BUILD_DIST = (Path(__file__).resolve().parents[1] / "viewer" / "scripts" / "build-dist.js").read_text(encoding="utf-8")


def test_the_bundled_sysml_is_the_pinned_one():
    block = re.search(r"const SYSML = \{(.*?)\};", BUILD_DIST, re.S).group(1)
    name, sha256 = deps.SYSML_ASSETS[("win32", "x86_64")]
    assert f"version: '{deps.SYSML_RELEASE}'" in block
    assert f"file: '{name}'" in block and f"sha256: '{sha256}'" in block


def test_the_license_texts_of_opensysml_match_that_version():
    tags = set(re.findall(r"Open-MBEE/OpenSysML/(v[\d.]+)/", BUILD_DIST))
    assert tags == {deps.SYSML_RELEASE}
