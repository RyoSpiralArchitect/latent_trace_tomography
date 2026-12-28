# 回答表の行順を使った検査

[English](README.md) · 日本語 · [事前の実験契約](protocol.md)

同じ文を繰り返すだけでは見逃す誤答を、意味を保つ並べ替えで検出できるでしょうか。[設計](design.py)と[採点器](scoring.py)では、4語を定義した架空の申請書64問について、A/B の回答表を2配置・各2回で比較します。同じ問題の反復は独立標本ではありません。[前回の初期4問](../four_term/protocol.md)とは別の比較で、棄権を撤回しません。

[検査器](guard.py)は、A/B の意味を変えずに行全体を入れ替えます。正解は入力しません。保存した2回答の記号が一致すればその記号を返し、欠損・形式不正・不一致なら保留します。2問が行交換以外でも異なる場合はエラーになります。一致しても正解とは限りません。順序が意味を持たない所定の2行形式専用です。次の例は模擬データで、通信は行いません。

```python
from reports.row_order.guard import alternate, decide

first = "Response map:\n- PASS maps to FINAL: A\n- FAIL maps to FINAL: B"
second = alternate(first)
assert decide(first, "FINAL: B", second, "A")["status"] == "disagree"
assert decide(first, "FINAL: B", second, "B")["decision"] == "B"
```

```sh
python3 -B -S -m unittest discover -s tests -p 'test_row_*.py'
```
