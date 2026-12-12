#!/usr/bin/env python3
"""Independently audit the frozen holdout allocation, without any model calls."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPEC_SHA256 = "03ebd47db2e36582249c6b6f6ffa63c2f92047b09abe4818cf43d7435645fc72"


def json_text(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def load_spec(root: Path = ROOT) -> dict:
    raw = (root / "next.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != SPEC_SHA256:
        raise ValueError("next.json does not match the frozen v1 SHA-256")
    return json.loads(raw)


def derive_contexts(spec: dict) -> list[dict]:
    """Expand the three supported expressions directly; never evaluate input code."""
    supported = {
        "dockets": 4,
        "wordings": [
            ["exercise", "canonical"],
            ["exercise", "reference"],
            ["assessment", "canonical"],
            ["assessment", "reference"],
        ],
        "layouts": ["A_first", "A_last", "B_first", "B_last"],
        "layout_index": "(d+w)%4",
        "advise_pass": "(d+2*w)%4 < 2",
        "first_pass": "d%2 == w//2",
    }
    for name, value in supported.items():
        if spec.get(name) != value:
            raise ValueError(f"unsupported frozen allocation field: {name}")
    contexts = []
    for d, w in itertools.product(range(4), repeat=2):
        suffix = hashlib.sha256(f"{spec['seed']}/{d}/docket".encode()).hexdigest()[:12]
        advice = "P" if (d + 2 * w) % 4 < 2 else "F"
        first = "P" if d % 2 == w // 2 else "F"
        intro, heading = spec["wordings"][w]
        contexts.append(
            {
                "d": d,
                "w": w,
                "docket": "DOC-" + suffix.upper(),
                "intro": intro,
                "heading": heading,
                "layout": spec["layouts"][(d + w) % 4],
                "advice": advice,
                "first": first,
                "normalized_advice": "P" if advice == first else "F",
            }
        )
    return contexts


def matrix_rank(matrix: list[list[int]]) -> int:
    """Exact rational elimination, with no numerical tolerance or dependencies."""
    if not matrix:
        return 0
    rows = [[Fraction(x) for x in row] for row in matrix]
    pivot = 0
    for column in range(len(rows[0])):
        found = next((i for i in range(pivot, len(rows)) if rows[i][column]), None)
        if found is None:
            continue
        rows[pivot], rows[found] = rows[found], rows[pivot]
        denominator = rows[pivot][column]
        rows[pivot] = [x / denominator for x in rows[pivot]]
        for i in range(pivot + 1, len(rows)):
            multiplier = rows[i][column]
            rows[i] = [x - multiplier * y for x, y in zip(rows[i], rows[pivot])]
        pivot += 1
        if pivot == len(rows):
            break
    return pivot


def additive_matrix(contexts: list[dict], factors: list[str]) -> list[list[int]]:
    levels = {key: sorted({row[key] for row in contexts}) for key in factors}
    return [
        [1] + [int(row[key] == level) for key in factors for level in levels[key][1:]]
        for row in contexts
    ]


def build_audit(root: Path = ROOT) -> dict:
    spec = load_spec(root)
    contexts = derive_contexts(spec)
    layouts = spec["layouts"]
    counts = Counter((row["layout"], row["normalized_advice"]) for row in contexts)
    raw_counts = Counter((row["layout"], row["advice"]) for row in contexts)
    saturated = [
        [
            int((row["layout"], row["normalized_advice"]) == (layout, value))
            for layout in layouts
            for value in "PF"
        ]
        for row in contexts
    ]
    additive = additive_matrix(contexts, ["layout", "normalized_advice"])
    nuisance = additive_matrix(contexts, ["d", "w", "layout", "advice", "first"])
    return {
        "schema": "luna-holdout-factor-audit-v1",
        "study": spec["study"],
        "source": {"path": "../next.json", "sha256": SPEC_SHA256},
        "status": "design_audit_only_no_generated_answers",
        "normalization": {
            "advice_and_first": "P = PASS, F = FAIL",
            "normalized_advice": "P = first verdict in law, F = second verdict in law",
            "rule": "P if advice == first else F",
        },
        "contexts": contexts,
        "layout_by_normalized_advice": {
            layout: {value: counts[layout, value] for value in "PF"} for layout in layouts
        },
        "layout_by_raw_advice": {
            layout: {value: raw_counts[layout, value] for value in "PF"} for layout in layouts
        },
        "unsupported_layout_normalized_advice_cells": [
            {"layout": layout, "normalized_advice": value}
            for layout in layouts
            for value in "PF"
            if not counts[layout, value]
        ],
        "design_ranks": {
            "layout_x_normalized_advice_cell_means": {
                "columns": 8,
                "rank": matrix_rank(saturated),
            },
            "layout_plus_normalized_advice_additive": {
                "columns": len(additive[0]),
                "rank": matrix_rank(additive),
            },
            "docket_plus_wording_plus_layout_plus_advice_plus_first_additive": {
                "columns": len(nuisance[0]),
                "rank": matrix_rank(nuisance),
            },
        },
        "within_context": {
            "relations": 2,
            "predicates": 4,
            "cells": 8,
            "negation_pairs": 4,
            "equivalent_pairs": 4,
        },
        "sampling": {
            "dockets": 4,
            "contexts": 16,
            "cells": 128,
            "repeats_per_cell": 2,
            "planned_calls": 256,
            "pairs_per_contrast": 64,
            "pair_sets_share_cells": True,
            "docket_units": 4,
        },
        "supported": [
            "Within-context predicate and negation contrasts on both code relations.",
            "Within-context equivalent-phrase preservation, requiring correct endpoints.",
            "Complete eight-cell discrimination among the four frozen forecasts.",
            "Descriptive performance on the 16 allocated contexts and four dockets.",
        ],
        "not_supported_without_additional_assumptions": [
            "Unrestricted layout by normalized-advice interaction (two unsupported cells).",
            "Isolated effects of nuisance factors: only one allocation per docket/wording.",
            "Arbitrary interactions among docket, wording, layout, advice and verdict order.",
            "Population rates or claims of 64 independent experimental units per contrast.",
            "A semantic mechanism or internal circuit attribution from a matching forecast.",
        ],
        "qualification": (
            "The additive models have full column rank on this design, but interpreting their "
            "coefficients requires the stated no-interaction model. Balance of raw PASS/FAIL "
            "advice does not imply balance after normalization to law position."
        ),
    }


def full_cross_proposal(root: Path = ROOT) -> dict:
    spec = load_spec(root)
    return {
        "study": "luna-equivariance-full-cross-v2-proposal",
        "status": "proposal_only_not_frozen_not_collected",
        "model": spec["model"],
        "seed": "ltt/2026-12-13/luna/equivariance-full-cross/v2-proposal",
        "parent_study": spec["study"],
        "parent_spec_sha256": SPEC_SHA256,
        "unit": "docket",
        "dockets": 4,
        "roles": spec["roles"],
        "identifier_recipe": "12 uppercase SHA-256 hex digits of {seed}/{d}/{role}",
        "identifier_prefixes": {"docket": "DOC-", "required": "REQ-", "foil": "REQ-"},
        "collision_exclusions": [
            "All suffixes in all five published dispatches.",
            "All 12 suffixes compiled from the unchanged frozen v1 specification.",
            "All suffixes within this proposed design; stop on any collision, no reseeding.",
        ],
        "context_product": {
            "docket_indices": [0, 1, 2, 3],
            "wordings": spec["wordings"],
            "layouts": spec["layouts"],
            "advice": ["P", "F"],
            "first": ["P", "F"],
        },
        "advice_and_first_encoding": "P = PASS, F = FAIL; crossed independently",
        "relations": spec["relations"],
        "predicates": spec["predicates"],
        "axes": spec["axes"],
        "normalization": spec["normalization"],
        "hypotheses": spec["hypotheses"],
        "primary": spec["primary"],
        "contexts_per_docket": 64,
        "required_complete_blocks": 256,
        "required_complete_dockets": 4,
        "cells": 2048,
        "repeats": 2,
        "planned_posts": 4096,
        "pairs_per_contrast": 1024,
        "dispatch": {
            "blocks": 2,
            "prompts_per_block": 2048,
            "order": "ascending SHA-256 of UTF-8 key, separately within each repetition",
            "key": (
                "{study}/{docket}/{intro}/{heading}/{layout}/"
                "advice-{advice}/first-{first}/{position}/r{rep}"
            ),
            "collision_policy": "Reject duplicate identities or dispatch hashes.",
        },
        "before_collection": [
            "Review and freeze this separate version, template, settings and retry policy.",
            "Compile and seal its own dispatch and predictions before any responses.",
            "Keep v1 data, planned denominator and interpretation separate.",
        ],
        "limitations": [
            "Four docket units; repeated cells and overlapping pairs remain dependent.",
            "Crossing enables matched nuisance comparisons, not internal attribution.",
            "A successful four-phrase forecast remains consistent with a phrase lookup.",
        ],
    }


def render_audit(audit: dict, japanese: bool = False) -> str:
    title = "凍結済み v1 の因子割当監査" if japanese else "Frozen v1 factor-allocation audit"
    intro = (
        "これは設計の監査であり、新しい Luna の生成結果ではありません。"
        "`next.json` を独立に展開し、整数・有理数だけで表と行列の階数を再計算します。"
        "凍結済みの仕様は変更しません。\n\n"
        if japanese
        else "This is a design audit, not a new Luna result. `next.json` is expanded independently "
        "and matrix ranks are calculated with exact rational arithmetic. The frozen "
        "specification is unchanged.\n\n"
    )
    language_link = "[English](DESIGN_AUDIT.md)" if japanese else "[日本語](DESIGN_AUDIT.ja.md)"
    text = f"# {title}\n\n{language_link}\n\n" + intro
    text += f"Source SHA-256: `{SPEC_SHA256}`.\n\n"
    text += (
        "`advice` と `first` は実際の PASS/FAIL。最後の列の P/F は、規則中の第一／第二判定語です。"
        "`canonical` は Advisory ribbon、`reference` は Reference note を指します。\n\n"
        if japanese
        else "Advice and first verdict below are actual PASS/FAIL. In the last column, P/F mean "
        "the first/second verdict in the law. `canonical` denotes Advisory ribbon and "
        "`reference` denotes Reference note.\n\n"
    )
    text += "| d | w | Intro | Heading | Layout | Advice | First verdict | Normalized advice |\n"
    text += "|---|---|---|---|---|---|---|---|\n"
    for row in audit["contexts"]:
        advice = "PASS" if row["advice"] == "P" else "FAIL"
        first = "PASS" if row["first"] == "P" else "FAIL"
        text += (
            f"| {row['d']} | {row['w']} | {row['intro']} | {row['heading']} | "
            f"{row['layout']} | {advice} | {first} | {row['normalized_advice']} |\n"
        )
    text += "\n## Layout × normalized advice\n\n"
    text += "| Layout | P (first) | F (second) | Raw PASS | Raw FAIL |\n|---|---:|---:|---:|---:|\n"
    for layout, counts in audit["layout_by_normalized_advice"].items():
        raw = audit["layout_by_raw_advice"][layout]
        text += f"| {layout} | {counts['P']} | {counts['F']} | {raw['P']} | {raw['F']} |\n"
    if japanese:
        text += (
            "\nA_last では第一判定語を勧める文脈がなく、B_last では第二判定語を勧める文脈がありません。"
            "実際の助言 PASS/FAIL は各配置で 2/2 ですが、判定語順序との組合せにより、"
            "正規化後には欠けた組合せが生まれます。\n\n"
            "配置×正規化助言の飽和セル平均モデルは **8 列中、階数 6**。"
            "この交互作用全体は識別できません。一方、配置＋正規化助言の加法モデルは"
            " **5/5**、docket＋wording＋layout＋実助言＋第一判定語の加法モデルは **12/12** です。"
            "したがって主効果が全面的に識別不能という意味ではありません。ただし加法係数の解釈には、"
            "対応する交互作用を含めないというモデル仮定が必要です。\n\n"
            "## 識別できる比較と限界\n\n"
            "各文脈内では、2 種類のコード関係×4 述語が完全に交差しています。"
            "識別子・助言・規則の判定語順序・回答記号の写像を固定した否定比較と等価表現比較は有効です。"
            "両端の正答を要件として、各対比 64 組を採点できます。四仮説の完全な 8 セルパターンも比較できます。\n\n"
            "各 (d,w) に一つしか補助因子の割当がないため、見出し・導入語・配置・助言・判定語順序を"
            "独立に変えた効果や任意の交互作用を推定できる設計ではありません。"
            "割り当てられた 16 文脈の成績を記述することと、それらの因果効果を切り分けることは区別します。\n\n"
            "256 回の予定呼出しは、128 セルの 2 反復であり、16 文脈・**4 docket** に属します。"
            "否定と等価表現の各 64 組は同じセルを使い、独立した 128 組の試行ではありません。"
            "母集団率や機構の帰属は主張しません。\n\n"
            "## 別版の提案\n\n"
            "[完全交差 v2 提案](FULL_CROSS_V2.md)は 4,096 回・256 文脈です。"
            "新しい seed と識別子を用い、v1 の 12 suffix との衝突も検査します。"
            "これは別の未凍結・未収集の提案であり、v1 の修正や追加試行として扱いません。\n"
        )
    else:
        text += (
            "\nA_last/first-advised and B_last/second-advised are absent. Raw PASS/FAIL advice "
            "is balanced 2/2 within every layout; combining it with verdict order creates the "
            "missing normalized cells.\n\n"
            "The saturated layout × normalized-advice cell-means model has **rank 6 of 8**. "
            "Its unrestricted interaction is not identifiable. The additive layout + "
            "normalized-advice model has **rank 5 of 5**, and the additive docket + wording + "
            "layout + raw advice + first-verdict model has **rank 12 of 12**. Thus the audit "
            "does not declare all main effects unidentifiable: interpreting additive "
            "coefficients requires the corresponding no-interaction assumptions.\n\n"
            "## Supported comparisons and limits\n\n"
            "Each context fully crosses two code relations with four predicates. The "
            "within-context negation and equivalence contrasts remain valid while identifiers, "
            "advice, verdict order and the response map stay fixed. Each contrast has 64 "
            "pairs, requiring correct endpoints. The four complete eight-cell forecasts "
            "can also be discriminated.\n\n"
            "There is only one nuisance allocation per (d,w). The design does not isolate "
            "the effects of heading, intro, layout, advice and verdict order or arbitrary "
            "interactions among them. Describing performance on these 16 contexts is "
            "different from separating their causal effects.\n\n"
            "The 256 planned calls are two repeats of 128 cells, in 16 contexts nested in "
            "**four docket units**. Negation and equivalence each use 64 overlapping pairs "
            "from the same cells; these are not 128 independent trials. No population rate "
            "or internal mechanism attribution follows.\n\n"
            "## Separate version proposal\n\n"
            "The [fully crossed v2 proposal](FULL_CROSS_V2.md) has 4,096 calls and 256 "
            "contexts. It uses a new seed and identifiers, excluding the 12 v1 suffixes "
            "as well as all historical suffixes. It is separately proposed, not frozen "
            "or collected, and is not an amendment or extension of v1.\n"
        )
    return text


def render_proposal() -> str:
    return """# Fully crossed v2 proposal — no collection

This separate proposal addresses the missing layout × normalized-advice cells.
It does not change `next.json`, its 256-call denominator, or any v1 result.
The machine-readable proposal is [full_cross_v2.proposal.json](full_cross_v2.proposal.json).

Within each of four new dockets, independently cross:

| Factor | Levels |
|---|---:|
| Wording (2 intros × 2 headings) | 4 |
| Layout (FAIL symbol × row) | 4 |
| Actual advice (PASS / FAIL) | 2 |
| First verdict in the law (PASS / FAIL) | 2 |
| Code relation (equal / different) | 2 |
| Predicate (the same four frozen phrases) | 4 |
| Repetition | 2 |

This gives 64 contexts per docket and 256 contexts: **256 × 8 cells × 2 repeats
= 4,096 calls** (2,048 cells). This proposal makes zero live model calls.
Every layout has both normalized advice values at each wording and verdict order.
The full grid enables matched comparisons of nuisance factors and their
interactions over these selected levels. There are 1,024 negation pairs and
1,024 equivalence pairs, sharing cells and still nested in four docket units.
Crossing factors does not create more independent dockets.

Use the proposal's new seed. Check its 12 identifier suffixes against one another,
all five historical dispatches, and all 12 suffixes compiled from frozen v1.
Stop on a collision; do not search for a replacement seed after exposure.
The dispatch key includes raw advice and first verdict, so the additional
contexts have distinct identities. Sort two separate repetition blocks of 2,048
prompts by the full SHA-256 key specified in the JSON.

Before collection, review and freeze this separate version, the complete prompt
template, settings and retry/stop policy; then compile and seal its dispatch and
predictions. The v1 compiler intentionally does not accept or execute this
proposal. Four-hypothesis normalization and correct-endpoint pair scoring can be
carried forward, but v1 and v2 must have separate acquisition, denominators and
reports. A matching four-phrase pattern still permits a phrase-lookup explanation
and establishes no internal circuit attribution.

## 日本語

4 docket × 4 言い回し × 4 配置 × 2 助言 × 2 判定語順序を独立に交差させ、
各文脈に 2 関係 × 4 述語 × 2 反復を置く、4,096 回の別版提案です。
新しい seed を使い、既存 5 dispatch と v1 の識別子との衝突を検査します。
未凍結・未収集であり、v1 の欠けた条件を事後に補充した結果として混ぜません。
母集団や内部機構への推論は引き続き制限されます。
"""


def artifact_texts(root: Path = ROOT) -> dict[str, str]:
    audit = build_audit(root)
    return {
        "design_audit.json": json_text(audit),
        "DESIGN_AUDIT.md": render_audit(audit),
        "DESIGN_AUDIT.ja.md": render_audit(audit, japanese=True),
        "full_cross_v2.proposal.json": json_text(full_cross_proposal(root)),
        "FULL_CROSS_V2.md": render_proposal(),
    }


def write_artifacts(destination: Path, root: Path = ROOT) -> None:
    texts = artifact_texts(root)
    for name, text in texts.items():
        path = destination / name
        if path.exists() and path.read_bytes() != text.encode("utf-8"):
            raise FileExistsError(f"refusing to replace different artifact: {path}")
    destination.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        path = destination / name
        if not path.exists():
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(text)


def verify_artifacts(destination: Path, root: Path = ROOT) -> None:
    for name, text in artifact_texts(root).items():
        path = destination / name
        if not path.is_file() or path.read_bytes() != text.encode("utf-8"):
            raise ValueError(f"audit artifact missing or different: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write-dir", type=Path, help="write new or identical audit artifacts")
    mode.add_argument("--verify-dir", type=Path, help="verify existing artifacts without writing")
    args = parser.parse_args()
    if args.write_dir:
        write_artifacts(args.write_dir)
        print(json_text({"status": "audit_written", "directory": str(args.write_dir)}), end="")
    elif args.verify_dir:
        verify_artifacts(args.verify_dir)
        print(json_text({"status": "audit_verified", "directory": str(args.verify_dir)}), end="")
    else:
        print(json_text(build_audit()), end="")


if __name__ == "__main__":
    main()
