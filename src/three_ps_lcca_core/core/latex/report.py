"""
Human-readable LaTeX LCCA reports from analysis inputs and results (debug_detail).
"""

from __future__ import annotations

import os
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple, Union

Number = Union[int, float]

_CONSTRUCTION_DISPLAY_KEYS = (
    "initial_construction_cost",
    "initial_carbon_emissions_cost",
    "superstructure_construction_cost",
    "total_scrap_value",
)


def _latex_escape(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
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
    out = []
    for ch in str(text):
        out.append(replacements.get(ch, ch))
    return "".join(out)


def _fmt_num(value: Any) -> str:
    if value is None:
        return "---"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if isinstance(value, float) and (value != value):  # NaN
            return "NaN"
        if isinstance(value, float):
            return f"{value:,.6g}"
        return f"{value:,}"
    if isinstance(value, dict):
        return _latex_escape(str(value))
    return _latex_escape(str(value))


def _humanize_key(key: str) -> str:
    return key.replace("_", " ").strip().title()


def _iter_numeric_leaves(
    obj: Any,
    *,
    skip_keys: Iterable[str] = ("breakdown", "debug_detail", "formulae", "inputs", "debug"),
) -> List[Tuple[str, Number]]:
    skip = set(skip_keys)
    out: List[Tuple[str, Number]] = []

    def walk(prefix: str, node: Any) -> None:
        if isinstance(node, Mapping):
            if "Note" in node and len(node) <= 3:
                return
            for k, v in node.items():
                if k in skip:
                    continue
                p = f"{prefix}{k}" if prefix else str(k)
                walk(p, v)
        elif isinstance(node, (int, float)) and not isinstance(node, bool):
            out.append((prefix, node))

    walk("", obj)
    return out


def _stage_subtotal(stage: Mapping[str, Any]) -> float:
    total = 0.0
    for _, v in _iter_numeric_leaves(dict(stage)):
        total += float(v)
    return total


def _kv_table(rows: List[Tuple[str, Any]], col_width: str = r"p{0.42\textwidth}") -> str:
    lines = [
        r"\begin{tabular}{@{}l" + col_width + r"@{}}",
        r"\toprule",
        r"\textbf{Item} & \textbf{Value} \\",
        r"\midrule",
    ]
    for k, v in rows:
        lines.append(
            f"{_latex_escape(_humanize_key(k))} & {_fmt_num(v)} \\\\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines)


def _render_formulae_block(formulae: Mapping[str, Any]) -> str:
    parts = [r"\paragraph{Formulae.}"]
    parts.append(r"\begin{itemize}\setlength{\itemsep}{0.25em}")
    for name, expr in formulae.items():
        parts.append(
            r"\item \textbf{"
            + _latex_escape(_humanize_key(str(name)))
            + r":} \,"
            + _latex_escape(str(expr))
        )
    parts.append(r"\end{itemize}")
    return "\n".join(parts)


def _render_inputs_computed(
    inputs: Optional[Mapping[str, Any]],
    computed: Optional[Mapping[str, Any]],
) -> str:
    parts: List[str] = []
    if inputs:
        parts.append(r"\paragraph{Input values.}")
        rows = [(str(k), v) for k, v in inputs.items()]
        parts.append(_kv_table(rows, col_width=r"p{0.55\textwidth}"))
    if computed:
        parts.append(r"\paragraph{Computed values (substitution results).}")
        rows = [(str(k), v) for k, v in computed.items()]
        parts.append(_kv_table(rows, col_width=r"p{0.55\textwidth}"))
    return "\n".join(parts)


def _render_spwf_like(obj: Any, title: str) -> str:
    if not isinstance(obj, Mapping):
        return ""
    lines = [rf"\paragraph{{{_latex_escape(title)}}}"]
    if "total" in obj and "breakdown" in obj:
        bd = obj.get("breakdown") or {}
        ymap = bd.get("year_to_pwf") if isinstance(bd, Mapping) else None
        lines.append(
            r"The present-worth factor total is "
            + _fmt_num(obj.get("total"))
            + r", summed over discrete event years."
        )
        if isinstance(ymap, Mapping) and ymap:
            lines.append(r"\begin{tabular}{@{}rr@{}}")
            lines.extend([r"\toprule", r"Year $t$ & Factor $r^t$ \\", r"\midrule"])
            for y in sorted(ymap.keys(), key=lambda x: float(x)):
                lines.append(f"{_fmt_num(y)} & {_fmt_num(ymap[y])} \\\\")
            lines.extend([r"\bottomrule", r"\end{tabular}"])
        return "\n".join(lines)
    if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in obj.values()):
        lines.append(r"\begin{tabular}{@{}rr@{}}")
        lines.extend([r"\toprule", r"Key & Value \\", r"\midrule"])
        for k, v in obj.items():
            lines.append(f"{_latex_escape(str(k))} & {_fmt_num(v)} \\\\")
        lines.extend([r"\bottomrule", r"\end{tabular}"])
        return "\n".join(lines)
    return ""


def _render_breakdown_object(obj: Any, heading: str) -> str:
    """Render a single breakdown dict (formulae/inputs/computed_values) or recurse."""
    if obj is None:
        return ""
    if isinstance(obj, (str, int, float, bool)):
        return rf"\paragraph{{{_latex_escape(heading)}}}" + "\n" + _fmt_num(obj) + "\n"

    if isinstance(obj, Mapping) and set(["formulae", "inputs", "computed_values"]).issubset(
        set(obj.keys())
    ):
        chunks = [
            rf"\subsubsection{{{_latex_escape(heading)}}}",
            _render_formulae_block(obj["formulae"]),
            _render_inputs_computed(
                obj.get("inputs"), obj.get("computed_values")
            ),
        ]
        for k, v in obj.items():
            if k in ("formulae", "inputs", "computed_values"):
                continue
            if isinstance(v, Mapping) and (
                "total" in v or "year_to_pwf" in str(v)
            ):
                chunks.append(_render_spwf_like(v, _humanize_key(str(k))))
            elif isinstance(v, Mapping):
                sub = _render_breakdown_object(v, _humanize_key(str(k)))
                if sub:
                    chunks.append(sub)
        return "\n".join(chunks)

    if isinstance(obj, Mapping):
        chunks = [rf"\subsubsection{{{_latex_escape(heading)}}}"]
        if "formulae" in obj:
            chunks.append(_render_formulae_block(obj["formulae"]))
        if "inputs" in obj or "computed_values" in obj:
            chunks.append(
                _render_inputs_computed(obj.get("inputs"), obj.get("computed_values"))
            )
        for k, v in obj.items():
            if k in ("formulae", "inputs", "computed_values"):
                continue
            sub = _render_breakdown_object(v, _humanize_key(str(k)))
            if sub:
                chunks.append(sub)
        return "\n".join(chunks)

    return ""


def _plain_explanation_for_component(component_key: str) -> str:
    k = component_key.lower()
    if "routine_inspection" in k:
        return (
            "Routine inspection spreads a small annual percentage of the initial "
            "construction cost across the analysis horizon, discounted using the "
            "sum of present-worth factors for the inspection interval."
        )
    if "maintenance" in k and "carbon" in k:
        return (
            "Periodic maintenance captures recurring upkeep as a fraction of initial "
            "construction and initial embodied carbon costs, annualised and present-worth "
            "adjusted on the maintenance interval."
        )
    if "major_inspection" in k:
        return (
            "Major inspection represents less frequent, larger inspection interventions "
            "as a lump fraction of initial construction cost at the specified interval."
        )
    if "repair" in k:
        return (
            "Major repair aggregates material repair, carbon, road user disruption, and "
            "vehicular emission social costs over the repair interval and closure duration."
        )
    if "replacement" in k or "bearing" in k:
        return (
            "Replacement of bearings and expansion joints uses a fraction of the "
            "superstructure cost, plus disruption-related road user and emission costs."
        )
    if "demolition" in k or "end_of_life" in k or "eol" in k:
        return (
            "End-of-life demolition applies disposal percentages to initial construction "
            "and carbon baselines, scaled by the demolition present-worth index at the "
            "end of the analysis period."
        )
    if "reconstruction" in k:
        return (
            "Reconstruction occurs when the analysis period exceeds one service-life cycle; "
            "costs mirror initial construction but are brought to present worth at each "
            "reconstruction event, including demolition, rebuilding, scrap, and financing."
        )
    if "initial" in k:
        return (
            "The initial stage records first-cost construction and carbon, construction-period "
            "road user and emission social costs, and the time cost of financing during build."
        )
    return (
        "This component contributes to the lifecycle cost total using the documented "
        "inputs, factors, and formulae from the 3psLCCA engine (see formulae block below)."
    )


def _render_stage_debug_detail(stage_key: str, detail: Any) -> str:
    if not isinstance(detail, Mapping):
        return _render_breakdown_object(detail, _humanize_key(stage_key))

    parts: List[str] = []
    if stage_key == "initial_stage":
        parts.append(_render_breakdown_object(detail, "Initial stage calculations"))
        return "\n".join(parts)

    for comp_key, comp_val in detail.items():
        title = _humanize_key(str(comp_key))
        parts.append(r"\subsection{" + _latex_escape(title) + "}")
        parts.append(r"\paragraph{Purpose.}" + " " + _latex_escape(_plain_explanation_for_component(comp_key)))
        if isinstance(comp_val, Mapping) and comp_val.get("breakdown") is not None:
            parts.append(_render_breakdown_object(comp_val["breakdown"], "Calculation breakdown"))
            if "total" in comp_val:
                parts.append(
                    r"\paragraph{Reported total for this line item.} "
                    + _fmt_num(comp_val.get("total"))
                )
            if "total_maintenance_costs" in comp_val:
                parts.append(
                    r"\paragraph{Maintenance and carbon totals.} Maintenance: "
                    + _fmt_num(comp_val.get("total_maintenance_costs"))
                    + r"; carbon: "
                    + _fmt_num(comp_val.get("total_carbon_costs"))
                    + "."
                )
            for extra in (
                "total_major_inspection_costs",
                "total_major_repair_costs",
                "total_major_repair_carbon_costs",
                "total_major_repair_road_user_costs",
                "total_major_repair_vehicular_emission_costs",
                "total_replacement_costs",
                "total_replacement_road_user_costs",
                "total_replacement_vehicular_emission_costs",
            ):
                if extra in comp_val:
                    parts.append(
                        r"\paragraph{"
                        + _latex_escape(_humanize_key(extra))
                        + r".} "
                        + _fmt_num(comp_val.get(extra))
                    )
        else:
            sub = _render_breakdown_object(comp_val, title)
            if sub:
                parts.append(sub)
    return "\n".join(parts)


def _summary_table_for_stage(stage: Mapping[str, Any]) -> str:
    if "Note" in stage:
        return (
            r"\begin{tabular}{@{}p{0.9\textwidth}@{}}"
            + "\n"
            + r"\toprule "
            + _latex_escape(str(stage.get("Note")))
            + r" \\"
            + "\n"
            + r"\bottomrule"
            + "\n"
            + r"\end{tabular}"
        )
    rows = _iter_numeric_leaves(dict(stage))
    lines = [
        r"\begin{tabular}{@{}l r@{}}",
        r"\toprule",
        r"\textbf{Line item} & \textbf{Value} \\",
        r"\midrule",
    ]
    for label, val in rows:
        short = label if len(label) < 80 else label[:77] + "..."
        lines.append(f"{_latex_escape(_humanize_key(short))} & {_fmt_num(val)} \\\\")
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines)


def write_lcca_latex_report(
    input_data: Mapping[str, Any],
    construction_costs: Mapping[str, Any],
    results: Mapping[str, Any],
    output_path: str,
) -> str:
    """
    Write a pdflatex-ready LCCA report to ``output_path``.

    ``results`` must contain ``debug_detail`` on each stage dict when derivations
    are required (produced when the engine runs with ``debug=True``).

    Returns:
        Absolute path to the written file.
    """
    gp = dict(input_data.get("general_parameters") or {})
    lines: List[str] = []

    lines.append(r"\documentclass[11pt,a4paper]{article}")
    lines.append(r"\usepackage[margin=1in]{geometry}")
    lines.append(r"\usepackage{booktabs}")
    lines.append(r"\usepackage{longtable}")
    lines.append(r"\usepackage{hyperref}")
    lines.append(r"\usepackage{amsmath}")
    lines.append(r"\hypersetup{colorlinks=true, linkcolor=blue, urlcolor=blue}")
    lines.append(r"\title{Life Cycle Cost Analysis Report}")
    lines.append(r"\author{3psLCCA Engine}")
    lines.append(r"\date{\today}")
    lines.append(r"\begin{document}")
    lines.append(r"\maketitle")

    lines.append(r"\section*{Project parameters}")
    lines.append(
        "This section lists global economic assumptions used for discounting, "
        "inflation, and currency handling."
    )
    param_rows = [
        ("service_life_years", gp.get("service_life_years")),
        ("analysis_period_years", gp.get("analysis_period_years")),
        ("discount_rate_percent", gp.get("discount_rate_percent")),
        ("inflation_rate_percent", gp.get("inflation_rate_percent")),
        ("interest_rate_percent", gp.get("interest_rate_percent")),
        ("currency_conversion", gp.get("currency_conversion")),
    ]
    lines.append(_kv_table(param_rows, col_width=r"p{0.55\textwidth}"))

    lines.append(r"\section{Construction cost inputs}")
    lines.append(
        "Baseline construction and scrap inputs supplied to the lifecycle engine "
        "(excluding derived road-user blocks injected at runtime)."
    )
    cc_rows = [
        (k, construction_costs[k])
        for k in _CONSTRUCTION_DISPLAY_KEYS
        if k in construction_costs
    ]
    lines.append(_kv_table(cc_rows, col_width=r"p{0.55\textwidth}"))

    stage_defs: Tuple[Tuple[str, str, str], ...] = (
        ("initial_stage", "Initial construction", "I"),
        ("use_stage", "Use (maintenance and operations)", "II"),
        ("reconstruction", "Reconstruction", "III"),
        ("end_of_life", "End-of-life (demolition and disposal)", "IV"),
    )

    for key, title, _roman in stage_defs:
        lines.append(r"\section{" + _latex_escape(title) + "}")
        stage = results.get(key) or {}
        lines.append(r"\subsection*{Summary}")
        lines.append(_summary_table_for_stage(stage))
        detail = stage.get("debug_detail") if isinstance(stage, Mapping) else None
        if detail is not None:
            lines.append(r"\subsection*{Step-by-step derivations}")
            lines.append(_render_stage_debug_detail(key, detail))
        elif isinstance(stage, Mapping) and "Note" not in stage:
            lines.append(
                r"\paragraph{Note.} Detailed derivations were not attached "
                r"(\texttt{debug\_detail} missing). Re-run with \texttt{latex\_report=True}."
            )

    lines.append(r"\section{Lifecycle summary}")
    lines.append(
        "Totals below sum all numeric leaves in each stage payload (economic, environmental, "
        "and social), excluding attached breakdown trees."
    )
    lines.append(r"\begin{tabular}{@{}l r@{}}")
    lines.extend([r"\toprule", r"\textbf{Stage} & \textbf{Subtotal} \\", r"\midrule"])
    grand = 0.0
    for key, title, _ in stage_defs:
        st = results.get(key) or {}
        if isinstance(st, Mapping) and "Note" in st:
            lines.append(_latex_escape(title) + r" & (not applicable) \\")
            continue
        sub = _stage_subtotal(st)
        grand += sub
        lines.append(_latex_escape(title) + f" & {_fmt_num(sub)} \\\\")
    lines.extend(
        [
            r"\midrule",
            r"\textbf{Grand total} & " + _fmt_num(grand) + r" \\",
            r"\bottomrule",
            r"\end{tabular}",
        ]
    )

    lines.append(r"\end{document}")

    text = "\n\n".join(lines) + "\n"
    out_abs = os.path.abspath(output_path)
    parent = os.path.dirname(out_abs)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_abs, "w", encoding="utf-8") as f:
        f.write(text)
    return out_abs
