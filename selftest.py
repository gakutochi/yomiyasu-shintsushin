#!/usr/bin/env python3
"""selftest.py — 組み立てた yomiyasu 運用版のテスト。

  python3 -I selftest.py 組み立てたフォルダ/yomiyasu

媒体スキル（fabscene-news-writer の predeliver.py、peaks-media-news-writer）が使う
呼び方と出力の形が保たれているかを確かめる。すべて通れば終了コード0。
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

SAMPLE = ("# 見出し\n\n"
          "この新製品は、業界初の機能を備えている。価格は299ドルで、今年中に発売される。"
          "デザインはとても面白いです。開発者は試作を繰り返したり。\n\n"
          "――開発のきっかけは？\n\n"
          "製造装置の解像度は0.05mmである。設定を保存した瞬間にエラーが出る。\n")
SRC = "設定を保存した瞬間に、古いキャッシュが静かに壊れます。\n"
FINAL = "設定を保存するとすぐに、古いキャッシュで気づかないうちに不整合が生じます。\n"
L1 = re.compile(r"^yomiyasu_lint: 見直し候補 \d+件（error \d+／warn \d+／info \d+）$")
L2 = re.compile(r"^house_rules_lint: スコア \d+/100（warn \d+／info \d+）$")


def main() -> int:
    skill = Path(sys.argv[1]).resolve()
    sc = skill / "scripts"
    py = sys.executable
    results = []

    with tempfile.TemporaryDirectory() as t:
        t = Path(t)

        def run(cmd):  # 上流は作業フォルダの外のファイルを読まないので、作業フォルダをテスト用フォルダにする
            return subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=t)

        doc = t / "t.md"
        doc.write_text(SAMPLE, encoding="utf-8")
        (t / "src.txt").write_text(SRC, encoding="utf-8")
        (t / "fin.txt").write_text(FINAL, encoding="utf-8")

        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        fm = text.split("---", 2)[1] if text.startswith("---") else ""
        name_ok = re.search(r'^name:\s*"?yomiyasu"?\s*$', fm, re.M) is not None
        desc = re.search(r"^description:\s*(.+)$", fm, re.M)
        meta = all(re.search(rf"^\s+{k}:", fm, re.M) for k in ("upstream-version", "upstream-commit", "local-version"))
        results.append(("SKILL.md の先頭（name、description 1024字以内、metadata 3行）",
                        name_ok and desc is not None and len(desc.group(1)) <= 1024 and meta))

        r = run([py, sc / "yomiyasu_lint.py", "--doc-type", "article", doc])
        results.append(("yomiyasu_lint.py --doc-type article", r.returncode == 0))
        r = run([py, sc / "yomiyasu_lint.py", "--doc-type", "article", "--json", doc])
        results.append(("yomiyasu_lint.py --json", r.returncode == 0 and '"counts"' in r.stdout))
        r = run([py, sc / "house_rules_lint.py", doc])
        results.append(("house_rules_lint.py（スコア: NN/100）", r.returncode == 0 and re.search(r"スコア: \d+/100", r.stdout) is not None))
        for extra in ([], ["--allow-taigen"], ["--cwd-outside"]):
            if extra == ["--cwd-outside"]:  # 原稿が作業フォルダの外にあっても2行が出ること（predeliver の呼び方）
                r = subprocess.run([py, sc / "yomiyasu_summary.py", doc, "--doc-type", "article", "--allow-taigen"],
                                   capture_output=True, text=True, timeout=300, cwd="/")
                lines = [x for x in r.stdout.splitlines() if x.strip()]
                ok = r.returncode == 0 and len(lines) == 2 and bool(L1.match(lines[0])) and bool(L2.match(lines[1]))
                results.append(("yomiyasu_summary.py の2行（原稿が作業フォルダの外）", ok))
                continue
            r = run([py, sc / "yomiyasu_summary.py", doc, "--doc-type", "article", *extra])
            lines = [x for x in r.stdout.splitlines() if x.strip()]
            ok = r.returncode == 0 and len(lines) == 2 and bool(L1.match(lines[0])) and bool(L2.match(lines[1]))
            results.append((f"yomiyasu_summary.py の2行 {' '.join(extra)}".strip(), ok))
        st = t / "state"
        r = run([py, sc / "yomiyasu_check.py", "run", "--source", t / "src.txt", "--final", t / "fin.txt",
                 "--stance=説明", "--fact-gaps", "--doc-type", "article", "--state-dir", st])
        r2 = run([py, sc / "yomiyasu_check.py", "verify", "--final", t / "fin.txt", "--state-dir", st])
        results.append(("yomiyasu_check.py run と verify", r.returncode == 0 and "ハッシュが記録と合いました" in r2.stdout))

    for name, ok in results:
        print(f"{'通過' if ok else '失敗'}: {name}")
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    sys.exit(main())
