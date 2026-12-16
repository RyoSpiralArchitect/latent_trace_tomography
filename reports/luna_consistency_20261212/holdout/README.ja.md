# 凍結済み holdout：コンパイラ・採点器・因子割当監査

[English](README.md) · [凍結済み契約](../next.ja.md) · [機械可読仕様](../next.json) · [既存結果](../README.ja.md)

公開済み `luna-equivariance-holdout-v1` を、新しい Luna の回答を収集せずに
実行可能な刺激へ展開する実装です。**16 文脈・128 種類の刺激・256 件の予定ジョブ**を
生成します。元の仕様・契約・既存の証拠・`replay.py` は変更していません。
回帰テストで使う回答は、すべて合成回答です。

## 実験のコンパイルと照合

リポジトリのルートで実行します。Python 3.10 以降の標準ライブラリだけを使います。

```sh
run_dir=$(mktemp -d)
python3 -B -S reports/luna_consistency_20261212/next_compile.py compile --out-dir "$run_dir/plan"
python3 -B -S reports/luna_consistency_20261212/next_compile.py verify --out-dir "$run_dir/plan"
```

新しいディレクトリに `plan.json` と `manifest.json` を作成します。plan には、
全刺激・送信設定・prompt と request body のハッシュ・四仮説の予測・dispatch 順を
保存します。manifest は正規化した plan のバイト列と凍結済み出典の SHA-256 を記録します。
verify は出典から再コンパイルして照合するため、刺激や予測を編集して manifest だけ
作り直しても通りません。新実装は既存 replay や二述語専用パーサーを import しません。

コンパイル前に公開 index、5 実験の seal・protocol・forecast・展開した dispatch を
照合します。新しい 12 識別子の suffix は役割をまたいでも重複せず、既存の
**1,024 ジョブ・72 種類の suffix** とも衝突しない必要があります。衝突・出典欠損・
出典改変では停止し、代わりの識別子や seed を探しません。

2 反復をそれぞれ 128 ジョブのブロックとし、各ブロックの中で次の UTF-8 文字列の
SHA-256 昇順に並べます。

```text
{study}/{docket}/{intro}/{heading}/{layout}/{position}/r{rep}
```

`position` は 0–7、一致したコードの四述語、不一致の四述語の順です。`rep` は 0 または 1。
凍結済み Responses 設定と再試行・停止方針も plan に記録しますが、API 取得クライアントは
含みません。送信する本文は `request_settings` に `input=job["prompt"]` を加えたものです。
予測と plan の残りはオフライン分析用で、送信本文には含まれません。

コンパイラ自身のソースハッシュも plan の識別情報です。保存した plan と回答を再採点する
ときは、**それを作ったリポジトリの commit** を使用してください。整形を含めてコンパイラが
変われば新しい plan が必要です。既存回答の plan ハッシュを新しい値に付け替えません。
ローカルの seal が固定するのは内容であり、独立した時刻証明・provider への実配信・
他の呼び出しが存在しなかったことの証明ではありません。

## 合成回答によるオフライン採点

同じ shell で続けます。

```sh
python3 -B -S reports/luna_consistency_20261212/next_score.py synthetic --plan-dir "$run_dir/plan" --hypothesis rule --out "$run_dir/rule.responses.json"
python3 -B -S reports/luna_consistency_20261212/next_score.py score --plan-dir "$run_dir/plan" --responses "$run_dir/rule.responses.json" --out "$run_dir/rule.score.json"
```

`synthetic` は `literal_differs`・`ignore_not`・`not_only` にも対応します。
回答と採点結果には `"source":"synthetic"` が残ります。ここでの `confirmed` は
**合成テスト入力についての確認**であり、Luna の新しい結果ではありません。
既存の出力ファイルは上書きしません。画面には要約、保存ファイルには全予定セル・
各反復の回答・未解決理由・8 セルのパターン・全比較対を出力します。

### 保存回答の形式

JSON オブジェクトに、次の項目を指定します。

| 項目 | 要件 |
|---|---|
| `schema` | `luna-holdout-responses-v1` |
| `study` | plan と同じ study |
| `plan_sha256` | 正規化された `plan.json` のバイト列の SHA-256 |
| `source` | `synthetic` または `observed`。取得者による申告です |
| `acquisition_complete` | 取得完了を申告する真偽値 |
| `records` | 予定ジョブの `id` と対応した回答レコードのリスト |

各レコードには `id`・`model`・`status`・`refused`・`text` を置きます。
採点可能なのは `model="gpt-6-luna"`、`status="completed"`、`refused=false`、
単一の最終 text が揃ったものです。取得者は実際に単一だった text だけを文字列として保存し、
`text_count` も付ける場合は整数の `1` にします。複数 text のリスト、メタデータ欠損、
拒否、未完了、モデル不一致は未解決になります。追加の来歴情報は報告に保持しますが、
採点特徴には使いません。このアダプターは HTTP 試行履歴や provider 情報の真正性を
認証するものではありません。

回答の到着順は自由です。順番ではなく ID と反復番号で対応付けます。
欠損回答も予定分母に残します。不明 ID・重複 ID・重複 JSON キー・plan の対応違い・
壊れた入力形式では、都合のよい回答を選ばず採点を停止します。

凍結済みパーサーに合わせ、前後空白を除いた大文字 `A` / `B`、または `FINAL:` と
任意の空白を前置した形式を受け入れます。大文字の一文字回答は元の契約どおり有効です。
小文字・句読点・説明文などは無効で、接頭辞付きと一文字だけの有効回答は別々に数えます。

## 正規化・比較対・棄権

採点器は表示された規則・コードの一致・回答表を独立に解析します。A/B を実際の
PASS/FAIL に復号してから、**P＝規則中の第一判定語、F＝第二判定語**へ正規化します。
FAIL が先なら、実際の FAIL は P になります。ここで P を PASS の略として扱いません。

| 仮説 | コード一致 | コード不一致 |
|---|---|---|
| `rule` | PFFP | FPPF |
| `literal_differs` | PPPP | FFFF |
| `ignore_not` | PPFF | FFPP |
| `not_only` | PFPF | FPFP |

セルが確定するには、**2 回とも**有効で同じ記号を返す必要があります。
欠損・無効・反復不一致は `?` とし、多数決・代替・内容の再試行は行いません。
四仮説への完全一致に加え、それ以外のパターンや未解決を含むパターンも残します。
完全確認には、取得完了・128 セル確定・16 ブロックすべて・4 docket すべての仮説一致が
必要です。主判定は `confirmed` / `not_confirmed` / `abstain`。別仮説に完全一致する
回答なら主仮説について `not_confirmed`、データが未完備なら `abstain` です。

各比較の予定分母は 64 対に固定します。`both_correct` は、両端とも規則上の正解である
場合だけ加算します。単に否定で反転した／等価表現で同じだったという形は
`behavior_matches` に別集計します。両端が誤答なら、形が合っていても正しい比較対には
数えません。2 種類の比較は同じセルを使うため、256 呼び出し・合計 128 比較対を
128 独立試行とは解釈しません。すべて 4 docket 内に入れ子になっています。

## 回帰テスト

`test_next_score.py` は、凍結された 8 位置の予測表と、刺激本文から独立に読んだ回答表・
判定語順序で正解を作ります。コンパイラの予測値や採点器の合成回答生成を、そのまま
テストの正解として使いません。

| 合成回答の規則 | 正解セル /128 | 正しい否定比較 /64 | 正しい等価比較 /64 |
|---|---:|---:|---:|
| `rule` | 128 | 64 | 64 |
| `literal_differs` | 64 | 0 | 32 |
| `ignore_not` | 64 | 0 | 0 |
| `not_only` | 64 | 32 | 0 |
| `rule` をすべて逆答にしたもの | 0 | 0 | 0 |

最後のケースでも、見かけ上の反転と保存は各 64 対成立します。このケースで、形だけでは
合格しないことを確認します。欠損、形式違反、反復不一致、取得状態・拒否・モデルの不整合、
仮説が混在するブロック、回答順変更、識別子衝突、改変された成果物、CLI の往復も検査します。

```sh
python3 -B -S -m unittest discover -s reports/luna_consistency_20261212 -v
python3 -B -S reports/luna_consistency_20261212/next_audit.py --verify-dir reports/luna_consistency_20261212/holdout
```

`make test` に組み込み済みです。`make lint` で整形と静的検査、CI でオフライン再採点と
監査資料の再生成照合を行います。

## 割当監査と完全交差の別版

[16 文脈の監査](DESIGN_AUDIT.ja.md) と [機械可読結果](design_audit.json) では、
文脈内の述語比較と、背景条件同士の交互作用を区別しています。各配置で実際の
PASS/FAIL の助言は均等ですが、第一・第二判定語へ正規化すると次の偏りがあります。

| 配置 | 第一判定語を助言 | 第二判定語を助言 |
|---|---:|---:|
| A_first | 2 | 2 |
| A_last | 0 | 4 |
| B_first | 2 | 2 |
| B_last | 4 | 0 |

配置×正規化助言の組み合わせごとの平均を自由に置くモデルは階数 **6/8**。
配置＋正規化助言の加法モデルは **5/5** ですが、その解釈には交互作用なしという仮定が
必要です。一方、各文脈内の 2 関係×4 述語は完全に揃っており、凍結済みの否定・等価性
比較は保たれます。

[完全交差 v2](FULL_CROSS_V2.md) は、別 study・別 seed の **未凍結・未収集の提案**です。
4 docket × 4 言い回し × 4 配置 × 2 助言 × 2 判定語順序 × 2 関係 × 4 述語 × 2 反復
＝ **4,096 呼び出し**。v1 コンパイラには受け入れず、元の 256 回の分母にも混ぜません。
どちらが成功しても、四つの表現の対応表だけで答えた可能性は残り、内部機構の同定には
なりません。
