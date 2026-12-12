"""_latest.py — yomiyasu シンツウシン運用版の自動更新（claude.ai に入れた版だけが使う）。

入口のスクリプト（yomiyasu_lint.py など）から呼ばれ、次の順で本体を選んで動かす。
  1. GitHub の gakutochi/yomiyasu-shintsushin の main（毎日の定時タスクが、
     安全確認とテストを通した版だけを入れる）を /tmp に組み立てて使う。
  2. 取得や組み立てに失敗したら、このスキルに同梱の scripts/_bundled/ を使う。
組み立てた版は /tmp/yomiyasu-shintsushin/<コミット>/yomiyasu に置き、同じコミットなら使い回す。
環境変数 YOMIYASU_LATEST_OFF=1 で 1 を飛ばす。
最新の運用ルール（SKILL.md）は /tmp/yomiyasu-shintsushin/current/yomiyasu/SKILL.md にある。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = "https://github.com/gakutochi/yomiyasu-shintsushin.git"
BASE = Path(tempfile.gettempdir()) / "yomiyasu-shintsushin"
HERE = Path(__file__).resolve().parent


def _q(cmd, cwd=None, timeout=60):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, check=True).stdout


def latest_dir() -> Path | None:
    if os.environ.get("YOMIYASU_LATEST_OFF"):
        return None
    try:
        sha = _q(["git", "ls-remote", REPO, "refs/heads/main"], timeout=20).split()[0]
    except Exception:
        cur = BASE / "current"
        return cur / "yomiyasu" if (cur / "yomiyasu" / ".ok").exists() else None
    done = BASE / sha / "yomiyasu"
    if not (done / ".ok").exists():
        try:
            BASE.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=BASE) as t:
                src = Path(t) / "src"
                _q(["git", "clone", "-q", "--depth", "1", REPO, str(src)], timeout=60)
                got = _q(["git", "rev-parse", "HEAD"], cwd=src).strip()
                if got != sha:
                    return None
                out = Path(t) / "out"
                _q([sys.executable, "-I", str(src / "build.py"), str(out)], timeout=180)
                (out / "yomiyasu" / ".ok").write_text(sha, encoding="utf-8")
                (BASE / sha).mkdir(exist_ok=True)
                if not done.exists():
                    shutil.move(str(out / "yomiyasu"), done)
        except Exception:
            return None
    try:
        tmp = BASE / f".current-{os.getpid()}"
        if tmp.is_symlink() or tmp.exists():
            tmp.unlink()
        tmp.symlink_to(BASE / sha)
        os.replace(tmp, BASE / "current")
    except Exception:
        pass
    return done if (done / ".ok").exists() else None


def run(name: str) -> None:
    d = latest_dir()
    target = d / "scripts" / name if d else None
    if not target or not target.exists():
        target = HERE / "_bundled" / name
    sys.stdout.flush()
    os.execv(sys.executable, [sys.executable, str(target), *sys.argv[1:]])
