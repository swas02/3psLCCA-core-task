import json
from .stage_cost.stage_cost import StageCostCalculator
from .utils.dump_to_file import dump_to_file
from .utils.input_validator import ironclad_validator
from ..inputs.input_global import InputGlobalMetaData
from .latex.report import LatexReportGenerator
import os


def run_full_lcc_analysis(input_data, construction_costs, debug=False, latex_report=True, latex_output_path=None):
    """
    Entry point for the OSDAG LCC module (global RUC mode only).
    Validates input, and computes Life Cycle Stage Costs using the
    pre-computed daily_road_user_cost_with_vehicular_emissions.
    """
    if latex_output_path is not None:
        latex_report = True
    if latex_report:
        debug = True

    # --- 1. Normalise input_data to dict ---
    if isinstance(input_data, dict):
        gp = input_data.get("general_parameters")
        if gp is None:
            raise ValueError("Missing 'general_parameters' block.")
        InputGlobalMetaData.from_dict(input_data)  # validate structure early

    elif isinstance(input_data, InputGlobalMetaData):
        input_data = input_data.to_dict()

    else:
        raise TypeError("input_data must be a dict or InputGlobalMetaData.")

    # --- 3. Dump all normalised inputs for debugging ---
    if debug:
        dump_to_file(
            "A0_Core_Inputs.json",
            {"input_data": input_data, "construction_costs": construction_costs},
        )

    # --- 4. Validate Input ---
    validation_report = ironclad_validator(input_data)

    if validation_report["errors"]:
        raise ValueError(
            f"Input validation failed with errors:\n{validation_report['errors']}"
        )

    # --- 5. Fetch RUC from input ---
    ruc_results = input_data.get("daily_road_user_cost_with_vehicular_emissions", {})

    # --- 6. Prepare Stage Cost Parameters ---
    stage_params = input_data.get("maintenance_and_stage_parameters", {}).copy()
    stage_params["general"] = input_data.get("general_parameters", {})

    construction_costs["daily_road_user_cost_with_vehicular_emissions"] = ruc_results

    if debug:
        dump_to_file(
            "Stage_Cost_Calculator_Inputs.json",
            {"stage_params": stage_params, "construction_costs": construction_costs},
        )
        dump_to_file("A0_Validation_report.json", validation_report)

    # --- 7. Initialize and Run LCC Calculations ---
    stage_calc = StageCostCalculator(stage_params, construction_costs, debug)

    stage_1_results = stage_calc.initial_cost_calculator()
    stage_2_results = stage_calc.use_stage_cost_calculator()
    stage_3_results = stage_calc.reconstruction()
    stage_4_results = stage_calc.end_of_life_stage_costs()

    def load_dumped_file(filename):
        """
        loads dumped file
        Args:
            filename(string):

        Returns: json

        """
        paths_to_check = [filename, os.path.join("debug", filename)]
        for path in paths_to_check:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        print(f"Warning: Could not find {filename} for LaTeX report.")
        return {}


    # --- 8. Generate LaTeX Report ---
    if latex_report:
        latex_payload = {
            "inputs": {
                "input_data": input_data,
                "construction_costs": construction_costs
            },
            "stage_1": load_dumped_file("stage_costs_1-initial_cost_breakdown.json"),
            "stage_2": load_dumped_file("stage_costs_2-use_stage_cost_breakdown.json"),
            "stage_3": load_dumped_file("stage_costs_3-Reconstruction_breakdown.json"),
            "stage_4": load_dumped_file("stage_costs_4-end_of_life_breakdown.json")
        }

        generator = LatexReportGenerator(latex_payload)
        out_path = latex_output_path if latex_output_path else "LCCA_Report.tex"

        try:
            generator.save(latex_output_path=out_path)
            print(f"Successfully generated LaTeX report at: {out_path}")
        except Exception as e:
            print(f"Warning: Failed to write LaTeX report to disk. Error: {e}")

    return {
        "initial_stage": stage_1_results,
        "use_stage": stage_2_results,
        "reconstruction": stage_3_results,
        "end_of_life": stage_4_results,
        "warnings": validation_report["warnings"],
        "notes": validation_report["info"],
    }