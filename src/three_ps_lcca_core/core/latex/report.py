import os
import re
from datetime import date


DEFAULT_REPORT_FILENAME = "LCCA_Report.tex"


def generate_latex_report(results, input_data, construction_costs, output_path=None):
    report_path = output_path or os.path.join(os.getcwd(), DEFAULT_REPORT_FILENAME)
    report_dir = os.path.dirname(report_path)
    if report_dir:
        os.makedirs(report_dir, exist_ok=True)

    content = _build_report(results, input_data, construction_costs)

    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write(content)

    return report_path


def _build_report(results, input_data, construction_costs):
    general_parameters = input_data.get("general_parameters", {})
    stages = [
        ("initial_stage", "Stage 1: Initial Construction"),
        ("use_stage", "Stage 2: Use (Maintenance)"),
        ("reconstruction", "Stage 3: Reconstruction"),
        ("end_of_life", "Stage 4: End-of-Life (Demolition)"),
    ]

    sections = [
        _latex_preamble(),
        _build_title_page(general_parameters),
        "\\tableofcontents\n\\newpage\n",
        "\\section{Project Parameters}\n",
        _build_key_value_table(
            [
                ("service_life_years", general_parameters.get("service_life_years")),
                (
                    "analysis_period_years",
                    general_parameters.get("analysis_period_years"),
                ),
                (
                    "discount_rate_percent",
                    general_parameters.get("discount_rate_percent"),
                ),
                (
                    "inflation_rate_percent",
                    general_parameters.get("inflation_rate_percent"),
                ),
                (
                    "interest_rate_percent",
                    general_parameters.get("interest_rate_percent"),
                ),
                ("currency_conversion", general_parameters.get("currency_conversion")),
            ],
            ["Parameter", "Value"],
        ),
        "\\section{Construction Cost Inputs}\n",
        _build_key_value_table(
            [
                (
                    "initial_construction_cost",
                    construction_costs.get("initial_construction_cost"),
                ),
                (
                    "initial_carbon_emissions_cost",
                    construction_costs.get("initial_carbon_emissions_cost"),
                ),
                (
                    "superstructure_construction_cost",
                    construction_costs.get("superstructure_construction_cost"),
                ),
                ("total_scrap_value", construction_costs.get("total_scrap_value")),
            ],
            ["Construction Input", "Value"],
        ),
    ]

    summary_rows = []
    grand_total = 0.0

    for stage_key, stage_title in stages:
        stage_data = results.get(stage_key, {})
        stage_total = _sum_stage_values(stage_data)
        grand_total += stage_total
        summary_rows.append((stage_title, stage_total))
        sections.append(_build_stage_section(stage_key, stage_title, stage_data))

    summary_rows.append(("Grand Total", grand_total))
    sections.append("\\section{Summary}\n")
    sections.append(
        _build_key_value_table(summary_rows, ["Stage", "Total Present Value"])
    )
    sections.append("\\end{document}\n")
    return "".join(sections)


def _latex_preamble():
    return r"""\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{tabularx}
\usepackage{array}
\usepackage{hyperref}
\usepackage{float}
\hypersetup{colorlinks=true,linkcolor=black,urlcolor=blue}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.6em}
\begin{document}
"""


def _build_title_page(general_parameters):
    return "".join(
        [
            "\\begin{titlepage}\n",
            "\\centering\n",
            "\\vspace*{3cm}\n",
            "{\\Huge \\textbf{Life Cycle Cost Analysis Report}\\par}\n",
            "\\vspace{1.5cm}\n",
            "{\\Large Engineering Review and Audit Record\\par}\n",
            "\\vfill\n",
            f"{{\\large Generated on {_escape_latex(date.today().isoformat())}\\par}}\n",
            "\\vspace{1cm}\n",
            _build_key_value_table(
                [
                    (
                        "service_life_years",
                        general_parameters.get("service_life_years"),
                    ),
                    (
                        "analysis_period_years",
                        general_parameters.get("analysis_period_years"),
                    ),
                    (
                        "discount_rate_percent",
                        general_parameters.get("discount_rate_percent"),
                    ),
                    (
                        "inflation_rate_percent",
                        general_parameters.get("inflation_rate_percent"),
                    ),
                    (
                        "interest_rate_percent",
                        general_parameters.get("interest_rate_percent"),
                    ),
                    (
                        "currency_conversion",
                        general_parameters.get("currency_conversion"),
                    ),
                ],
                ["Project Parameter", "Value"],
            ),
            "\\end{titlepage}\n",
        ]
    )


def _build_stage_section(stage_key, stage_title, stage_data):
    parts = [f"\\section{{{_escape_latex(stage_title)}}}\n"]

    if isinstance(stage_data, dict) and "Note" in stage_data:
        parts.append(_escape_latex(stage_data["Note"]))
        parts.append("\n")
        return "".join(parts)

    parts.append("\\subsection{Stage Summary}\n")
    parts.append(
        _build_key_value_table(
            _flatten_stage_rows(stage_data),
            ["Category", "Computed Value"],
        )
    )

    components = _extract_components(stage_key, stage_data)
    for component_name, component_data in components:
        parts.append(_build_component_section(component_name, component_data))

    return "".join(parts)


def _extract_components(stage_key, stage_data):
    debug_breakdown = stage_data.get("debug_breakdown") if isinstance(stage_data, dict) else None
    if not isinstance(debug_breakdown, dict):
        return []

    if stage_key == "initial_stage":
        return _extract_initial_stage_components(debug_breakdown)

    return [(_humanize(key), value) for key, value in debug_breakdown.items()]


def _extract_initial_stage_components(debug_breakdown):
    components = [
        (
            "Initial Construction Cost",
            {
                "formulae": {"initial_construction_cost": "initial_construction_cost"},
                "inputs": {
                    "initial_construction_cost": debug_breakdown.get("inputs", {}).get(
                        "initial_construction_cost"
                    )
                },
                "computed_values": {
                    "initial_construction_cost": debug_breakdown.get("inputs", {}).get(
                        "initial_construction_cost"
                    )
                },
            },
        ),
        (
            "Initial Material Carbon Emission Cost",
            {
                "formulae": {
                    "initial_material_carbon_emission_cost": "initial_carbon_cost"
                },
                "inputs": {
                    "initial_carbon_cost": debug_breakdown.get("inputs", {}).get(
                        "initial_carbon_cost"
                    )
                },
                "computed_values": {
                    "initial_material_carbon_emission_cost": debug_breakdown.get(
                        "inputs", {}
                    ).get("initial_carbon_cost")
                },
            },
        ),
    ]

    road_user_breakdown = debug_breakdown.get("road_user_cost_breakdown", {})
    if road_user_breakdown:
        components.extend(
            [
                (
                    "Initial Road User Cost",
                    {
                        "formulae": {
                            "initial_road_user_cost": road_user_breakdown.get(
                                "formulae", {}
                            ).get("road_user_cost")
                        },
                        "inputs": road_user_breakdown.get("inputs", {}),
                        "computed_values": {
                            "initial_road_user_cost": road_user_breakdown.get(
                                "computed_values", {}
                            ).get("road_user_cost")
                        },
                    },
                ),
                (
                    "Initial Vehicular Emission Cost",
                    {
                        "formulae": {
                            "initial_vehicular_emission_cost": road_user_breakdown.get(
                                "formulae", {}
                            ).get("vehicular_emission_cost")
                        },
                        "inputs": road_user_breakdown.get("inputs", {}),
                        "computed_values": {
                            "initial_vehicular_emission_cost": road_user_breakdown.get(
                                "computed_values", {}
                            ).get("vehicular_emission_cost")
                        },
                    },
                ),
            ]
        )

    time_cost_breakdown = debug_breakdown.get("total_time_cost_of_loan")
    if time_cost_breakdown:
        components.append(("Time Cost Of Loan", time_cost_breakdown))

    return components


def _build_component_section(component_name, component_data):
    parts = [f"\\subsection{{{_escape_latex(component_name)}}}\n"]

    if _is_breakdown_dict(component_data):
        parts.append(_build_breakdown_content(component_name, component_data, component_data))
        return "".join(parts)

    if isinstance(component_data, dict) and "breakdown" in component_data:
        parts.append(_build_breakdown_content(component_name, component_data["breakdown"], component_data))
        scalar_rows = _scalar_rows(component_data, exclude_keys={"breakdown"})
        if scalar_rows:
            parts.append("\\paragraph{Component Totals}\\mbox{}\\\\\n")
            parts.append(_build_key_value_table(scalar_rows, ["Output", "Value"]))
        return "".join(parts)

    if isinstance(component_data, dict) and "formula" in component_data and "value" in component_data:
        synthetic_breakdown = {
            "formulae": {"reported_value": component_data["formula"]},
            "inputs": {},
            "computed_values": {"reported_value": component_data["value"]},
        }
        parts.append(_build_breakdown_content(component_name, synthetic_breakdown, component_data))
        if "note" in component_data:
            parts.append(
                f"\\textbf{{Note:}} {_escape_latex(component_data['note'])}\\par\n"
            )
        return "".join(parts)

    if isinstance(component_data, dict):
        scalar_rows = _scalar_rows(component_data)
        nested_items = [
            (key, value) for key, value in component_data.items() if isinstance(value, dict)
        ]

        if scalar_rows:
            parts.append(_build_key_value_table(scalar_rows, ["Field", "Value"]))

        if nested_items:
            parts.append(
                "This component contains nested calculation outputs used by the engine.\n"
            )
            for nested_name, nested_value in nested_items:
                parts.append(
                    _build_component_section(_humanize(nested_name), nested_value)
                )
            return "".join(parts)

        if scalar_rows:
            return "".join(parts)

    parts.append(_build_key_value_table([("Value", component_data)], ["Field", "Value"]))
    return "".join(parts)


def _build_breakdown_content(component_name, breakdown, context):
    parts = []
    formulae = breakdown.get("formulae", {})
    inputs = breakdown.get("inputs", {})
    computed_values = breakdown.get("computed_values", {})
    supporting_rows = _scalar_rows(
        breakdown,
        exclude_keys={"formulae", "inputs", "computed_values", "breakdown"},
    )

    if formulae:
        for formula_key, formula_text in formulae.items():
            result_value = _resolve_formula_result(formula_key, computed_values, context)
            parts.append(
                f"\\subsubsection{{{_escape_latex(_humanize(formula_key))}}}\n"
            )
            parts.append(
                _build_formula_block(
                    component_name,
                    formula_key,
                    formula_text,
                    inputs,
                    computed_values,
                    result_value,
                    context,
                )
            )
    else:
        parts.append(
            "This component is reported as a structured set of intermediate values rather than named formula entries.\n"
        )

    if inputs:
        parts.append("\\paragraph{Input Values}\\mbox{}\\\\\n")
        parts.append(_build_key_value_table(_scalar_rows(inputs), ["Input", "Value"]))

    if computed_values:
        parts.append("\\paragraph{Computed Values}\\mbox{}\\\\\n")
        parts.append(
            _build_key_value_table(
                _scalar_rows(computed_values), ["Computed Quantity", "Value"]
            )
        )

    if supporting_rows:
        parts.append("\\paragraph{Supporting Values}\\mbox{}\\\\\n")
        parts.append(_build_key_value_table(supporting_rows, ["Field", "Value"]))

    nested_dict_rows = []
    for key, value in breakdown.items():
        if key in {"formulae", "inputs", "computed_values", "breakdown"}:
            continue
        if isinstance(value, dict) and not _is_breakdown_dict(value):
            nested_dict_rows.append((key, value))

    for nested_name, nested_value in nested_dict_rows:
        parts.append(_build_component_section(_humanize(nested_name), nested_value))

    return "".join(parts)


def _build_formula_block(
    component_name,
    formula_key,
    formula_text,
    inputs,
    computed_values,
    result_value,
    context,
):
    context_map = _flatten_scalar_context(context)
    context_map.update(inputs)
    context_map.update(computed_values)

    explanation = _explain_formula(component_name, formula_key)
    formatted_result = _format_value(result_value)
    symbolic_formula = _is_symbolic_formula(formula_text)

    parts = [
        f"{_escape_latex(explanation)}\\par\n",
        "\\paragraph{Formula}\\mbox{}\\\\\n",
    ]

    if symbolic_formula:
        substitution = _substitute_formula(formula_text, context_map)
        parts.extend(
            [
                _display_formula(formula_text),
                "\\paragraph{Substitution}\\mbox{}\\\\\n",
                _display_formula(substitution),
                "\\paragraph{Step-by-Step Derivation}\\mbox{}\\\\\n",
                "\\begin{enumerate}\n",
                f"\\item Start from the {_escape_latex(_humanize(formula_key)).lower()} relationship for {_escape_latex(component_name).lower()}.\n",
                "\\item Insert the input values and any required intermediate values shown in the tables for this component.\n",
                f"\\item Evaluate the substituted expression to obtain {_escape_latex(_humanize(formula_key)).lower()} = {_escape_latex(formatted_result)}.\n",
                "\\end{enumerate}\n",
            ]
        )
    else:
        parts.extend(
            [
                f"{_escape_latex(formula_text)}\\par\n",
                "\\paragraph{Step-by-Step Derivation}\\mbox{}\\\\\n",
                "\\begin{enumerate}\n",
                f"\\item Review the supporting inputs and computed values listed for {_escape_latex(component_name).lower()}.\n",
                "\\item Use the detailed supporting calculation blocks referenced in this component for the full derivation.\n",
                f"\\item The engine reports {_escape_latex(_humanize(formula_key)).lower()} = {_escape_latex(formatted_result)}.\n",
                "\\end{enumerate}\n",
            ]
        )

    parts.extend(
        [
            "\\paragraph{Final Computed Value}\\mbox{}\\\\\n",
            _display_formula(f"{_humanize(formula_key)} = {formatted_result}"),
        ]
    )

    return "".join(parts)


def _build_key_value_table(rows, headers):
    lines = [
        "\\begin{longtable}{p{0.55\\textwidth}p{0.35\\textwidth}}\n",
        "\\toprule\n",
        f"{_escape_latex(headers[0])} & {_escape_latex(headers[1])} \\\\ \n",
        "\\midrule\n",
        "\\endfirsthead\n",
        "\\toprule\n",
        f"{_escape_latex(headers[0])} & {_escape_latex(headers[1])} \\\\ \n",
        "\\midrule\n",
        "\\endhead\n",
    ]

    for key, value in rows:
        lines.append(
            f"{_escape_latex(_humanize(str(key)))} & {_escape_latex(_format_value(value))} \\\\ \n"
        )

    lines.extend(["\\bottomrule\n", "\\end{longtable}\n"])
    return "".join(lines)


def _flatten_stage_rows(stage_data):
    rows = []
    if not isinstance(stage_data, dict):
        return rows

    for group_name, group_values in stage_data.items():
        if group_name == "debug_breakdown":
            continue
        if isinstance(group_values, dict):
            for item_name, value in group_values.items():
                if isinstance(value, (int, float)):
                    rows.append((f"{group_name}: {item_name}", value))
        elif isinstance(group_values, (int, float, str)):
            rows.append((group_name, group_values))

    rows.append(("stage_total", _sum_stage_values(stage_data)))
    return rows


def _sum_stage_values(stage_data):
    total = 0.0
    if not isinstance(stage_data, dict):
        return total

    for key, value in stage_data.items():
        if key == "debug_breakdown":
            continue
        if isinstance(value, dict):
            total += _sum_stage_values(value)
        elif isinstance(value, (int, float)):
            total += float(value)

    return total


def _scalar_rows(data, exclude_keys=None):
    exclude_keys = exclude_keys or set()
    rows = []
    if not isinstance(data, dict):
        return rows

    for key, value in data.items():
        if key in exclude_keys:
            continue
        if isinstance(value, (int, float, str)):
            rows.append((key, value))
    return rows


def _flatten_scalar_context(data, prefix=""):
    flattened = {}
    if not isinstance(data, dict):
        return flattened

    for key, value in data.items():
        composite_key = f"{prefix}{key}" if not prefix else f"{prefix}_{key}"
        if isinstance(value, dict):
            flattened.update(_flatten_scalar_context(value, composite_key))
        elif isinstance(value, (int, float, str)):
            flattened[composite_key] = value

    return flattened


def _resolve_formula_result(formula_key, computed_values, context):
    if formula_key in computed_values:
        return computed_values[formula_key]

    flattened_context = {}
    if isinstance(context, dict):
        flattened_context.update(_flatten_numeric_context(context))

    key_tokens = set(_tokenize(formula_key))
    best_match = None
    best_score = -1
    for candidate_key, candidate_value in flattened_context.items():
        if not isinstance(candidate_value, (int, float)):
            continue
        candidate_tokens = set(_tokenize(candidate_key))
        score = len(key_tokens & candidate_tokens)
        if formula_key.startswith("present_value_of_") and candidate_key.startswith("total_"):
            score += 1
        if score > best_score:
            best_match = candidate_value
            best_score = score

    return best_match if best_match is not None else "Not explicitly reported"


def _flatten_numeric_context(data, prefix=""):
    flattened = {}
    if not isinstance(data, dict):
        return flattened

    for key, value in data.items():
        composite_key = f"{prefix}{key}" if not prefix else f"{prefix}_{key}"
        if isinstance(value, dict):
            flattened.update(_flatten_numeric_context(value, composite_key))
        else:
            flattened[composite_key] = value
    return flattened


def _substitute_formula(formula_text, context_map):
    substitution = formula_text
    tokens = sorted(set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", formula_text)), key=len, reverse=True)
    for token in tokens:
        resolved_value = _resolve_token_value(token, context_map)
        if resolved_value is None:
            continue
        substitution = re.sub(
            rf"\b{re.escape(token)}\b",
            _format_value(resolved_value),
            substitution,
        )
    return substitution


def _resolve_token_value(token, context_map):
    if token in context_map and isinstance(context_map[token], (int, float, str)):
        return context_map[token]

    token_tokens = set(_tokenize(token))
    best_value = None
    best_score = -1
    for candidate_key, candidate_value in context_map.items():
        if isinstance(candidate_value, dict):
            continue
        candidate_tokens = set(_tokenize(candidate_key))
        score = len(token_tokens & candidate_tokens)
        if token == "present_worth_factor" and "sum" in candidate_tokens:
            score += 2
        if token == "demolition_spwi" and "spwi" in candidate_tokens:
            score += 2
        if score > best_score:
            best_value = candidate_value
            best_score = score

    return best_value if best_score > 0 else None


def _display_formula(text):
    return f"\\[ {_latexify_expression(text)} \\]\n"


def _latexify_expression(text):
    pieces = []
    for token in str(text).split():
        if token == "x":
            pieces.append(r"\times")
        elif token == "/":
            pieces.append(token)
        elif re.fullmatch(r"-?\d+(\.\d+)?", token.replace(",", "")):
            pieces.append(token.replace(",", r"{,}"))
        else:
            pieces.append(r"\text{" + _escape_latex(token.replace("_", " ")) + "}")
    return " ".join(pieces)


def _is_breakdown_dict(value):
    return isinstance(value, dict) and any(
        key in value for key in ("formulae", "inputs", "computed_values")
    )


def _is_symbolic_formula(formula_text):
    text = str(formula_text)
    if text.lower().startswith("calculated based on"):
        return False
    return any(operator in text for operator in (" x ", " / ", " + ", " - ", "="))


def _tokenize(value):
    return [token for token in re.split(r"[^a-z0-9]+", str(value).lower()) if token]


def _humanize(value):
    text = str(value).replace("_", " ").replace("-", " ")
    return re.sub(r"\s+", " ", text).strip().title()


def _explain_formula(component_name, formula_key):
    key_text = _humanize(formula_key).lower()
    component_text = _humanize(component_name).lower()
    if "present value" in key_text:
        return (
            f"This calculation converts the {component_text} cost into present-value terms so that it can be compared consistently with the other lifecycle stages."
        )
    if "road user" in key_text:
        return (
            f"This calculation estimates the user-delay cost borne by traffic while the {component_text} activity is in progress."
        )
    if "vehicular emission" in key_text or "carbon" in key_text:
        return (
            f"This calculation quantifies the emissions-related cost associated with the {component_text} activity."
        )
    if "time cost of loan" in key_text:
        return (
            "This calculation estimates the financing burden during the construction or reconstruction period."
        )
    return f"This calculation evaluates {key_text} for the {component_text} component."


def _format_value(value):
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        formatted = f"{value:,.6f}".rstrip("0").rstrip(".")
        return formatted
    return str(value)


def _escape_latex(value):
    text = str(value)
    replacements = {
        "\\": r"\\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text