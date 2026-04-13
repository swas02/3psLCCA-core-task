"""Tests for LaTeX LCCA report generation."""

import os
import tempfile
import unittest


class TestLatexReport(unittest.TestCase):
    def test_run_full_lcc_analysis_writes_tex(self):
        from src.examples.from_dict.Input_global import Input_global
        from src.three_ps_lcca_core.core.main import run_full_lcc_analysis

        construction_costs = {
            "initial_construction_cost": 12843979.44,
            "initial_carbon_emissions_cost": 2065434.91,
            "superstructure_construction_cost": 9356038.92,
            "total_scrap_value": 2164095.02,
        }

        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "custom_report.tex")
            run_full_lcc_analysis(
                Input_global,
                construction_costs,
                latex_report=True,
                latex_output_path=out_path,
            )
            self.assertTrue(os.path.isfile(out_path))
            with open(out_path, "r", encoding="utf-8") as f:
                body = f.read()
            self.assertIn(r"\documentclass", body)
            self.assertIn("Life Cycle Cost Analysis Report", body)
            self.assertIn("Service Life Years", body)
            self.assertIn(r"\end{document}", body)


if __name__ == "__main__":
    unittest.main()
