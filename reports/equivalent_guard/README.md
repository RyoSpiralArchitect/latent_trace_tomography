# Equivalent guard

Can an auditor recover a correct answer when a logically equivalent probe
disagrees? This is a fixed synthetic two-code task. The [protocol](protocol.md)
separates error forecasting on four equivalent wordings from the actual
decision to accept or hold the starting symbol. No lookup of model internals
or answer labels is required by the guard.

A term such as PEK may mean “distinct”. Testing whether it holds and testing
whether “identical” does *not* hold give the same branch. These are different
from exchanging the verdicts and using the other definition with the same
polarity. All three texts preserve the verdict and the A/B codebook.

## Offline use

From the repository root, run:

```sh
python3 -B -S -m unittest discover -s tests -p test_equivalent_guard.py -v
```

- [design.py](design.py): 64 synthetic filings, one designated start and
  four follow-ups each. The 256 non-repeat forms have fixed risk predictions.
- [guard.py](guard.py): pass two `(prompt, text)` pairs to `decide`. Only on
  `needs_confirmation` pass an additional pair using
  `alternate(original_prompt, "same_branch")`. A returned `None` never
  authorizes accepting a symbol. This assumes a valid generated filing,
  not an arbitrary natural-language policy.
- [scoring.py](scoring.py): `evaluate` takes records containing exactly
  `id`, `prompt_sha256` and `text`. It checks input binding and scores the
  fixed panel. It cannot certify provenance or the provider's identity.

## 日本語

同じ判断になるように言い換えたのに回答が割れたとき、正しい初答まで保留して
しまうことがあります。この検査は、初答を受理するか、確認に戻すかを決めます。
別の回答への差し替えはしません。

1. 用語の定義と判定順を反転して再度問います。記号が一致すれば初答を受理します。
2. 一致しない場合、元の条件が「コードが違うとき」を表すかだけを調べます。
   実際のコードが一致するかは判定しません。
3. 「違うとき」を表す場合に限り、定義と肯否を反転し、分岐を変えずに確認します。
   この回答が初答と一致した場合だけ保留を解除します。

[実験契約](protocol.md)には、正答の回収と誤答の通過を別々に記録するための
事前条件があります。汎用の正解判定器や、内部機構の同定手法ではありません。
