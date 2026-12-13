"""同じ名前の最上位パッケージを、複数のフェンスから、1つにまとめる（#718）。"""
import pytest

from text_compositor import sysml_merge as merge

FIRST = "package P {\n    part def A;\n}\n"
SECOND = "package P {\n    part def B;\n    view v {}\n}\n"


def test_top_packages_ignores_braces_in_comments_and_strings():
    text = ("// package X {\n/* package Y { */\npackage 'My Pkg' {\n    doc /* } */\n    attribute s = \"}\";\n"
            "    package Inner { }\n}\npackage Q { }\n")
    found = merge.top_packages(text)
    assert [p["name"] for p in found] == ["'My Pkg'", "Q"]   # 入れ子は、最上位に数えない


@pytest.mark.parametrize("text", ["package P {", "package P { } }", "package P { /* ", 'package P { "x }'])
def test_unbalanced_text_cannot_be_read(text):
    assert merge.top_packages(text) is None


def test_same_named_packages_are_merged_into_the_first():
    files, trace = merge.merge_packages({"a.sysml": FIRST, "b.sysml": SECOND})
    assert list(files) == ["a.sysml"]   # 本体を全部取り除いた2つ目は、渡さない
    assert files["a.sysml"].count("package P") == 1
    assert "part def A;" in files["a.sysml"] and "part def B;" in files["a.sysml"] and "view v {}" in files["a.sysml"]
    assert trace is not None


def test_lines_of_the_merged_text_go_back_to_the_original_fence():
    files, trace = merge.merge_packages({"a.sysml": FIRST, "b.sysml": SECOND})
    lines = files["a.sysml"].split("\n")
    for want, fence, line in (("part def A;", "a.sysml", 2), ("part def B;", "b.sysml", 2), ("view v {}", "b.sysml", 3)):
        merged_line = next(i for i, text in enumerate(lines, 1) if want in text)
        assert merge.locate(trace, "a.sysml", merged_line) == (fence, line), want
    brace = max(i for i, text in enumerate(lines, 1) if text.startswith("}"))
    assert merge.locate(trace, "a.sysml", brace) == ("a.sysml", 3)   # 閉じる波かっこは、元の行


def test_other_content_of_a_later_fence_stays_and_keeps_its_lines():
    second = "package P {\n    part def B;\n}\npackage Other {\n    part def C;\n}\n"
    files, trace = merge.merge_packages({"a.sysml": FIRST, "b.sysml": second})
    assert "package P" not in files["b.sysml"] and files["b.sysml"].split("\n")[4].strip() == "part def C;"   # 行が動かない
    assert "b.sysml" not in trace   # 動かないファイルは、対応表に載せない


def test_three_fences_are_merged_in_order():
    third = "package P {\n    part def C;\n}\n"
    files, trace = merge.merge_packages({"a.sysml": FIRST, "b.sysml": SECOND, "c.sysml": third})
    text = files["a.sysml"]
    assert text.index("part def A") < text.index("part def B") < text.index("part def C")
    assert list(files) == ["a.sysml"]


def test_different_names_and_unreadable_text_are_left_alone():
    files = {"a.sysml": FIRST, "b.sysml": "package Q {\n}\n"}
    assert merge.merge_packages(files) == (files, None)
    broken = {"a.sysml": FIRST, "b.sysml": "package P {\n"}
    assert merge.merge_packages(broken) == (broken, None)   # 読み取れなければ、まとめない


def test_locate_without_a_trace_is_the_identity():
    assert merge.locate(None, "x.sysml", 7) == ("x.sysml", 7)
    assert merge.locate({"y.sysml": []}, "x.sysml", 7) == ("x.sysml", 7)


def test_quoted_and_library_package_names_are_merged():
    first = "standard library package 'My Pkg' {\n    part def A;\n}\n"
    second = "package 'My Pkg' {\n    part def B;\n}\n"
    files, _ = merge.merge_packages({"a": first, "b": second})
    assert list(files) == ["a"] and "part def A;" in files["a"] and "part def B;" in files["a"]


def test_a_package_inside_another_or_without_a_body_is_not_merged():
    nested = {"a": "package Outer {\n    package P { }\n}\n", "b": "package P { }\n"}
    assert merge.merge_packages(nested) == (nested, None)   # 入れ子は、最上位ではない
    no_body = {"a": "package P;\n", "b": "package P;\n"}
    assert merge.merge_packages(no_body) == (no_body, None)


def test_two_names_are_merged_independently_and_lines_still_go_back():
    first = "package P {\n    part def A;\n}\npackage Q {\n    part def C;\n}\n"
    second = "package Q {\n    part def D;\n}\npackage P {\n    part def B;\n}\n"
    files, trace = merge.merge_packages({"a": first, "b": second})
    assert list(files) == ["a"]
    lines = files["a"].split("\n")
    for want, fence, line in (("part def A;", "a", 2), ("part def C;", "a", 5), ("part def D;", "b", 2), ("part def B;", "b", 5)):
        merged_line = next(i for i, text in enumerate(lines, 1) if want in text)
        assert merge.locate(trace, "a", merged_line) == (fence, line), want


def test_code_after_the_package_keeps_its_original_line():
    first = "package P {\n    part def A;\n}\npart def Z;\n"
    files, trace = merge.merge_packages({"a": first, "b": SECOND})
    merged_line = next(i for i, text in enumerate(files["a"].split("\n"), 1) if "part def Z;" in text)
    assert merge.locate(trace, "a", merged_line) == ("a", 4)


def test_crlf_text_is_merged_and_lines_still_go_back():
    files, trace = merge.merge_packages({"a": FIRST.replace("\n", "\r\n"), "b": SECOND.replace("\n", "\r\n")})
    merged_line = next(i for i, text in enumerate(files["a"].split("\n"), 1) if "view v" in text)
    assert merge.locate(trace, "a", merged_line) == ("b", 3)


def test_a_package_name_inside_a_comment_or_a_longer_word_is_not_a_package():
    text = "// package P {\npart def mypackage P { }\n/* package P { */\n"
    assert merge.top_packages(text) == []
