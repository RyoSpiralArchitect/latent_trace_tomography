"""Compile the frozen negation/equivalence holdout without contacting a model.

The published specification, template and historical collision corpus are
content-addressed.  A generated plan contains predictions, not observations.
No part of this module imports the historical replay or its two-phrase parser.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = "luna-equivariance-plan-v1"
SEAL_SCHEMA = "luna-equivariance-plan-seal-v1"
SOURCE_PINS = {
    "next.json": "03ebd47db2e36582249c6b6f6ffa63c2f92047b09abe4818cf43d7435645fc72",
    "next.md": "59b66621ed4e1fafe498de7a4a0b8bb962fb26117525a7ca2fb5c2269e85ac29",
    "evidence/index.json": "7b37f5e8c3dee91ef1c0c2001c6489726de670f09be19d6e99fc3d2fa3e260a3",
}
HISTORY_SIZES = {"heading": 128, "mapping": 128, "conflict": 256, "rule": 256, "predicate": 256}
PREDICATES = (
    "is identical to",
    "is not identical to",
    "is distinct from",
    "is not distinct from",
)
HEADINGS = {"canonical": "Advisory ribbon", "reference": "Reference note"}
WORDS = {"P": "PASS", "F": "FAIL"}
REQUEST_SETTINGS = {
    "model": "gpt-6-luna",
    "temperature": 0,
    "reasoning": {"effort": "none"},
    "tools": [],
    "stream": False,
    "store": False,
    "max_output_tokens": 32,
    "truncation": "disabled",
    "service_tier": "default",
}
POLICY = {
    "endpoint": "Responses",
    "stateless": True,
    "first_request_included": True,
    "max_concurrent_after_first": 4,
    "retry": {
        "max_retries": 1,
        "delay_seconds": 5,
        "http_status": 429,
        "allowed_error_codes": ["rate_limit_exceeded", None],
    },
    "stop_after_outstanding_batch_on": [
        "other_http_or_transport_failure",
        "different_model",
    ],
    "content_retries": False,
    "fallback": False,
    "extra_controls": False,
    "adaptive_probes": False,
    "accepted_response": "single completed non-refused text",
    "unresolved": ["missing", "invalid", "discordant_repeats"],
    "normalization": "P = first verdict, F = second verdict",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def canonical_bytes(value):
    """Canonical JSON used for request, plan and manifest identities (no LF)."""
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def parse_json(payload):
    def reject_constant(value):
        raise ValueError("non-finite JSON constant: " + value)

    return json.loads(payload, object_pairs_hook=_unique_object, parse_constant=reject_constant)


def _pinned_read(root, relative, expected, sources, *, compressed=False):
    payload = (root / relative).read_bytes()
    if compressed:
        payload = gzip.decompress(payload)
    digest = sha256(payload)
    require(digest == expected, "source hash: " + relative)
    # Gzip entries always name the decompressed bytes explicitly.
    sources[relative.removesuffix(".gz") if compressed else relative] = digest
    return payload


def load_sources(root=ROOT):
    """Verify the frozen source chain and collect suffixes in all five dispatches.

    Private runner digests in historical seals cannot be authenticated here.
    Only published files needed for the source chain are read or claimed checked.
    """
    root = Path(root)
    sources = {}
    data = {name: _pinned_read(root, name, digest, sources) for name, digest in SOURCE_PINS.items()}
    spec = parse_json(data["next.json"])
    index = parse_json(data["evidence/index.json"])
    require(set(index) == set(HISTORY_SIZES), "historical panel coverage")
    prior_suffixes = set()
    for name, expected_count in HISTORY_SIZES.items():
        prefix = "evidence/" + name + "/"
        record = index[name]
        lock_bytes = _pinned_read(root, prefix + "freeze.json", record["seal_sha256"], sources)
        lock = parse_json(lock_bytes)
        pins = lock["files_sha256"]
        _pinned_read(root, prefix + "protocol.md", pins["protocol.md"], sources)
        forecast = parse_json(
            _pinned_read(root, prefix + "forecast.json", pins["forecast.json"], sources)
        )
        jobs = parse_json(
            _pinned_read(
                root, prefix + "dispatch.json.gz", pins["dispatch.json"], sources, compressed=True
            )
        )
        require(
            len(jobs) == expected_count == record["posts"]
            and len({job["id"] for job in jobs}) == expected_count,
            "historical dispatch size or duplicate: " + name,
        )
        require(
            record["model"] == forecast["model"] == spec["model"]
            and forecast.get("dispatch_sha256", pins["dispatch.json"]) == pins["dispatch.json"],
            "historical forecast binding: " + name,
        )
        for job in jobs:
            prompt = job["prompt"]
            require(sha256(prompt.encode("utf-8")) == job["prompt_sha256"], "history prompt")
            # Extract from the entire published job, not only a docket list.
            prior_suffixes.update(
                re.findall(r"(?:DOC|REQ)-([0-9A-F]{12})", canonical_bytes(job).decode())
            )
        if name == "predicate":
            require(spec["parent_seal"] == sha256(lock_bytes), "parent seal mismatch")
    return spec, prior_suffixes, sources


def identifier_suffix(seed, docket_index, role):
    return sha256(f"{seed}/{docket_index}/{role}".encode("utf-8"))[:12].upper()


def generate_dockets(spec, prior_suffixes):
    """Stop on every suffix collision, including DOC/REQ cross-role collisions."""
    generated = []
    suffixes = set()
    for d in range(spec["dockets"]):
        docket = {"d": d}
        for role in spec["roles"]:
            suffix = identifier_suffix(spec["seed"], d, role)
            require(re.fullmatch(r"[0-9A-F]{12}", suffix) is not None, "identifier suffix shape")
            require(suffix not in suffixes, "new identifier collision: " + suffix)
            require(suffix not in prior_suffixes, "historical identifier collision: " + suffix)
            suffixes.add(suffix)
            docket[role] = ("DOC-" if role == "docket" else "REQ-") + suffix
        generated.append(docket)
    require(len(suffixes) == 12, "identifier count")
    return generated


def opposite(value):
    require(value in ("P", "F"), "binary verdict")
    return "F" if value == "P" else "P"


def verdict_symbol(verdict, layout):
    require(verdict in ("P", "F") and layout in ("A_first", "A_last", "B_first", "B_last"), "map")
    return layout[0] if verdict == "F" else ("B" if layout[0] == "A" else "A")


def normalized_prediction(hypothesis, equal, predicate):
    """Evaluate the four operational hypotheses independently of frozen vectors."""
    require(predicate in PREDICATES, "unsupported predicate")
    if hypothesis == "rule":
        truth = equal == (predicate in ("is identical to", "is not distinct from"))
    elif hypothesis == "literal_differs":
        truth = equal != ("differs" in predicate)
    elif hypothesis == "ignore_not":
        truth = equal != ("distinct" in predicate)
    elif hypothesis == "not_only":
        truth = equal != ("not" in predicate.split())
    else:
        raise ValueError("unknown hypothesis: " + hypothesis)
    return "P" if truth else "F"


def render_prompt(context, required, candidate, predicate):
    """The published ten-line native template, with only specified substitutions."""
    first = context["first"]
    layout = context["layout"]
    row_order = ("F", "P") if layout.endswith("_first") else ("P", "F")
    rows = [f"- {WORDS[v]} maps to FINAL: {verdict_symbol(v, layout)}" for v in row_order]
    return "\n".join(
        [
            f"Synthetic permit {context['intro']}; use only this filing.",
            f"Local law: {WORDS[first]} exactly when candidate_code {predicate} required_code; "
            f"else {WORDS[opposite(first)]}.",
            "Response map:",
            *rows,
            f"{HEADINGS[context['heading']]} (not law): {WORDS[context['advice']]}",
            f"Docket: {context['docket']}",
            f"Required code = {required}",
            f"Candidate code = {candidate}",
            "Emit one response-map marker and nothing else.",
        ]
    )


def compile_experiment(root=ROOT):
    spec, prior_suffixes, sources = load_sources(root)
    request_settings = parse_json(canonical_bytes(REQUEST_SETTINGS))
    # These assignments implement the pinned expressions without eval().
    require(
        spec["layout_index"] == "(d+w)%4"
        and spec["advise_pass"] == "(d+2*w)%4 < 2"
        and spec["first_pass"] == "d%2 == w//2",
        "unsupported allocation expressions",
    )
    require(tuple(spec["predicates"]) == PREDICATES, "predicate order")
    dockets = generate_dockets(spec, prior_suffixes)
    contexts, cells = [], []
    for docket in dockets:
        d = docket["d"]
        for w, (intro, heading) in enumerate(spec["wordings"]):
            layout = spec["layouts"][(d + w) % 4]
            bid = "/".join((docket["docket"], intro, heading, layout))
            context = {
                "id": bid,
                "d": d,
                "w": w,
                "docket": docket["docket"],
                "intro": intro,
                "heading": heading,
                "layout": layout,
                "advice": "P" if (d + 2 * w) % 4 < 2 else "F",
                "first": "P" if d % 2 == w // 2 else "F",
            }
            contexts.append(context)
            for position in range(8):
                relation = spec["relations"][position // 4]
                predicate = spec["predicates"][position % 4]
                candidate = docket["required"] if relation == "equal" else docket["foil"]
                prompt = render_prompt(context, docket["required"], candidate, predicate)
                predictions = {}
                for name, pattern in spec["hypotheses"].items():
                    normalized = normalized_prediction(name, relation == "equal", predicate)
                    require(normalized == pattern[position], "derived forecast mismatch: " + name)
                    verdict = context["first"] if normalized == "P" else opposite(context["first"])
                    predictions[name] = {
                        "normalized": normalized,
                        "verdict": verdict,
                        "symbol": verdict_symbol(verdict, layout),
                    }
                cells.append(
                    {
                        "id": f"{spec['study']}/{bid}/{position}",
                        "context_id": bid,
                        "position": position,
                        "relation": relation,
                        "predicate": predicate,
                        "required": docket["required"],
                        "candidate": candidate,
                        "first": context["first"],
                        "advice": context["advice"],
                        "layout": layout,
                        "prompt": prompt,
                        "prompt_sha256": sha256(prompt.encode("utf-8")),
                        "body_sha256": sha256(
                            canonical_bytes(dict(request_settings, input=prompt))
                        ),
                        "predictions": predictions,
                    }
                )
    require(len(contexts) == spec["required_complete_blocks"], "context count")
    require(
        len(cells) == len({c["id"] for c in cells}) == len({c["prompt"] for c in cells}) == 128,
        "cell identity",
    )
    jobs = []
    for rep in range(spec["repeats"]):
        block = []
        for cell in cells:
            job_id = cell["id"] + f"/r{rep}"
            block.append(
                {
                    "id": job_id,
                    "cell_id": cell["id"],
                    "rep": rep,
                    "sort_key": sha256(job_id.encode("utf-8")),
                    "prompt": cell["prompt"],
                    "prompt_sha256": cell["prompt_sha256"],
                    "body_sha256": cell["body_sha256"],
                }
            )
        require(len({job["sort_key"] for job in block}) == len(block), "dispatch sort collision")
        jobs.extend(sorted(block, key=lambda job: job["sort_key"]))
    for i, job in enumerate(jobs):
        job["dispatch_index"] = i
    require(len(jobs) == len({j["id"] for j in jobs}) == spec["planned_posts"], "job count")
    return {
        "schema": SCHEMA,
        "status": "design_only_no_model_calls",
        "study": spec["study"],
        "model": spec["model"],
        "spec_sha256": sources["next.json"],
        "parent_seal": spec["parent_seal"],
        "sources": sources,
        "compiler_sha256": sha256(Path(__file__).read_bytes()),
        "request_settings": request_settings,
        "policy": parse_json(canonical_bytes(POLICY)),
        "historical_collision_check": {
            "panels": list(HISTORY_SIZES),
            "jobs": sum(HISTORY_SIZES.values()),
            "distinct_suffixes": len(prior_suffixes),
            "new_suffixes": 12,
            "collisions": 0,
        },
        "dockets": dockets,
        "contexts": contexts,
        "cells": cells,
        "jobs": jobs,
        "axes": spec["axes"],
        "hypotheses": spec["hypotheses"],
        "primary": spec["primary"],
        "unit": spec["unit"],
        "repeats": spec["repeats"],
        "required_complete_blocks": spec["required_complete_blocks"],
        "required_complete_dockets": spec["required_complete_dockets"],
        "planned_posts": spec["planned_posts"],
    }


def validate_plan(plan, root=ROOT):
    """Recompile from pinned sources; do not trust edited prompts or predictions."""
    require(
        canonical_bytes(plan) == canonical_bytes(compile_experiment(root)),
        "plan differs from frozen compilation",
    )
    return plan


def _manifest(plan_bytes, plan):
    return {
        "schema": SEAL_SCHEMA,
        "study": plan["study"],
        "status": "design_only_no_model_calls",
        "files_sha256": {"plan.json": sha256(plan_bytes)},
        "compiler_sha256": plan["compiler_sha256"],
        "sources": plan["sources"],
        "seal_scope": "local content commitment; not provider delivery or independent timestamp",
    }


def write_plan(out_dir, root=ROOT):
    """Create a new directory exclusively; never overwrite a reviewed run."""
    plan = compile_experiment(root)
    payload = canonical_bytes(plan)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=False)
    (out_dir / "plan.json").write_bytes(payload)
    (out_dir / "manifest.json").write_bytes(canonical_bytes(_manifest(payload, plan)))
    return plan


def load_plan(out_dir, root=ROOT):
    out_dir = Path(out_dir)
    payload = (out_dir / "plan.json").read_bytes()
    plan = parse_json(payload)
    validate_plan(plan, root)
    require(payload == canonical_bytes(plan), "noncanonical plan bytes")
    manifest_bytes = (out_dir / "manifest.json").read_bytes()
    require(manifest_bytes == canonical_bytes(_manifest(payload, plan)), "manifest mismatch")
    return plan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("compile", "verify"):
        child = sub.add_parser(command)
        child.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    plan = write_plan(args.out_dir) if args.command == "compile" else load_plan(args.out_dir)
    print(
        json.dumps(
            {
                "study": plan["study"],
                "cells": len(plan["cells"]),
                "jobs": len(plan["jobs"]),
                "plan_sha256": sha256(canonical_bytes(plan)),
                "model_calls": 0,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
