import os
import pytest
from src.three_ps_lcca_core.core.main import run_full_lcc_analysis
from src.examples.from_dict.Input_global import Input_global
from src.examples.from_dict.example import life_cycle_construction_cost_breakdown

def test_latex_report_generation(tmp_path):
    output_file = tmp_path / "Test_Report.tex"
    
    # Run the analysis with latex_report=True
    results = run_full_lcc_analysis(
        input_data=Input_global,
        construction_costs=life_cycle_construction_cost_breakdown,
        debug=False,
        latex_report=True,
        latex_output_path=str(output_file)
    )
    
    # Verify the results dictionary is still returned accurately
    assert "initial_stage" in results
    assert "use_stage" in results
    
    # Verify the LaTeX file was created
    assert output_file.exists(), "LaTeX report file was not generated."
    
    # Verify the contents somewhat
    content = output_file.read_text(encoding="utf-8")
    assert r"\documentclass{article}" in content
    assert "Project Parameters" in content
    assert "Grand Total" in content
