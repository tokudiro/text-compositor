"""先頭の章の見出しを、本文から外したことの知らせ（#631）のテスト。

`document.cover`の既定は`none`で、このとき、表紙は出ず、先頭の章の`#`見出しも、本文から外れる。
設計書のように、先頭の章の見出しが大事な原稿で、気づきにくかったため、外したときは、既定であることと、
残す方法（`markdown`・`template`）を、infoで知らせる。既定の挙動（外すこと）自体は、変えない。
"""
from text_compositor import diagnostics
from text_compositor.chapters import _render_markdown_chapter
from text_compositor.renderer import TypstRenderer

DESIGN_DOC = "# 1 はじめに と 目標\n\n本文の段落。\n"


def _render_first_chapter(tmp_path, md_text, cover_mode, is_first_chapter=True):
    inputs_dir = tmp_path / "inputs"
    inputs_dir.mkdir(exist_ok=True)
    (inputs_dir / "chapter.md").write_text(md_text, encoding="utf-8")
    renderer = TypstRenderer(line_mapping="off", base_dir=str(tmp_path), typst_root=str(tmp_path))
    with diagnostics.collect() as c:
        typst_code, *_ = _render_markdown_chapter(
            {}, "chapter.md", str(inputs_dir), renderer, False, "a4",
            False, "a4", is_first_chapter, cover_mode, {},
            "Title", None, True, "Title", None, True, None, None, None, None)
    return typst_code, [d.message for d in c.of("info")]


class TestCoverNoneNotice:
    def test_dropped_heading_is_reported_with_how_to_keep_it(self, tmp_path):
        typst_code, infos = _render_first_chapter(tmp_path, DESIGN_DOC, "none")
        assert "1 はじめに と 目標" not in typst_code   # 既定の挙動は変えない
        assert "本文の段落" in typst_code
        notices = [m for m in infos if m.startswith("Cover:")]
        assert len(notices) == 1
        assert "'none' (the default)" in notices[0]
        assert "1 はじめに と 目標" in notices[0]
        assert "'markdown'" in notices[0] and "'template'" in notices[0]

    def test_replace_keeps_the_existing_message(self, tmp_path):
        _, infos = _render_first_chapter(tmp_path, DESIGN_DOC, "replace")
        notices = [m for m in infos if m.startswith("Cover:")]
        assert len(notices) == 1
        assert notices[0].startswith("Cover: replaced the leading title slide of")
        assert "(the default)" not in notices[0]

    def test_markdown_and_template_keep_the_heading_without_notice(self, tmp_path):
        for mode in ("markdown", "template"):
            typst_code, infos = _render_first_chapter(tmp_path, DESIGN_DOC, mode)
            assert "1 はじめに と 目標" in typst_code
            assert not [m for m in infos if m.startswith("Cover:")]

    def test_later_chapters_keep_their_heading(self, tmp_path):
        typst_code, infos = _render_first_chapter(tmp_path, DESIGN_DOC, "none", is_first_chapter=False)
        assert "1 はじめに と 目標" in typst_code
        assert not [m for m in infos if m.startswith("Cover:")]

    def test_heading_after_a_layout_block_is_not_dropped(self, tmp_path):
        """先頭の断片だけが対象。2つめ以降の断片の見出しは、noneでも外さない。"""
        md = "本文が先。\n\n::: align {align=right}\n右寄せ\n:::\n\n# 後の見出し\n"
        typst_code, infos = _render_first_chapter(tmp_path, md, "none")
        assert "後の見出し" in typst_code
        assert not [m for m in infos if m.startswith("Cover:")]
