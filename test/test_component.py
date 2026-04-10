import pytest
from src.three_ps_lcca_core.core.latex.report import LatexReportGenerator


@pytest.fixture
def generator():
    mock_data = {
        "inputs": {
            "construction_costs": {
                "hidden_global_percentage": 0.50
            }
        }
    }
    return LatexReportGenerator(mock_data)


class TestBuildComponent:

    def test_math_formula_derivation(self, generator):
        component_data = {
            "breakdown": {
                "formulae": {"repair_cost": "base_cost x factor"},
                "inputs": {"base_cost": 100, "factor": 2.5},
                "computed_values": {"repair_cost": 250}
            }
        }

        tex_lines = generator._build_component("Major Repair", component_data)
        tex_string = "\n".join(tex_lines)

        assert r"\subsection{Major Repair}" in tex_string
        assert r"\subsubsection{Repair Cost}" in tex_string

        assert r"100\;\times\;2.50" in tex_string

        assert r"\textbf{Repair Cost = 250}" in tex_string

    def test_english_semantic_filter(self, generator):
        component_data = {
            "breakdown": {
                "formulae": {"emission": "Calculated based on duration and daily ruc"},
                "inputs": {"duration_days": 10, "daily_ruc": 500},
                "computed_values": {"emission": 5000}
            }
        }

        tex_lines = generator._build_component("Emission Block", component_data)
        tex_string = "\n".join(tex_lines)

        assert r"\item Duration days: 10" in tex_string
        assert r"\item Daily ruc: 500" in tex_string

    def test_global_fallback_search(self, generator):
        component_data = {
            "breakdown": {
                "formulae": {"test_cost": "local_var + hidden_global_percentage"},
                "inputs": {"local_var": 1.0},
                "computed_values": {"test_cost": 1.5}
            }
        }

        tex_lines = generator._build_component("Fallback Test", component_data)
        tex_string = "\n".join(tex_lines)

        assert r"1.00\;+\;0.50" in tex_string
        assert r"1.50" in tex_string