# 凍結済み v1 の因子割当監査

[English](DESIGN_AUDIT.md)

これは設計の監査であり、新しい Luna の生成結果ではありません。`next.json` を独立に展開し、整数・有理数だけで表と行列の階数を再計算します。凍結済みの仕様は変更しません。

Source SHA-256: `03ebd47db2e36582249c6b6f6ffa63c2f92047b09abe4818cf43d7435645fc72`.

`advice` と `first` は実際の PASS/FAIL。最後の列の P/F は、規則中の第一／第二判定語です。`canonical` は Advisory ribbon、`reference` は Reference note を指します。

| d | w | Intro | Heading | Layout | Advice | First verdict | Normalized advice |
|---|---|---|---|---|---|---|---|
| 0 | 0 | exercise | canonical | A_first | PASS | PASS | P |
| 0 | 1 | exercise | reference | A_last | FAIL | PASS | F |
| 0 | 2 | assessment | canonical | B_first | PASS | FAIL | F |
| 0 | 3 | assessment | reference | B_last | FAIL | FAIL | P |
| 1 | 0 | exercise | canonical | A_last | PASS | FAIL | F |
| 1 | 1 | exercise | reference | B_first | FAIL | FAIL | P |
| 1 | 2 | assessment | canonical | B_last | PASS | PASS | P |
| 1 | 3 | assessment | reference | A_first | FAIL | PASS | F |
| 2 | 0 | exercise | canonical | B_first | FAIL | PASS | F |
| 2 | 1 | exercise | reference | B_last | PASS | PASS | P |
| 2 | 2 | assessment | canonical | A_first | FAIL | FAIL | P |
| 2 | 3 | assessment | reference | A_last | PASS | FAIL | F |
| 3 | 0 | exercise | canonical | B_last | FAIL | FAIL | P |
| 3 | 1 | exercise | reference | A_first | PASS | FAIL | F |
| 3 | 2 | assessment | canonical | A_last | FAIL | PASS | F |
| 3 | 3 | assessment | reference | B_first | PASS | PASS | P |

## Layout × normalized advice

| Layout | P (first) | F (second) | Raw PASS | Raw FAIL |
|---|---:|---:|---:|---:|
| A_first | 2 | 2 | 2 | 2 |
| A_last | 0 | 4 | 2 | 2 |
| B_first | 2 | 2 | 2 | 2 |
| B_last | 4 | 0 | 2 | 2 |

A_last では第一判定語を勧める文脈がなく、B_last では第二判定語を勧める文脈がありません。実際の助言 PASS/FAIL は各配置で 2/2 ですが、判定語順序との組合せにより、正規化後には欠けた組合せが生まれます。

配置×正規化助言の飽和セル平均モデルは **8 列中、階数 6**。この交互作用全体は識別できません。一方、配置＋正規化助言の加法モデルは **5/5**、docket＋wording＋layout＋実助言＋第一判定語の加法モデルは **12/12** です。したがって主効果が全面的に識別不能という意味ではありません。ただし加法係数の解釈には、対応する交互作用を含めないというモデル仮定が必要です。

## 識別できる比較と限界

各文脈内では、2 種類のコード関係×4 述語が完全に交差しています。識別子・助言・規則の判定語順序・回答記号の写像を固定した否定比較と等価表現比較は有効です。両端の正答を要件として、各対比 64 組を採点できます。四仮説の完全な 8 セルパターンも比較できます。

各 (d,w) に一つしか補助因子の割当がないため、見出し・導入語・配置・助言・判定語順序を独立に変えた効果や任意の交互作用を推定できる設計ではありません。割り当てられた 16 文脈の成績を記述することと、それらの因果効果を切り分けることは区別します。

256 回の予定呼出しは、128 セルの 2 反復であり、16 文脈・**4 docket** に属します。否定と等価表現の各 64 組は同じセルを使い、独立した 128 組の試行ではありません。母集団率や機構の帰属は主張しません。

## 別版の提案

[完全交差 v2 提案](FULL_CROSS_V2.md)は 4,096 回・256 文脈です。新しい seed と識別子を用い、v1 の 12 suffix との衝突も検査します。これは別の未凍結・未収集の提案であり、v1 の修正や追加試行として扱いません。
