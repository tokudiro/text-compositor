"""外部ツールと取得物（フォント・Mermaid・JRE・PlantUML・D2）の、検出・ダウンロード・キャッシュ。"""
import os
import re
import sys
import subprocess
import hashlib
import shutil
import urllib.error
import urllib.request
import http.client
import zipfile
import tarfile
import time
import platform
import platformdirs
from text_compositor import i18n
from text_compositor.log import _error, _log_info, _warn

# ローカル環境やGitHub Actionsランナー(ubuntu-latest)に標準搭載されているChrome/Edgeの
# インストール先候補。見つかればmermaidレンダリング用にそのまま起動して再利用し、
# ブラウザの自動ダウンロード（実測699MB。#34）を回避する（仕様書11章、#35）。
SYSTEM_BROWSER_PATHS = {
    "win32": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ],
    "darwin": [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ],
    "linux": [
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
        "/usr/bin/microsoft-edge",
        "/usr/bin/microsoft-edge-stable",
    ],
}
SYSTEM_BROWSER_COMMANDS = [
    "google-chrome", "google-chrome-stable", "chromium-browser", "chromium",
    "msedge", "microsoft-edge", "microsoft-edge-stable",
]

# 取得（ダウンロード）の再試行（#189）。GitHubのリリース等は、一時的に5xxや接続エラーを返すことがある。CIの
# ように、毎回まっさらな環境で、取得が必ず起こる場合、1回の失敗が、テスト全体の失敗になっていた。
DOWNLOAD_ATTEMPTS = 3
DOWNLOAD_RETRY_DELAYS = (1.0, 3.0)   # 失敗ごとの、次の試行までの待ち時間（秒）

def _is_transient_download_error(error):
    """再試行して、成功する見込みのある失敗か。HTTPの5xx・408・429、接続や時間切れ、途中で切れた転送。
    404などのクライアントエラーや、ディスクへの書き込みの失敗は、再試行しても直らないため、対象外。"""
    if isinstance(error, urllib.error.HTTPError):
        return error.code >= 500 or error.code in (408, 429)
    return isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError))

def _ssl_context():
    """取得に使うTLSの設定。Windowsでは、証明書の検証をWindowsに任せる（#741）。まっさらなWindowsは、
    ルート証明書を、必要になった時に取り込む。OpenSSLは、取り込み済みのものしか読めず、取得が失敗する。
    ライブラリとしても使われるため、プロセス全体を書き換える`truststore.inject_into_ssl()`は、使わない。
    ほかのOSはNone（Pythonの既定）。"""
    if sys.platform != "win32":
        return None
    import ssl
    import truststore
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

def _retrieve(url, path):
    """urlをpathへ書き出す。`urllib.request.urlretrieve`は、TLSの設定を渡せないため、使わない。
    途中で切れた転送は、urlretrieveと同じく、ContentTooShortErrorにする。"""
    with urllib.request.urlopen(url, context=_ssl_context()) as response, open(path, "wb") as f:
        size = 0
        while chunk := response.read(64 * 1024):
            f.write(chunk)
            size += len(chunk)
        length = response.headers.get("Content-Length")
    if length is not None and size < int(length):
        raise urllib.error.ContentTooShortError(f"retrieval incomplete: got only {size} out of {length} bytes", None)

def _download(url, dest, attempts=DOWNLOAD_ATTEMPTS, delays=DOWNLOAD_RETRY_DELAYS, sleep=None):
    """urlをdestへ取得する。一時的な失敗は、間隔を空けて再試行する（合計attempts回）。
    取得中は、`dest.part`へ書き、成功したときだけdestへ置き換える。途中で失敗した書きかけのファイルが、
    destに残って、次回以降、取得済みとして使われるのを防ぐ。最後の失敗は、OSErrorとして、そのまま送出する。"""
    part = dest + ".part"
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            _retrieve(url, part)
            os.replace(part, dest)
            return
        except http.client.HTTPException as e:   # 切れた応答など。一時的な失敗とみなす。呼び出し側は、OSErrorだけを扱う
            last_error = OSError(f"{type(e).__name__}: {e}")
            last_error.__cause__ = e
            transient = True
        except OSError as e:
            last_error = e
            transient = _is_transient_download_error(e)
        finally:
            if os.path.exists(part):
                os.remove(part)
        if attempt == attempts or not transient:
            raise last_error
        delay = delays[min(attempt - 1, len(delays) - 1)]
        _log_info(i18n.t("deps.retrying", error=last_error, delay=delay, attempt=attempt, attempts=attempts))
        (sleep or time.sleep)(delay)
    raise last_error

def _user_cache_dir():
    """フォント/JRE/PlantUMLの取得物を置くアプリ専用のキャッシュディレクトリを返す。
    tool_dir（インストール場所）ではなくOS標準のユーザー領域（Windows:
    %LOCALAPPDATA%\\text-compositor\\Cache、Linux: ~/.cache/text-compositor、
    macOS: ~/Library/Caches/text-compositor）を使うことで、「クローンして直接叩く」
    でも「pipインストール」でも同じ場所にキャッシュが置ける（#50、#110）。"""
    return platformdirs.user_cache_dir("text-compositor", appauthor=False)

def find_system_browser():
    """既存のChrome/Edgeの実行ファイルパスを探す。見つからなければNone。"""
    platform_key = "darwin" if sys.platform == "darwin" else ("linux" if sys.platform.startswith("linux") else "win32")
    for path in SYSTEM_BROWSER_PATHS.get(platform_key, []):
        if os.path.exists(path):
            return path
    for cmd in SYSTEM_BROWSER_COMMANDS:
        found = shutil.which(cmd)
        if found:
            return found
    return None

# Obunzu（Viewer）が、配布物に同梱したJava・plantuml.jar・D2・structurizr-cliの場所を教える環境変数
# （#290）。FONT_DIR_ENV・TYPST_PACKAGES_ENVと同じ仕組み。設定されていて実在すれば、システムの検出・
# 自動取得より先にこれを使う（Obunzuを、追加の取得なしで動かすため）。
BUNDLED_JAVA_BIN_ENV = "TEXT_COMPOSITOR_JAVA_BIN"
BUNDLED_PLANTUML_JAR_ENV = "TEXT_COMPOSITOR_PLANTUML_JAR"
BUNDLED_D2_BIN_ENV = "TEXT_COMPOSITOR_D2_BIN"
BUNDLED_STRUCTURIZR_CLI_LIB_ENV = "TEXT_COMPOSITOR_STRUCTURIZR_CLI_LIB"

def bundled_java_bin():
    path = os.environ.get(BUNDLED_JAVA_BIN_ENV)
    return path if path and os.path.isfile(path) else None

def bundled_plantuml_jar():
    path = os.environ.get(BUNDLED_PLANTUML_JAR_ENV)
    return path if path and os.path.isfile(path) else None

def bundled_d2_bin():
    path = os.environ.get(BUNDLED_D2_BIN_ENV)
    return path if path and os.path.isfile(path) else None

def bundled_structurizr_cli_lib():
    path = os.environ.get(BUNDLED_STRUCTURIZR_CLI_LIB_ENV)
    return path if path and os.path.isdir(path) else None

def find_system_java():
    """PATH上のjavaコマンドを探し、PlantUML（最新版はJava 11+要求）を実行できるバージョンか
    確認する。見つからない、またはバージョンが古い場合はNoneを返す（#22）。
    見つかった場合はensure_temurin_jre()によるJRE取得を回避できる（2章の最小限のダウンロード）。"""
    java_path = shutil.which("java")
    if not java_path:
        return None
    try:
        result = subprocess.run([java_path, "-version"], capture_output=True, text=True, timeout=10)
    except OSError:
        return None
    # java -version は慣習的にstderrへ出力される（stdoutは空のことが多い）
    output = result.stderr or result.stdout
    m = re.search(r'version "([\d.]+)', output)
    if not m:
        return None
    parts = m.group(1).split('.')
    major = int(parts[0])
    if major == 1 and len(parts) > 1:
        # 旧来の "1.8.0_xxx" 形式（Java 8以前）。実質バージョンは2つ目の要素。
        major = int(parts[1])
    return java_path if major >= 11 else None

def find_system_d2():
    """PATH上のdコマンドを探す。PlantUMLのJava 11+のようなバージョン下限は無いため、
    存在確認のみ行う（#90）。見つかった場合はensure_d2_binary()によるダウンロードを回避できる
    （2章の最小限のダウンロード）。"""
    return shutil.which("d2")

def _system_d2_version(d2_bin):
    """`d2 --version`の出力（例: "v0.9.0"）を返す。取得できなければNone。"""
    try:
        result = subprocess.run([d2_bin, "--version"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None

# CJKフォント(Noto Sans JP)の取得元。バイナリはリポジトリに同梱せず、初回ビルド時にのみ
# ここから取得しユーザーキャッシュディレクトリ（#110）に保存する（2章の「最小限のダウンロード」方針）。
# 版とSHA256を固定し、同梱バイナリと違って取得結果が変わらないようにする（9章の決定論的出力）。
NOTO_SANS_JP_RELEASE_URL = "https://github.com/notofonts/noto-cjk/releases/download/Sans2.004/16_NotoSansJP.zip"
NOTO_SANS_JP_FILES = {
    "NotoSansJP-Regular.otf": "dff723ba59d57d136764a04b9b2d03205544f7cd785a711442d6d2d085ac5073",
    "NotoSansJP-Bold.otf": "1b0edfb500b73a4fa8a4fcaae1bbbd403994e08e73e3e0da37e70d3853f42c5f",
}

# コードブロック用の等幅フォント（Noto Sans Mono CJK JP。#511）。取得元は、Noto Sans JPと同じリリース（Sans2.004）。
# ライセンスも同じ（OFL-1.1）。コードの中の日本語も、半角の2倍の幅に揃う。Regular・Boldの両方を使う
# （コード内の太字を、合成ではなく本物のBoldで出すため）。
NOTO_SANS_MONO_JP_RELEASE_URL = "https://github.com/notofonts/noto-cjk/releases/download/Sans2.004/11_NotoSansMonoCJKjp.zip"
NOTO_SANS_MONO_JP_FILES = {
    "NotoSansMonoCJKjp-Regular.otf": "4d01725be822d144cf9a56ade981e6fb920cd7a610b8fc24cc601a920beea5b9",
    "NotoSansMonoCJKjp-Bold.otf": "dfdffe149bc6cbf52860dabd8b8dadbca40ae87a4fbe143b55c0258db2dadfb8",
}

# 呼び出し元が、同梱したフォントのフォルダを教える環境変数（#263）。ViewerのZIPは、Noto Sans JPを`fonts/`に同梱しており、
# Electronが、この変数で、ワーカーに教える。フォルダに、必要なフォントが揃っていれば、ダウンロードしない。
FONT_DIR_ENV = "TEXT_COMPOSITOR_FONT_DIR"


def _font_sets():
    """取得するフォントの組（表示名・zipのURL・ファイル名→SHA256）。テストが、定数を差し替えられるように、呼ぶたびに読む。"""
    return (
        ("Noto Sans JP", NOTO_SANS_JP_RELEASE_URL, NOTO_SANS_JP_FILES),
        ("Noto Sans Mono CJK JP", NOTO_SANS_MONO_JP_RELEASE_URL, NOTO_SANS_MONO_JP_FILES),
    )


def font_file_names():
    """PDFが使うフォントのファイル名すべて（取得・同梱の確認に使う）。"""
    return [name for _, _, files in _font_sets() for name in files]


def _fetch_font_set(label, url, files, missing, font_dir):
    """zipを取得して、`missing`のフォントだけを、SHA256を確かめて、`font_dir`に置く。"""
    _log_info(i18n.t("deps.downloading_font", label=label, dir=font_dir))
    zip_path = os.path.join(font_dir, "_download.zip")
    try:
        _download(url, zip_path)
        with zipfile.ZipFile(zip_path) as zf:
            for name in missing:
                data = zf.read(name)
                digest = hashlib.sha256(data).hexdigest()
                if digest != files[name]:
                    _error(i18n.t("deps.checksum_mismatch", name=name, expected=files[name], actual=digest))
                    sys.exit(1)
                with open(os.path.join(font_dir, name), "wb") as f:
                    f.write(data)
    except zipfile.BadZipFile as e:
        _error(i18n.t("deps.font_download_bad_zip", error=e))
        sys.exit(1)
    except OSError as e:
        _error(i18n.t("deps.font_download_failed", error=e))
        sys.exit(1)
    finally:
        if os.path.exists(zip_path):
            os.remove(zip_path)


def ensure_fonts():
    """Noto Sans JP（Regular/Bold）と、Noto Sans Mono CJK JP（Regular/Bold。#511）が、ユーザーキャッシュディレクトリの
    fonts/NotoSansJP/ になければダウンロードする。2回目以降のビルドはキャッシュを使い、ネットワークアクセスなしで
    完結する（#110）。フォルダの名前は、Noto Sans JPだけだった頃のまま（変えると、取得済みのフォントを、取り直すことになる）。
    環境変数`TEXT_COMPOSITOR_FONT_DIR`のフォルダに、フォントが揃っていれば、
    それを使う（ダウンロードしない。ViewerのZIPに同梱したフォント。#263）。"""
    names = font_file_names()
    bundled = os.environ.get(FONT_DIR_ENV)
    if bundled:
        if all(os.path.exists(os.path.join(bundled, name)) for name in names):
            return bundled
        # 同梱のフォルダが不完全なとき（配布物の不具合）は、黙って続けず、知らせてから、通常の取得へ進む
        _warn(i18n.t("deps.font_dir_incomplete", env=FONT_DIR_ENV, bundled=bundled, names=', '.join(names)))
    font_dir = os.path.join(_user_cache_dir(), "fonts", "NotoSansJP")
    os.makedirs(font_dir, exist_ok=True)

    for label, url, files in _font_sets():
        missing = [name for name in files if not os.path.exists(os.path.join(font_dir, name))]
        if missing:
            _fetch_font_set(label, url, files, missing, font_dir)

    return font_dir

# Mermaid公式配布の単一バンドルJS（UMD形式、全図種込み）。mermaid-cli丸ごと（npm依存ツリー約396MB）
# ではなくこのファイル単体（実測約5.5MB）だけを取得し、Playwright経由でヘッドレスブラウザに
# 読み込ませてmermaid.render()を直接呼び出す（仕様書11章、#35）。バージョン・SHA256を固定し、
# Noto Sans JPと同様に決定論的な取得結果にする（9章）。
MERMAID_JS_URL = "https://cdn.jsdelivr.net/npm/mermaid@12.3.0/dist/mermaid.min.js"
MERMAID_JS_SHA256 = "336df803d87a38b70a01e736e666c8f7601d2ce42f5e47c8fafe5d721074b9a3"

# 呼び出し元が、同梱したmermaid.min.jsのファイルを教える環境変数（#310）。ViewerのZIPは、これを`mermaid/`に
# 同梱しており、FONT_DIR_ENVと同じ仕組みで、ダウンロードせずに、これを使う。
MERMAID_JS_ENV = "TEXT_COMPOSITOR_MERMAID_JS"

def ensure_mermaid_js():
    """mermaid.min.jsがユーザーキャッシュディレクトリの mermaid/ になければダウンロードする。
    2回目以降のビルドはキャッシュを使い、ネットワークアクセスなしで完結する（#110）。環境変数
    `TEXT_COMPOSITOR_MERMAID_JS`のファイルがあれば、それを使う（ダウンロードしない。ViewerのZIPに
    同梱したもの。#310）。"""
    bundled = os.environ.get(MERMAID_JS_ENV)
    if bundled and os.path.isfile(bundled):
        return bundled

    return _ensure_verified_js(MERMAID_JS_URL, MERMAID_JS_SHA256, "mermaid", "mermaid.min.js")

# Vega・Vega-Lite公式配布の単一バンドルJS（UMD形式。どちらもBSD-3-Clause。#211）。合わせて実測約779KBで、
# Mermaidと同じヘッドレスブラウザに読み込ませて描画する。Vega-LiteはVegaへコンパイルされるため、両方を読み込む
# （Vega本体の仕様は、vega.min.jsだけで描ける）。バージョン・SHA256を固定し、Mermaidと同様に決定論的にする。
VEGA_JS_URL = "https://cdn.jsdelivr.net/npm/vega@6.4.0/build/vega.min.js"
VEGA_JS_SHA256 = "8f6a3587cf8d4f42c7e08120e3eb05d067e746d554e39d2dcf52acc0bd5ba28f"
VEGA_LITE_JS_URL = "https://cdn.jsdelivr.net/npm/vega-lite@6.5.0/build/vega-lite.min.js"
VEGA_LITE_JS_SHA256 = "83e215e84e308ee8688fa6503ba0f1cf8a3c05c0d61df2841a0b92bf86809e00"

# 確認済みのキャッシュのファイル（パス・更新時刻・サイズ）。プロセスの間は、同じファイルを、毎回ハッシュし直さない。
_verified_cache_files = set()


def _cache_file_name(filename, sha256):
    """キャッシュの名前に、固定したSHA256の先頭12文字を含める（`mermaid.min-a8a6a6f805b0.js`）。固定した版を上げると、
    名前が変わり、取得済みの古い版は、使われない（PlantUMLのjarと同じ考え方。#240・#597）。"""
    stem, ext = os.path.splitext(filename)
    return f"{stem}-{sha256[:12]}{ext}"


def _cached_file_matches(path, sha256):
    """キャッシュのファイルが、固定したSHA256と一致するか。一致の確認は、プロセスごとに1回（更新時刻かサイズが変わったら、もう一度）。"""
    stat = os.stat(path)
    token = (path, sha256, stat.st_mtime_ns, stat.st_size)
    if token in _verified_cache_files:
        return True
    with open(path, "rb") as f:
        ok = hashlib.sha256(f.read()).hexdigest() == sha256
    if ok:
        _verified_cache_files.add(token)
    return ok


def _ensure_verified_js(url, sha256, cache_subdir, filename):
    """urlのJSをユーザーキャッシュのcache_subdir/へ取得し、SHA256を確認して、パスを返す（2回目以降は、ネットワーク不要）。
    キャッシュの名前は、固定したSHA256を含む。同じ名前のファイルがあっても、一致を確認し、壊れていれば、取得し直す（#597）。"""
    cache_dir = os.path.join(_user_cache_dir(), cache_subdir)
    os.makedirs(cache_dir, exist_ok=True)
    js_path = os.path.join(cache_dir, _cache_file_name(filename, sha256))
    if os.path.exists(js_path):
        if _cached_file_matches(js_path, sha256):
            return js_path
        _log_info(i18n.t("deps.cache_stale", filename=filename))
        os.remove(js_path)

    _log_info(i18n.t("deps.downloading", what=filename, dir=cache_dir))
    try:
        _download(url, js_path)
    except OSError as e:
        _error(i18n.t("deps.download_failed", what=filename, error=e))
        sys.exit(1)

    with open(js_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != sha256:
        os.remove(js_path)
        _error(i18n.t("deps.checksum_mismatch", name=filename, expected=sha256, actual=digest))
        sys.exit(1)
    return js_path

# 呼び出し元が、同梱したvega.min.js・vega-lite.min.jsのフォルダを教える環境変数（#351）。ViewerのZIPは、これを`vega/`に
# 同梱しており、MERMAID_JS_ENVと同じ仕組みで、ダウンロードせずに、これを使う。
VEGA_JS_DIR_ENV = "TEXT_COMPOSITOR_VEGA_JS_DIR"

def ensure_vega_js():
    """(vega.min.jsのパス, vega-lite.min.jsのパス)を返す。無ければ、取得して、SHA256を確認する。
    環境変数`TEXT_COMPOSITOR_VEGA_JS_DIR`のフォルダに、2つのファイルがあれば、それを使う（ダウンロードしない。#351）。"""
    bundled = os.environ.get(VEGA_JS_DIR_ENV)
    if bundled:
        paths = (os.path.join(bundled, "vega.min.js"), os.path.join(bundled, "vega-lite.min.js"))
        if all(os.path.isfile(p) for p in paths):
            return paths
    return (_ensure_verified_js(VEGA_JS_URL, VEGA_JS_SHA256, "vega", "vega.min.js"),
            _ensure_verified_js(VEGA_LITE_JS_URL, VEGA_LITE_JS_SHA256, "vega", "vega-lite.min.js"))

# WaveDrom公式配布のブラウザ用JS（MIT。#299）。本体と、スキン（既定の見た目）の2ファイルで、合わせて実測約98KB。
# Mermaid・Vegaと同じヘッドレスブラウザに読み込ませて描画する。バージョン・SHA256を固定し、決定論的にする。
WAVEDROM_JS_URL = "https://cdn.jsdelivr.net/npm/wavedrom@3.8.0/wavedrom.min.js"
WAVEDROM_JS_SHA256 = "c02e6212b9515036b9531cb708996e95eef50bc8a030eb13d128c77b550a79e5"
WAVEDROM_SKIN_URL = "https://cdn.jsdelivr.net/npm/wavedrom@3.8.0/skins/default.js"
WAVEDROM_SKIN_SHA256 = "6d42a35297a5faa2e07e565ddc47dd6e1228af045881291a64a336b3f062d152"

# 呼び出し元が、同梱したdefault.js（スキン）・wavedrom.min.jsのフォルダを教える環境変数（#392）。ViewerのZIPは、これを`wavedrom/`に
# 同梱しており、VEGA_JS_DIR_ENVと同じ仕組みで、ダウンロードせずに、これを使う。
WAVEDROM_JS_DIR_ENV = "TEXT_COMPOSITOR_WAVEDROM_JS_DIR"

def ensure_wavedrom_js():
    """(スキンのパス, wavedrom.min.jsのパス)を返す。無ければ、取得して、SHA256を確認する。読み込む順序は、スキンが先。
    環境変数`TEXT_COMPOSITOR_WAVEDROM_JS_DIR`のフォルダに、2つのファイルがあれば、それを使う（ダウンロードしない。#392）。"""
    bundled = os.environ.get(WAVEDROM_JS_DIR_ENV)
    if bundled:
        paths = (os.path.join(bundled, "default.js"), os.path.join(bundled, "wavedrom.min.js"))
        if all(os.path.isfile(p) for p in paths):
            return paths
    return (_ensure_verified_js(WAVEDROM_SKIN_URL, WAVEDROM_SKIN_SHA256, "wavedrom", "default.js"),
            _ensure_verified_js(WAVEDROM_JS_URL, WAVEDROM_JS_SHA256, "wavedrom", "wavedrom.min.js"))

# Bytefield-svg公式配布のブラウザ用JS（EPL-2.0。#300）。ClojureScriptをコンパイルした、単一のUMDバンドルで、約1.1MB。
# Mermaid・Vega・WaveDromと同じヘッドレスブラウザに読み込ませ、`window.returnExports(source)`を呼ぶ。
# EPL-2.0は、弱いコピーレフト（ファイル単位）。改変せずに、実行時に取得して使うため、このツールのライセンス（MIT）には及ばない。
# バージョン・SHA256を固定し、決定論的にする。
BYTEFIELD_JS_URL = "https://cdn.jsdelivr.net/npm/bytefield-svg@1.12.0/lib.js"
BYTEFIELD_JS_SHA256 = "a1335c2eea405b6ff5f2fb230827802c2ac4c743380a6ef75cf156899e2e064a"

# 呼び出し元が、同梱したlib.jsのフォルダを教える環境変数（#300）。ViewerのZIPは、これを`bytefield/`に同梱している。
BYTEFIELD_JS_DIR_ENV = "TEXT_COMPOSITOR_BYTEFIELD_JS_DIR"

def ensure_bytefield_js():
    """lib.jsのパスを返す。無ければ、取得して、SHA256を確認する。
    環境変数`TEXT_COMPOSITOR_BYTEFIELD_JS_DIR`のフォルダに、lib.jsがあれば、それを使う（ダウンロードしない。#300）。"""
    bundled = os.environ.get(BYTEFIELD_JS_DIR_ENV)
    if bundled:
        path = os.path.join(bundled, "lib.js")
        if os.path.isfile(path):
            return path
    return _ensure_verified_js(BYTEFIELD_JS_URL, BYTEFIELD_JS_SHA256, "bytefield", "lib.js")

# ローカルにJava 11+が見つからない場合のみ取得するEclipse Temurin JRE（Adoptium配布、
# GPLv2+Classpath Exception。OpenJDK本体と同じライセンス系統で安心度が高い）。CI
# （GitHub Actions ubuntu-latest等）はJavaが標準搭載されているためこの取得は発生しない（#22）。
# バージョン・プラットフォーム別にURL・SHA256を固定し、決定論的な取得結果にする（9章）。
TEMURIN_JRE_RELEASE = "jdk-21.0.13.1+2"
TEMURIN_JRE_BASE_URL = "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/"
TEMURIN_JRE_TOP_DIR = "jdk-21.0.13.1+2-jre"
# Adoptiumは、21.0.13.1+2のWindows ARM（aarch64）向けJREを配布していない（前の版の21.0.12.1+1は、再リリースで配布していた。
# 公式のAPIでも、確認した）。ARMだけ、前のリリースのまま残し、ARMのパソコンで、JREを自動で取得できなくならないようにする（#255）。
# AdoptiumがARM向けを出したら、この例外をなくす。`check-pins.py`は、`TEMURIN_JRE_RELEASE`だけを見るため、この例外は、報告に出ない。
TEMURIN_JRE_RELEASE_OVERRIDES = {
    ("win32", "aarch64"): "jdk-21.0.12.1+1",
}
_TEMURIN_RELEASES_URL = "https://github.com/adoptium/temurin21-binaries/releases/download/"


def temurin_jre_release(key):
    """プラットフォーム（`_temurin_platform_key()`の値）に使うJREの、(リリース名, 取得先のURL, 展開先のフォルダ名)。
    例外（`TEMURIN_JRE_RELEASE_OVERRIDES`）がなければ、`TEMURIN_JRE_RELEASE`。"""
    release = TEMURIN_JRE_RELEASE_OVERRIDES.get(key, TEMURIN_JRE_RELEASE)
    return release, _TEMURIN_RELEASES_URL + release.replace("+", "%2B") + "/", f"{release}-jre"

# キー: (sys.platform判定用キー, platform.machine()正規化キー)。
# 値: (アーカイブファイル名, SHA256, アーカイブ形式, TEMURIN_JRE_TOP_DIR配下のjava実行ファイルへの相対パス)
TEMURIN_JRE_ASSETS = {
    ("win32", "x86_64"): ("OpenJDK21U-jre_x64_windows_hotspot_21.0.13.1_2.zip",
                           "e15ee1e54a5a3b38027a09cedfa87bc3348d7dd3ce50866dd3d9671d7fffc6c1",
                           "zip", ("bin", "java.exe")),
    ("win32", "aarch64"): ("OpenJDK21U-jre_aarch64_windows_hotspot_21.0.12.1_1.zip",
                            "e82cc17e0bf89a25b0b0ed106d072f2ea420587d0a6870534b71b1dce3ae28c3",
                            "zip", ("bin", "java.exe")),
    ("linux", "x86_64"): ("OpenJDK21U-jre_x64_linux_hotspot_21.0.13.1_2.tar.gz",
                           "18f44fab9065217f3ba61d0eef8a7b5f3c3713aa7293001b0d4ac10ede3850f0",
                           "tar.gz", ("bin", "java")),
    ("linux", "aarch64"): ("OpenJDK21U-jre_aarch64_linux_hotspot_21.0.13.1_2.tar.gz",
                            "52bc58323d9266538a6361a3cf8365fc1186dd9510d7f33f623681c4aabb7e72",
                            "tar.gz", ("bin", "java")),
    ("darwin", "x86_64"): ("OpenJDK21U-jre_x64_mac_hotspot_21.0.13.1_2.tar.gz",
                            "10cee6ba4cd83fd4613a3f0bb3ef9dddd68c68d5f3ccfcc7e456707c9e1eafe0",
                            "tar.gz", ("Contents", "Home", "bin", "java")),
    ("darwin", "aarch64"): ("OpenJDK21U-jre_aarch64_mac_hotspot_21.0.13.1_2.tar.gz",
                             "848feb1906c7de79de4f8391636042193fbd46eff86e26299506c4656f62c260",
                             "tar.gz", ("Contents", "Home", "bin", "java")),
}

def _temurin_platform_key():
    if sys.platform == "darwin":
        os_key = "darwin"
    elif sys.platform.startswith("linux"):
        os_key = "linux"
    else:
        os_key = "win32"
    machine = platform.machine().lower()
    arch_key = "aarch64" if machine in ("arm64", "aarch64") else "x86_64"
    return os_key, arch_key

def _jre_cache_root():
    return os.path.join(_user_cache_dir(), "jre")

def ensure_temurin_jre():
    """ユーザーキャッシュディレクトリの jre/ にEclipse Temurin JREが無ければダウンロード・
    展開する。java実行ファイルの絶対パスを返す。2回目以降のビルドはキャッシュを使い、
    ネットワークアクセスなしで完結する（find_system_java()でシステムJavaが見つからなかった
    場合のみ呼ばれる、#22、#110）。"""
    key = _temurin_platform_key()
    asset = TEMURIN_JRE_ASSETS.get(key)
    if asset is None:
        _error(i18n.t("deps.no_build_java", os=key[0], arch=key[1]))
        sys.exit(1)
    filename, sha256, archive_type, java_rel_parts = asset
    release, base_url, top_dir = temurin_jre_release(key)

    cache_root = _jre_cache_root()
    java_bin_path = os.path.join(cache_root, top_dir, *java_rel_parts)
    if os.path.exists(java_bin_path):
        return java_bin_path

    os.makedirs(cache_root, exist_ok=True)
    archive_path = os.path.join(cache_root, filename)
    _log_info(i18n.t("deps.not_found_downloading", tool="Java 11+", package="Eclipse Temurin JRE", release=release, dir=cache_root))
    try:
        _download(base_url + filename, archive_path)
    except OSError as e:
        _error(i18n.t("deps.download_failed", what="Eclipse Temurin JRE", error=e))
        sys.exit(1)

    with open(archive_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != sha256:
        os.remove(archive_path)
        _error(i18n.t("deps.checksum_mismatch", name=filename, expected=sha256, actual=digest))
        sys.exit(1)

    if archive_type == "zip":
        with zipfile.ZipFile(archive_path) as zf:
            zf.extractall(cache_root)
    else:
        with tarfile.open(archive_path, "r:gz") as tf:
            tf.extractall(cache_root)
    os.remove(archive_path)

    if not os.path.exists(java_bin_path):
        _error(i18n.t("deps.extract_no_binary", what="Eclipse Temurin JRE", path=java_bin_path))
        sys.exit(1)
    if key[0] != "win32":
        os.chmod(java_bin_path, 0o755)

    return java_bin_path

# PlantUML本体（MIT版。GPL/LGPL/Apache/EPL版と機能差はDITAA等ごく一部のみで、UML図生成は
# 100%対応。#22の調査でmit-light版はstdlib/クラウドアイコン素材と絵文字データのみが欠けることが
# 分かったが、Markdown原稿（GitHub管理・AI生成）には絵文字が含まれ得るため、フル機能のmit版を
# 採用する）。レイアウトエンジンはSmetana（純Java実装）を明示指定し、Graphviz(dot)実行ファイルへの
# 依存を避ける（-Playout=smetana）。バージョン・SHA256を固定し、決定論的な取得結果にする（9章）。
PLANTUML_JAR_URL = "https://github.com/plantuml/plantuml/releases/download/v1.2026.10/plantuml-mit-1.2026.10.jar"
PLANTUML_JAR_SHA256 = "30a66b81a16127fd3ec560992f31964fe9ae3f1233c614ef4558a4558a21489e"

def ensure_plantuml_jar():
    """plantuml.jarがユーザーキャッシュディレクトリの plantuml/ になければダウンロードする。
    2回目以降のビルドはキャッシュを使い、ネットワークアクセスなしで完結する（#110）。"""
    cache_dir = os.path.join(_user_cache_dir(), "plantuml")
    os.makedirs(cache_dir, exist_ok=True)
    # 版を含むファイル名（plantuml-mit-<版>.jar）で保存する。固定名にすると、版を上げても、取得済みの
    # 古いjarが使われ続け、脆弱性の修正が利用者に届かない（#240）。
    jar_path = os.path.join(cache_dir, os.path.basename(PLANTUML_JAR_URL))
    if os.path.exists(jar_path):
        return jar_path

    _log_info(i18n.t("deps.downloading", what="plantuml.jar", dir=cache_dir))
    try:
        _download(PLANTUML_JAR_URL, jar_path)
    except OSError as e:
        _error(i18n.t("deps.download_failed", what="plantuml.jar", error=e))
        sys.exit(1)

    with open(jar_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != PLANTUML_JAR_SHA256:
        os.remove(jar_path)
        _error(i18n.t("deps.checksum_mismatch", name="plantuml.jar", expected=PLANTUML_JAR_SHA256, actual=digest))
        sys.exit(1)

    return jar_path

# Structurizr CLI（公式、Apache-2.0）。C4モデルのDSLを検証し、PlantUML/Mermaid/dot等へ書き出す
# （#212）。公式配布物は約99MBだが、実際に使うのは.dslテキスト形式の解析・書き出しに要る
# 一部のjar（約14MB）のみで、残りはKotlin/JRuby/Groovyスクリプト形式のワークスペース定義
# （.kts/.rb/.groovy、本ツールでは使わない）向けである。個別jarをMaven Centralから取得し直すと
# 十数個のSHA256を別途固定する必要があり保守コストが増えるため、既存のplantuml.jar/D2と同じ
# 「1URL・1SHA256」の単純な形を優先し、公式zipをそのまま1つの取得物として固定する（Mermaidの
# 自動取得（既定false、約700MB）と同じ「重いため既定オフ」の位置づけにする。#22の設計議論を踏襲）。
STRUCTURIZR_CLI_RELEASE = "v2025.11.09"
STRUCTURIZR_CLI_URL = f"https://github.com/structurizr/cli/releases/download/{STRUCTURIZR_CLI_RELEASE}/structurizr-cli.zip"
STRUCTURIZR_CLI_SHA256 = "f5365a463fc44d539ed19bec00c48ba1e1ecda0ccfd1ba40d2e7472d264eb79a"

def _structurizr_cli_cache_root():
    return os.path.join(_user_cache_dir(), "structurizr-cli", STRUCTURIZR_CLI_RELEASE)

def _structurizr_cli_lib_dir(cache_root):
    return os.path.join(cache_root, "lib")

def ensure_structurizr_cli():
    """structurizr-cli一式（lib/配下の全jar）がユーザーキャッシュディレクトリの
    structurizr-cli/<版>/ になければダウンロード・展開する。lib/ディレクトリの絶対パスを返す
    （呼び出し側が`java -cp <このパス>/* ...`で使う）。2回目以降のビルドはキャッシュを使い、
    ネットワークアクセスなしで完結する（#110）。"""
    cache_root = _structurizr_cli_cache_root()
    lib_dir = _structurizr_cli_lib_dir(cache_root)
    if os.path.isdir(lib_dir):
        return lib_dir

    os.makedirs(cache_root, exist_ok=True)
    zip_path = os.path.join(cache_root, "_download.zip")
    _log_info(i18n.t("deps.downloading_structurizr", release=STRUCTURIZR_CLI_RELEASE, dir=cache_root))
    try:
        _download(STRUCTURIZR_CLI_URL, zip_path)
    except OSError as e:
        _error(i18n.t("deps.download_failed", what="structurizr-cli", error=e))
        sys.exit(1)

    with open(zip_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != STRUCTURIZR_CLI_SHA256:
        os.remove(zip_path)
        _error(i18n.t("deps.checksum_mismatch", name="structurizr-cli.zip", expected=STRUCTURIZR_CLI_SHA256, actual=digest))
        sys.exit(1)

    try:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(cache_root)
    except zipfile.BadZipFile as e:
        _error(i18n.t("deps.extract_bad_zip", what="structurizr-cli", error=e))
        sys.exit(1)
    finally:
        os.remove(zip_path)

    if not os.path.isdir(lib_dir):
        _error(i18n.t("deps.extract_no_dir", what="structurizr-cli", path=lib_dir))
        sys.exit(1)
    return lib_dir

# D2公式CLIバイナリ（Go製、単一実行ファイル、外部ランタイム不要）。mermaid/plantumlと同じ設計方針
# （#90）で、GitHub Releasesから取得しSHA256を固定した上でtool_dir配下にキャッシュする。
# バージョン・SHA256を固定し、決定論的な取得結果にする（9章）。SHA256は公式リリースの
# SHA256SUMSアセットから取得した値（https://github.com/d2lang/d2/releases/tag/v0.9.0）。
D2_RELEASE = "v0.9.0"
D2_BASE_URL = f"https://github.com/d2lang/d2/releases/download/{D2_RELEASE}/"
D2_TOP_DIR = f"d2-{D2_RELEASE}"
D2_ASSETS = {
    ("win32", "x86_64"): ("d2-v0.9.0-windows-amd64.tar.gz",
                           "5f63b643de8f5a6dfb922d172e1b5496e4caf47497c33c4427cf1127f28c340f"),
    ("win32", "aarch64"): ("d2-v0.9.0-windows-arm64.tar.gz",
                           "dd05cab459410c287d7ca3eb9cf78145a071742ee8e1b81a0122f84f471883e1"),
    ("linux", "x86_64"): ("d2-v0.9.0-linux-amd64.tar.gz",
                          "5669ddc46b99e942cc96078f4a4e36d5e62103348f4c05179ede27802fdd87a9"),
    ("linux", "aarch64"): ("d2-v0.9.0-linux-arm64.tar.gz",
                           "ac2c028697199479acb321db1e3d68caee9f2ba492ed73caa3cd13f3829bf913"),
    ("darwin", "x86_64"): ("d2-v0.9.0-macos-amd64.tar.gz",
                           "cad39576a480d6bb02ea142fef1726647914b0d2da51ccc9b30b660a2b1babf0"),
    ("darwin", "aarch64"): ("d2-v0.9.0-macos-arm64.tar.gz",
                            "eaf6c0c143e56dd9fa97bfb6df25ea9c1ebce40245f056a0768cf1a6c15d3064"),
}

def _d2_cache_root():
    return os.path.join(_user_cache_dir(), "d2")

def _d2_bin_path(cache_root, os_key):
    exe = "d2.exe" if os_key == "win32" else "d2"
    return os.path.join(cache_root, D2_TOP_DIR, "bin", exe)

def ensure_d2_binary():
    """ユーザーキャッシュディレクトリの d2/ にD2公式CLIバイナリが無ければダウンロード・展開する。
    d2実行ファイルの絶対パスを返す。2回目以降のビルドはキャッシュを使い、ネットワークアクセス
    なしで完結する（find_system_d2()でシステムのdコマンドが見つからなかった場合のみ呼ばれる、
    #90）。プラットフォーム判定は_temurin_platform_key()を共用する（OS/CPUアーキテクチャの
    検出ロジックはD2固有の事情が無く、Temurin JRE用のものと同一のため）。"""
    key = _temurin_platform_key()
    asset = D2_ASSETS.get(key)
    if asset is None:
        _error(i18n.t("deps.no_build_d2", os=key[0], arch=key[1]))
        sys.exit(1)
    filename, sha256 = asset

    cache_root = _d2_cache_root()
    d2_bin_path = _d2_bin_path(cache_root, key[0])
    if os.path.exists(d2_bin_path):
        return d2_bin_path

    os.makedirs(cache_root, exist_ok=True)
    archive_path = os.path.join(cache_root, filename)
    _log_info(i18n.t("deps.not_found_downloading", tool="D2", package="D2 CLI", release=D2_RELEASE, dir=cache_root))
    try:
        _download(D2_BASE_URL + filename, archive_path)
    except OSError as e:
        _error(i18n.t("deps.download_failed", what="D2 CLI", error=e))
        sys.exit(1)

    with open(archive_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != sha256:
        os.remove(archive_path)
        _error(i18n.t("deps.checksum_mismatch", name=filename, expected=sha256, actual=digest))
        sys.exit(1)

    with tarfile.open(archive_path, "r:gz") as tf:
        tf.extractall(cache_root)
    os.remove(archive_path)

    if not os.path.exists(d2_bin_path):
        _error(i18n.t("deps.extract_no_binary", what="D2 CLI", path=d2_bin_path))
        sys.exit(1)
    if key[0] != "win32":
        os.chmod(d2_bin_path, 0o755)

    return d2_bin_path


# OpenSysMLの`sysml`コマンド（Apache-2.0。標準ライブラリはEPL-2.0、libavoidはLGPL。#656）。pip版は再配布せず、
# 実行時に公式のGitHub Releasesから取得する（Obunzuは、同梱する。#687）。SHA256は、リリースの各アセットのdigestの値（#665）。
SYSML_RELEASE = "v0.13.0"
SYSML_BASE_URL = f"https://github.com/Open-MBEE/OpenSysML/releases/download/{SYSML_RELEASE}/"
SYSML_ASSETS = {
    ("win32", "x86_64"): ("sysml-windows-amd64.zip",
                           "f2b4f37dd47bd112d949ebb6aa57dacabc1e23d6aab3d73d6446e7792723ba00"),
    ("linux", "x86_64"): ("sysml-linux-amd64.tar.gz",
                          "d62166d9d2757c5a0e7e0ce589d44e922f96b0ad71e211a7d56aa4fdce161740"),
    ("linux", "aarch64"): ("sysml-linux-arm64.tar.gz",
                           "dd483572474b4b7f7429b6e9e0f4ade5bbaf2d603873f141a4932b343b7fb9f3"),
    ("darwin", "x86_64"): ("sysml-darwin-amd64.tar.gz",
                           "71578e47c24b8f3e3d44e0f9000ad312efbcefd67ce2cbbaa6d800a81ad87a87"),
    ("darwin", "aarch64"): ("sysml-darwin-arm64.tar.gz",
                            "6396c8a76f4dc6fb6844573b17db931855b4e5fa13f615f132096209269a1f3a"),
}


# Obunzu（Viewer）が、配布物に同梱した`sysml`の場所を教える環境変数（#687）
BUNDLED_SYSML_BIN_ENV = "TEXT_COMPOSITOR_SYSML_BIN"


def bundled_sysml_bin():
    path = os.environ.get(BUNDLED_SYSML_BIN_ENV)
    return path if path and os.path.isfile(path) else None


def find_system_sysml():
    return shutil.which("sysml")


def _extract_sysml(archive_path, dest):
    """アーカイブの中の実行ファイル1つだけを、destへ書き出す（全体は展開しない）。"""
    if archive_path.endswith(".zip"):
        with zipfile.ZipFile(archive_path) as archive:
            names = [n for n in archive.namelist() if os.path.basename(n).startswith("sysml")]
            data = archive.read(names[0]) if len(names) == 1 else None
    else:
        with tarfile.open(archive_path, "r:gz") as archive:
            members = [m for m in archive.getmembers() if m.isfile() and os.path.basename(m.name).startswith("sysml")]
            data = archive.extractfile(members[0]).read() if len(members) == 1 else None
    if data is None:
        _error(i18n.t("deps.sysml_archive_bad", path=archive_path))
        sys.exit(1)
    with open(dest + ".part", "wb") as f:
        f.write(data)
    os.chmod(dest + ".part", 0o755)
    os.replace(dest + ".part", dest)


def ensure_sysml_binary():
    """ユーザーキャッシュの sysml/ に無ければ、取得してSHA256を検証し、実行ファイルのパスを返す。"""
    key = _temurin_platform_key()
    asset = SYSML_ASSETS.get(key)
    if asset is None:
        _error(i18n.t("deps.no_build_sysml", os=key[0], arch=key[1]))
        sys.exit(1)
    filename, sha256 = asset
    folder = os.path.join(_user_cache_dir(), "sysml", SYSML_RELEASE)
    bin_path = os.path.join(folder, "sysml.exe" if key[0] == "win32" else "sysml")
    if os.path.exists(bin_path):
        return bin_path
    os.makedirs(folder, exist_ok=True)
    archive_path = os.path.join(folder, filename)
    _log_info(i18n.t("deps.not_found_downloading", tool="sysml", package="OpenSysML", release=SYSML_RELEASE, dir=folder))
    try:
        _download(SYSML_BASE_URL + filename, archive_path)
    except OSError as e:
        _error(i18n.t("deps.download_failed", what="sysml", error=e))
        sys.exit(1)
    with open(archive_path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != sha256:
        os.remove(archive_path)
        _error(i18n.t("deps.checksum_mismatch", name=filename, expected=sha256, actual=digest))
        sys.exit(1)
    _extract_sysml(archive_path, bin_path)
    os.remove(archive_path)
    return bin_path
