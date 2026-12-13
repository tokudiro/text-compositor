"""メッセージの言語（#715）。日本語（`ja`）と英語（`en`）。

文の一覧表は`messages.py`。コードからは`t("ID", 引数=…)`で呼ぶ。

言語は、次の順に決める。
1. `use()`で、いまの処理に決めた言語（ワーカーの`params.lang`・APIの`lang=`）
2. `set_default()`で、プロセス全体に決めた言語（コマンドラインの`--lang`）
3. OSの言語。日本語以外を明示していれば英語。分からなければ（未設定・`C`・`POSIX`）日本語

環境変数や設定ファイルで、言語を決める仕組みは、持たない（マシンごとに挙動が変わるため。#715の論点1）。
3つ目のOSの言語は、指定が無いときの初期値としてだけ読む（#715の論点2）。
"""
from __future__ import annotations

import contextlib
import contextvars
import os
import re
import string
import sys
from typing import Iterator, List, Optional

LANGUAGES = ("ja", "en")
FALLBACK = "ja"   # OSの言語が分からないとき。今までの出力を変えない

# `use()`で決めた言語。contextvarsなので、スレッドや非同期処理をまたいでも混ざらない
_current: "contextvars.ContextVar[Optional[str]]" = contextvars.ContextVar("text_compositor_language", default=None)
_default: Optional[str] = None


def normalize(value) -> Optional[str]:
    """`ja`・`ja-JP`・`ja_JP.UTF-8`なら`ja`。ほかの指定は、`en`。空（またはNone）なら、None（指定なし）。"""
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    return "ja" if re.split(r"[-_.@]", text.lower())[0] in ("ja", "jpn", "japanese") else "en"


def os_language() -> str:
    """OSの言語。ロケールの環境変数（`LC_ALL`・`LC_MESSAGES`・`LANG`の順）を読む。無ければ、Windowsは表示言語。"""
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(name, "").strip()
        if value:
            if value.split(".")[0].split("@")[0] in ("C", "POSIX"):   # 言語を表さない値
                return FALLBACK
            return normalize(value) or FALLBACK
    if sys.platform == "win32":
        try:
            import ctypes
            return "ja" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x11 else "en"   # 0x11: 日本語
        except (AttributeError, OSError):
            pass
    return FALLBACK


def language() -> str:
    """いま使う言語（`ja`か`en`）。"""
    return _current.get() or _default or os_language()


def set_default(lang) -> None:
    """プロセス全体の言語を決める（コマンドラインの`--lang`）。指定なし（None・空）なら、決めない。"""
    global _default
    _default = normalize(lang)


@contextlib.contextmanager
def use(lang) -> Iterator[None]:
    """この間だけ、言語を決める（ワーカーの`params.lang`・APIの`lang=`）。指定なし（None・空）なら、何も変えない。"""
    value = normalize(lang)
    if value is None:
        yield
        return
    token = _current.set(value)
    try:
        yield
    finally:
        _current.reset(token)


def t(key: str, **params) -> str:
    """文の一覧表（`messages.MESSAGES`）から、いまの言語の文を取り、引数を埋める。

    その言語の文が無ければ、日本語の文を使う。IDが無いのは、書き間違いなので、例外にする。
    """
    from text_compositor.messages import MESSAGES
    entry = MESSAGES[key]
    return (entry.get(language()) or entry[FALLBACK]).format_map(params)


def placeholders(text: str) -> List[str]:
    """文に含まれる引数の名前（重複なし、出てきた順）。テストが、日本語と英語の食い違いを調べるために使う。"""
    names: List[str] = []
    for _, name, _, _ in string.Formatter().parse(text):
        if name and name not in names:
            names.append(name)
    return names


def problems() -> List[str]:
    """文の一覧表の誤り。すべてのIDに両方の言語があること、引数の名前が両方で同じことを確かめる。"""
    from text_compositor.messages import MESSAGES
    found = []
    for key, entry in MESSAGES.items():
        missing = [lang for lang in LANGUAGES if not entry.get(lang)]
        if missing:
            found.append(f"{key}: no text for {', '.join(missing)}")
            continue
        names = {lang: sorted(placeholders(entry[lang])) for lang in LANGUAGES}
        if names["ja"] != names["en"]:
            found.append(f"{key}: placeholders differ (ja={names['ja']}, en={names['en']})")
    return found
