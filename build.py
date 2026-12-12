#!/usr/bin/env python3
"""build.py — yomiyasu シンツウシン運用版を組み立てる。

  python3 -I build.py 出力先フォルダ [--installable]

UPSTREAM に書かれた nanaism/yomiyasu のコミットを取り、skills/yomiyasu を
出力先/yomiyasu に写して、overlay/ の運用版ファイルを重ねる。
  - assets/、.claude-plugin/、.codex-plugin/、__pycache__ は除く
  - 上流の SKILL.md は references/upstream-SKILL.md に置く
--installable を付けると、claude.ai に入れる形（scripts/ の入口を自動更新の
シムにし、本体を scripts/_bundled/ に置く形）で組む。
上流ファイルの中身は変えない。
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UPSTREAM_URL = "https://github.com/nanaism/yomiyasu.git"
EXCLUDE = {"assets", ".claude-plugin", ".codex-plugin", "__pycache__"}
SHIMMED = ("yomiyasu_lint.py", "yomiyasu_check.py", "yomiyasu_diff.py",
           "house_rules_lint.py", "yomiyasu_summary.py")


def read_upstream() -> dict:
    d = {}
    for line in (ROOT / "UPSTREAM").read_text(encoding="utf-8").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            d[k.strip()] = v.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", d.get("commit", "")):
        raise SystemExit("UPSTREAM の commit が40桁のハッシュではありません")
    return d


def git(*args: str, cwd: Path | None = None) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, timeout=120,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def fetch_upstream(commit: str, work: Path) -> Path:
    src = work / "upstream"
    src.mkdir()
    git("init", "-q", cwd=src)
    git("remote", "add", "origin", UPSTREAM_URL, cwd=src)
    git("fetch", "-q", "--depth", "1", "origin", commit, cwd=src)
    git("checkout", "-q", "FETCH_HEAD", cwd=src)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=src, capture_output=True,
                          text=True, check=True).stdout.strip()
    if head != commit:
        raise SystemExit(f"上流のコミットが一致しません: {head} != {commit}")
    return src / "skills" / "yomiyasu"


def build(out: Path, installable: bool) -> Path:
    up = read_upstream()
    with tempfile.TemporaryDirectory() as t:
        work = Path(t)
        skill_src = fetch_upstream(up["commit"], work)
        m = re.search(r'^\s*version:\s*"?([^"\n]+)"?', (skill_src / "SKILL.md").read_text(encoding="utf-8"), re.M)
        if not m or m.group(1).strip() != up.get("version"):
            raise SystemExit(f"上流 SKILL.md の版（{m.group(1) if m else '不明'}）が UPSTREAM の version と違います")
        dst = work / "yomiyasu"
        shutil.copytree(skill_src, dst, ignore=lambda d, names: [n for n in names if n in EXCLUDE])
        (dst / "references").mkdir(exist_ok=True)
        (dst / "SKILL.md").rename(dst / "references" / "upstream-SKILL.md")
        for f in (ROOT / "overlay").rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                target = dst / f.relative_to(ROOT / "overlay")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
        if installable:
            bundled = dst / "scripts" / "_bundled"
            bundled.mkdir()
            for p in list((dst / "scripts").iterdir()):
                if p.is_file() and p.suffix == ".py" and p.name != "_latest.py":
                    shutil.move(str(p), bundled / p.name)
            for name in SHIMMED:
                (dst / "scripts" / name).write_text(
                    "#!/usr/bin/env python3\n"
                    "# 自動更新の入口（シンツウシン運用版）。検証済みの最新版があればそれを、なければ同梱版を動かす。\n"
                    "import os, sys\n"
                    "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n"
                    "import _latest\n"
                    f"_latest.run({name!r})\n", encoding="utf-8")
        else:
            lt = dst / "scripts" / "_latest.py"
            if lt.exists():
                lt.unlink()
        for p in dst.rglob("__pycache__"):
            shutil.rmtree(p)
        out.mkdir(parents=True, exist_ok=True)
        final = out / "yomiyasu"
        if final.exists():
            shutil.rmtree(final)
        shutil.move(str(dst), final)
    return final


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    p = build(Path(args[0]).resolve(), "--installable" in sys.argv)
    print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
