from .stage_cost.stage_cost import StageCostCalculator
from .stage_cost import stage_cost as sc_module
from .utils.dump_to_file import dump_to_file
from .utils.input_validator import ironclad_validator
from ..inputs.input_global import InputGlobalMetaData


def run_full_lcc_analysis(input_data, construction_costs, debug=False, latex_report=False, latex_output_path=None,):
    """
    Entry point for the OSDAG LCC module (global RUC mode only).
    Validates input, and computes Life Cycle Stage Costs using the
    pre-computed daily_road_user_cost_with_vehicular_emissions.

    Args:
        input_data (dict | InputGlobalMetaData): Project input.
        construction_costs (dict): Initial construction costs.
        debug (bool, optional): If True, dumps intermediate inputs to JSON.

    Returns:
        dict: Stage-wise LCC results (initial, use, reconstruction, end-of-life).

    Raises:
        TypeError: If input_data is of an unexpected type.
        ValueError: If input fails validation or required fields are missing.
    """
    user_debug = debug
    internal_debug = debug or latex_report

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
    if user_debug:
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

    if user_debug:
        dump_to_file(
            "Stage_Cost_Calculator_Inputs.json",
            {"stage_params": stage_params, "construction_costs": construction_costs},
        )
        dump_to_file("A0_Validation_report.json", validation_report)

    captured_breakdowns = {}
    original_dump = sc_module.dump_to_file

    #def memory_dump(*args, **kwargs):
    def memory_dump(name, data):
        '''name = args[0] if len(args) > 0 else kwargs.get("name")
        data = args[1] if len(args) > 1 else kwargs.get("data")

        if name:
            '''
        captured_breakdowns[name] = data
        if user_debug:
            #original_dump(*args, **kwargs)
            original_dump(name, data)

    sc_module.dump_to_file = memory_dump

    try:
        # --- 7. Initialize and Run LCC Calculations ---
        stage_calc = StageCostCalculator(stage_params, construction_costs, debug)

        results = {
            "initial_stage": stage_calc.initial_cost_calculator(),
            "use_stage": stage_calc.use_stage_cost_calculator(),
            "reconstruction": stage_calc.reconstruction(),
            "end_of_life": stage_calc.end_of_life_stage_costs(),
            "warnings": validation_report["warnings"],
            "notes": validation_report["info"],
        }

        if latex_report:
            from .latex.report import generate_latex_report
            generate_latex_report(
                input_data = input_data,
                construction_costs = construction_costs,
                breakdowns = captured_breakdowns,
                results = results,
                output_path = latex_output_path,
            )

        return results

    finally:
        sc_module.dump_to_file = original_dump