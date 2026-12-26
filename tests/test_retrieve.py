"""取得の本体（_retrieve、#741）のテスト。ネットワークは使わず、urlopenを差し替える。"""
import io
import ssl
import sys
import urllib.error
import urllib.request

import pytest

import text_compositor.deps as deps_mod


class Response(io.BytesIO):
    def __init__(self, body, length=None):
        super().__init__(body)
        self.headers = {} if length is None else {"Content-Length": str(length)}


def serve(monkeypatch, response):
    seen = {}

    def urlopen(url, context=None):
        seen.update(url=url, context=context)
        return response

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return seen


@pytest.mark.parametrize("length", [None, 7])
def test_writes_the_body(tmp_path, monkeypatch, length):
    seen = serve(monkeypatch, Response(b"content", length))
    deps_mod._retrieve("https://example.invalid/x", str(tmp_path / "x"))
    assert (tmp_path / "x").read_bytes() == b"content"
    assert seen["url"] == "https://example.invalid/x"


def test_a_truncated_body_is_a_transient_error(tmp_path, monkeypatch):
    serve(monkeypatch, Response(b"con", 7))
    with pytest.raises(urllib.error.ContentTooShortError) as raised:
        deps_mod._retrieve("https://example.invalid/x", str(tmp_path / "x"))
    assert deps_mod._is_transient_download_error(raised.value)


@pytest.mark.skipif(sys.platform != "win32", reason="truststore is used only on Windows")
def test_windows_verifies_certificates_through_truststore():
    import truststore
    context = deps_mod._ssl_context()
    assert isinstance(context, truststore.SSLContext)
    assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
    assert ssl.SSLContext is not truststore.SSLContext   # プロセス全体は、書き換えない


def test_other_systems_use_the_default(monkeypatch):
    monkeypatch.setattr(deps_mod.sys, "platform", "linux")
    assert deps_mod._ssl_context() is None
