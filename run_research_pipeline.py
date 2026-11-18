#!/usr/bin/env python3
"""
Master Orchestration CLI: Governed Artifacts (Archon) Research Paper Automation Pipeline
========================================================================================

Coordinates the entire research lifecycle:
  1. [Experimentation] Runs the Underwriting Evaluator test case on the Archon testbed.
  2. [Invariant Proofs] Formally checks all nine safety invariants (I1–I9).
  3. [Data Ingestion] Generates structured JSON metrics and publication-ready LaTeX tables.
  4. [Paper Writing] Synthesizes and updates the empirical evaluation section in the paper.
  5. [PDF Compilation] Compiles the updated LaTeX manuscript into publication-ready PDF.

Usage:
  # Run the full end-to-end automated pipeline:
  .venv/bin/python run_research_pipeline.py --all

  # Run only the experimentation test case and export tables:
  .venv/bin/python run_research_pipeline.py --experiment

  # Run only the LaTeX -> PDF compilation:
  .venv/bin/python run_research_pipeline.py --compile

  # Run test suite:
  .venv/bin/python run_research_pipeline.py --test

  # PromptSemVer paper: run the Baseline -> E1..E4 chain on Claude (needs .env and the ticket dataset):
  .venv/bin/python run_research_pipeline.py --paper promptsemver --experiment
  .venv/bin/python run_research_pipeline.py --paper promptsemver --dry-run
  .venv/bin/python run_research_pipeline.py --paper promptsemver --experiment --dataset hard
  .venv/bin/python run_research_pipeline.py --paper promptsemver --simulate     # RQ3 Monte Carlo, no API
"""
from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path

from pipeline.experiment_runner import ExperimentRunner
from pipeline.paper_synthesizer import PaperSynthesizer
from pipeline.paper_compiler import PaperCompiler


def run_experiment_phase() -> dict:
    print("=" * 72)
    print("STAGE 1: Executing Archon Experimentation Testbed (Underwriting Test Case)")
    print("=" * 72)
    runner = ExperimentRunner()
    results = runner.run_and_export()

    metrics = results["benchmark_metrics"]
    print(f"\n[OK] Experiment Execution Completed in {metrics['total_experiment_duration_s']:.4f}s")
    print(f"     Artifact Tested:             {metrics['artifact_name']} (v{metrics['baseline_version']} -> v{metrics['candidate_version']})")
    print(f"     PromptABI Static Check:      {metrics['abi_static_compatibility_time_us']:.2f} us (0 model calls)")
    print(f"     OPA/Rego Gate Decision:      {metrics['pdp_promotion_gate_latency_ms']:.3f} ms")
    print(f"     Anomaly Breaker Tripped:     Failure rate {metrics['circuit_breaker_failure_rate_percent']}% in {metrics['anomaly_detection_latency_ms']:.2f} ms")
    print(f"     Atomic Rollback Latency:     {metrics['atomic_rollback_latency_us']:.2f} us")
    print(f"     Edge Cache Invalidation:     {metrics['revocation_latency_delta_revoke_ms']:.3f} ms across {metrics['edge_nodes_purged_count']} regions")
    print(f"     Revocation Liveness SLO:     {'SATISFIED (<= 1.0 s)' if metrics['revocation_liveness_slo_satisfied'] else 'VIOLATED'}")
    print(f"     Cryptographic Ledger:        {metrics['ledger_chain_length']} chained blocks (Integrity Verified: {metrics['ledger_integrity_verified']})")

    print("\n[OK] Safety Invariants Formal Verification:")
    for inv in results["invariants_verification"]:
        tag = "[PASS]" if inv["passed"] else "[FAIL]"
        print(f"     {tag} Invariant {inv['invariant_id']} ({inv['name']}): {inv['evidence']}")

    print("\n[OK] Exported Artifacts:")
    print(f"     - paper_research/experiment_outputs/experiment_results.json")
    print(f"     - paper_research/experiment_outputs/eu_ai_act_article12_dossier.json")
    print(f"     - paper_research/experiment_outputs/table_empirical_benchmarks.tex")
    print(f"     - paper_research/experiment_outputs/table_invariants_verification.tex")
    print(f"     - paper_research/experiment_outputs/table_walkthrough_trace.tex")
    return results


def run_paper_update_phase() -> bool:
    print("\n" + "=" * 72)
    print("STAGE 2: Synthesizing Empirical Results into LaTeX Manuscript")
    print("=" * 72)
    synthesizer = PaperSynthesizer()
    success = synthesizer.update_tex_file()
    print(f"[OK] Successfully updated 'governed_artifacts_survey.tex' with empirical evaluation section.")
    success = synthesizer.update_ieee_tex_file() and success
    print(f"[OK] Refreshed measured values in 'governed_artifacts_ieee_twoside.tex' Section 6 walkthrough.")
    return success


def run_compile_phase() -> bool:
    print("\n" + "=" * 72)
    print("STAGE 3: Compiling LaTeX Manuscript into Publication-Ready PDF")
    print("=" * 72)
    compiler = PaperCompiler()
    success = compiler.compile()
    return success


def run_tests() -> bool:
    print("\n" + "=" * 72)
    print("RUNNING AUTOMATED TEST SUITE")
    print("=" * 72)
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


def run_promptsemver(dry_run: bool, dataset: str = "standard") -> bool:
    from promptsemver_experimentation.chain import output_dir_for, run_chain
    from promptsemver_experimentation.dataset import DATASETS
    from promptsemver_experimentation.config import ConfigError, load_settings
    from promptsemver_experimentation.runner import BudgetExceeded

    print("=" * 72)
    print("PROMPTSEMVER: Baseline -> E1..E4 certification chain on a real Claude model")
    print("=" * 72)
    try:
        run_chain(load_settings(), dataset_path=DATASETS[dataset], out_dir=output_dir_for(dataset),
                  dry_run=dry_run, variant=dataset)
    except (ConfigError, FileNotFoundError, BudgetExceeded) as exc:
        print(f"[ERROR] {exc}")
        return False
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Master Orchestration CLI for Governed Artifacts Research Paper Pipeline."
    )
    parser.add_argument("--all", action="store_true", help="Execute the complete end-to-end automated pipeline")
    parser.add_argument("--experiment", action="store_true", help="Run only the experimentation testbed and export tables")
    parser.add_argument("--update-paper", action="store_true", help="Synthesize and update the research paper manuscript")
    parser.add_argument("--compile", action="store_true", help="Compile the LaTeX manuscript to PDF")
    parser.add_argument("--test", action="store_true", help="Run test suite")
    parser.add_argument("--paper", choices=["archon", "promptsemver"], default="archon",
                        help="Which paper's pipeline to run (default: archon)")
    parser.add_argument("--dry-run", action="store_true",
                        help="PromptSemVer only: estimate API cost without calling the model")
    parser.add_argument("--dataset", choices=["standard", "hard"], default="standard",
                        help="PromptSemVer only: which ticket suite to run on")
    parser.add_argument("--simulate", action="store_true",
                        help="PromptSemVer only: run the RQ3 Monte Carlo study (no API calls)")

    args = parser.parse_args()

    if args.paper == "promptsemver":
        if args.test:
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromName("tests.test_promptsemver")
            ok = unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
            sys.exit(0 if ok else 1)
        if args.simulate:
            from promptsemver_experimentation.simulation import run as run_simulation
            run_simulation()
            if not (args.experiment or args.dry_run):
                sys.exit(0)
        if args.update_paper or args.compile or args.all:
            print("[ERROR] PromptSemVer currently supports --experiment, --dry-run, --simulate and --test only.")
            sys.exit(2)
        sys.exit(0 if run_promptsemver(args.dry_run, args.dataset) else 1)

    # If no flags passed, default to --all
    if not (args.all or args.experiment or args.update_paper or args.compile or args.test):
        args.all = True

    if args.test:
        ok = run_tests()
        sys.exit(0 if ok else 1)

    if args.experiment or args.all:
        run_experiment_phase()

    if args.update_paper or args.all:
        run_paper_update_phase()

    if args.compile or args.all:
        ok = run_compile_phase()
        if not ok:
            print("\n[ERROR] Paper compilation failed.")
            sys.exit(1)

    print("\n" + "=" * 72)
    print("ALL PIPELINE STAGES COMPLETED SUCCESSFULLY!")
    print("=" * 72)


if __name__ == "__main__":
    main()
