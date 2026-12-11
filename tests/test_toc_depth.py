"""目次に載せる見出しの深さ`document.toc_depth`（#633）のテスト。"""
import os
import shutil

import pytest

import text_compositor.build as build
from text_compositor.document import _build_document_preamble, _toc_depth_typst_arg

TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(build.__file__)), "templates")


class TestSetting:
    def test_omitted_passes_nothing(self):
        """未指定なら引数を渡さない（すべての深さを載せる従来の動作。toc_depthを知らない既存のテンプレートも壊さない）。"""
        assert _toc_depth_typst_arg({}) == ""
        assert _toc_depth_typst_arg({"toc_depth": None}) == ""

    @pytest.mark.parametrize("value", [1, 2, 3, 6])
    def test_positive_integers(self, value):
        assert _toc_depth_typst_arg({"toc_depth": value}) == f"  toc_depth: {value},\n"

    @pytest.mark.parametrize("value", [0, -1, True, False, "2", 2.0, "2; x", [2]])
    def test_wrong_values_are_errors(self, value, capsys):
        with pytest.raises(SystemExit) as e:
            _toc_depth_typst_arg({"toc_depth": value})
        assert e.value.code == 1
        captured = capsys.readouterr()
        assert "toc_depth" in captured.out + captured.err

    def test_key_is_known_to_the_config_check(self):
        from text_compositor.config import _ALLOWED_DOCUMENT_KEYS
        assert "toc_depth" in _ALLOWED_DOCUMENT_KEYS


class TestPreamble:
    def build_preamble(self, doc):
        preamble, *_ = _build_document_preamble({"document": doc}, "/t.typ", True, "/proj", "/proj")
        return preamble

    def test_argument_is_passed_to_conf_when_configured(self):
        pre = self.build_preamble({"toc": True, "toc_depth": 2})
        assert "  toc_depth: 2,\n" in pre
        assert pre.index("toc: true") < pre.index("toc_depth:") < pre.index("graphviz:")

    def test_no_argument_when_not_configured(self):
        """指定しないときの出力は、これまでと同じ。"""
        assert "toc_depth" not in self.build_preamble({"toc": True})
        assert "toc_depth" not in self.build_preamble({})


def toc_levels(tmp_path, template, args):
    """テンプレートで、レベル1〜3の見出しを並べ、目次に載った項目の見出しレベルを、順に`"1,2,3"`の形で返す。
    目次の項目ごとにstateへレベルを足し、文書の最後で、その並びをラベル付きのmetadataにして、typst.queryで取り出す。"""
    typst = pytest.importorskip("typst")
    for name in (template, "_common.typ"):
        shutil.copy(os.path.join(TEMPLATES, name), tmp_path / name)
    main = tmp_path / "main.typ"
    main.write_text(
        "\n".join([
            f'#import "{template}": conf',
            '#let levels = state("toc-levels", ())',
            '#show outline.entry: it => [#levels.update(l => l + (it.level,))#it]',
            f'#show: doc => conf(title: "T", cover: false, toc: true, {args}doc)',
            "= A",
            "== A.1",
            "=== A.1.1",
            "= B",
            "== B.1",
            "=== B.1.1",
            '#context [#metadata(levels.final().map(str).join(",")) <toc-levels>]',
            "",
        ]),
        encoding="utf-8")
    out = typst.query(str(main), "<toc-levels>", field="value", one=True)
    return out.strip().strip('"')


class TestTemplate:
    def test_without_toc_depth_every_level_is_listed(self, tmp_path):
        """指定しないときは、これまでと同じ（すべての深さ）。"""
        assert toc_levels(tmp_path, "template.typ", "") == "1,2,3,1,2,3"

    def test_toc_depth_limits_the_listed_levels(self, tmp_path):
        assert toc_levels(tmp_path, "template.typ", "toc_depth: 2, ") == "1,2,1,2"
        assert toc_levels(tmp_path, "template.typ", "toc_depth: 1, ") == "1,1"


@pytest.mark.parametrize("template", ["paper.typ", "slide.typ"])
def test_other_templates_accept_and_ignore_the_argument(tmp_path, template):
    """論文・スライドには目次が無いが、config.yamlに書いてもエラーにしない（conf()契約）。"""
    typst = pytest.importorskip("typst")
    for name in (template, "_common.typ"):
        shutil.copy(os.path.join(TEMPLATES, name), tmp_path / name)
    main = tmp_path / "main.typ"
    main.write_text(
        f'#import "{template}": conf\n#show: doc => conf(title: "T", cover: false, toc: true, toc_depth: 2, doc)\n= A\n',
        encoding="utf-8")
    assert typst.compile(str(main), format="svg")
