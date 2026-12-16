# ドキュメント

[English](README.md) | 日本語

初めての方は[プロジェクトの概要](../README.ja.md)から、結果を先に知りたい方は[暫定総括](../reports/README.ja.md)からお読みください。回答の予測、内部への介入、根拠が足りず予測を見送った例を分けて紹介しています。

12月の記録は[公開重みでの試験](../reports/heading_transfer_20261208/README.ja.md)、[Lunaの最初の5試験](../reports/luna_consistency_20261212/README.ja.md)、[続く2試験](../reports/luna_holdout_20261216/README.ja.md)の順に読めます。[12月2日のロードマップ](research_roadmap_20261202.ja.md)には当時の判断・停止条件を残しています。

## 目的別の入口

| 目的 | English | 日本語 |
|---|---|---|
| 新規実測を行わずに、見出し効果の次の自然回答診断を準備する | [Design and scorer](../successors/oss_reliance_regime_v0/heading_dependence_v1/README.md) | [規則・助言・文字・行順の診断](../successors/oss_reliance_regime_v0/heading_dependence_v1/README.ja.md) |
| 11月3–4日：APIの挙動、公開重みへの介入、次に比較する範囲 | [Research checkpoint](../reports/advisory_interventions_20261104/README.md) | [実験記録と次の小設計](../reports/advisory_interventions_20261104/README.ja.md) |
| tomographyと呼ぶために何が不足しているか | [Readiness and stop rules](tomography_readiness.md) | [判定条件](tomography_readiness.ja.md) |
| 弱観測・衝突例・Lunaへの事前予測 | [Checkpoint](../reports/weak_projection_checkpoint_20261102/README.md) | [実験記録](../reports/weak_projection_checkpoint_20261102/README.ja.md) |
| 概要と最初の目標 | [README](../README.md) | [README](../README.ja.md) |
| セットアップ・合成試験・主張の範囲 | [Technical guide](technical_guide.md) | [技術ガイド](technical_guide.ja.md) |
| 10月31日のGPT-6 Luna結果とreplay | [Report](../reports/gpt6luna_answer_mapping_20261031/README.md) | [レポート](../reports/gpt6luna_answer_mapping_20261031/README.ja.md) |
| 凍結したoutput-contract設計（実行許可ではありません） | [Design](../successors/oss_reliance_regime_v0/output_contract_probe_v1/README.md) | [小設計](../successors/oss_reliance_regime_v0/output_contract_probe_v1/README.ja.md) |
| 保存済み回答を採点する・モデルなしで動作を確かめる | [Guide](../successors/oss_reliance_regime_v0/output_contract_scoring_v1/README.md) | [採点と模擬実行](../successors/oss_reliance_regime_v0/output_contract_scoring_v1/README.ja.md) |
| 10月29日のMistral結果とreplay | [Report](../reports/mistral_bridge_20261029/README.md) | [レポート](../reports/mistral_bridge_20261029/README.ja.md) |
| 凍結済みの親answer-mapping設計 | [Design](../successors/oss_reliance_regime_v0/answer_mapping_probe_v1/README.md) | [小設計](../successors/oss_reliance_regime_v0/answer_mapping_probe_v1/README.ja.md) |
| 初回の実測結果とoffline replay | [Report](../reports/output_only_bridge_20261023/README.md) | [レポート](../reports/output_only_bridge_20261023/README.ja.md) |
| V2のcontent/format/reference-set interface | [V2](../successors/oss_reliance_regime_v0/output_only_bridge_v2/README.md) | [V2](../successors/oss_reliance_regime_v0/output_only_bridge_v2/README.ja.md) |
| 以前の小規模bridge試験の提案 | [Strategy](next_bridge_pilot.md) | [以前の作戦](next_bridge_pilot.ja.md) |
| 開発への参加と証拠の扱い | [Contributing](../CONTRIBUTING.md) | [開発への参加](../CONTRIBUTING.ja.md) |
| 実行許可とデータ管理 | [Responsible use](../RESPONSIBLE_USE.md) | [責任ある利用](../RESPONSIBLE_USE.ja.md) |

## 詳細な研究資料

以下の仕様書は英語の原本を維持しています。日英の[技術ガイド](technical_guide.ja.md)では主な設計判断を説明していますが、仕様書の代わりではありません。

- [Research contract](research_contract.md)：estimand、証拠の段階、独立単位を定義しています。
- [Architecture](architecture.md)：観測、較正、評価の境界を説明しています。
- [Roadmap](roadmap.md)：合成対照からprospective transferへ進む条件をまとめています。
- [Industrial thesis](industrial_thesis.md)：思考を読む装置ではなく、範囲を限定した監査器としての用途を示しています。
- [Prior art](prior_art.md)：関連研究と目指す貢献を整理しています。
- [凍結済みOSS-1 protocol](../protocols/oss_reliance_regime_v0/protocol.json)。
- [v1実行時のsource contract](../successors/oss_reliance_regime_v0/output_only_bridge_v1/README.md)。

## 翻訳と証拠の扱い

英日どちらでも、数値、分母、コマンド、識別子、不確実性、主張の強さを揃えます。
翻訳を理由に開発用データをprospective evidenceへ格上げしません。
記述が食い違う場合は、リンク先の機械可読な契約とデータを確認してください。
強い方の主張を黙って採用せず、両言語の文書を修正します。

ハッシュ固定したprotocol、実行時ソース、manifest、生の観測記録は翻訳で書き換えません。
必要な説明は別文書に追加します。公開replayはv1の６ソースすべてのハッシュを検証し、
元の棄権を一次結果として維持します。

core package、10月29日・31日のreplay、両probe設計はPython 3.10以降に対応しています。
10月23日の保存済みreplayにはPython 3.12が必要です。
掲載しているofflineの実行例では、モデルやAPIを呼び出しません。
