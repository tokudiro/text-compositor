"""見出しの前の改ページ`pagebreak_before`と、見出しの導入の段落を図と同じページへ送る処理（#629）のテスト。"""
import pytest

from text_compositor.chapters import _expand_chapters, parse_pagebreak_before, ChapterDefaults
from text_compositor.config import _ALLOWED_DOCUMENT_KEYS
from text_compositor.renderer import TypstRenderer

SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30" viewBox="0 0 60 30">'
       '<rect width="60" height="30" fill="#cde"/></svg>')
PAGEBREAK = "#pagebreak(weak: true)\n"


def render(tmp_path, md_text, pagebreak_before=(), heading_offset=0):
    renderer = TypstRenderer(line_mapping="off", base_dir=str(tmp_path), typst_root=str(tmp_path))
    renderer.pagebreak_before = pagebreak_before
    renderer.heading_offset = heading_offset
    return renderer.render_chapter(md_text, filepath=str(tmp_path / "c.md"))


class TestParse:
    def test_omitted_and_empty_mean_no_page_break(self):
        assert parse_pagebreak_before(None, "document") == ()
        assert parse_pagebreak_before([], "document") == ()

    def test_list_and_single_integer(self):
        assert parse_pagebreak_before([3, 2, 2], "document") == (2, 3)
        assert parse_pagebreak_before(2, "document") == (2,)

    @pytest.mark.parametrize("value", [0, -1, True, "2", 2.0, [2, "3"], [0], [[2]], {"level": 2}])
    def test_wrong_values_are_errors(self, value, capsys):
        with pytest.raises(SystemExit) as e:
            parse_pagebreak_before(value, "document")
        assert e.value.code == 1
        captured = capsys.readouterr()
        assert "pagebreak_before" in captured.out + captured.err

    def test_key_is_known_to_the_config_check(self):
        assert "pagebreak_before" in _ALLOWED_DOCUMENT_KEYS


class TestPageBreakBeforeHeading:
    MD = "# 章\n\n本文\n\n## 節A\n\n本文\n\n### 項A\n\n本文\n\n## 節B\n\n本文\n"

    def test_off_by_default(self, tmp_path):
        assert PAGEBREAK not in render(tmp_path, self.MD)

    def test_breaks_before_the_given_level_only(self, tmp_path):
        code = render(tmp_path, self.MD, pagebreak_before=(2,))
        assert code.count(PAGEBREAK) == 2
        assert PAGEBREAK + "== 節A" in code
        assert PAGEBREAK + "== 節B" in code
        assert PAGEBREAK + "= 章" not in code
        assert PAGEBREAK + "=== 項A" not in code

    def test_several_levels(self, tmp_path):
        code = render(tmp_path, self.MD, pagebreak_before=(2, 3))
        assert code.count(PAGEBREAK) == 3

    def test_level_counts_the_heading_after_heading_offset(self, tmp_path):
        """レベルは、PDF上の見出し（`heading_offset`で下げた後）で数える。`toc_depth`と同じ。"""
        code = render(tmp_path, "# 章\n\n本文\n\n## 節\n\n本文\n", pagebreak_before=(2,), heading_offset=1)
        assert PAGEBREAK + "== 章" in code
        assert PAGEBREAK + "=== 節" not in code


class TestChapterOverride:
    def defaults(self, levels=()):
        return ChapterDefaults(
            landscape=False, paper="a4", header=None, footer=None, paginate=True, background=None, logo=None,
            table_header={}, heading_offset=0, pagebreak_before=levels)

    def test_section_inherits_and_overrides(self):
        chapters = [
            {"section": "第1部", "chapters": ["a.md"]},
            {"section": "第2部", "pagebreak_before": [3], "chapters": ["b.md"]},
            {"section": "第3部", "pagebreak_before": [], "chapters": ["c.md"]},
        ]
        entries = _expand_chapters(chapters, self.defaults((2,)), ".", ".")
        sections = {e[1]: e[2].pagebreak_before for e in entries if e[0] == "section"}
        assert sections == {"第1部": (2,), "第2部": (3,), "第3部": ()}

    def test_wrong_chapter_value_is_reported_before_rendering(self, capsys):
        with pytest.raises(SystemExit):
            _expand_chapters([{"file": "a.md", "pagebreak_before": "2"}], self.defaults(), ".", ".")
        captured = capsys.readouterr()
        assert "pagebreak_before" in captured.out + captured.err


class TestLeadInToFigure:
    """見出しの直後の導入の段落が、次の図と同じページへ行く（見出しのstickyは、直後の1ブロックにしか効かない）。"""
    STICKY = "#block(sticky: true)["

    def test_paragraph_between_heading_and_figure_is_sticky(self, tmp_path):
        code = render(tmp_path, f"## 8.5 データ構造\n\n主なデータを示す。\n\n```svg\n{SVG}\n```\n")
        assert self.STICKY + "主なデータを示す。]" in code

    def test_inline_markup_stays_inside_the_block(self, tmp_path):
        code = render(tmp_path, f"## 節\n\n**主な**データを示す。\n\n```svg\n{SVG}\n```\n")
        assert self.STICKY + "#strong[主な]データを示す。]\n\n" in code

    def test_not_sticky_without_a_figure(self, tmp_path):
        code = render(tmp_path, "## 節\n\n導入の段落。\n\n次の段落。\n")
        assert self.STICKY not in code

    def test_not_sticky_when_a_plain_code_block_follows(self, tmp_path):
        code = render(tmp_path, "## 節\n\n導入の段落。\n\n```python\nprint(1)\n```\n")
        assert self.STICKY not in code

    def test_not_sticky_when_the_paragraph_does_not_follow_a_heading(self, tmp_path):
        code = render(tmp_path, f"## 節\n\n最初の段落。\n\n図の説明。\n\n```svg\n{SVG}\n```\n")
        assert code.count(self.STICKY) == 0

    def test_plain_paragraph_after_it_is_unchanged(self, tmp_path):
        code = render(tmp_path, f"## 節\n\n導入。\n\n```svg\n{SVG}\n```\n\n図の後の段落。\n")
        assert code.count(self.STICKY) == 1
        assert "図の後の段落。\n\n" in code
