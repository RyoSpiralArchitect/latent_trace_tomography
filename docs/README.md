# Documentation

English | [日本語](README.ja.md)

Start with [the project](../README.md) or go straight to the
[interim findings](../reports/README.md). The synthesis separates forecasts,
internal interventions and cases where the evidence did not support a prediction.

For December, read the [open-weight test](../reports/heading_transfer_20261208/README.md),
the [first five Luna panels](../reports/luna_consistency_20261212/README.md)
and the [two follow-ups](../reports/luna_holdout_20261216/README.md).
The [December 2 roadmap](research_roadmap_20261202.md) records the earlier gates.

## Reading paths

| Purpose | English | 日本語 |
|---|---|---|
| Next natural-answer heading diagnostic, without new inference | [Design and scorer](../successors/oss_reliance_regime_v0/heading_dependence_v1/README.md) | [規則・助言・文字・行順の診断](../successors/oss_reliance_regime_v0/heading_dependence_v1/README.ja.md) |
| November 3–4: endpoint behavior, OSS interventions and the next span test | [Research checkpoint](../reports/advisory_interventions_20261104/README.md) | [実験記録と次の小設計](../reports/advisory_interventions_20261104/README.ja.md) |
| What is still missing before a tomography claim? | [Readiness and stop rules](tomography_readiness.md) | [判定条件](tomography_readiness.ja.md) |
| Weak projections, known collisions and a prospective Luna check | [Checkpoint](../reports/weak_projection_checkpoint_20261102/README.md) | [実験記録](../reports/weak_projection_checkpoint_20261102/README.ja.md) |
| Project and first goal | [README](../README.md) | [README](../README.ja.md) |
| Setup, synthetic checks and scientific boundaries | [Technical guide](technical_guide.md) | [技術ガイド](technical_guide.ja.md) |
| GPT-6 Luna result and replay (October 31) | [Report](../reports/gpt6luna_answer_mapping_20261031/README.md) | [レポート](../reports/gpt6luna_answer_mapping_20261031/README.ja.md) |
| Frozen output-contract design (not itself an authorization) | [Design](../successors/oss_reliance_regime_v0/output_contract_probe_v1/README.md) | [小設計](../successors/oss_reliance_regime_v0/output_contract_probe_v1/README.ja.md) |
| Score saved text or rehearse without a model | [Guide](../successors/oss_reliance_regime_v0/output_contract_scoring_v1/README.md) | [採点と模擬実行](../successors/oss_reliance_regime_v0/output_contract_scoring_v1/README.ja.md) |
| Mistral result and replay (October 29) | [Report](../reports/mistral_bridge_20261029/README.md) | [レポート](../reports/mistral_bridge_20261029/README.ja.md) |
| Frozen parent answer-mapping design | [Design](../successors/oss_reliance_regime_v0/answer_mapping_probe_v1/README.md) | [小設計](../successors/oss_reliance_regime_v0/answer_mapping_probe_v1/README.ja.md) |
| First live results and offline replay | [Report](../reports/output_only_bridge_20261023/README.md) | [レポート](../reports/output_only_bridge_20261023/README.ja.md) |
| V2 content/format/reference-set interface | [V2](../successors/oss_reliance_regime_v0/output_only_bridge_v2/README.md) | [V2](../successors/oss_reliance_regime_v0/output_only_bridge_v2/README.ja.md) |
| Earlier bounded bridge proposal (historical) | [Strategy](next_bridge_pilot.md) | [以前の作戦](next_bridge_pilot.ja.md) |
| Contribution and evidence rules | [Contributing](../CONTRIBUTING.md) | [開発への参加](../CONTRIBUTING.ja.md) |
| Authorization and data handling | [Responsible use](../RESPONSIBLE_USE.md) | [責任ある利用](../RESPONSIBLE_USE.ja.md) |

## Detailed research references

The following specifications remain in English. The bilingual
[technical guide](technical_guide.md) explains the main decisions but does not replace them.

- [Research contract](research_contract.md): estimand, evidence tiers, independent units.
- [Architecture](architecture.md): observation, calibration, and evaluation boundaries.
- [Roadmap](roadmap.md): gates from synthetic controls to prospective transfer.
- [Industrial thesis](industrial_thesis.md): a bounded audit instrument, not a thought reader.
- [Prior art](prior_art.md): related research and the intended contribution.
- [Frozen OSS-1 protocol](../protocols/oss_reliance_regime_v0/protocol.json).
- [As-run v1 source contract](../successors/oss_reliance_regime_v0/output_only_bridge_v1/README.md).

## Translation and evidence policy

English and Japanese narrative documents must preserve counts, denominators,
commands, identifiers, uncertainty, and claim strength. Neither translation may
upgrade development data into prospective evidence. If versions disagree, inspect
the linked machine-readable contract and data; do not silently choose the stronger
claim. Submit a correction to both narrative versions.

Hash-pinned protocols, archived source, manifests, and raw observations are not
rewritten for translation. Add a companion document instead. The public replay
checks all six v1 source hashes; the original abstention remains the primary result.

The core package, October 29/31 replays and both probe designs support Python 3.10+.
The October 23 archived replay needs Python 3.12. All documented offline examples
are call-free.
