"""実行環境の前提を事前確認する`--check-env`（#37）と、ビルド時のTypstバージョン確認（#49）。"""
import os
import re
import sys
import importlib.metadata
from collections import namedtuple
from text_compositor.config import _load_project_config, yaml
from text_compositor.deps import D2_ASSETS, font_file_names, TEMURIN_JRE_ASSETS, temurin_jre_release, _d2_bin_path, _d2_cache_root, _jre_cache_root, _structurizr_cli_cache_root, _structurizr_cli_lib_dir, _temurin_platform_key, _user_cache_dir, find_system_browser, find_system_d2, find_system_java, find_system_sysml, bundled_sysml_bin, SYSML_ASSETS, SYSML_RELEASE
from text_compositor.log import _warn
from text_compositor import i18n

def _typst_version_info(repo_root):
    """typstのインストール済みバージョンと、requirements.txtでピン留めされたバージョンを返す
    （#49のビルド時チェックと#37の--check-envで共用する）。requirements.txtが無い/`typst`の
    行が無い場合、pinned側はNoneになる。repo_rootは「クローンして直接叩く」場合のリポジトリ
    ルート（pipインストール後は同梱されないため、requirements.txtは見つからず自然にスキップ
    される、#111）。"""
    try:
        installed_version = importlib.metadata.version("typst")
    except importlib.metadata.PackageNotFoundError:
        installed_version = None

    requirements_path = os.path.join(repo_root, "requirements.txt")
    pinned_version = None
    if os.path.exists(requirements_path):
        with open(requirements_path, "r", encoding="utf-8") as f:
            requirements_text = f.read()
        m = re.search(r'^typst==([\w.]+)', requirements_text, re.MULTILINE)
        if m:
            pinned_version = m.group(1)
    return installed_version, pinned_version

def check_typst_version(repo_root):
    """requirements.txtでピン留めされたtypstのバージョンと、実際にインストールされている
    バージョンが一致するかを確認する（#49）。9章の決定論的出力の前提が崩れていないかの
    簡易チェック。不一致でも警告のみでビルドは継続する（Fail-fastにはしない）。
    毎回のビルド時に自動実行される。requirements.txtが見つからない、または`typst`の行が
    無い場合は何もしない（将来pipインストール化された場合等を想定）。"""
    installed_version, pinned_version = _typst_version_info(repo_root)
    if installed_version and pinned_version and installed_version != pinned_version:
        _warn(i18n.t("env.typst_version_mismatch", installed=installed_version, pinned=pinned_version))

# 実行環境の前提を事前確認する`--check-env`（#37）。status: "OK"/"WARN"/"NG"。
# NGはこのままではビルドが失敗する状態、WARNは動作はするが何か（自動ダウンロード等）が
# 起きる状態、を表す。ビルド失敗時の原因切り分け（該当項目だけの再チェック）にも使う。
CheckResult = namedtuple("CheckResult", ["name", "status", "message"])

def _is_store_python_base(base_prefix):
    """base_prefixがMicrosoft Store版Pythonのインストール先かどうかを判定する（#138）。
    Store版Pythonは`C:\\Program Files\\WindowsApps\\<Publisher>.<Name>_...`配下にインストール
    される。venv/pipxが作る`python.exe`はCPython本体のコピーではなく別物の小さなランチャー
    （venvlauncher）で、`pyvenv.cfg`の`home`を通じて実行時にこのインストール先を参照しにいく
    ため、venv/pipx環境の内部であってもここが判定対象になる（実機検証済み）。"""
    return sys.platform == "win32" and "\\windowsapps\\" in base_prefix.lower()

def _check_isolated_env():
    """Windows + Microsoft Store版Pythonでは、ファイルシステムの透過的なリダイレクトにより、
    サブプロセス（PlantUML用のJava等）がキャッシュファイルを見失う既知の問題がある（実機で
    確認済み、#113）。venv/pipxで作った`python.exe`（venvlauncher）も、`pyvenv.cfg`の`home`を
    通じて結局Store版Pythonのインストール先を参照し続けるため、venv/pipxで隔離してもこの問題を
    回避できないことが判明した（実機検証済み、#138）。そのため「隔離環境を使っているか」では
    なく「ベースのPythonがStore版かどうか」を直接判定し、Store版なら隔離環境の有無に関わらず
    NGとする。隔離環境の使用自体は（Store版でなければ）引き続き一般的なベストプラクティスとして
    WARNで推奨する。"""
    base_prefix = sys.base_prefix
    if _is_store_python_base(base_prefix):
        return CheckResult("isolated environment", "NG",
                            i18n.t("env.store_python", base_prefix=base_prefix))
    if sys.prefix != sys.base_prefix:
        return CheckResult("isolated environment", "OK", i18n.t("env.isolated"))
    return CheckResult("isolated environment", "WARN",
                        i18n.t("env.not_isolated"))

def _check_pyyaml(config_path):
    """PyYAML（`import yaml`、ファイル冒頭でオプショナルインポート）の導入状況を確認する。
    YAML形式のconfigを使う場合のみ必須（JSON設定なら不要）。config未指定時は既定の
    探索対象がYAMLのため、YAML想定として扱う。"""
    uses_yaml = config_path is None or config_path.lower().endswith((".yaml", ".yml"))
    if yaml is not None:
        return CheckResult("PyYAML", "OK", i18n.t("env.installed"))
    if uses_yaml:
        return CheckResult("PyYAML", "NG", i18n.t("env.pyyaml_needed"))
    return CheckResult("PyYAML", "OK", i18n.t("env.pyyaml_not_needed"))

def _check_typst_env(repo_root):
    installed_version, pinned_version = _typst_version_info(repo_root)
    if pinned_version is None:
        return CheckResult("typst", "OK", i18n.t("env.typst_no_pin", version=installed_version))
    if installed_version == pinned_version:
        return CheckResult("typst", "OK", i18n.t("env.typst_matches", version=installed_version))
    return CheckResult("typst", "WARN", i18n.t("env.typst_mismatch", version=installed_version, pinned=pinned_version))

def _check_font_cache():
    font_dir = os.path.join(_user_cache_dir(), "fonts", "NotoSansJP")
    missing = [name for name in font_file_names() if not os.path.exists(os.path.join(font_dir, name))]
    if not missing:
        return CheckResult("Noto Sans JP font", "OK", i18n.t("env.cached_under", path=font_dir))
    return CheckResult("Noto Sans JP font", "WARN", i18n.t("env.font_not_cached"))

def _check_mermaid(mermaid_enabled, mermaid_auto_download):
    if not mermaid_enabled:
        return CheckResult("mermaid", "OK", i18n.t("env.disabled", setting='plugins.mermaid'))
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return CheckResult("mermaid", "NG", i18n.t("env.playwright_missing"))
    browser_path = find_system_browser()
    if browser_path:
        return CheckResult("mermaid", "OK", i18n.t("env.browser_found", path=browser_path))
    if mermaid_auto_download:
        return CheckResult("mermaid", "WARN",
                            i18n.t("env.chromium_download"))
    return CheckResult("mermaid", "NG",
                        i18n.t("env.browser_missing"))

def _check_plantuml(plantuml_enabled, plantuml_auto_download):
    if not plantuml_enabled:
        return CheckResult("plantuml", "OK", i18n.t("env.disabled", setting='plugins.plantuml'))
    java_path = find_system_java()
    if java_path:
        return CheckResult("plantuml", "OK", i18n.t("env.java_found", path=java_path))
    key = _temurin_platform_key()
    asset = TEMURIN_JRE_ASSETS.get(key)
    if asset:
        _, _, _, java_rel_parts = asset
        java_bin_path = os.path.join(_jre_cache_root(), temurin_jre_release(key)[2], *java_rel_parts)
        if os.path.exists(java_bin_path):
            return CheckResult("plantuml", "OK", i18n.t("env.jre_cached", path=_jre_cache_root()))
    if plantuml_auto_download:
        return CheckResult("plantuml", "WARN",
                            i18n.t("env.jre_download", label='plantuml'))
    return CheckResult("plantuml", "NG",
                        i18n.t("env.java_missing", setting='plugins.plantuml_auto_download'))

def _check_structurizr(structurizr_enabled, structurizr_auto_download):
    """plugins.structurizr_auto_downloadは、Java（PlantUMLと共用）・structurizr-cli本体の、
    どちらの自動取得も併せて制御する（structurizrを使うプロジェクトが常にPlantUMLも有効とは
    限らないため、plugins.plantuml_auto_downloadとは独立させる）。"""
    if not structurizr_enabled:
        return CheckResult("structurizr", "OK", i18n.t("env.disabled", setting='plugins.structurizr'))
    java_path = find_system_java()
    if not java_path:
        key = _temurin_platform_key()
        asset = TEMURIN_JRE_ASSETS.get(key)
        cached = asset and os.path.exists(os.path.join(_jre_cache_root(), temurin_jre_release(key)[2], *asset[3]))
        if not cached:
            if structurizr_auto_download:
                return CheckResult("structurizr", "WARN",
                                    i18n.t("env.jre_download", label='structurizr'))
            return CheckResult("structurizr", "NG",
                                i18n.t("env.java_missing", setting='plugins.structurizr_auto_download'))
    lib_dir = _structurizr_cli_lib_dir(_structurizr_cli_cache_root())
    if os.path.isdir(lib_dir):
        return CheckResult("structurizr", "OK", i18n.t("env.structurizr_cached", path=lib_dir))
    if structurizr_auto_download:
        return CheckResult("structurizr", "WARN",
                            i18n.t("env.structurizr_download"))
    return CheckResult("structurizr", "NG",
                        i18n.t("env.structurizr_missing"))

def _check_d2(d2_enabled, d2_auto_download):
    if not d2_enabled:
        return CheckResult("d2", "OK", i18n.t("env.disabled", setting='plugins.d2'))
    d2_path = find_system_d2()
    if d2_path:
        return CheckResult("d2", "OK", i18n.t("env.d2_found", path=d2_path))
    key = _temurin_platform_key()
    asset = D2_ASSETS.get(key)
    if asset:
        d2_bin_path = _d2_bin_path(_d2_cache_root(), key[0])
        if os.path.exists(d2_bin_path):
            return CheckResult("d2", "OK", i18n.t("env.d2_cached", path=_d2_cache_root()))
    if d2_auto_download:
        return CheckResult("d2", "WARN",
                            i18n.t("env.d2_download"))
    return CheckResult("d2", "NG",
                        i18n.t("env.d2_missing"))

def _check_sysml(sysml_enabled, sysml_auto_download):
    if not sysml_enabled:
        return CheckResult("sysml", "OK", i18n.t("env.disabled", setting='plugins.sysml'))
    if bundled_sysml_bin():
        return CheckResult("sysml", "OK", i18n.t("env.sysml_bundled", path=bundled_sysml_bin()))
    sysml_path = find_system_sysml()
    if sysml_path:
        return CheckResult("sysml", "OK", i18n.t("env.sysml_found", path=sysml_path))
    key = _temurin_platform_key()
    if key not in SYSML_ASSETS:
        return CheckResult("sysml", "NG", i18n.t("env.sysml_no_build"))
    exe = "sysml.exe" if key[0] == "win32" else "sysml"
    cached = os.path.join(_user_cache_dir(), "sysml", SYSML_RELEASE, exe)
    if os.path.exists(cached):
        return CheckResult("sysml", "OK", i18n.t("env.sysml_cached", path=cached))
    if sysml_auto_download:
        return CheckResult("sysml", "WARN", i18n.t("env.sysml_download"))
    return CheckResult("sysml", "NG", i18n.t("env.sysml_missing"))

def _check_diagram_trim(diagram_trim_enabled):
    """plugins.diagram_trim: trueは、resvg_py・Pillowという追加のpipパッケージを要る（#315）。
    どちらもopt-inの依存で、requirements.txtには含めていない（プラグインを使わないプロジェクトに
    要らないダウンロードを強いないため）。"""
    if not diagram_trim_enabled:
        return CheckResult("diagram_trim", "OK", i18n.t("env.disabled", setting='plugins.diagram_trim'))
    try:
        import resvg_py  # noqa: F401
        import PIL  # noqa: F401
    except ImportError as e:
        return CheckResult("diagram_trim", "NG",
                            i18n.t("env.trim_missing", error=e))
    return CheckResult("diagram_trim", "OK", i18n.t("env.trim_ok"))

def run_env_check(repo_root, config_path):
    """`--check-env`本体。configを指定すればそのplugins設定を反映し、未指定なら全項目を
    既定値（すべて有効）でチェックする。実際のビルドは行わない。戻り値はexit code
    （NGが1件でもあれば1、無ければ0。WARNのみ・全部OKなら0）。"""
    if config_path is not None:
        _project_dir, config, _chapters = _load_project_config(config_path)
        plugins_config = config.get("plugins") or {}
    else:
        plugins_config = {}
    mermaid_enabled = bool(plugins_config.get("mermaid", True))
    mermaid_auto_download = bool(plugins_config.get("mermaid_auto_download", False))
    plantuml_enabled = bool(plugins_config.get("plantuml", True))
    plantuml_auto_download = bool(plugins_config.get("plantuml_auto_download", True))
    d2_enabled = bool(plugins_config.get("d2", True))
    d2_auto_download = bool(plugins_config.get("d2_auto_download", True))
    structurizr_enabled = bool(plugins_config.get("structurizr", False))
    structurizr_auto_download = bool(plugins_config.get("structurizr_auto_download", True))
    sysml_enabled = bool(plugins_config.get("sysml", False))
    sysml_auto_download = bool(plugins_config.get("sysml_auto_download", True))
    diagram_trim_enabled = bool(plugins_config.get("diagram_trim", False))

    results = [
        _check_isolated_env(),
        _check_pyyaml(config_path),
        _check_typst_env(repo_root),
        _check_font_cache(),
        _check_mermaid(mermaid_enabled, mermaid_auto_download),
        _check_plantuml(plantuml_enabled, plantuml_auto_download),
        _check_d2(d2_enabled, d2_auto_download),
        _check_structurizr(structurizr_enabled, structurizr_auto_download),
        _check_sysml(sysml_enabled, sysml_auto_download),
        _check_diagram_trim(diagram_trim_enabled),
    ]
    _print_check_results(results)
    return 1 if any(r.status == "NG" for r in results) else 0

def _print_check_results(results):
    for r in results:
        print(f"[{r.status}] {r.name}: {r.message}")
    counts = {"OK": 0, "WARN": 0, "NG": 0}
    for r in results:
        counts[r.status] += 1
    print("\n" + i18n.t("env.summary", ok=counts['OK'], warn=counts['WARN'], ng=counts['NG']))
