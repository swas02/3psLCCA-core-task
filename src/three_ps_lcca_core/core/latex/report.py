import os

def escape_latex(text):
    if not isinstance(text, str):
        return str(text)
    char_map = {
        '&': r'&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
        '\\': r'\textbackslash{}',
    }
    return ''.join(char_map.get(c, c) for c in text)

def format_value(val):
    if isinstance(val, (int, float)):
        return f"{val:,.2f}"
    return str(val)

def _generate_breakdown_section(title, breakdown):
    if not breakdown:
        return ""

    lines = []
    lines.append(f"\\subsection{{{escape_latex(title)}}}")

    formulae = breakdown.get("formulae", {})
    inputs = breakdown.get("inputs", {})
    computed_values = breakdown.get("computed_values", {})

    if not formulae and not inputs and not computed_values:
        return ""

    if formulae:
        lines.append("\\textbf{Formulae Used:}\n\\begin{itemize}")
        for k, f in formulae.items():
            fname = escape_latex(k.replace('_', ' ').title())
            math_f = escape_latex(f).replace(' x ', ' \\times ').replace(' / ', ' \\div ')
            lines.append(f"    \\item \\textbf{{{fname}}}: $\\text{{{fname}}} = {math_f}$")
        lines.append("\\end{itemize}\n")

    if inputs:
        lines.append("\\textbf{Input Values:}\n\\begin{itemize}")
        for k, v in inputs.items():
            iname = escape_latex(k.replace('_', ' ').title())
            lines.append(f"    \\item {iname} = {format_value(v)}")
        lines.append("\\end{itemize}\n")

    if computed_values:
        lines.append("\\textbf{Computed Results & Step-by-Step Derivations:}\n")
        lines.append(f"This calculation derives the final cost for {escape_latex(title).lower()} by standard mathematical substitution into the defined formulas.\n")
        lines.append("\\begin{itemize}")
        for k, v in computed_values.items():
            cname = escape_latex(k.replace('_', ' ').title())
            lines.append(f"    \\item {cname} = \\textbf{{{format_value(v)}}}")
        lines.append("\\end{itemize}\n")
    
    return "\n".join(lines)


def generate_latex_report(captured_data, results, output_path=None):
    if output_path is None:
        output_path = "LCCA_Report.tex"

    # Combine parts
    content = []
    content.append(r"\documentclass{article}")
    content.append(r"\usepackage[utf8]{inputenc}")
    content.append(r"\usepackage{geometry}")
    content.append(r"\usepackage{booktabs}")
    content.append(r"\usepackage{longtable}")
    content.append(r"\usepackage{amsmath}")
    content.append(r"\geometry{a4paper, margin=1in}")
    content.append(r"\title{Life Cycle Cost Analysis Report}")
    content.append(r"\author{3psLCCA Engine}")
    content.append(r"\date{\today}")
    
    content.append(r"\begin{document}")
    content.append(r"\maketitle")
    content.append(r"\tableofcontents")
    content.append(r"\newpage")
    
    # Title Page / General Parameters
    a0_inputs = captured_data.get("A0_Core_Inputs.json", {})
    input_data = a0_inputs.get("input_data", {})
    general_params = input_data.get("general_parameters", {})
    
    content.append(r"\section{Project Parameters}")
    content.append(r"\begin{itemize}")
    for k in ['service_life_years', 'analysis_period_years', 'discount_rate_percent', 
              'inflation_rate_percent', 'interest_rate_percent', 'currency_conversion']:
        if k in general_params:
            content.append(f"\\item \\textbf{{{escape_latex(k.replace('_', ' ').title())}}}: {format_value(general_params[k])}")
    content.append(r"\end{itemize}")
    
    # Construction Cost Inputs
    construction_costs = a0_inputs.get("construction_costs", {})
    content.append(r"\section{Construction Cost Inputs}")
    content.append(r"\begin{itemize}")
    for k in ['initial_construction_cost', 'initial_carbon_emissions_cost', 'superstructure_construction_cost', 'total_scrap_value']:
        if k in construction_costs:
            content.append(f"\\item \\textbf{{{escape_latex(k.replace('_', ' ').title())}}}: {format_value(construction_costs[k])}")
    content.append(r"\end{itemize}")
    
    # Initial Stage
    content.append(r"\section{Initial Stage}")
    content.append(r"\textbf{Summary of Initial Stage Results:}")
    content.append(r"\begin{itemize}")
    initial_stage_results = results.get("initial_stage", {})
    for category, amounts in initial_stage_results.items():
        if isinstance(amounts, dict):
            for k, val in amounts.items():
                content.append(f"\\item {escape_latex(k.replace('_', ' ').title())}: \\textbf{{{format_value(val)}}}")
    content.append(r"\end{itemize}")
    
    initial_breakdown = captured_data.get("stage_costs_1-initial_cost_breakdown.json", {})
    content.append(_generate_breakdown_section("Initial Cost Calculations", initial_breakdown))
    
    # Use Stage
    content.append(r"\section{Use Stage}")
    content.append(r"\textbf{Summary of Use Stage Results:}")
    content.append(r"\begin{itemize}")
    use_stage_results = results.get("use_stage", {})
    for category, amounts in use_stage_results.items():
        if isinstance(amounts, dict):
            for k, val in amounts.items():
                content.append(f"\\item {escape_latex(k.replace('_', ' ').title())}: \\textbf{{{format_value(val)}}}")
    content.append(r"\end{itemize}")
    
    use_breakdown = captured_data.get("stage_costs_2-use_stage_cost_breakdown.json", {})
    content.append(_generate_breakdown_section("Routine Inspection Costs", use_breakdown.get("routine_inspection_costs", {}).get("breakdown", {})))
    content.append(_generate_breakdown_section(r"Routine Maintenance \& Carbon Costs", use_breakdown.get("routine_maintenance_and_carbon_costs", {}).get("breakdown", {})))
    content.append(_generate_breakdown_section("Major Inspection Costs", use_breakdown.get("major_inspection_costs", {}).get("breakdown", {})))
    content.append(_generate_breakdown_section(r"Major Repair Carbon \& Road User Costs", use_breakdown.get("major_repair_carbon_and_road_user_costs", {}).get("breakdown", {})))
    content.append(_generate_breakdown_section("Replacement Costs for Bearing and Expansion Joint", use_breakdown.get("replacement_costs_for_bearing_and_expansion_joint", {}).get("breakdown", {})))

    # Reconstruction
    content.append(r"\section{Reconstruction Stage}")
    recon_breakdown = captured_data.get("stage_costs_3-Reconstruction_breakdown.json", {})
    if recon_breakdown:
        content.append(r"\textbf{Summary of Reconstruction Results:}")
        content.append(r"\begin{itemize}")
        recon_stage_results = results.get("reconstruction", {})
        for category, amounts in recon_stage_results.items():
            if isinstance(amounts, dict):
                for k, val in amounts.items():
                    content.append(f"\\item {escape_latex(k.replace('_', ' ').title())}: \\textbf{{{format_value(val)}}}")
        content.append(r"\end{itemize}")
        
        content.append(_generate_breakdown_section(r"Reconstruction Demolition \& Disposal", recon_breakdown.get("demolition_and_disposal_breakdown", {})))
        content.append(_generate_breakdown_section("Reconstruction Costs", recon_breakdown.get("reconstruction_costs_breakdown", {})))
        
        pwf_demolition = recon_breakdown.get("present_worth_factor_for_demolition", {})
        content.append(r"\subsection{Present Worth Factor for Demolition}")
        content.append(r"This highlights the discounting logic used for cyclic replacement.\\")
        content.append(r"\begin{itemize}")
        for k, val in pwf_demolition.items():
            content.append(f"\\item {escape_latex(str(k))}: {escape_latex(str(val))}")
        content.append(r"\end{itemize}")
        
    else:
        content.append("No reconstruction occurs as the analysis period does not exceed the service life.")

    # End-of-Life Stage
    content.append(r"\section{End-of-Life Stage}")
    content.append(r"\textbf{Summary of End-of-Life Stage Results:}")
    content.append(r"\begin{itemize}")
    eol_stage_results = results.get("end_of_life", {})
    for category, amounts in eol_stage_results.items():
        if isinstance(amounts, dict):
            for k, val in amounts.items():
                content.append(f"\\item {escape_latex(k.replace('_', ' ').title())}: \\textbf{{{format_value(val)}}}")
    content.append(r"\end{itemize}")
    
    eol_breakdown = captured_data.get("stage_costs_4-end_of_life_breakdown.json", {})
    if eol_breakdown:
        content.append(_generate_breakdown_section(r"End-of-Life Demolition \& Disposal", eol_breakdown.get("demolition_and_disposal_breakdown", {})))
        
    # Summary
    content.append(r"\section{Summary}")
    grand_total = 0
    
    content.append(r"\begin{itemize}")
    for stage_name, stage_data in results.items():
        if stage_name in ["initial_stage", "use_stage", "reconstruction", "end_of_life"]:
            stage_sum = 0
            for type_name, type_data in stage_data.items():
                if type_name in ["economic", "environmental", "social"]:
                    for cost_key, cost_val in type_data.items():
                        if isinstance(cost_val, (int, float)):
                            stage_sum += cost_val
            content.append(f"\\item \\textbf{{{escape_latex(stage_name.replace('_', ' ').title())} Total}}: {format_value(stage_sum)}")
            grand_total += stage_sum
    content.append(r"\end{itemize}")
            
    content.append(f"\\vspace{{1em}}\n\\Large\\textbf{{Grand Total: {format_value(grand_total)}}}")
    
    content.append(r"\end{document}")
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(content))
