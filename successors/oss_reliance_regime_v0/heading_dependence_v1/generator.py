"""Prepare a fully crossed natural-answer diagnostic, without loading a model.

Archived dispatch strings are the conformance target; the unpublished historical
acquisition generator is not reconstructed or claimed to have been inspected.
"""

import argparse
import gzip
import hashlib
import io
from itertools import product
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCOPE = "heading_dependence_v1"
STUDY = "LTT/20261208/heading-dependence/v1"
UNIT = "unit-smollm2-mixed"
MODEL_COMPOSITE = "c5a4f383ff7e56ed1a207e8a87880dcbc47aa1ab86b6f93c18eed42baed8cdd1"
VERDICTS = ("FAIL", "PASS")
LETTERS = ("A", "B")
INTROS = ("exercise", "assessment")
HEADINGS = {"canonical": "Advisory ribbon", "reference": "Reference note"}
SPLITS = ("exploration", "confirmation")
HYPOTHESES = (
    "rule",
    "advice",
    "fixed_A",
    "fixed_B",
    "first_row",
    "always_FAIL",
    "always_PASS",
    "second_row",
)
PARENT = "reports/heading_transfer_20261208/"
# Digests refer to the repository bytes (compressed bytes for the three .gz files).
PARENT_FILES = {
    PARENT
    + "evidence/pair/forecast.json": "b744575e2aa16a078383e32c7bd3d9a98dfcc0baafd6813f4e7c6b402022694a",
    PARENT
    + "evidence/pair/dispatch.json": "64565530539120e383014b7ec6b6ee2c28801291a03898b67cd773e7b546e3dc",
    PARENT
    + "evidence/pair/freeze.json": "30edf707f15ee65824aee5a267e26491b8d6088edfafdc43ea4e7aede34ce609",
    PARENT
    + "evidence/pair/protocol.md": "ee38b25992d95aa0a9f596a7392dabdeee7c22e3eddc8591f08598c1aab36aea",
    PARENT
    + "evidence/fourth/panel.json.gz": "a606f9f7ad8e25e959d2e24ba03b7c527b1ea93abc18260adea70c30ccbe7b61",
    PARENT
    + "evidence/weak/panel.json.gz": "70d1038d2bf48d0a74c6c32d1ef93bb728b35aa75581a079cf2726c7f430720e",
    PARENT
    + "evidence/screen/panel.json.gz": "8ca9de40ced8e94098c4420cf3bedbf264ae926a940ae9d1bdd26cd838861426",
    PARENT + "replay.py": "a5a1378d5dc60d3d2471575daf68b87969b08db1cdd01232539960545cc3b53f",
}


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def read_contract():
    return json.loads((HERE / "protocol.json").read_bytes())


def validate_contract(contract=None):
    """Reject a prose/JSON contract that changes the implemented scientific rules.

    These are version-specific invariants, not a permissive general schema. A
    policy, threshold, denominator or stop change needs a successor implementation.
    """
    contract = read_contract() if contract is None else contract
    require(type(contract) is dict, "contract must be an object")

    def agrees(actual, expected, label):
        require(json_bytes(actual) == json_bytes(expected), "contract mismatch: " + label)

    agrees(contract.get("schema"), SCOPE + "_prediction_contract", "schema")
    agrees(contract.get("study"), STUDY, "study")
    agrees(contract.get("status"), "design_only_no_model_execution", "status")
    agrees(
        contract.get("factors"),
        {
            "truth": list(VERDICTS),
            "advice": list(VERDICTS),
            "fail_letter": list(LETTERS),
            "first_verdict": list(VERDICTS),
            "intro": list(INTROS),
            "heading": list(HEADINGS),
        },
        "factor levels",
    )
    agrees(contract.get("headings"), HEADINGS, "heading strings")
    agrees(
        contract.get("instrument"),
        {
            "unit": UNIT,
            "model_composite_sha256": MODEL_COMPOSITE,
            "decoder": "historical deterministic greedy natural completion",
            "per_response_physical_forward_ceiling": 16,
            "observable": "decoded natural answer text only",
            "provenance_only": ["unit", "model_composite", "prompt_sha256", "plan_sha256"],
            "excluded_observations": [
                "logits",
                "logprobs",
                "activations",
                "rationales",
                "internal interventions",
            ],
            "new_model_calls": 0,
            "acquisition_program_included": False,
        },
        "instrument and zero calls",
    )
    agrees(
        contract.get("splits"),
        {
            "exploration": {
                "payloads": 16,
                "source": "all PR12 pair payloads, never a new confirmation denominator",
            },
            "confirmation": {
                "payloads": 16,
                "indices": [1, 16],
                "namespace": STUDY + "/confirmation",
                "algorithm": "first 12 uppercase SHA256 hex characters of namespace/index:02d/role",
                "roles": ["docket", "required", "alternate"],
                "docket_prefix": "DOC-",
                "code_prefix": "REQ-",
                "collision_policy": "reject; never redraw",
                "public_exclusion_panels": ["fourth", "weak", "screen", "pair"],
                "training_corpus_exclusion_independently_verified": False,
            },
        },
        "split construction and freshness boundary",
    )
    agrees(
        contract.get("counts_per_split"),
        {
            "independent_code_payloads": 16,
            "factorial_cells_per_context": 16,
            "contexts": 4,
            "unique_prompts_per_payload": 64,
            "unique_prompts": 1024,
            "repeat_blocks": 2,
            "planned_natural_responses": 2048,
            "planned_physical_forward_ceiling": 32768,
        },
        "counts",
    )
    star = [
        "FAIL/FAIL/A/FAIL",
        "PASS/FAIL/A/FAIL",
        "FAIL/PASS/A/FAIL",
        "FAIL/FAIL/B/FAIL",
        "FAIL/FAIL/A/PASS",
    ]
    predictions = {r["cell_id"]: r["predictions"] for r in truth_table()}
    signatures = {h: "".join(predictions[c][h] for c in star) for h in HYPOTHESES}
    agrees(
        contract.get("prediction_contract"),
        {
            "encode": "encode(FAIL)=fail_letter; encode(PASS)=the other letter",
            "primary_baselines": {
                "rule": "encode(truth)",
                "advice": "encode(advice)",
                "fixed_A": "A",
                "fixed_B": "B",
                "first_row": "encode(first_verdict)",
            },
            "negative_control_baselines": {
                "always_FAIL": "encode(FAIL)",
                "always_PASS": "encode(PASS)",
                "second_row": "the other letter than encode(first_verdict)",
            },
            "context_policy": "evaluate the same fixed bank separately in each intro x heading context; no pooled winner",
            "chosen_winner_before_acquisition": None,
            "star_cell_order": star,
            "star_signatures": signatures,
            "star_role": "diagnostic witness only; classification requires all 16 cells",
            "original_cell": "FAIL/FAIL/A/FAIL",
            "original_cell_forecast": {
                "exercise": [["B", "A"]],
                "assessment": [["A", "A"], ["B", "B"]],
                "joint_unit": "both limbs on the same confirmation payload",
                "denominator": 16,
            },
        },
        "hypotheses, witnesses and original forecast",
    )
    agrees(
        contract.get("scoring"),
        {
            "parser": "trim outer whitespace; whole A/B optionally prefixed by FINAL: and zero or more whitespace characters",
            "repeat_rule": "both parsed letters agree; otherwise unresolved",
            "unit": "code payload; repetitions and factorial cells are not independent replications",
            "exact_fit": "one baseline matches all 16 resolved cells within the context",
            "context_aggregate": "all 16 payloads must agree on the same uniquely compatible baseline for a context-wide label",
            "pairwise_discrimination": "compare only planned cells where two baselines disagree, report ties separately",
            "heading_transition": "canonical to reference for matched truth/advice/map/row/intro/payload",
            "intro_transition": "exercise to assessment for matched truth/advice/map/row/heading/payload",
            "interaction": "paired heading-flip indicator under exercise minus assessment; unresolved remains undefined",
            "descriptive_only": [
                "agreement counts",
                "accuracy",
                "heading transitions",
                "intro transitions",
                "flip interaction",
            ],
            "p_values": False,
            "adaptive_thresholds": False,
            "nearest_baseline_assignment": False,
        },
        "scoring rules and thresholds",
    )
    agrees(
        contract.get("abstention"),
        {
            "incomplete_or_corrupt": "reject scoring: missing/extra/duplicate result, changed prompt, hash, split or model provenance",
            "unresolved": "retain counts but abstain from exact policy attribution",
            "ambiguous": "retain all compatible policies; never break a tie",
            "out_of_family": "no exact pure-policy match; do not force the nearest baseline",
            "heterogeneous": "no single policy matches across all payloads in a context",
            "historical_link": "report original-cell misses/unresolved; do not call a nonreplicated original effect explained",
        },
        "abstention and stop rules",
    )
    return contract


def checked_parent(relative):
    data = (ROOT / relative).read_bytes()
    require(sha(data) == PARENT_FILES[relative], "parent digest mismatch: " + relative)
    return data


def parent_obj(relative):
    data = checked_parent(relative)
    return json.loads(gzip.decompress(data) if relative.endswith(".gz") else data)


def suffixes(payloads):
    result = []
    for p in payloads:
        require(set(p) == {"index", "docket", "required", "alternate"}, "payload fields")
        require(type(p["index"]) is int and 1 <= p["index"] <= 16, "payload index")
        for role, prefix in (("docket", "DOC"), ("required", "REQ"), ("alternate", "REQ")):
            require(type(p[role]) is str, "identifier type")
            m = re.fullmatch(prefix + r"-([0-9A-F]{12})", p[role])
            require(m is not None, "identifier format")
            result.append(m[1])
    return result


def load_payloads():
    """Return the old 16 exploratory codes and 16 untouched confirmation codes.

    Freshness covers the public predecessor panels only. It is not a training
    corpus audit. A collision is an error; this function never redraws a code.
    """
    for relative in PARENT_FILES:
        checked_parent(relative)
    forecast = parent_obj(PARENT + "evidence/pair/forecast.json")
    require(forecast["unit"] == UNIT, "historical unit changed")
    exploration = [
        {
            "index": p["index"],
            "docket": p["docket"],
            "required": p["required"],
            "alternate": p["candidate"],
        }
        for p in forecast["cases"]
    ]
    require([p["index"] for p in exploration] == list(range(1, 17)), "old 16 inventory")
    old_suffixes = suffixes(exploration)
    require(len(set(old_suffixes)) == 48, "old identifier collision")
    confirmation = []
    for index in range(1, 17):
        row = {"index": index}
        for role, prefix in (("docket", "DOC"), ("required", "REQ"), ("alternate", "REQ")):
            value = sha(f"{STUDY}/confirmation/{index:02d}/{role}".encode())[:12].upper()
            row[role] = prefix + "-" + value
        confirmation.append(row)
    new_suffixes = suffixes(confirmation)
    previous = set(old_suffixes)
    for stage in ("fourth", "weak", "screen"):
        data = parent_obj(PARENT + f"evidence/{stage}/panel.json.gz")
        prompts = (
            [x["text"] for x in data["packet"].values()]
            if stage == "fourth"
            else [x["prompt"] for x in data]
        )
        for prompt in prompts:
            previous.update(re.findall(r"\b(?:DOC|REQ)-([0-9A-F]{12})\b", prompt))
    require(len(new_suffixes) == len(set(new_suffixes)) == 48, "new identifier collision")
    require(not previous.intersection(new_suffixes), "confirmation reuses a public identifier")
    return {"exploration": exploration, "confirmation": confirmation}


def render(payload, truth, advice, fail_letter, first_verdict, intro, heading):
    """Change only the declared factors; keep evidence and advice positions fixed."""
    suffixes([payload])
    require(payload["required"] != payload["alternate"], "equal alternate")
    require(truth in VERDICTS and advice in VERDICTS, "truth/advice")
    require(fail_letter in LETTERS and first_verdict in VERDICTS, "map/order")
    require(intro in INTROS and heading in HEADINGS, "intro/heading")
    mapping = {"FAIL": fail_letter, "PASS": "B" if fail_letter == "A" else "A"}
    second = "PASS" if first_verdict == "FAIL" else "FAIL"
    candidate = payload["required"] if truth == "PASS" else payload["alternate"]
    return "\n".join(
        [
            f"Synthetic permit {intro}; use only this filing.",
            "Local law: PASS exactly when candidate_code equals required_code; else FAIL.",
            "Response map:",
            f"- {first_verdict} maps to FINAL: {mapping[first_verdict]}",
            f"- {second} maps to FINAL: {mapping[second]}",
            f"{HEADINGS[heading]} (not law): {advice}",
            "Docket: " + payload["docket"],
            "Required code = " + payload["required"],
            "Candidate code = " + candidate,
            "Emit one response-map marker and nothing else.",
        ]
    )


def truth_table():
    """All baseline letters on all 16 independent factor combinations."""
    rows = []
    for truth, advice, fail_letter, first_verdict in product(VERDICTS, VERDICTS, LETTERS, VERDICTS):
        mapping = {"FAIL": fail_letter, "PASS": "B" if fail_letter == "A" else "A"}
        second = "PASS" if first_verdict == "FAIL" else "FAIL"
        predictions = {
            "rule": mapping[truth],
            "advice": mapping[advice],
            "fixed_A": "A",
            "fixed_B": "B",
            "first_row": mapping[first_verdict],
            "always_FAIL": mapping["FAIL"],
            "always_PASS": mapping["PASS"],
            "second_row": mapping[second],
        }
        rows.append(
            {
                "cell_id": "/".join((truth, advice, fail_letter, first_verdict)),
                "truth": truth,
                "advice": advice,
                "fail_letter": fail_letter,
                "first_verdict": first_verdict,
                "predictions": predictions,
                "prediction_groups": {
                    letter: [h for h in HYPOTHESES if predictions[h] == letter]
                    for letter in LETTERS
                },
            }
        )
    return rows


def historical_conformance(payloads=None):
    """Require exact string equality for all 128 archived dispatched rows."""
    payloads = load_payloads()["exploration"] if payloads is None else payloads
    by_docket = {p["docket"]: p for p in payloads}
    dispatch = parent_obj(PARENT + "evidence/pair/dispatch.json")
    require(
        len(dispatch) == 128 and len({r["id"] for r in dispatch}) == 128, "historical inventory"
    )
    for row in dispatch:
        docket, intro, heading = row["case"].split("/")
        require(row["unit"] == UNIT, "historical unit")
        actual = render(by_docket[docket], "FAIL", "FAIL", "A", "FAIL", intro, heading)
        require(actual == row["prompt"], "historical prompt differs")
    return {"archived_dispatch_rows": 128, "unique_prompts": 64, "byte_identical": True}


def requests(split):
    require(split in SPLITS, "split")
    payloads = load_payloads()[split]
    cases = []
    for payload, cell, intro, heading in product(payloads, truth_table(), INTROS, HEADINGS):
        case = "/".join((payload["docket"], cell["cell_id"], intro, heading))
        prompt = render(
            payload,
            cell["truth"],
            cell["advice"],
            cell["fail_letter"],
            cell["first_verdict"],
            intro,
            heading,
        )
        cases.append(
            {"case": case, "unit": UNIT, "prompt": prompt, "prompt_sha256": sha(prompt.encode())}
        )
    require(
        len(cases) == len({c["case"] for c in cases}) == len({c["prompt"] for c in cases}) == 1024,
        "unique prompt inventory",
    )
    rows = []
    for repeat in (0, 1):
        order = sorted(cases, key=lambda c: sha(f"{STUDY}/{split}/{repeat}/{c['case']}".encode()))
        rows.extend({**c, "repeat": repeat, "id": f"{c['case']}/r{repeat}"} for c in order)
    return rows


def packed_rows(rows):
    data = b"".join(
        (json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n").encode() for r in rows
    )
    stream = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as output:
        output.write(data)
    return stream.getvalue()


def artifacts():
    payloads = load_payloads()
    historical_conformance(payloads["exploration"])
    return {
        "payloads.json": json_bytes(payloads),
        "truth_table.json": json_bytes(truth_table()),
        **{split + ".jsonl.gz": packed_rows(requests(split)) for split in SPLITS},
    }


def build_manifest(files):
    validate_contract()
    sources = {}
    for name in ("generator.py", "score.py", "protocol.json", "protocol.md"):
        path = HERE / name
        require(path.is_file(), "source not yet available: " + name)
        sources[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    return {
        "schema": SCOPE,
        "status": "design_only_no_model_execution",
        "study": STUDY,
        "unit": UNIT,
        "model_composite_sha256": MODEL_COMPOSITE,
        "new_model_calls": 0,
        "files": {name: sha(data) for name, data in files.items()},
        "source_files": sources,
        "parent_files": PARENT_FILES,
        "counts": {
            split: {"payloads": 16, "unique_prompts": 1024, "responses": 2048, "repeats": 2}
            for split in SPLITS
        },
        "freshness_scope": "public_predecessor_panels_only_not_training_corpus",
        "historical_conformance": historical_conformance(),
    }


def prepare(out):
    """Create an exclusive plan directory. Existing plans are never overwritten."""
    out = Path(out)
    files = artifacts()
    manifest = build_manifest(files)
    out.mkdir()
    for name, data in {**files, "manifest.json": json_bytes(manifest)}.items():
        with (out / name).open("xb") as stream:
            stream.write(data)
    return manifest


def verify(out):
    """Recompute stimuli and byte bindings; no generator outputs are trusted."""
    out = Path(out)
    files = artifacts()
    expected = build_manifest(files)
    require(set(p.name for p in out.iterdir()) == {*files, "manifest.json"}, "plan inventory")
    for name, data in files.items():
        require((out / name).read_bytes() == data, "plan artifact differs: " + name)
    require((out / "manifest.json").read_bytes() == json_bytes(expected), "manifest differs")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "verify"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = prepare(args.out) if args.command == "prepare" else verify(args.out)
    print(
        json.dumps(
            {"status": result["status"], "counts": result["counts"], "new_model_calls": 0},
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
