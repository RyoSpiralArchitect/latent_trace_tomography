PYTHON ?= python3
.DEFAULT_GOAL := lint
CHECKPOINT_PATHS = reports/mistral_bridge_20261029 successors/oss_reliance_regime_v0/answer_mapping_probe_v1 reports/gpt6luna_answer_mapping_20261031 successors/oss_reliance_regime_v0/output_contract_probe_v1 scripts/export_research_checkpoint.py
CONTRACT_SCORING = successors/oss_reliance_regime_v0/output_contract_scoring_v1
WEAK_CHECKPOINT = reports/weak_projection_checkpoint_20261102
SCALED_CHECKPOINT = reports/scaled_reference_screen_20261102
ALIGNED_SEPARATOR = successors/oss_reliance_regime_v0/aligned_reference_separator_v1
ADVISORY_CHECKPOINT = reports/advisory_interventions_20261104
HEADING_CHECKPOINT = reports/heading_transfer_20261208
HEADING_DIAGNOSTIC = successors/oss_reliance_regime_v0/heading_dependence_v1
LUNA_CHECKPOINT = reports/luna_consistency_20261212
GLOSSARY_PATHS = reports/four_term reports/row_order reports/branch_crossover reports/equivalent_guard reports/matched_faults

.PHONY: lint test preflight design-summary smoke check replay-paper

# These scripts are run in isolation: the paper and the later masked analysis
# share observations but neither should import local packages by accident.
replay-paper:
	$(PYTHON) -I -B -S paper/reconstruct.py
	$(PYTHON) -I -B -S paper/replay.py
	$(PYTHON) -I -B -S paper/review_analysis.py
	$(PYTHON) -I -B -S paper/test_paper.py
	$(PYTHON) -I -B -S paper/test_review.py
	$(PYTHON) -I -B -S reports/matched_faults/retrospective.py
	$(PYTHON) -I -B -S reports/matched_faults/test_matched_faults.py

lint:
	PYTHONPATH=src $(PYTHON) -m ruff check $(GLOSSARY_PATHS)
	PYTHONPATH=src $(PYTHON) -m ruff format --check $(GLOSSARY_PATHS)
	PYTHONPATH=src $(PYTHON) -m ruff check src tests $(CHECKPOINT_PATHS) $(CONTRACT_SCORING) $(WEAK_CHECKPOINT) $(SCALED_CHECKPOINT) $(ALIGNED_SEPARATOR) $(ADVISORY_CHECKPOINT) $(HEADING_CHECKPOINT) $(HEADING_DIAGNOSTIC) $(LUNA_CHECKPOINT)
	PYTHONPATH=src $(PYTHON) -m ruff format --check src tests $(CHECKPOINT_PATHS) $(CONTRACT_SCORING) $(WEAK_CHECKPOINT) $(SCALED_CHECKPOINT) $(ALIGNED_SEPARATOR) $(ADVISORY_CHECKPOINT) $(HEADING_CHECKPOINT) $(HEADING_DIAGNOSTIC) $(LUNA_CHECKPOINT)

test: replay-paper
	$(PYTHON) -B -S -m unittest discover -s $(HEADING_DIAGNOSTIC) -p 'test_*.py' -v
	$(PYTHON) -B -S $(HEADING_DIAGNOSTIC)/generator.py verify --out $(HEADING_DIAGNOSTIC)/plan
	$(PYTHON) -B -S $(HEADING_DIAGNOSTIC)/rehearse.py --verify $(HEADING_DIAGNOSTIC)/synthetic_summary.json
	$(PYTHON) -B -S -m unittest discover -s $(HEADING_CHECKPOINT) -p 'test_*.py' -v
	$(PYTHON) -B -S -m unittest discover -s $(LUNA_CHECKPOINT) -p 'test_*.py' -v
	$(PYTHON) -B -S $(LUNA_CHECKPOINT)/next_audit.py --verify-dir $(LUNA_CHECKPOINT)/holdout
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) -S -m unittest discover -s reports/mistral_bridge_20261029 -v
	$(PYTHON) -S -m unittest discover -s successors/oss_reliance_regime_v0/answer_mapping_probe_v1 -v
	$(PYTHON) -S -m unittest discover -s reports/gpt6luna_answer_mapping_20261031 -v
	$(PYTHON) -S -m unittest discover -s successors/oss_reliance_regime_v0/output_contract_probe_v1 -v
	$(PYTHON) -S -m unittest discover -s $(CONTRACT_SCORING) -v
	$(PYTHON) -S -m unittest discover -s $(WEAK_CHECKPOINT) -v
	$(PYTHON) -S -m unittest discover -s $(SCALED_CHECKPOINT) -v
	$(PYTHON) -S -m unittest discover -s $(ALIGNED_SEPARATOR) -v
	$(PYTHON) -S -m unittest discover -s $(ADVISORY_CHECKPOINT) -v

preflight:
	PYTHONPATH=src $(PYTHON) -S -m latent_trace_tomography preflight \
		--protocol protocols/oss_reliance_regime_v0/protocol.json

design-summary:
	PYTHONPATH=src $(PYTHON) -S -m latent_trace_tomography oss-design-summary

smoke:
	@smoke_root=$$(mktemp -d); \
	PYTHONPATH=src $(PYTHON) -S -m latent_trace_tomography synthetic-demo \
		--out-dir "$$smoke_root/run" \
		--seed 7

check: lint test preflight design-summary smoke
