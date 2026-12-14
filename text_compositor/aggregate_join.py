"""`aggregate`章の表（列の設定#65、テスト仕様と結果の結合#66）をTypstへ変換する。"""
import os
import re
import sys
import json
from collections import Counter

from text_compositor.config import yaml
from text_compositor import i18n
from text_compositor.log import _error, _warn
from text_compositor.typst_literal import insert_soft_break_hints

# columns省略時の列。#65以前の固定の5列と、見出し・幅・揃え・描画を同じにする（後方互換）。
_DEFAULT_AGGREGATE_COLUMNS = [
    {"key": "id", "title": "ID", "width": "auto", "align": "center", "markdown": False},
    {"key": "title", "title": "Title", "width": "1fr", "align": "left", "markdown": False},
    {"key": "priority", "title": "Priority", "width": "auto", "align": "center", "markdown": False},
    {"key": "steps", "title": "Steps", "width": "2fr", "align": "left", "markdown": True},
    {"key": "expected", "title": "Expected", "width": "2fr", "align": "left", "markdown": True},
]
_AGGREGATE_ALIGNS = ("left", "center", "right")
_AGGREGATE_WIDTH_RE = re.compile(r"auto|\d+(\.\d+)?fr")
_JOIN_KEYS = ("aggregate", "key", "runs", "missing", "columns", "skip_missing", "summary", "retired", "rev")
_JOIN_RUNS = ("latest", "all")
_SUMMARY_KEYS = ("show", "position", "title", "by", "order", "missing_label", "rate", "classes", "group_by")
_SUMMARY_CLASSES = ("pass", "fail", "pending", "excluded")
_UNFILLED_LABEL = "（未記入）"   # 集計で、`by`のキーに値が無い結果を数える区分

def _parse_aggregate_columns(value, where):
    """aggregateの`columns`（#65）を検証し、正規化した列のリストを返す。省略（None）は既定の5列。
    誤りは描画の前にFail-fastで報告する（keyなし・width/alignの不正・keyの重複・空のリスト）。"""
    if value is None:
        return [dict(c) for c in _DEFAULT_AGGREGATE_COLUMNS]
    if not isinstance(value, list) or not value:
        _error(i18n.t("aggregate.columns_empty", where=where))
        sys.exit(1)
    columns, seen = [], set()
    for i, col in enumerate(value, 1):
        label = f"{where}: columns[{i}]"
        if not isinstance(col, dict):
            _error(i18n.t("aggregate.column_not_mapping", where=label))
            sys.exit(1)
        unknown = sorted(str(k) for k in col if k not in ("key", "title", "width", "align", "markdown"))
        if unknown:
            _error(i18n.t("aggregate.unknown_keys", where=label, unknown=', '.join(unknown), allowed="key, title, width, align, markdown"))
            sys.exit(1)
        key = col.get("key")
        if not isinstance(key, str) or not key:
            _error(i18n.t("aggregate.column_key_required", where=label))
            sys.exit(1)
        if key in seen:
            _error(i18n.t("aggregate.duplicate_key", where=label, id_key=key))
            sys.exit(1)
        seen.add(key)
        width = col.get("width", "1fr")
        if not isinstance(width, str) or not _AGGREGATE_WIDTH_RE.fullmatch(width):
            _error(i18n.t("aggregate.bad_width", where=label, value=width))
            sys.exit(1)
        align = col.get("align", "left")
        if align not in _AGGREGATE_ALIGNS:
            _error(i18n.t("aggregate.must_be_one_of", where=label, name="align", choices=', '.join(_AGGREGATE_ALIGNS), value=align))
            sys.exit(1)
        markdown = col.get("markdown", False)
        if not isinstance(markdown, bool):
            _error(i18n.t("aggregate.must_be_bool", where=label, name="markdown", value=markdown))
            sys.exit(1)
        columns.append({"key": key, "title": str(col.get("title", key)), "width": width,
                        "align": align, "markdown": markdown})
    return columns

_FONT_SIZE_RE = re.compile(r"\d+(\.\d+)?pt")

def _parse_aggregate_font_size(value, where):
    """aggregateの`font_size`（#484）を検証して返す。`8pt`・`7.5pt`のように、数値＋ptのみ
    （front-matterのfont_sizeと同じ書式）。省略（None）はNone＝本文と同じ大きさ。"""
    if value is None:
        return None
    if not isinstance(value, str) or not _FONT_SIZE_RE.fullmatch(value):
        _error(i18n.t("aggregate.bad_font_size", where=where, value=value))
        sys.exit(1)
    return value

def _parse_aggregate_join(value, where):
    """aggregateの`join`（#66）を検証し、正規化したdictを返す。結果の列（columns）は必須で、
    既定の列は無い（結果のキーは、利用者ごとに違うため）。"""
    where = f"{where}: join"
    if not isinstance(value, dict):
        _error(i18n.t("aggregate.must_be_mapping", where=where))
        sys.exit(1)
    unknown = sorted(str(k) for k in value if k not in _JOIN_KEYS)
    if unknown:
        _error(i18n.t("aggregate.unknown_keys", where=where, unknown=', '.join(unknown), allowed=', '.join(_JOIN_KEYS)))
        sys.exit(1)
    directory = value.get("aggregate")
    if not isinstance(directory, str) or not directory:
        _error(i18n.t("aggregate.join_needs_aggregate", where=where))
        sys.exit(1)
    key = value.get("key", "id")
    if not isinstance(key, str) or not key:
        _error(i18n.t("aggregate.must_be_nonempty_string", where=where, name="key", value=key))
        sys.exit(1)
    runs = value.get("runs", "latest")
    if runs not in _JOIN_RUNS:
        _error(i18n.t("aggregate.must_be_one_of", where=where, name="runs", choices=', '.join(_JOIN_RUNS), value=runs))
        sys.exit(1)
    missing = value.get("missing", "")
    if not isinstance(missing, str):
        _error(i18n.t("aggregate.must_be_string", where=where, name="missing", value=missing))
        sys.exit(1)
    if value.get("columns") is None:
        _error(i18n.t("aggregate.join_needs_columns", where=where))
        sys.exit(1)
    skip_missing = value.get("skip_missing", False)
    if not isinstance(skip_missing, bool):
        _error(i18n.t("aggregate.must_be_bool", where=where, name="skip_missing", value=skip_missing))
        sys.exit(1)
    summary = _parse_summary(value.get("summary"), where)
    retired = _parse_retired(value.get("retired"), where)
    rev = _parse_rev(value.get("rev"), where)
    summary["rev_label"] = rev["label"] if rev else None   # 「要再実施」は、classesに無ければpending扱い
    return {"aggregate": directory, "key": key, "runs": runs, "missing": missing,
            "columns": _parse_aggregate_columns(value["columns"], where),
            "skip_missing": skip_missing, "summary": summary, "retired": retired, "rev": rev}

def _parse_retired(value, where):
    """`join.retired`（廃止したテストの扱い、#66）を検証する。省略はNone（廃止の判定をしない）。"""
    if value is None:
        return None
    where = f"{where}.retired"
    if not isinstance(value, dict):
        _error(i18n.t("aggregate.retired_not_mapping", where=where))
        sys.exit(1)
    unknown = sorted(str(k) for k in value if k not in ("key", "values", "show"))
    if unknown:
        _error(i18n.t("aggregate.unknown_keys", where=where, unknown=', '.join(unknown), allowed="key, values, show"))
        sys.exit(1)
    key = value.get("key")
    if not isinstance(key, str) or not key:
        _error(i18n.t("aggregate.retired_needs_key", where=where))
        sys.exit(1)
    values = _string_list(value.get("values"), f"{where}: values")
    if not values:
        _error(i18n.t("aggregate.retired_values_empty", where=where))
        sys.exit(1)
    show = value.get("show", False)
    if not isinstance(show, bool):
        _error(i18n.t("aggregate.must_be_bool", where=where, name="show", value=show))
        sys.exit(1)
    return {"key": key, "values": values, "show": show}

def _parse_rev(value, where):
    """`join.rev`（仕様の版の確認、#66）を検証する。省略・falseはNone。trueは、全て既定値。"""
    if value is None or value is False:
        return None
    where = f"{where}.rev"
    if value is True:
        value = {}
    if not isinstance(value, dict):
        _error(i18n.t("aggregate.rev_bad_type", where=where))
        sys.exit(1)
    unknown = sorted(str(k) for k in value if k not in ("spec", "result", "label"))
    if unknown:
        _error(i18n.t("aggregate.unknown_keys", where=where, unknown=', '.join(unknown), allowed="spec, result, label"))
        sys.exit(1)
    rev = {"spec": value.get("spec", "rev"), "result": value.get("result", "spec_rev"),
           "label": value.get("label", "要再実施")}
    for name, v in rev.items():
        if not isinstance(v, str) or not v:
            _error(i18n.t("aggregate.must_be_nonempty_string", where=where, name=name, value=v))
            sys.exit(1)
    return rev

def _parse_summary(value, where):
    """`join.summary`（集計の表示、#66）を検証し、正規化したdictを返す。省略・falseでも、`by`と
    `missing_label`の既定値は必要（skip_missingが使う）ため、`show`だけがfalseのdictを返す。
    rate: trueなのにclasses.passが無い、同じ値が複数の区分にある、などは、描画の前にFail-fastで止める。"""
    where = f"{where}.summary"
    if value is None or value is False:
        value = {"show": False}
    elif value is True:
        value = {}
    elif not isinstance(value, dict):
        _error(i18n.t("aggregate.summary_bad_type", where=where))
        sys.exit(1)
    unknown = sorted(str(k) for k in value if k not in _SUMMARY_KEYS)
    if unknown:
        _error(i18n.t("aggregate.unknown_keys", where=where, unknown=', '.join(unknown), allowed=', '.join(_SUMMARY_KEYS)))
        sys.exit(1)
    cfg = {"show": value.get("show", True), "position": value.get("position", "bottom"),
           "title": value.get("title", "集計"), "by": value.get("by", "status"),
           "order": value.get("order", []), "missing_label": value.get("missing_label", "未実施"),
           "rate": value.get("rate", False), "group_by": value.get("group_by")}
    for name in ("show", "rate"):
        if not isinstance(cfg[name], bool):
            _error(i18n.t("aggregate.must_be_bool", where=where, name=name, value=cfg[name]))
            sys.exit(1)
    if cfg["position"] not in ("top", "bottom"):
        _error(i18n.t("aggregate.bad_position", where=where, value=cfg['position']))
        sys.exit(1)
    for name in ("title", "by", "missing_label"):
        if not isinstance(cfg[name], str):
            _error(i18n.t("aggregate.must_be_string", where=where, name=name, value=cfg[name]))
            sys.exit(1)
    if not cfg["by"] or not cfg["missing_label"]:
        _error(i18n.t("aggregate.summary_empty_labels", where=where))
        sys.exit(1)
    if cfg["group_by"] is not None and (not isinstance(cfg["group_by"], str) or not cfg["group_by"]):
        _error(i18n.t("aggregate.must_be_nonempty_string", where=where, name="group_by", value=cfg['group_by']))
        sys.exit(1)
    cfg["order"] = _string_list(cfg["order"], f"{where}: order")
    classes_raw = value.get("classes") or {}
    if not isinstance(classes_raw, dict):
        _error(i18n.t("aggregate.classes_not_mapping", where=where))
        sys.exit(1)
    unknown = sorted(str(k) for k in classes_raw if k not in _SUMMARY_CLASSES)
    if unknown:
        _error(i18n.t("aggregate.unknown_classes", where=where, unknown=', '.join(unknown), allowed=', '.join(_SUMMARY_CLASSES)))
        sys.exit(1)
    classes, owner = {}, {}
    for name, values in classes_raw.items():
        classes[name] = _string_list(values, f"{where}: classes.{name}")
        for v in classes[name]:
            if owner.setdefault(v, name) != name:
                _error(i18n.t("aggregate.class_overlap", where=where, value=v, first=owner[v], second=name))
                sys.exit(1)
    cfg["classes"] = classes
    if cfg["rate"] and not classes.get("pass"):
        _error(i18n.t("aggregate.rate_needs_pass", where=where))
        sys.exit(1)
    return cfg

def _string_list(value, where):
    if not isinstance(value, list) or not all(isinstance(v, (str, int, float)) and not isinstance(v, bool) for v in value):
        _error(i18n.t("aggregate.not_a_list", where=where))
        sys.exit(1)
    return [str(v) for v in value]

def _aggregate_cell(renderer, value, column, tc_path):
    """aggregateの1セル分のTypst断片を返す。キーが無い・nullは空欄。markdown: trueはMarkdownとして描画し、
    リストは各要素を改行で連結する（#65以前のsteps/expectedと同じ）。それ以外は文字をそのまま出し、
    リストは読点で連結する。幅がautoでない列には、長い識別子の折り返し用ソフト改行点を入れる（#269）。"""
    if value is None:
        return ""
    if column["markdown"]:
        text = "\n".join(str(v) for v in value) if isinstance(value, list) else str(value)
        return renderer.render(text, filepath=tc_path).strip()
    text = "、".join(str(v) for v in value) if isinstance(value, list) else str(value)
    if column["width"] != "auto":
        text = insert_soft_break_hints(text)
    return renderer.escape_typst(text)

def _load_records(agg_path):
    """ディレクトリ直下の.yaml/.yml/.jsonを名前順に読み、[(パス, dict), ...]を返す。構文エラーのファイルと、
    トップレベルがマッピングでないファイルは、警告して飛ばす。"""
    records = []
    for name in sorted(f for f in os.listdir(agg_path) if f.endswith(('.yaml', '.yml', '.json'))):
        path = os.path.join(agg_path, name)
        with open(path, "r", encoding="utf-8") as f:
            try:
                data = (json.load(f) if name.endswith('.json') else yaml.safe_load(f)) or {}
            except Exception as e:
                _warn(i18n.t("aggregate.parse_failed", name=name, error=e))
                continue
        if not isinstance(data, dict):
            _warn(i18n.t("aggregate.skipped_not_mapping", name=name))
            continue
        records.append((path, data))
    return records

def _result_runs(records, key):
    """結果のファイル群を、{id文字列: [実施の記録, ...]}にそろえる（#66）。実施の記録は{"data", "path"}。
    書き方1（1回=1ファイル）も、書き方2（`runs`リスト）も、同じ形になる。`runs`の外側のキーは全回の共通値で、
    各回に同じキーがあれば各回の値が優先する。並びは`tested_at`の昇順で、無い・同じときは、ファイル名順、
    `runs`内の並び順（YAMLの日付はISO形式の文字列にして比べる）。最後の1件が「最新」になる。"""
    entries = []
    for path, data in records:
        name = os.path.basename(path)
        rid = data.get(key)
        if rid is None or not str(rid).strip():
            _warn(i18n.t("aggregate.skipped_no_key", name=name, id_key=key))
            continue
        common = {k: v for k, v in data.items() if k != "runs"}
        if "runs" in data:
            runs = data["runs"]
            if not isinstance(runs, list) or not all(isinstance(r, dict) for r in runs):
                _warn(i18n.t("aggregate.skipped_bad_runs", name=name))
                continue
            items = [{**common, **r, key: rid} for r in runs]
        else:
            items = [common]
        for index, item in enumerate(items):
            tested_at = "" if item.get("tested_at") is None else str(item["tested_at"])
            entries.append((str(rid), (tested_at, name, index), item, path))
    entries.sort(key=lambda e: e[1])
    by_id = {}
    for rid, (tested_at, _, _), item, path in entries:
        by_id.setdefault(rid, []).append({"data": item, "path": path, "tested_at": tested_at})
    for rid, runs in by_id.items():
        for tested_at, count in Counter(r["tested_at"] for r in runs).items():
            if count > 1:
                _warn(i18n.t("aggregate.duplicate_runs", count=count, rid=rid, tested_at=tested_at or '(none)'))
    return by_id

def _run_status(run, join):
    value = run["data"].get(join["summary"]["by"])
    return None if value is None else str(value)

def _latest_run(runs, join):
    """テストごとの「最新の1件」を返す（無ければNone）。`skip_missing: true`のときは、`by`の値が
    `missing_label`と等しい記録（再実施の予定を先に「未実施」と書いたもの）を除いてから選ぶ。
    `runs: latest`の表と集計が、この関数を共有するので、2つの数が食い違わない（#66）。"""
    if join["skip_missing"]:
        runs = [r for r in runs if _run_status(r, join) != join["summary"]["missing_label"]]
    return runs[-1] if runs else None

def _is_retired(spec, join):
    """仕様が、廃止したテスト（join.retired）かを返す。"""
    retired = join["retired"]
    if retired is None or spec.get(retired["key"]) is None:
        return False
    return str(spec[retired["key"]]) in retired["values"]

def _is_stale(spec, run, join):
    """最新の結果が、仕様の版（join.rev）と合わないかを返す。仕様に版が無いテスト・結果が無いテストは、
    確認しない。結果に版（spec_rev）が無いときも、古い結果を見逃さないよう、合わない扱いにする。"""
    rev = join["rev"]
    if rev is None or spec is None or run is None or spec.get(rev["spec"]) is None:
        return False
    actual = run["data"].get(rev["result"])
    return actual is None or str(actual) != str(spec[rev["spec"]])

def _warn_runs_without_rev(spec_records, results, join):
    """仕様に版があるのに、最新の結果にspec_revが無いテストを、まとめて警告する（古い結果の見逃し防止）。"""
    rev, key = join["rev"], join["key"]
    names = []
    for _, data in spec_records:
        if _is_retired(data, join) or data.get(key) is None or data.get(rev["spec"]) is None:
            continue
        run = _latest_run(results.get(str(data[key]), []), join)
        if run is not None and run["data"].get(rev["result"]) is None:
            names.append(str(data[key]))
    if names:
        _warn(i18n.t("aggregate.result_without_rev", field=rev['result'], label=rev['label'], names=', '.join(names)))

def _joined_rows(spec_records, results, join):
    """仕様と結果を結合した行を、[(仕様のdictまたはNone, 仕様のパス, 結果の記録またはNone), ...]で返す（#66）。
    `runs: all`は、実施の数だけ行を出し、仕様は最初の行にだけ付ける。結果が無いテストは、結果をNoneにして
    1行出す（未実施。エラーにしない）。仕様が無い結果は、警告して、最後に仕様なしで足す（黙って捨てない）。"""
    key = join["key"]
    rows, spec_ids = [], set()
    for path, data in spec_records:
        sid = None if data.get(key) is None else str(data[key])
        if _is_retired(data, join) and not join["retired"]["show"]:
            if sid is not None:
                spec_ids.add(sid)   # 廃止したテストの結果が残っていても、警告も追記もしない
            continue
        if sid is None:
            _warn(i18n.t("aggregate.spec_without_key", file=os.path.basename(path), id_key=key))
        elif sid in spec_ids:
            _warn(i18n.t("aggregate.duplicate_test", id_key=key, sid=sid, file=os.path.basename(path)))
        if sid is not None:
            spec_ids.add(sid)
        runs = results.get(sid, [])
        if join["runs"] == "latest":
            latest = _latest_run(runs, join)
            runs = [latest] if latest else []
        for i, run in enumerate(runs or [None]):
            rows.append((data if i == 0 else None, path if i == 0 else None, run))
    for rid, runs in results.items():
        if rid in spec_ids:
            continue
        _warn(i18n.t("aggregate.result_without_test", id_key=key, rid=rid))
        for run in (runs[-1:] if join["runs"] == "latest" else runs):
            rows.append((None, None, run))
    return rows

def _class_of(label, cfg):
    """集計の区分（pass/fail/pending/excluded）を返す。書かれていない値はNone（区分なし）。
    結果が無いテストの表示名（missing_label）は、classesに書かれていなければpending。"""
    for name, values in cfg["classes"].items():
        if label in values:
            return name
    return "pending" if label in (cfg["missing_label"], cfg.get("rev_label")) else None

def _summary_tally(rows, cfg):
    """[(区分の表示名, 区分), ...]から、集計の1行分（合計・値ごとの件数・対象外・合格率の元）を作る。"""
    counts = Counter(label for label, _ in rows)
    classes = Counter(cls for _, cls in rows)
    return {"counts": counts, "excluded": classes["excluded"], "pass": classes["pass"],
            "fail": classes["fail"], "total": len(rows) - classes["excluded"]}

def _summary_table(spec_records, results, join, renderer):
    """集計の表（#table）と見出しのTypstコードを返す（#66）。単位はテスト（id）の数で、テストごとに「最新の
    1件」だけで数える（再実施で合計が水増しされない）。結果が無いテストはmissing_label、`by`の値が無い結果は
    （未記入）に数える。仕様が無い結果は含めない。excludedは合計に含めず、件数だけ別の列に出す。
    合格率 ＝ pass ÷ （pass＋fail）で、分母が0なら「-」。"""
    cfg, key = join["summary"], join["key"]
    tests, seen = [], set()
    for _, data in spec_records:
        if _is_retired(data, join):
            continue   # 廃止したテストは、show: trueでも、集計に含めない
        sid = None if data.get(key) is None else str(data[key])
        if sid is not None:
            if sid in seen:
                continue   # 重複したidは1件に数える（警告は表の側で出している）
            seen.add(sid)
        run = _latest_run(results.get(sid, []), join) if sid is not None else None
        if run is None:
            label = cfg["missing_label"]
        else:
            label = _run_status(run, join)
            if _is_stale(data, run, join):
                label = join["rev"]["label"]
            elif label is None or not label.strip():
                label = _UNFILLED_LABEL
        group = None
        if cfg["group_by"]:
            gv = data.get(cfg["group_by"])
            group = _UNFILLED_LABEL if gv is None else str(gv)
        tests.append((group, label, _class_of(label, cfg)))

    # 列: orderに書いた値、続いて出てきた順（missing_labelは最後）。excludedの値は「対象外」の列にまとめる。
    seen_labels = []
    for _, label, _cls in tests:
        if label not in seen_labels:
            seen_labels.append(label)
    extras = [v for v in seen_labels if v not in cfg["order"] and v != cfg["missing_label"]]
    if cfg["missing_label"] in seen_labels and cfg["missing_label"] not in cfg["order"]:
        extras.append(cfg["missing_label"])
    labels = [v for v in cfg["order"] + extras if _class_of(v, cfg) != "excluded"]
    has_excluded = bool(cfg["classes"].get("excluded"))

    groups = []
    if cfg["group_by"]:
        for group, _l, _c in tests:
            if group not in groups:
                groups.append(group)
    lines = [(g, [(l, c) for gg, l, c in tests if gg == g]) for g in groups]
    lines.append(("全体" if cfg["group_by"] else None, [(l, c) for _g, l, c in tests]))

    headers = ([cfg["group_by"]] if cfg["group_by"] else []) + ["合計"] + labels
    if has_excluded:
        headers.append("対象外")
    if cfg["rate"]:
        headers.append("合格率")
    esc = renderer.escape_typst
    code = ""
    if cfg["title"]:
        code += f'*{esc(cfg["title"])}*\n\n'
    code += f'#table(\n  columns: ({", ".join(["auto"] * len(headers))}),\n'
    aligns = ["center"] * len(headers)
    if cfg["group_by"]:
        aligns[0] = "left"
    code += f'  align: ({", ".join(aligns)}),\n'
    code += '  stroke: 0.5pt + luma(150),\n  fill: (col, row) => if row == 0 { luma(240) } else { none },\n'
    code += '  ' + ', '.join(f'[*{esc(h)}*]' for h in headers) + ',\n'
    for name, rows in lines:
        t = _summary_tally(rows, cfg)
        cells = ([esc(name)] if cfg["group_by"] else []) + [str(t["total"])]
        cells += [str(t["counts"][v]) for v in labels]
        if has_excluded:
            cells.append(str(t["excluded"]))
        if cfg["rate"]:
            done = t["pass"] + t["fail"]
            cells.append(f'{t["pass"] / done * 100:.0f}%（{t["pass"]}/{done}）' if done else "-")
        code += '  ' + ', '.join(f'[{c}]' for c in cells) + ',\n'
    return code + ')\n\n'

def render_aggregate_table(ch_dict, ch_file, agg_path, inputs_dir, renderer):
    """aggregateの表（#table(...)）のTypstコードを返す。agg_pathは、仕様のディレクトリ（存在確認済み）。"""
    where = f"chapter {ch_file!r}"
    columns = _parse_aggregate_columns(ch_dict.get("columns"), where)
    join = _parse_aggregate_join(ch_dict["join"], where) if "join" in ch_dict else None
    all_columns = columns + (join["columns"] if join else [])

    code = f'#table(\n  columns: ({", ".join(c["width"] for c in all_columns)}),\n'
    code += f'  align: ({", ".join(c["align"] for c in all_columns)}),\n'
    code += '  stroke: 0.5pt + luma(150),\n'
    code += '  fill: (col, row) => if row == 0 { luma(240) } else { none },\n'
    code += '  ' + ', '.join(f'[*{renderer.escape_typst(c["title"])}*]' for c in all_columns) + ',\n'

    spec_records = _load_records(agg_path)
    summary_code = ""
    if join is None:
        rows = [(data, path, None) for path, data in spec_records]
    else:
        results_path = os.path.join(inputs_dir, join["aggregate"])
        if not os.path.isdir(results_path):
            _error(i18n.t("aggregate.dir_not_found", path=results_path))
            sys.exit(1)
        results = _result_runs(_load_records(results_path), join["key"])
        if join["rev"]:
            _warn_runs_without_rev(spec_records, results, join)
        rows = _joined_rows(spec_records, results, join)
        if join["summary"]["show"]:
            summary_code = _summary_table(spec_records, results, join, renderer)

    for spec, spec_path, run in rows:
        cells = [_aggregate_cell(renderer, spec.get(c["key"]), c, spec_path) if spec is not None else ""
                 for c in columns]
        if join is not None:
            if run is None:
                cells += [renderer.escape_typst(join["missing"]) if join["missing"] else ""] * len(join["columns"])
            else:
                # 版が古い結果は、合否の欄を「要再実施」にする。runs: allの表は、履歴なので置き換えない。
                stale = join["runs"] == "latest" and _is_stale(spec, run, join)
                cells += [renderer.escape_typst(join["rev"]["label"]) if stale and c["key"] == join["summary"]["by"]
                          else _aggregate_cell(renderer, run["data"].get(c["key"]), c, run["path"])
                          for c in join["columns"]]
        code += '  ' + ', '.join(f'[{cell}]' for cell in cells) + ',\n'
    code += ')\n\n'
    if summary_code:
        code = summary_code + code if join["summary"]["position"] == "top" else code + summary_code
    # 文字の大きさは、表と集計だけに効かせる（章の見出しは、呼び出し側で表の外に出している）。
    font_size = _parse_aggregate_font_size(ch_dict.get("font_size"), where)
    if font_size:
        # `document.table_font_size`のshowルールより優先させるため、表にも同じ大きさのshowルールを重ねる
        code = f'#[\n#set text(size: {font_size})\n#show table: set text(size: {font_size})\n{code}]\n'
    return code + '#pagebreak(weak: true)\n'
