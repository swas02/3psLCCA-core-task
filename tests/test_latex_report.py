import os
from src.three_ps_lcca_core.core.main import run_full_lcc_analysis
from src.examples.from_dict.Input_global import Input_global

life_cycle_construction_cost_breakdown = {
    "initial_construction_cost": 12843979.44,
    "initial_carbon_emissions_cost": 2065434.91,
    "superstructure_construction_cost": 9356038.92,
    "total_scrap_value": 2164095.02,
}

def test_latex_report_generation(tmp_path):
    """Tests LaTeX report generator"""
    output_file = tmp_path / "Test_Report.tex"

    results = run_full_lcc_analysis(
        input_data=Input_global,
        construction_costs=life_cycle_construction_cost_breakdown,
        debug=False,
        latex_report=True,
        latex_output_path=str(output_file)
    )

    # Does API return correct dictionary results?
    assert "initial_stage" in results
    assert "use_stage" in results

    # Is the LaTeX file written?
    assert output_file.exists()

    # Were any JSON files leaked to disk in the working directory?
    assert not os.path.exists("debug/stage_costs_1-initial_cost_breakdown.json")

    # Did the template substitution work?
    content = output_file.read_text(encoding="utf-8")
    assert "\\section{Initial Stage Costs}" in content
    assert "12,843,979.44" in content