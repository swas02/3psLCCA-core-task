import copy
import os
import shutil
import subprocess
import tempfile
import unittest

from src.examples.from_dict.Input_global import Input_global
from src.examples.from_dict.example import life_cycle_construction_cost_breakdown
from src.three_ps_lcca_core.core.main import run_full_lcc_analysis


def _find_pdflatex_executable():
    executable = shutil.which("pdflatex")
    if executable:
        return executable

    candidates = [
        r"C:\Users\Admin\AppData\Local\Programs\MiKTeX\miktex\bin\x64\pdflatex.exe",
        r"C:\Program Files\MiKTeX\miktex\bin\x64\pdflatex.exe",
        r"C:\Program Files\MiKTeX\miktex\bin\pdflatex.exe",
    ]
    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate

    return None


PDFLATEX_EXECUTABLE = _find_pdflatex_executable()


class LatexReportGenerationTests(unittest.TestCase):
    def test_generates_report_at_explicit_path_without_debug_dump(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "custom_report.tex")

            results = run_full_lcc_analysis(
                copy.deepcopy(Input_global),
                copy.deepcopy(life_cycle_construction_cost_breakdown),
                latex_report=True,
                latex_output_path=output_path,
            )

            self.assertTrue(os.path.exists(output_path))
            self.assertFalse(os.path.exists(os.path.join(temp_dir, "debug")))
            self.assertIn("debug_breakdown", results["initial_stage"])

            with open(output_path, "r", encoding="utf-8") as report_file:
                report_text = report_file.read()

            self.assertIn("\\section{Stage 1: Initial Construction}", report_text)
            self.assertIn("\\section{Summary}", report_text)
            self.assertIn("Life Cycle Cost Analysis Report", report_text)

    def test_uses_default_report_name_in_current_working_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            previous_cwd = os.getcwd()

            try:
                os.chdir(temp_dir)
                run_full_lcc_analysis(
                    copy.deepcopy(Input_global),
                    copy.deepcopy(life_cycle_construction_cost_breakdown),
                    latex_report=True,
                )

                self.assertTrue(os.path.exists(os.path.join(temp_dir, "LCCA_Report.tex")))
                self.assertFalse(os.path.exists(os.path.join(temp_dir, "debug")))
            finally:
                os.chdir(previous_cwd)

    @unittest.skipUnless(PDFLATEX_EXECUTABLE, "pdflatex is not available")
    def test_generated_report_compiles_with_pdflatex(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "LCCA_Report.tex")

            run_full_lcc_analysis(
                copy.deepcopy(Input_global),
                copy.deepcopy(life_cycle_construction_cost_breakdown),
                latex_report=True,
                latex_output_path=output_path,
            )

            try:
                compile_result = subprocess.run(
                    [
                        PDFLATEX_EXECUTABLE,
                        "-interaction=nonstopmode",
                        "-halt-on-error",
                        os.path.basename(output_path),
                    ],
                    cwd=temp_dir,
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=120,
                )
            except subprocess.TimeoutExpired as exc:
                self.fail(f"pdflatex timed out: {exc.stdout}\n{exc.stderr}")

            self.assertEqual(
                compile_result.returncode,
                0,
                msg=compile_result.stdout + "\n" + compile_result.stderr,
            )
            self.assertTrue(os.path.exists(os.path.join(temp_dir, "LCCA_Report.pdf")))


if __name__ == "__main__":
    unittest.main()