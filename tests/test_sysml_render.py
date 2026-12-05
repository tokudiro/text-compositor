"""SysML v2の図（#665）。`sysml`の呼び出しは偽物に差し替え、引数と診断の扱いを確かめる。"""
import subprocess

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
