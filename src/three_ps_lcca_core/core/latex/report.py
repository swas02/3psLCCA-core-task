import os
from string import Template

class LatexFormatter:
    @staticmethod
    def clean_name(name):
        """To convert snake_case to Title Case"""
        return str(name).replace("_", " ").title().replace("Cabron", "Carbon").replace("cabron", "carbon")

    @staticmethod
    def format_value(val):
        """To format numbers safely while keeping 2 decimals for floats"""
        if isinstance(val, (int, float)):
            return f"{val:,.2f}"
        return str(val).replace("_", " ").title()

    @staticmethod
    def format_formula(formula_str):
        """To convert ASCII formulae to Latex formula"""
        latex_formula = str(formula_str).replace("_", " ").title()
        latex_formula = latex_formula.replace(" x "," $\\times$ ").replace(" X ", " $\\times$ ")
        latex_formula = latex_formula.replace(" / ","$\\div$")
        return latex_formula

    @classmethod
    def generate_summary_table(cls, stage_name, stage_results):
        """To generate a summary table for every LCCA stage."""
        if not stage_results or "Note" in stage_results:
            return f"% No costs applicable for {stage_name}\n"

        lines = [
            "\\vspace{1em}",
            "\\begin{center}",
            "\\begin{tabular}{lr}",
            "\\toprule",
            f"\\textbf{{{stage_name} Component}} & \\textbf{{Cost}} \\\\",
            "\\midrule"
        ]

        stage_total = 0
        for category, items in stage_results.items():
            if isinstance(items, dict):
                for key, value in items.items():
                    clean_key = cls.clean_name(key).replace("_", "\\_")
                    lines.append(f"{clean_key} & {cls.format_value(value)} \\\\")
                    stage_total += value

        lines.extend([
            "\\midrule",
            f"\\textbf{{Stage Total}} & \\textbf{{{cls.format_value(stage_total)}}} \\\\",
            "\\bottomrule",
            "\\end{tabular}",
            "\\end{center}",
            "\\vspace{1em}"
        ])
        return "\n".join(lines), stage_total

    @classmethod
    def generate_component_block(cls, component_name, breakdown_data):
        if not breakdown_data:
            return ""

        clean_title = cls.clean_name(component_name)
        lines = [f"\\subsection{{{clean_title}}}"]

        lines.append(f"\\textbf{{Description:}} This step computes the {clean_title} by applying the required parameters and present worth factors.\\\\")

        if "formulae" in breakdown_data:
            lines.append("\\textbf{Equations Used:}\n\\begin{itemize}")
            for key, formula in breakdown_data["formulae"].items():
                clean_key = cls.clean_name(key).replace("_", "\\_")
                formatted_formula = cls.format_formula(formula)
                lines.append(f"    \\item \\textbf{{{clean_key}}}: {formatted_formula}")

                subbed = str(formula)
                if "inputs" in breakdown_data:
                    for in_key, in_val in sorted(breakdown_data["inputs"].items(), key=lambda x: len(x[0]),
                                                 reverse=True):
                        subbed = subbed.replace(in_key, str(cls.format_value(in_val)))

                        clean_in_key = in_key.replace("_for_inspection", "").replace("_for_repair", "").replace(
                            "_for_replacement", "")
                        subbed = subbed.replace(clean_in_key, str(cls.format_value(in_val)))

                formula_lower = str(formula).lower()
                if "calculated based on" in formula_lower:
                    if "road user cost" in formula_lower and "road_user_cost_breakdown" in breakdown_data:
                        ruc = breakdown_data["road_user_cost_breakdown"]
                        subbed = f"{cls.format_value(ruc.get('duration_days', 0))} Days $\\times$ {cls.format_value(ruc.get('daily_ruc', 0))} Daily Cost"
                    elif "vehicular emission" in formula_lower and "road_user_cost_breakdown" in breakdown_data:
                        ruc = breakdown_data["road_user_cost_breakdown"]
                        subbed = f"{cls.format_value(ruc.get('duration_days', 0))} Days $\\times$ Daily Emission Cost"
                    elif "loan interest rate" in formula_lower and "total_time_cost_of_loan" in breakdown_data:
                        tc = breakdown_data["total_time_cost_of_loan"].get("inputs", {})
                        subbed = f"{cls.format_value(tc.get('initial_cost_of_construction', 0))} $\\times$ {cls.format_value(tc.get('interest_rate', 0))} $\\times$ {cls.format_value(tc.get('time_for_construction_years', 0))}"
                else:
                    subbed = subbed.replace(" x ", " $\\times$ ").replace(" / ", " $\\div$ ")

                if subbed != str(formula).replace(" x ", " $\\times$ ").replace(" / ", " $\\div$ "):
                    lines.append(f"    \\\\ \\textit{{Substitution}}: {subbed}")
            lines.append("\\end{itemize}\n")

        input_vals = []
        if "inputs" in breakdown_data:
            lines.append("\\textbf{Input Parameters:}\n\\begin{itemize}")
            for key, val in breakdown_data["inputs"].items():
                clean_key = cls.clean_name(key).replace("_", "\\_")
                formatted_val = cls.format_value(val)
                lines.append(f"    \\item {clean_key}: {formatted_val}")
            lines.append("\\end{itemize}\n")


        if "computed_values" in breakdown_data:
            lines.append("\\textbf{Computed Results:}\n\\begin{itemize}")
            for key, val in breakdown_data["computed_values"].items():
                if isinstance(val, dict):
                    continue
                clean_key = cls.clean_name(key).replace("_", "\\_")
                lines.append(f"    \\item \\textbf{{{clean_key}}}: {cls.format_value(val)}")
            lines.append("\\end{itemize}\n")

        for key, val in breakdown_data.items():
            if isinstance(val, dict) and "formula" in val and "value" in val:
                lines.append(f"\\textbf{{{cls.clean_name(key)}:}} {cls.format_value(val['value'])} \\\\")
                lines.append(f"\\textit{{Formula:}} {cls.format_formula(val['formula'])} \\\\")
                if "note" in val:
                    lines.append(f"\\textit{{Note:}} {val['note']} \\\\")

        return "\n".join(lines)


def generate_latex_report(input_data, construction_costs, breakdowns, results, output_path=None):
    """To parse the breakdown dictionaries and insert them into the Latex template"""
    if not output_path:
        output_path = os.path.join(os.getcwd(), "LCCA_Report.tex")

    current_dir = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(current_dir, "template.tex")

    with open(template_path, "r", encoding="utf-8") as f:
        tex_template = Template(f.read())

    gp = input_data.get("general_parameters", {})

    dynamic_content_lines = []
    grand_total = 0

    try:
        dynamic_content_lines.append("\\section{Initial Stage Costs}")
        summary_tex, st1_total = LatexFormatter.generate_summary_table("Initial Stage", results.get("initial_stage", {}))
        dynamic_content_lines.append(summary_tex)
        grand_total += st1_total
        if "stage_costs_1-initial_cost_breakdown.json" in breakdowns:
            initial_data = breakdowns["stage_costs_1-initial_cost_breakdown.json"]
            dynamic_content_lines.append(LatexFormatter.generate_component_block("Initial Construction Summary", initial_data))
            if "total_time_cost_of_loan" in initial_data:
                dynamic_content_lines.append(LatexFormatter.generate_component_block("Time Cost of Loan", initial_data["total_time_cost_of_loan"]))

        dynamic_content_lines.append("\\section{Use Stage Costs}")
        summary_tex, st2_total = LatexFormatter.generate_summary_table("Use Stage", results.get("use_stage", {}))
        dynamic_content_lines.append(summary_tex)
        grand_total += st2_total
        if "stage_costs_2-use_stage_cost_breakdown.json" in breakdowns:
            use_data = breakdowns["stage_costs_2-use_stage_cost_breakdown.json"]
            for key, value in use_data.items():
                if isinstance(value, dict) and "breakdown" in value:
                    dynamic_content_lines.append(LatexFormatter.generate_component_block(key, value["breakdown"]))

        dynamic_content_lines.append("\\section{Reconstruction Costs}")
        summary_tex, st3_total = LatexFormatter.generate_summary_table("Reconstruction", results.get("reconstruction", {}))
        dynamic_content_lines.append(summary_tex)
        grand_total += st3_total
        if "stage_costs_3-Reconstruction_breakdown.json" in breakdowns:
            recon_data = breakdowns["stage_costs_3-Reconstruction_breakdown.json"]
            if "reconstruction_costs_breakdown" in recon_data:
                recon_b = recon_data["reconstruction_costs_breakdown"]
                if "total_scrap_value" in recon_data:
                    recon_b["total_scrap_value"] = recon_data["total_scrap_value"]
                dynamic_content_lines.append(LatexFormatter.generate_component_block("Reconstruction Breakdown", recon_b))
                if "time_cost_of_loan" in recon_data:
                    dynamic_content_lines.append(LatexFormatter.generate_component_block("Time Cost of Loan", recon_data["time_cost_of_loan"]))

        dynamic_content_lines.append("\\section{End of Life Costs}")
        summary_tex, st4_total = LatexFormatter.generate_summary_table("End of Life", results.get("end_of_life", {}))
        dynamic_content_lines.append(summary_tex)
        grand_total += st4_total
        if "stage_costs_4-end_of_life_breakdown.json" in breakdowns:
            eol_data = breakdowns["stage_costs_4-end_of_life_breakdown.json"]
            if "demolition_and_disposal_breakdown" in eol_data:
                eol_b = eol_data["demolition_and_disposal_breakdown"]
                if "total_scrap_value" in eol_data:
                    eol_b["total_scrap_value"] = eol_data["total_scrap_value"]
                dynamic_content_lines.append(LatexFormatter.generate_component_block("Demolition and Disposal", eol_b))

        dynamic_content_lines.append("\\section{Final Summary}")
        dynamic_content_lines.append(
            "The following tables aggregate the total lifecycle costs computed across all operational stages, categorized into Economic, Environmental, and Social factors to reflect a comprehensive Triple Bottom Line assessment.\\\\")

        stages_map = [
            ("Initial Stage", "initial_stage"),
            ("Use Stage", "use_stage"),
            ("Reconstruction Stage", "reconstruction"),
            ("End-of-Life Stage", "end_of_life")
        ]

        for display_name, stage_key in stages_map:
            stage_data = results.get(stage_key, {})
            if not stage_data or "Note" in stage_data:
                continue

            dynamic_content_lines.extend([
                "\\vspace{1em}",
                f"\\subsection*{{{display_name}}}",
                "\\begin{center}",
                "\\begin{tabular}{lr}",
                "\\toprule",
                "\\textbf{Category / Component} & \\textbf{Computed Value} \\\\",
                "\\midrule"
            ])

            stage_subtotal = 0
            for category in ["economic", "environmental", "social"]:
                if category in stage_data:
                    dynamic_content_lines.append(f"\\textbf{{{category.title()}}} & \\\\")
                    for comp_key, comp_val in stage_data[category].items():
                        if isinstance(comp_val, (int, float)):
                            dynamic_content_lines.append(
                                f"\\hspace{{1em}} {LatexFormatter.clean_name(comp_key)} & {LatexFormatter.format_value(comp_val)} \\\\")
                            stage_subtotal += comp_val

            dynamic_content_lines.extend([
                "\\midrule",
                f"\\textbf{{{display_name} Subtotal}} & \\textbf{{{LatexFormatter.format_value(stage_subtotal)}}} \\\\",
                "\\bottomrule",
                "\\end{tabular}",
                "\\end{center}"
            ])

        dynamic_content_lines.append(
            f"\\vspace{{2em}}\\noindent\\textbf{{\\Large Grand Total Life Cycle Cost: {LatexFormatter.format_value(grand_total)}}}")
    except Exception as e:
        dynamic_content_lines.append(f"% Error generating dynamic content: {str(e)}")

    dynamic_string = "\n\n".join(dynamic_content_lines)

    mapping = {
        "service_life_years": LatexFormatter.format_value(gp.get("service_life_years", "N/A")),
        "analysis_period_years": LatexFormatter.format_value(gp.get("analysis_period_years", "N/A")),
        "discount_rate_percent": LatexFormatter.format_value(gp.get("discount_rate_percent", "N/A")),
        "inflation_rate_percent": LatexFormatter.format_value(gp.get("inflation_rate_percent", "N/A")),
        "interest_rate_percent": LatexFormatter.format_value(gp.get("interest_rate_percent", "N/A")),
        "currency_conversion": LatexFormatter.format_value(gp.get("currency_conversion", "N/A")),

        "initial_construction_cost": LatexFormatter.format_value(construction_costs.get("initial_construction_cost", 0)),
        "initial_carbon_emissions_cost": LatexFormatter.format_value(construction_costs.get("initial_carbon_emissions_cost", 0)),
        "superstructure_construction_cost": LatexFormatter.format_value(construction_costs.get("superstructure_construction_cost", 0)),
        "total_scrap_value" : LatexFormatter.format_value(construction_costs.get("total_scrap_value", 0)),

        "dynamic_content": dynamic_string
    }

    final_text = tex_template.safe_substitute(mapping)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(final_text)