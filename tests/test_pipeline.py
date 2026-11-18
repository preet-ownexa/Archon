"""
Automated Test Suite for Research Paper Automation Pipeline.
"""
import unittest
from pathlib import Path

from pipeline.experiment_runner import ExperimentRunner
from pipeline.paper_synthesizer import PaperSynthesizer
from pipeline.paper_compiler import PaperCompiler


class TestResearchPaperPipeline(unittest.TestCase):

    def setUp(self):
        # Ensure experiment has been executed and outputs exist
        self.runner = ExperimentRunner(output_dir="paper_research/experiment_outputs")
        self.results = self.runner.run_and_export()

    def test_pipeline_experiment_and_export(self):
        self.assertEqual(self.results["execution_status"], "SUCCESS")

        # Verify exported files
        self.assertTrue(Path("paper_research/experiment_outputs/experiment_results.json").exists())
        self.assertTrue(Path("paper_research/experiment_outputs/table_empirical_benchmarks.tex").exists())
        self.assertTrue(Path("paper_research/experiment_outputs/table_invariants_verification.tex").exists())
        self.assertTrue(Path("paper_research/experiment_outputs/table_walkthrough_trace.tex").exists())
        self.assertTrue(Path("paper_research/experiment_outputs/eu_ai_act_article12_dossier.json").exists())

    def test_paper_synthesizer_updates_tex(self):
        synthesizer = PaperSynthesizer(
            tex_path="governed_artifacts_survey.tex",
            results_path="paper_research/experiment_outputs/experiment_results.json",
        )
        success = synthesizer.update_tex_file()
        self.assertTrue(success)

        with open("governed_artifacts_survey.tex", "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn(r"\section{Archon Prototype Implementation \& Empirical Evaluation}", content)
        self.assertIn(r"\input{paper_research/experiment_outputs/table_empirical_benchmarks.tex}", content)
        self.assertIn(r"\input{paper_research/experiment_outputs/table_invariants_verification.tex}", content)


if __name__ == "__main__":
    unittest.main()
