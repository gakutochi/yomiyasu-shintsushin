---
name: "yomiyasu"
description: 日本語の文章からAI生成特有の不自然さ（非生物主語、比喩動詞、直訳語、空疎な前置き、コピー調、間を作るだけの読点、過剰な太字・箇条書き、絵文字、文末コロン、ダッシュ記号など）を検出し、執筆共通ルール（形容詞＋です、〜とか／〜たり止め、体言止め、根拠のない最上級など）とあわせて点検する全媒体共通のチェック用スキル。「文章をチェックして」「AIっぽさを点検して」「読みやすくして」「脱臭して」「自然な日本語にして」「yomiyasuで」という依頼、または原稿・記事・提案書・メール・note等の仕上げ点検で使用する。媒体別スキル（fabscene-*、peaks-media-*、jac-interview-writer、cognitive-rhythm-writing）で原稿を作った後の最終点検にも使うが、その場合は媒体別スキルの規定を常に優先する。既定は指摘一覧を返す点検モードで、全文の書き直しは明示の依頼があったときだけ行う。
license: MIT
metadata:
  upstream: https://github.com/nanaism/yomiyasu
  upstream-version: '3.5.1'
  upstream-commit: 'f0b626fd7f7a4d466e0f6c6abb31dcd282c1164b'
  local-version: '3.5.1-shintsushin.2'
---

# yomiyasu（シンツウシン運用版）

nanaism/yomiyasu（MIT License）を、全プロジェクト共通の文章チェック用に組み替えたスキルです。変換原則と書き直しの手順は上流のまま `references/upstream-SKILL.md` と `references/` 配下に置き、このファイルには運用ルールだけを書いています。上流ファイルは改変しません。

## 0. 優先順位（最初に必ず確認する）

上流は「類似の日本語校正スキルと併用すると指示が食い違う場合がある」としています。この環境では媒体別スキルを無効化できないため、yomiyasuを最下層の点検レイヤーとして扱い、次の順で判断します。

1. 媒体別スキル（fabscene-*、peaks-media-*、jac-interview-writer、cognitive-rhythm-writing）の規定
2. ユーザー設定の「執筆共通ルール」と「推測禁止」
3. 専用スキルが無い媒体は、そのProjectのカスタム指示
4. yomiyasuの変換原則（`references/upstream-SKILL.md` と `references/`）

上位と衝突する指摘は出さないか、出す場合は「上位規定により対象外」と明記します。衝突を見つけたこと自体は納品時に一言添えます。

上流のSKILL.mdは、名前を出して頼まれたときだけ動く設計です（v2.0.2以降）。この運用版は、上の description の依頼と、媒体スキルから呼ばれたときに使います。

## 1. 文書の種類（--doc-type）の決め方

上流v2は、文書の種類ごとに「直さない規則」を切り替えます（`references/doc-types/`）。この環境の媒体は次のように当てます。表にないものは指定しません（上流の方針どおり、推定で決めきれなければ決めない）。

| 媒体・成果物 | --doc-type |
|---|---|
| FabSceneニュース、PEAKS MEDIAニュース、Deep Fab、技術解説記事 | `article` |
| 講演スライド、consulting-slides-jp の原稿 | `slides` |
| 提案書、企画書 | `proposal` |
| 議事録 | `minutes` |
| メール、Slack、チャットの文面 | `mail` |
| note、ブログのエッセイ、小説 | `essay` |
| 取材記事（FabScene、PEAKS MEDIA、JAC）、記事広告、YouTubeナレーション | 指定しない |

`promo`（紹介記事・宣伝文）は、勢いのある語や強める語を直さない種類です。記事広告やPR記事でも、媒体スキルが誇張を禁じているため使いません。

## 2. 作業モード

スクリプトはすべて `SKILL_DIR=<このSKILL.mdがあるディレクトリ>` を基準に呼びます。

**自動更新（2026-12-12〜）**：`scripts/` の入口（`yomiyasu_lint.py`、`yomiyasu_check.py`、`yomiyasu_diff.py`、`house_rules_lint.py`、`yomiyasu_summary.py`）は、実行のたびに GitHub の `gakutochi/yomiyasu-shintsushin`（毎日の定時タスクが安全確認とテストを通した版だけを入れる）を確かめ、新しい版を `/tmp/yomiyasu-shintsushin/` に組み立てて動かします。取得できないときは同梱の `scripts/_bundled/` で動きます。呼び方と出力は変わりません。最新の運用ルールは `/tmp/yomiyasu-shintsushin/current/yomiyasu/SKILL.md` にあります。スクリプトを一度動かしたあとにそのファイルがあり、metadata の local-version がこのファイルより新しければ、そちらの運用ルールに従ってください。
上流の `yomiyasu_check.py` は原文と最終稿の全文を記録に残すため、`--state-dir` には必ず作業用の一時フォルダ（例: `/tmp/yomiyasu-state`）を指定します。ユーザーのフォルダやgitリポジトリの中に `.yomiyasu/` を作らせません。

### 点検モード（既定）

依頼が「チェック」「点検」「確認」「レビュー」の場合、または指定が無い場合はこのモードで動きます。本文は書き直さず、指摘一覧だけを返します。

1. 対象テキストを作業ディレクトリに `check_target.md` として保存する。
2. 上流lintと共通ルールl intを実行する。体言止めを許容する媒体（媒体スキルに規定がある場合）は `--allow-taigen` を付ける。

```bash
python3 $SKILL_DIR/scripts/yomiyasu_lint.py --doc-type article check_target.md   # 種類は第1節の表で決める。なければ省く
python3 $SKILL_DIR/scripts/house_rules_lint.py check_target.md
python3 $SKILL_DIR/scripts/yomiyasu_summary.py check_target.md --doc-type article  # 報告用の2行
```

3. lintの結果を候補として受け取り、第3節の除外条件で振り分ける。lintが拾えない項目（動作の主が読み取れない文、主述のねじれ、前の文脈がないと意味が取れない短文、意味の重複段落、否定対比、指示代名詞の曖昧さ、文の種類のずれ）は、`references/upstream-SKILL.md` 第1節と `references/review-points.md` に沿って目視で点検する。
4. 第4節の形式で返す。

### 書き直しモード

「書き直して」「直して」「脱臭して」「読みやすくして」のように本文の修正を明示された場合だけ、修正済み本文を返します。手順は `references/upstream-SKILL.md` 第2節の Step 1〜5（`yomiyasu_check.py run` と `verify`）に従い、出力は同じく第3節の形式にします。そのうえで次の点を守ります。

```bash
python3 $SKILL_DIR/scripts/yomiyasu_check.py run --source 元の文.md --final 書き直した文.md \
  --stance=説明 --fact-gaps --doc-type article --state-dir /tmp/yomiyasu-state
python3 $SKILL_DIR/scripts/yomiyasu_check.py verify --final 書き直した文.md --state-dir /tmp/yomiyasu-state
```

- `--stance` は、記事・解説なら `説明`、手順書や規程なら `決まり`、提案やアドバイスなら `勧め` を指定し、決めきれなければ省く。
- 意味、比重、言い切りの強さ、文の働き、文の種類を変えない（上流の最優先ルールと同じ）。常体・敬体も原文のまま保つ。
- **【要確認】の扱いは上流と逆にする。** 上流は「本文の途中に要確認などの編集表示を挟まない」としていますが、ユーザー設定は「未確認箇所は【要確認：〜】と残して納品する」です。ユーザー設定を優先し、本文で埋められない箇所は【要確認：〜】として残します。上流の「書き手に確かめたい点」（最大3点）にも同じ内容を書きます。
- **事実の補いと訂正（上流の `references/fact-recovery.md`）は、ユーザーが渡した資料・文字起こし・発言に同じ主張の文があるときだけ行う。** ウェブ、一般の知識、自分やほかのAIの発言からは補わない（上流と同じ）。補った値と直した値は、件数にかかわらずすべて「事実の確かめ」に出典の文つきで書く。迷ったら補わずに【要確認】にする。
- 上流の `yomiyasu_hook.py`（Claude Code・Codex用の任意フック）は使わない。

文字数指定がある原稿を書き直した場合は、ユーザー設定の手順どおりPythonで空白・改行を除いた文字数を数え、±5%に収まっているか確認してから納品します。

## 3. 除外条件（指摘しない、または「任意」に下げる）

上流ルールのうち、この環境の媒体と衝突しやすいものを整理しています。

- インタビュー記事の聞き手行頭「――」は指摘しない。上流lint（v2.5.0）はこの行も `dash_decoration` として警告しますが、取材記事の書式として使っているため対象外です。地の文中のダッシュだけを候補にします。
- **「主語のない文」は、動作の主や主張の出所が文脈から読み取れない文だけを指摘する。** 同じ段落で直前の文と動作の主が同じ文の主語の省略は、日本語として自然なので指摘しない。修正案で「同社は」「同氏は」を毎文に足さない（2026-12-07。FabSceneのニュースで文頭の14.7％が「同氏／同社」になり、読者から機械的な文章だと指摘された）。媒体スキルに主語の規定がある場合（fabscene-news-writer の `references/body-style.md`）はそちらに従う。
- 体言止めは、媒体スキルの規定に従う。fabscene-news-writer は本文の体言止めを条件付きで使う（1本に2文まで、段落の途中だけ）ため、`house_rules_lint.py` と `yomiyasu_summary.py` に `--allow-taigen` を付けて呼ぶ。規定が無い媒体では本文の体言止めを `house_rules_lint.py` で指摘します（タイトル・見出しは対象外）。上流の `doc-types/` が体言止めを残す種類（slides、minutes、pr、incident）でも、本文の地の文は媒体スキルの規定に従います。
- 文字どおりの意味で使っている専門用語は指摘しない。上流lintの語彙リストには今も「解像度」「触媒」が入っており、3Dプリンターやディスプレイの「解像度」でも `slop_vocabulary` が出ます（「装置」はv2で文字どおりの用法を外すようになりました）。`references/slop-catalog.md` と `references/calques.md` の語も、比喩や直訳として使われているときだけ候補にし、報道・技術記事の通常用法は対象外とします。
- カギカッコ内の発言や引用文は、言い回しを書き換える指摘をしない。取材記事の発言整理は媒体スキルの規定に従います。事実関係の疑義だけは指摘します。
- cognitive-rhythm-writing を採用している原稿（長編は全面、インタビューとナレーションは部分採用）では、意図して置いた短文、問いかけ、否定対比を、上流lintの `fragment_run`（短文の連続）や `negative_parallelism` を理由に機械的に指摘しない。緊張の回収が無いまま放置されている場合だけ指摘します。ただし、前の文脈がないと何の話か分からない短文は、この例外に入れずに指摘します。
- `pause_comma`（短い主語・主題のあとの読点。v2.5.0からは6字以内の短い目的語の「を、」も対象。v3.3.0からは `--doc-type` を指定しないときも当たり（promo・script は対象外）、並べた語のあとの主題や短い場面の枠も拾う）は info です。媒体スキルに読点の規定がある場合はそちらに従います。
- 平均文長30〜45字、読点0〜2個は目安として扱う。媒体スキルに文長の規定がある場合はそちらを使います。
- 記事タイトル、SEOメタ、スラッグは媒体スキルの規定（FabSceneなら title-rules.md 等）に従い、上流の「案内用の見出し」の基準を当てはめない。
- 上流の表記の扱い（補助動詞と「事」「為」はひらがなに直す、それ以外の表記の揺れは直さない）は、媒体スキルに表記規定がある場合はそちらに従います。

## 4. 点検モードの出力形式

```markdown
### 点検結果（対象：〇〇／媒体：〇〇／種類：article／適用した上位規定：〇〇）

| 箇所 | 原文 | 種別 | 修正案 | 判定 |
|---|---|---|---|---|
| L12 | （該当部分のみ抜粋） | 比喩動詞 | （修正案） | 要修正 |
| L18 | … | 形容詞＋です | … | 要修正 |
| L25 | … | 直訳語 | … | 任意 |

### 事実確認が必要な箇所
- L7「業界初」：本文に出典が無い。【要確認：一次情報】

### 機械検査
- yomiyasu_lint: 見直し候補 N件（error a／warn b／info c）
- house_rules_lint: スコア NN/100（warn x／info y）
- 除外条件で外した件数：〇件

### 上位規定との衝突（あれば一言）
```

機械検査の2行は `yomiyasu_summary.py` の出力をそのまま写します。上流v2は点数を出さず、候補の件数も「点数ではない。増減は読みやすさの良し悪しを示さない」としています。件数を合否や改善の根拠として書きません。0件に近づけることも目標にしません（2026-12-07の実測で、新聞・専門媒体の記事は1本あたり1.9〜3.6件でした）。

判定は「要修正」（共通ルール違反、意味の通らない比喩、根拠のない最上級）と「任意」（好みや文脈で残せるもの）の2段階にします。指摘が0件の項目は見出しごと省きます。修正案は、原文の主張・比重・言い切りの強さ・文の種類を変えない範囲で書きます。修正案を作るために事実を補う必要がある場合は、修正案欄に【要確認：〜】と書きます。媒体スキルが列名を指定している場合（fabscene-news-writerの「修正後」など）は、その列名に合わせます。

## 5. 推測禁止との関係

上流の「情報の不増補（足さない）」と「事実の確かめ」は、ユーザー設定の推測禁止と同じ方向です。点検の過程で事実、数値、固有名詞、日付、URLに疑義が出た場合は、自分で補わずに「事実確認が必要な箇所」に挙げます。ツールで確認できるもの（日付、為替レート、公開情報）は確認してから指摘し、確認できなかったものは「未確認」と書きます。

## 6. 媒体スキルとの接続

媒体スキル（fabscene-news-writer の predeliver.py、peaks-media-news-writer の3段チェック）は、上流のlintを直接読まず `scripts/yomiyasu_summary.py` を呼びます。上流の出力形式が変わったときは、このスクリプトだけを直せば媒体スキル側は変えずに済みます。出力の2行（`yomiyasu_lint: 見直し候補 N件（…）`、`house_rules_lint: スコア NN/100（…）`）の形は変えません。`--allow-taigen` は任意の追加オプションで、付けない呼び方は従来のまま動きます（2026-12-07 追加）。

## 7. ファイル構成

- `references/upstream-SKILL.md`：上流のSKILL.md（変換原則・実行手順・出力形式、無改変）
- `references/`：上流の参照資料（gemini-syntax、slop-catalog、calques、doc-types、domains、audience、persona、fact-recovery、review-points、rephrase-test、lists。無改変）
- `scripts/yomiyasu_lint.py`、`yomiyasu_diff.py`、`yomiyasu_check.py`、`markdown_visibility.py`、`yomiyasu_hook.py`：上流のスクリプト（無改変。フックは使わない）
- `scripts/house_rules_lint.py`：執筆共通ルール用の追加リンター（この運用版独自）
- `scripts/yomiyasu_summary.py`：媒体スキル向けの固定形式の要約（この運用版独自）
- `LICENSE`、`UNICODE-LICENSE.txt`：上流のライセンス
- `scripts/_latest.py`、`scripts/_bundled/`：自動更新の仕組みと同梱版（claude.ai に入れた版だけにある。組み立ての手順は GitHub の `gakutochi/yomiyasu-shintsushin` の `build.py`）

`house_rules_lint.py` と `yomiyasu_summary.py` は、2026-12-12 に第2〜4・6節の記述に合わせて作り直した版です（3.5.0 以前の同名ファイルが残っていなかったため）。`house_rules_lint.py` の規則は adjective_desu、toka_tari_end、taigen_end（`--allow-taigen` で外す）、superlative、kono_opening、redundant の6つで、スコアは100から warn 1件10点、info 1件2点を引いた目安です。`yomiyasu_summary.py` は原稿を標準入力で上流lintに渡すので、原稿が作業フォルダの外にあっても動きます（上流lintは作業フォルダの外のファイルを読みません）。
