#!/usr/bin/env python3
"""yomiyasu_summary.py — 媒体スキル向けの固定形式の要約（シンツウシン運用版）。

上流 yomiyasu_lint.py（--json）と house_rules_lint.py を実行し、次の2行だけを出す。
  yomiyasu_lint: 見直し候補 N件（error a／warn b／info c）
  house_rules_lint: スコア NN/100（warn x／info y）
この2行の形は fabscene-news-writer の predeliver.py と peaks-media-news-writer が読むので変えない。
上流の出力形式が変わったときは、このファイルだけを直す。
2026-12-12 に作り直した版（以前の同名ファイルは手元に残っていなかった）。

使い方:
  python3 yomiyasu_summary.py 原稿.md [--doc-type article] [--allow-taigen]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

__version__ = "3.5.1-shintsushin.2"
HERE = Path(__file__).resolve().parent


def run_json(cmd: list[str], stdin: str | None = None) -> dict:
    r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, encoding="utf-8", timeout=120)
    if not r.stdout.strip():
        raise RuntimeError((r.stderr or "出力なし").strip().splitlines()[-1])
    return json.loads(r.stdout)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="yomiyasu の機械検査を2行に要約する（シンツウシン運用版）")
    ap.add_argument("file")
    ap.add_argument("--doc-type", default=None)
    ap.add_argument("--allow-taigen", action="store_true")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    if not Path(a.file).is_file():
        print(f"ファイルがありません: {a.file}", file=sys.stderr)
        return 2
    status = 0

    cmd = [sys.executable, str(HERE / "yomiyasu_lint.py"), "--json"]
    if a.doc_type:
        cmd += ["--doc-type", a.doc_type]
    # 上流 lint は作業フォルダの外のファイルを読まないので、本文は標準入力で渡す（媒体スキルは原稿の場所を選ばない）。
    cmd.append("-")
    try:
        d = run_json(cmd, Path(a.file).read_text(encoding="utf-8-sig"))
        c = d.get("counts", {})
        e, w, i = int(c.get("error", 0)), int(c.get("warn", 0)), int(c.get("info", 0))
        n = int(d.get("candidate_count", e + w + i))
        print(f"yomiyasu_lint: 見直し候補 {n}件（error {e}／warn {w}／info {i}）")
    except Exception as ex:  # noqa: BLE001
        print(f"yomiyasu_lint: 実行失敗（{ex}）")
        status = 1

    cmd = [sys.executable, str(HERE / "house_rules_lint.py"), "--json", a.file]
    if a.allow_taigen:
        cmd.append("--allow-taigen")
    try:
        d = run_json(cmd)
        c = d.get("counts", {})
        print(f"house_rules_lint: スコア {int(d['score'])}/100（warn {int(c.get('warn', 0))}／info {int(c.get('info', 0))}）")
    except Exception as ex:  # noqa: BLE001
        print(f"house_rules_lint: 実行失敗（{ex}）")
        status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
