import re
from src.three_ps_lcca_core.core.latex.report import LatexReportGenerator

# ==========================================
# 2. TEST CASES
# ==========================================

class TestGetRobustComputed:
    def test_found_in_comp_dict(self):
        comp = {"target": 100}
        inp = {"target": 50, "fallback": 25}
        # Static methods are called directly on the class
        ans = LatexReportGenerator.get_robust_computed("target", "fallback", comp, inp)
        assert ans == 100

class TestIsEnglishDescription:
    def test_exact_match(self):
        ans = LatexReportGenerator.is_english_description("Calculated based on duration")
        assert ans is True

class TestGetSubstitution:
    def test_basic_substitution(self):
        formula = "cost_a + cost_b"
        inputs = {"cost_a": 10, "cost_b": 20}
        # THE PYTHON TRICK: Call the instance method on the class, pass 'None' for self!
        ans = LatexReportGenerator._get_substitution(None, formula, inputs)
        assert ans == "10 + 20"

    def test_preserves_multiplication_x(self):
        formula = "width X height x depth"
        inputs = {"width": 2, "height": 3, "depth": 4}
        ans = LatexReportGenerator._get_substitution(None, formula, inputs)
        assert ans == "2 x 3 x 4"

class TestGetInputs:
    def test_extracts_clean_variables(self):
        formula = "initial_cost + secondary_cost"
        ans = LatexReportGenerator._get_inputs(None, formula)
        assert ans == ["initial_cost", "secondary_cost"]

    def test_deduplicates_variables(self):
        formula = "A + B - A * C"
        ans = LatexReportGenerator._get_inputs(None, formula)
        assert ans == ["A", "B", "C"]

class TestSanitize:
    def test_latex_special_character_escaping(self):
        raw_text = r"10% & $50 \ cost"
        expected = r"10\% \& \$50 \textbackslash  cost"
        ans = LatexReportGenerator.sanitize(None, raw_text)
        assert ans == expected

    def test_name_formatting_title(self):
        ans = LatexReportGenerator.sanitize(None, "initial_construction_cost", name=True, title=True)
        assert ans == "Initial Construction Cost"