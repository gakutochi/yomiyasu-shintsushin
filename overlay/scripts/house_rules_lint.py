#!/usr/bin/env python3
"""house_rules_lint.py — シンツウシン運用版 yomiyasu の追加リンター（執筆共通ルール）。

上流 yomiyasu にはない、岳さんの「執筆共通ルール」のうち機械で拾えるものを検出する。
2026-12-12 に作り直した版（3.5.0 以前の同名ファイルは手元に残っていなかったため、
運用版 SKILL.md 第2〜4・6節の記述に合わせて書き直した）。

使い方:
  python3 house_rules_lint.py 原稿.md [--allow-taigen] [--json]

出力（既定）: 指摘の一覧と「スコア: NN/100」「内訳: warn x件、info y件」。
スコアは 100 から warn 1件につき10点、info 1件につき2点を引いた値（下限0）。
点数は目安であり、合否の根拠にしない。

検出する規則:
  adjective_desu (warn)   形容詞＋です（「白いです」「面白いです」）
  toka_tari_end (warn)    「〜とか」「〜たり」で文を結ぶ
  taigen_end (warn)       本文の体言止め（--allow-taigen で外す。見出し・箇条書き・聞き手行は対象外）
  superlative (warn)      根拠のない最上級（業界初、世界初、唯一、最高 など。本文に出典の語がない文）
  kono_opening (info)     段落の冒頭が「この〇〇は」で始まる
  redundant (info)        冗長表現（「〜することができる」「〜という形で」など）
インタビューの聞き手行（行頭「――」）とカギカッコ内の発言は、言い回しの規則を当てない。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

__version__ = "3.5.1-shintsushin.2"

ADJ_DESU = re.compile(r"[ぁ-んァ-ヶ一-龠]+(?<![でな])い(?:です|でした)(?:ね|よ|が|。|、|！|!|\s|$)")
ADJ_DESU_EXCLUDE = re.compile(r"(?:ない|たい|ください|ちがい|違い|せい|ぐらい|くらい|みたい|あい|合い|会い|かい|がい|ばい|ぶい)(?:です|でした)")
TOKA_TARI_END = re.compile(r"(?:とか|たり|だり)[。！？!?]?\s*$")
SUPERLATIVE = re.compile(r"(業界初|世界初|日本初|国内初|史上初|業界最高|世界最高|世界最大|業界最大|国内最大|業界最小|世界最小|最高峰|最先端|唯一|圧倒的|随一|No\.?\s?1|ナンバーワン|トップクラス)")
SOURCE_HINT = re.compile(r"(によると|によれば|調べ|発表|同社|として|と説明|と述べ|と話|としている|出典|（.*?）|\(.*?\)|「.*?」)")
KONO_OPENING = re.compile(r"^この[^、。]{1,20}は")
REDUNDANT = re.compile(r"(することができ(?:る|ます)|という形で|ということになり|させていただ|と言っても過言ではない|において重要な役割)")
# 体言止め: 文末が名詞（漢字・カタカナ・英数字）で終わり、述語がない。
TAIGEN = re.compile(r"(?:[一-龠々]{2,}|[ァ-ヶー]{2,}|[A-Za-z0-9]{2,})[。]?$")
PREDICATE_END = re.compile(r"(だ|である|です|ます|た|る|い|ない|う|か|ん|ず|よ|ね|ぬ|ろ|れ|け|せ|て|し|き|な)[。！？!?」』）)]?$")
QUOTE = re.compile(r"「[^「」]*」|『[^『』]*』")


def split_sentences(line: str) -> list[str]:
    parts = re.split(r"(?<=[。！？!?])", line)
    return [p for p in parts if p.strip()]


def is_structural(line: str) -> bool:
    s = line.lstrip()
    return (not s or s.startswith(("#", "-", "*", "+", ">", "|", "```", "<!--"))
            or re.match(r"^\d+[.)．]\s", s) is not None)


def lint(text: str, allow_taigen: bool = False) -> list[dict]:
    findings: list[dict] = []
    in_code = False
    in_front = False
    lines = text.splitlines()
    for i, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if i == 1 and line.strip() == "---":
            in_front = True
            continue
        if in_front:
            if line.strip() == "---":
                in_front = False
            continue
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line.strip():
            continue
        interviewer = line.lstrip().startswith("――") or line.lstrip().startswith("—")
        structural = is_structural(line)
        body = QUOTE.sub("「」", line)  # 発言・引用の中身は言い回しの規則を当てない

        def add(rule, sev, msg):
            findings.append({"rule": rule, "line": i, "severity": sev, "message": msg, "text": line.strip()})

        if interviewer:
            continue
        for m in ADJ_DESU.finditer(body):
            if not ADJ_DESU_EXCLUDE.search(m.group(0)):
                add("adjective_desu", "warn", f"形容詞＋です（「{m.group(0).rstrip('。、！! ')[-8:]}」）。「〜だ」「〜である」や別の述語にする。")
        for s in split_sentences(body):
            st = s.strip()
            if TOKA_TARI_END.search(st):
                add("toka_tari_end", "warn", f"「〜とか／〜たり」で文を結んでいる（「…{st[-12:]}」）。文として完結させる。")
            sup = SUPERLATIVE.search(st)
            if sup and not SOURCE_HINT.search(st):
                add("superlative", "warn", f"根拠の示されていない最上級・唯一表現（「{sup.group(0)}」）。出典を添えるか【要確認】にする。")
            if (not structural and not allow_taigen and st.endswith("。")
                    and TAIGEN.search(st) and not PREDICATE_END.search(st)):
                add("taigen_end", "warn", f"本文の体言止め（「…{st[-12:]}」）。媒体スキルに規定がなければ述語で結ぶ。")
            r = REDUNDANT.search(st)
            if r:
                add("redundant", "info", f"冗長表現（「{r.group(0)}」）。短く言い切れないか確かめる。")
        if not structural:
            prev = lines[i - 2].strip() if i >= 2 else ""
            if not prev and KONO_OPENING.match(line.strip()):
                add("kono_opening", "info", "段落が「この〇〇は」で始まっている（AI生成らしい定型の冒頭）。主語を具体的に書く。")
    return findings


def score(findings: list[dict]) -> tuple[int, int, int]:
    warn = sum(1 for f in findings if f["severity"] == "warn")
    info = sum(1 for f in findings if f["severity"] == "info")
    return max(0, 100 - 10 * warn - 2 * info), warn, info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="執筆共通ルールの追加リンター（シンツウシン運用版）")
    ap.add_argument("file")
    ap.add_argument("--allow-taigen", action="store_true", help="本文の体言止めを指摘しない（媒体スキルが許容する場合）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    try:
        text = Path(a.file).read_text(encoding="utf-8-sig")
    except OSError as e:
        print(f"ファイルを読めません: {e}", file=sys.stderr)
        return 2
    fs = lint(text, a.allow_taigen)
    sc, w, inf = score(fs)
    if a.json:
        print(json.dumps({"format": "house-rules-lint", "tool_version": __version__, "score": sc,
                          "counts": {"warn": w, "info": inf}, "allow_taigen": a.allow_taigen,
                          "findings": fs}, ensure_ascii=False, indent=2))
        return 0
    print("執筆共通ルールの検査を実行しました。")
    print(f"スコア: {sc}/100")
    print(f"内訳: warn {w}件、info {inf}件" + ("（体言止めは対象外）" if a.allow_taigen else ""))
    for f in fs:
        print(f"\nL{f['line']} [{f['severity'].upper()}] {f['rule']}: {f['message']}\n  > {f['text']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
