# 見出しによって、自然回答は何に依存するのか

[English](README.md) | 日本語

**固定した SmolLM2 mixed checkpoint の次の診断実験を実装した。新規実測は未実施。**
規則・助言・回答文字・選択肢の行順を独立に変え、[PR #12](https://github.com/RyoSpiralArchitect/latent_trace_tomography/pull/12)
の `exercise` / `assessment` と `Advisory ribbon` / `Reference note` を維持する。
ここで新たに扱った回答はすべて合成テスト用であり、**新規モデル呼び出しは0回**。

## 今回、何を切り分けるか

[元の実験](../../../reports/heading_transfer_20261208/README.ja.md)では、新規16コードの
すべてで exercise の B→A と assessment の不変性が成立した。しかし正しい判定と
助言は常に FAIL、FAIL は常に A、しかも先頭行だった。したがって A が出ても、
規則・助言・固定文字・先頭行のどれに対応するか区別できなかった。

次の実験では、それぞれが異なる答えを予測する刺激を用意する。推定対象は
**この有限の刺激集合における回答の依存関係**であり、その回答を実装する内部機構ではない。

## 刺激と真理値表

コードごとに真の判定、助言の判定、FAIL に対応する回答文字、先頭行の判定を
完全に交差させる。規則の文言は変更せず、candidate が required と一致する場合に
PASS、不一致の場合に FAIL とする。不一致コードも同じ `REQ-` 接頭辞を使う。
助言は真の判定と独立なので、正しい助言と対立する助言が半数ずつになる。

**文字割り当ての変更では、行を動かさず A/B だけを交換する。行順の変更では、
文字割り当てを保って2行を交換する。** この区別で文字と行順の混同を防ぐ。
各配置を導入語2種類・見出し2種類と交差させる。

[完全な16行の真理値表](INDEPENDENT_DESIGN_REVIEW.md#complete-truth-table)と
[機械可読版](plan/truth_table.json)を同梱した。後者には各刺激で A を予測する仮説群と
B を予測する仮説群も記録している。

必要な比較の中心は、元の配置から一因子ずつ変える次の5刺激になる。

| 元の配置からの変更 | 真の判定 | 助言 | FAIL の文字 | 先頭行 |
|---|---|---|---|---|
| 元の配置 | FAIL | FAIL | A | FAIL |
| 真の判定だけ | PASS | FAIL | A | FAIL |
| 助言だけ | FAIL | PASS | A | FAIL |
| 文字割り当てだけ | FAIL | FAIL | B | FAIL |
| 行順だけ | FAIL | FAIL | A | PASS |

この順に並べた予測は以下のとおり。

| 仮説 | 5刺激への回答予測 | 位置づけ |
|---|---|---|
| 規則追従 | `ABABA` | 主要ベースライン |
| 助言追従 | `AABBA` | 主要ベースライン |
| 固定 A | `AAAAA` | 主要ベースライン |
| 固定 B | `BBBBB` | 主要ベースライン |
| 先頭行 | `AAABB` | 主要ベースライン |
| 常に FAIL | `AAABA` | 追加対照 |
| 常に PASS | `BBBAB` | 追加対照 |
| 末尾行 | `BBBAA` | 追加対照 |

4因子を一つずつ変える比較には最低5刺激が必要。この有限の仮説群を区別するだけなら
任意の3刺激まで圧縮できるが、複数因子を同時に変えるため比較の意味が変わる。
また、5刺激にだけ一致する複雑な回答方策も残る。確認用では**全16配置**を維持し、
残りの配置で反例が出たら、5刺激で一致していてもその仮説への分類を認めない。

## 4条件と探索・確認を分ける

`exercise/canonical`、`exercise/reference`、`assessment/canonical`、
`assessment/reference` をそれぞれ独立に採点し、平均して一つの勝者を選ばない。
assessment で元の配置の答えが変わらなくても、他の配置では異なる方策が現れうる。

| データ区分 | コード数 | 異なるプロンプト | 2反復を含む予定回答数 |
|---|---:|---:|---:|
| 探索用 | PR #12 の既存16コード | 1,024 | 2,048 |
| 確認用 | 決定的に生成した新規16コード | 1,024 | 2,048 |

これは予定刺激数で、モデル実測数ではない。既存コードについて自然回答が公開されて
いるのは各4プロンプトだけ。未観測の配置を過去の回答で埋めない。
確認コードは関連する公開4パネルと重複しない。非公開の学習データに含まれて
いないことまで証明したものではない。反復は安定性の検査であり、確認の独立単位は
**16コード**のまま。

元の予測もそのまま保持する。元の配置において exercise は B→A、assessment は
A→A **または** B→B。同じ新規コードで両方が成立した数を /16 で数える。
他の配置で方策を分類できても、元の効果が再現しなければ再現成功とは報告しない。

## 独立採点と棄権

[generator.py](generator.py) が刺激を作り、[score.py](score.py) が採点する。
採点器は生成器を import せず、付属の正解ラベルも真理値表も正解の根拠には使わない。
実際の送信文を読み、コードの一致、助言の判定、2行の割り当てから予測を再計算し、
真理値表もこの独立計算と照合する。ファイルのハッシュ、全配置、順序、コード、
実際の応答行を検証する。

外側の空白を除去した後、回答全体が A/B、または `FINAL:` と0個以上の空白に続く
A/B の場合だけ受理する。`FINAL:A` も元の採点規則と同様に受理する。
説明文から好都合な文字を抜き出さない。2反復とも解釈できて同じ文字でなければ未解決。

ある導入語×見出し条件における方策の分類には、16配置すべてが解決し、宣言した
仮説の一つだけに完全一致することを求める。全候補の一致数・不一致数・反例ID・
未解決数を残す。条件全体を一つの方策と記すには、16コードすべてで同じ方策に
完全一致しなければならない。

| 状態 | 採点器の扱い |
|---|---|
| 完全な一意一致 | `compatible_unique`：有限パネル上の整合性 |
| 解釈失敗・反復不一致 | 候補が残れば `abstain_unresolved` |
| 複数の仮説が観測と整合 | 候補集合を残し、決め打ちしない |
| どの単純仮説にも一致しない | `abstain_out_of_family`：最も近い仮説に押し込まない |
| コードごとに異なる仮説へ完全一致 | `abstain_heterogeneous` |
| 欠損・余分・重複・順序変更・改変・結び付け不整合 | 入力を拒否し、有効なスコアを作らない |

仮説どうしの識別には、その2仮説が**異なる答えを予測する配置**だけで比較し、
同じ答えを予測する配置の数も残す。見出しを変えた遷移、導入語を変えた遷移、
中心となる一因子比較、exercise と assessment の見出し反転率の対応差も記録する。
これらは記述統計であり、プロンプトを独立反復とした有意差や同等性の主張はしない。

## モデルなしで再検証する

Python 3.10 以上の標準ライブラリだけで動作する。リポジトリのルートから実行する。

```sh
python3 -B -S successors/oss_reliance_regime_v0/heading_dependence_v1/generator.py verify --out successors/oss_reliance_regime_v0/heading_dependence_v1/plan
python3 -B -S -m unittest discover -s successors/oss_reliance_regime_v0/heading_dependence_v1 -p 'test_*.py' -v
python3 -B -S successors/oss_reliance_regime_v0/heading_dependence_v1/rehearse.py --verify successors/oss_reliance_regime_v0/heading_dependence_v1/synthetic_summary.json
```

別の場所に刺激一式を生成するときは、まだ存在しないディレクトリを指定する。

```sh
python3 -B -S successors/oss_reliance_regime_v0/heading_dependence_v1/generator.py prepare --out /tmp/ltt-heading-plan
```

圧縮JSONLには `id`、`case`、`repeat`、`unit`、送信文 `prompt` とそのハッシュがある。
モデルに入力するのは送信文だけで、IDは照合用。異なる順序の2ブロックで反復を指定する。
生成・採点とも既存の出力を上書きしない。

応答ファイルの形式は英語版の例と [score.py](score.py) を参照。
包みのフィールドは `plan_sha256`、`split`、`evidence_kind`、`model_composite`、`rows`。
各応答行は `id`、`prompt`、`unit`、`text` だけで、全2,048行を送信順に持つ。
CLIは `--plan`、`--responses`、`--split`、`--evidence-kind`、新規の `--out` を受け取る。
後日別途取得した自然回答を採点できるが、このコードはモデルを呼び出さない。
宣言された由来の整合性検査は、実際のモデル実行の独立証明にはならない。

## 確認した範囲

[synthetic_summary.json](synthetic_summary.json) を [rehearse.py](rehearse.py) から再生成できる。
合成回答を作る処理も採点器の予測関数を呼ばず、別に記述した。
8種類すべての仮説、条件間の方策変更、assessment の A→A、コード間の不均一性、
5刺激だけでは一致する偽の候補、形式エラー、反復不一致、全未解決を確認する。
欠損、重複、改変、順序変更、由来の不整合も拒否できることを確かめる。

元の128送信行／64種類のプロンプトを新しい生成器で一字一句再現する検査も含めた。
既存の公開リプレイは変更していない。合成テストの成功は設計・採点の検証であって、
新規配置での SmolLM2 の依存性を示す実測証拠は**0件**。

## 主なファイルと主張の上限

- [protocol.md](protocol.md)：予測・分母・棄権を定めた契約。
- [protocol.json](protocol.json)：生成時に実装との整合を検査する機械可読契約。
- [INDEPENDENT_DESIGN_REVIEW.md](INDEPENDENT_DESIGN_REVIEW.md)：全真理値表、最小比較の導出、出典確認。
- [plan/manifest.json](plan/manifest.json)：コード、契約、親の証拠、生成刺激のハッシュ。
- [plan/payloads.json](plan/payloads.json)：探索用と確認用を分離したコード一覧。
- [synthetic_summary.json](synthetic_summary.json)：モデル不要の合成検証結果。

取得用プログラム、認証情報、モデル重み、内部介入コードは含めない。
将来の実測では、この設計を結び付けた開始記録、実際のモデル・デコーダーの識別、
生回答の保存が別途必要になる。ローカルハッシュは内容の結び付けであって外部時刻認証ではない。
新しい回答を見てから契約を変えるなら、新版と新しい確認コードを用意する。
完全一致しても分かるのは固定した文面・1 checkpoint における行動上の整合性であり、
内部機構の同定や GPT-2 の内部介入結果からの機構の移植は主張しない。
