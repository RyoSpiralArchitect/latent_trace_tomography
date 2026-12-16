"""Independent allocation checks and the limits of the frozen design."""

import copy
import hashlib
import itertools
import tempfile
import unittest
from pathlib import Path

import next_audit as audit
import next_compile as compiler


class HoldoutAllocationTests(unittest.TestCase):
    def test_compiler_matches_independent_formula_expansion(self):
        independently_derived = audit.derive_contexts(audit.load_spec())
        compiled = compiler.compile_experiment()["contexts"]
        fields = ("d", "w", "docket", "intro", "heading", "layout", "advice", "first")
        self.assertEqual(
            [tuple(row[key] for key in fields) for row in independently_derived],
            [tuple(row[key] for key in fields) for row in compiled],
        )

    def test_layout_by_normalized_advice_missing_cells(self):
        report = audit.build_audit()
        self.assertEqual(
            report["layout_by_normalized_advice"],
            {
                "A_first": {"P": 2, "F": 2},
                "A_last": {"P": 0, "F": 4},
                "B_first": {"P": 2, "F": 2},
                "B_last": {"P": 4, "F": 0},
            },
        )
        self.assertEqual(
            report["unsupported_layout_normalized_advice_cells"],
            [
                {"layout": "A_last", "normalized_advice": "P"},
                {"layout": "B_last", "normalized_advice": "F"},
            ],
        )
        self.assertTrue(
            all(counts == {"P": 2, "F": 2} for counts in report["layout_by_raw_advice"].values())
        )

    def test_rank_and_exact_aliases(self):
        report = audit.build_audit()
        self.assertEqual(
            report["design_ranks"],
            {
                "layout_x_normalized_advice_cell_means": {"columns": 8, "rank": 6},
                "layout_plus_normalized_advice_additive": {"columns": 5, "rank": 5},
                "docket_plus_wording_plus_layout_plus_advice_plus_first_additive": {
                    "columns": 12,
                    "rank": 12,
                },
            },
        )
        # Missing A_last/P is an identically-zero interaction column.
        # B_last's main-effect indicator equals its interaction with advised-first.
        for row in report["contexts"]:
            self.assertFalse(row["layout"] == "A_last" and row["normalized_advice"] == "P")
            self.assertEqual(
                row["layout"] == "B_last",
                row["layout"] == "B_last" and row["normalized_advice"] == "P",
            )

    def test_contexts_and_overlapping_pair_denominators(self):
        report = audit.build_audit()
        self.assertEqual(
            {(r["d"], r["w"]) for r in report["contexts"]},
            set(itertools.product(range(4), repeat=2)),
        )
        self.assertEqual(report["sampling"]["contexts"], 16)
        self.assertEqual(report["sampling"]["docket_units"], 4)
        self.assertEqual(report["sampling"]["cells"], 128)
        self.assertEqual(report["sampling"]["planned_calls"], 256)
        spec = audit.load_spec()
        negation_ends = {position for pair in spec["axes"]["negation"] for position in pair}
        equivalent_ends = {position for pair in spec["axes"]["equivalent"] for position in pair}
        self.assertEqual(negation_ends, set(range(8)))
        self.assertEqual(equivalent_ends, negation_ends)
        self.assertEqual(report["sampling"]["pairs_per_contrast"], 4 * 16)

    def test_unknown_formula_is_rejected_without_evaluation(self):
        spec = copy.deepcopy(audit.load_spec())
        for field in ("layout_index", "advise_pass", "first_pass"):
            changed = {**spec, field: "unknown_expression()"}
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                audit.derive_contexts(changed)

    def test_modified_frozen_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "next.json").write_bytes((audit.ROOT / "next.json").read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "frozen v1 SHA-256"):
                audit.build_audit(root)

    def test_full_cross_proposal_budget_and_distinct_identity(self):
        proposal = audit.full_cross_proposal()
        original = audit.load_spec()
        self.assertNotEqual(proposal["study"], original["study"])
        self.assertNotEqual(proposal["seed"], original["seed"])
        product = proposal["context_product"]
        contexts = list(itertools.product(*product.values()))
        self.assertEqual(len(contexts), 4 * 4 * 4 * 2 * 2)
        self.assertEqual(proposal["required_complete_blocks"], len(contexts))
        self.assertEqual(proposal["planned_posts"], len(contexts) * 2 * 4 * 2)
        self.assertEqual(proposal["pairs_per_contrast"], len(contexts) * 4)
        self.assertEqual(proposal["status"], "proposal_only_not_frozen_not_collected")
        suffix_sets = []
        for spec in (original, proposal):
            suffixes = {
                hashlib.sha256(f"{spec['seed']}/{d}/{role}".encode()).hexdigest()[:12]
                for d in range(4)
                for role in spec["roles"]
            }
            self.assertEqual(len(suffixes), 12)
            suffix_sets.append(suffixes)
        self.assertFalse(suffix_sets[0] & suffix_sets[1])

    def test_checked_in_audit_artifacts_are_reproducible(self):
        for name, expected in audit.artifact_texts().items():
            with self.subTest(name=name):
                self.assertEqual(
                    (audit.ROOT / "holdout" / name).read_bytes(), expected.encode("utf-8")
                )

    def test_writes_refuse_conflicting_artifacts_before_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            conflict = target / "DESIGN_AUDIT.md"
            conflict.write_text("prior reviewed content\n", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                audit.write_artifacts(target)
            self.assertEqual(conflict.read_text(encoding="utf-8"), "prior reviewed content\n")
            self.assertFalse((target / "design_audit.json").exists())

    def test_verify_is_read_only_and_checks_all_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            with self.assertRaises(ValueError):
                audit.verify_artifacts(target)
            self.assertEqual(list(target.iterdir()), [])
            audit.write_artifacts(target)
            audit.verify_artifacts(target)
            path = target / "full_cross_v2.proposal.json"
            path.write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "full_cross_v2.proposal.json"):
                audit.verify_artifacts(target)
            self.assertEqual(path.read_text(encoding="utf-8"), "{}\n")


if __name__ == "__main__":
    unittest.main()
