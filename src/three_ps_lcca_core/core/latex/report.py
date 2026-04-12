def format_formula(formula):
    formula = formula.replace("_", "\\_")
    formula = formula.replace("x", " \\times ")
    formula = formula.replace("sum_of_present_worth_factor", "SPWF")
    formula = formula.replace("initial_cost_of_construction", "C")
    formula = formula.replace("interest_rate", "r")
    formula = formula.replace("time_for_construction_years", "t")
    formula = formula.replace("investment_ratio", "I")
    return formula


def generate_detailed_component(name, comp_data):
    section = f"\\subsubsection{{{name.replace('_', ' ').title()}}}\n"

    # Formula
    if "formulae" in comp_data:
        for key, formula in comp_data["formulae"].items():
            section += "\\textbf{Formula:}\n"
            section += "\\begin{align*}\n"
            section += format_formula(formula) + "\n"
            section += "\\end{align*}\n"

    # Inputs table
    if "inputs" in comp_data:
        section += "\\textbf{Inputs:}\n"
        section += "\\begin{tabular}{ll}\n\\toprule\nParameter & Value \\\\\n\\midrule\n"
        for k, v in comp_data["inputs"].items():
            section += f"{k.replace('_',' ').title()} & {v} \\\\\n"
        section += "\\bottomrule\n\\end{tabular}\n"

    # Output table
    if "computed_values" in comp_data:
        section += "\\textbf{Computed Values:}\n"
        section += "\\begin{tabular}{ll}\n\\toprule\nOutput & Value \\\\\n\\midrule\n"
        for k, v in comp_data["computed_values"].items():
            section += f"{k.replace('_',' ').title()} & {round(v,2)} \\\\\n"
        section += "\\bottomrule\n\\end{tabular}\n"

    return section
def generate_latex_report(data, output_path=None):
    if output_path is None:
        output_path = "LCCA_Report.tex"

    latex = ""

    # -------------------------
    # Document Start
    # -------------------------
    latex += "\\documentclass{article}\n"
    latex += "\\usepackage{booktabs}\n"
    latex += "\\usepackage{amsmath}\n"
    latex += "\\usepackage{geometry}\n"
    latex += "\\geometry{margin=1in}\n"

    latex += "\\begin{document}\n"

    # -------------------------
    # Title Page
    # -------------------------
    latex += "\\title{Life Cycle Cost Analysis Report}\n"
    latex += "\\author{3psLCCA Engine}\n"
    latex += "\\date{\\today}\n"
    latex += "\\maketitle\n"

    # -------------------------
    # Helper function
    # -------------------------
    def generate_table(section_data):
        table = "\\begin{tabular}{ll}\n\\toprule\nComponent & Value \\\\\n\\midrule\n"
        for key, value in section_data.items():
            table += f"{key.replace('_', ' ').title()} & {round(value, 2)} \\\\\n"
        table += "\\bottomrule\n\\end{tabular}\n"
        return table

    # -------------------------
    # STAGES
    # -------------------------
    for stage_name, stage_data in data.items():

        if stage_name in ["warnings", "notes"]:
            continue

        latex += f"\\section{{{stage_name.replace('_', ' ').title()}}}\n"

    # -------------------------
    # NORMAL TABLE DATA
    # -------------------------
        for category, values in stage_data.items():
            latex += f"\\subsection{{{category.title()}}}\n"

            for key, value in values.items():
                latex += f"{key.replace('_', ' ').title()} = {round(value,2)}\\\\\n"

    # -------------------------
    # 🔥 ADD DETAILED INITIAL STAGE
    # -------------------------
        if stage_name == "initial_stage":
            latex += "\\subsection{Detailed Calculations}\n"

            import json
            with open("debug/stage_costs_1-initial_cost_breakdown.json") as f:
                initial_data = json.load(f)

            for comp_name, comp_data in initial_data.items():
                if isinstance(comp_data, dict):
                    latex += generate_detailed_component(comp_name, comp_data)

    # -------------------------
    # End
    # -------------------------
    latex += "\\end{document}"

    # -------------------------
    # Save file
    # -------------------------
    with open(output_path, "w") as f:
        f.write(latex)

    print(f"LaTeX report generated at: {output_path}")