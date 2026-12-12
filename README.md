# yomiyasu-shintsushin

[nanaism/yomiyasu](https://github.com/nanaism/yomiyasu)（MIT License）を、シンツウシン株式会社の執筆ルールに合わせて組み直した運用版の元ファイルです。

- `UPSTREAM`：使う上流の版とコミット
- `overlay/`：運用版だけのファイル（SKILL.md、house_rules_lint.py、yomiyasu_summary.py、_latest.py）
- `build.py`：上流の指定コミットを取り、overlay を重ねて組み立てる（上流ファイルは改変しない）
- `selftest.py`：組み立てた版のテスト

main には、定時タスクが上流の更新を安全確認し、テストを通した版だけを入れます。claude.ai に入れた yomiyasu スキルは、実行時にこの main を組み立てて使います。

上流の著作権とライセンスは nanaism/yomiyasu の LICENSE に従います。
