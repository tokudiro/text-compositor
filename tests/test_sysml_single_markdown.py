"""単体のMarkdownを開くとき（Obunzu）の、SysMLの外部モデルと、同梱の`sysml`（#687）。"""
from text_compositor import api, deps


def _md(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text("# t", encoding="utf-8")
    return str(path)


def _config(path):
    return api._single_markdown_config(path, "template", None, None, None, None)


def test_only_the_model_setting_is_read_from_the_neighbor_config(tmp_path):
    path = _md(tmp_path)
    (tmp_path / "text-compositor.config.yaml").write_text(
        "document:\n  title: other\nplugins:\n  sysml: true\ninputs:\n  dir: x\n  sysml_model: model\n", encoding="utf-8")
    config = _config(path)
    assert config["inputs"] == {"dir": ".", "files": None, "sysml_model": "model"}
    assert config["document"]["title"] == "doc" and not (config.get("plugins") or {}).get("sysml")


def test_no_neighbor_config_and_json(tmp_path):
    path = _md(tmp_path)
    assert "sysml_model" not in _config(path)["inputs"]
    (tmp_path / "text-compositor.config.json").write_text('{"inputs": {"sysml_model": ["a.sysml"]}}', encoding="utf-8")
    assert _config(path)["inputs"]["sysml_model"] == ["a.sysml"]


def test_a_broken_neighbor_config_is_ignored(tmp_path):
    path = _md(tmp_path)
    (tmp_path / "text-compositor.config.yaml").write_text("inputs: [", encoding="utf-8")
    assert "sysml_model" not in _config(path)["inputs"]


def test_bundled_sysml_is_taken_from_the_environment(tmp_path, monkeypatch):
    exe = tmp_path / "sysml.exe"
    monkeypatch.setenv(deps.BUNDLED_SYSML_BIN_ENV, str(exe))
    assert deps.bundled_sysml_bin() is None
    exe.write_bytes(b"x")
    assert deps.bundled_sysml_bin() == str(exe)
